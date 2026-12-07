"""Unit tests for L50: matched arm comparison harness.

The tests prove the harness's contract, not a scientific result:

1. The graph guard refuses a width mismatch instead of padding the input.
2. The graph guard refuses a graph with no substitution edge type.
3. The edge split and candidate universe are deterministic for one seed.
4. Strata partition every test case into exactly one label.
5. Both arms run on one graph and one candidate universe, with equal
   denominators and zero silent drops.
6. The receipt can never be read as a benchmark.

Tests that need the real model class are skipped when the sibling
`chefkix-ai-service` checkout is not reachable. Set `CHEFKIX_AI_SERVICE_SRC`
to its `src` directory to run them anywhere.
"""

from __future__ import annotations

import os
import sys

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_geometric")

from torch_geometric.data import HeteroData

from tools.research.l50.arm_comparison import (
    EXPECTED_NODE_DIM,
    STRATUM_REPEATED,
    STRATUM_UNSEEN,
    ArmUnavailable,
    ComparisonContract,
    build_candidate_universe,
    load_graph,
    run_comparison,
    split_edges,
    wilson_interval,
)


def _ai_service_src() -> str | None:
    explicit = os.environ.get("CHEFKIX_AI_SERVICE_SRC")
    if explicit and os.path.isdir(explicit):
        return explicit
    here = os.path.abspath(__file__)
    for _ in range(6):
        here = os.path.dirname(here)
        candidate = os.path.join(here, "chefkix-ai-service", "src")
        if os.path.isfile(os.path.join(candidate, "research", "hgat_model.py")):
            return candidate
    return None


def _require_model() -> None:
    src = _ai_service_src()
    if src is None:
        pytest.skip("chefkix-ai-service/src not reachable; set CHEFKIX_AI_SERVICE_SRC")
    if src not in sys.path:
        sys.path.insert(0, src)
    pytest.importorskip("research.hgat_model")


def make_graph(num_nodes: int = 30, width: int = EXPECTED_NODE_DIM, num_edges: int = 40) -> HeteroData:
    generator = torch.Generator().manual_seed(7)
    graph = HeteroData()
    graph["ingredient"].x = torch.randn(num_nodes, width, generator=generator)
    src = torch.randint(0, num_nodes, (num_edges,), generator=generator)
    dst = torch.randint(0, num_nodes, (num_edges,), generator=generator)
    keep = src != dst
    graph["ingredient", "substitutes", "ingredient"].edge_index = torch.stack([src[keep], dst[keep]])
    return graph


def save_graph(graph: HeteroData, tmp_path) -> str:
    path = os.path.join(str(tmp_path), "graph.pt")
    torch.save(graph, path)
    return path


def test_wilson_interval_bounds() -> None:
    lower, upper = wilson_interval(0, 10)
    assert lower == 0.0
    assert 0.25 < upper < 0.30
    lower, upper = wilson_interval(10, 10)
    assert 0.70 < lower < 0.75
    assert upper == pytest.approx(1.0)


def test_load_graph_refuses_feature_width_mismatch(tmp_path) -> None:
    path = save_graph(make_graph(width=560), tmp_path)
    with pytest.raises(ArmUnavailable) as caught:
        load_graph(path)
    assert caught.value.reason == "feature_width_mismatch"
    assert "511" in caught.value.detail


def test_load_graph_refuses_nonfinite_feature_rows(tmp_path) -> None:
    graph = make_graph(num_nodes=5, width=EXPECTED_NODE_DIM, num_edges=8)
    graph["ingredient"].x[0, 0] = float("nan")
    path = save_graph(graph, tmp_path)
    with pytest.raises(ArmUnavailable) as caught:
        load_graph(path)
    assert caught.value.reason == "non_finite_node_features"
    assert "missing feature rows" in caught.value.detail


def test_load_graph_refuses_missing_substitution_edge(tmp_path) -> None:
    graph = HeteroData()
    graph["ingredient"].x = torch.randn(5, EXPECTED_NODE_DIM)
    graph["ingredient", "co_occurs", "ingredient"].edge_index = torch.tensor([[0, 1], [1, 2]])
    path = save_graph(graph, tmp_path)
    with pytest.raises(ArmUnavailable) as caught:
        load_graph(path)
    assert caught.value.reason == "substitution_edge_missing"


def test_load_graph_accepts_contract_graph(tmp_path) -> None:
    path = save_graph(make_graph(), tmp_path)
    graph, layout = load_graph(path)
    assert int(graph["ingredient"].x.shape[1]) == EXPECTED_NODE_DIM
    assert layout == {
        "semantic": (0, 300),
        "nutritional": (300, 305),
        "chemical": (305, 511),
    }


def test_load_graph_accepts_declared_layout_for_other_width(tmp_path) -> None:
    path = save_graph(make_graph(width=319), tmp_path)
    graph, layout = load_graph(
        path, {"semantic": [0, 64], "chemical": [64, 319]}
    )
    assert int(graph["ingredient"].x.shape[1]) == 319
    assert layout == {"semantic": (0, 64), "chemical": (64, 319)}


def test_layout_must_tile_the_full_width(tmp_path) -> None:
    path = save_graph(make_graph(width=319), tmp_path)
    with pytest.raises(ArmUnavailable) as caught:
        load_graph(path, {"semantic": [0, 64], "chemical": [64, 300]})
    assert caught.value.reason == "layout_incomplete"


def test_layout_must_be_contiguous(tmp_path) -> None:
    path = save_graph(make_graph(width=319), tmp_path)
    with pytest.raises(ArmUnavailable) as caught:
        load_graph(path, {"semantic": [0, 64], "chemical": [100, 319]})
    assert caught.value.reason == "layout_not_contiguous"


def test_layout_patch_restores_module_globals() -> None:
    _require_model()
    import research.hgat_model as module

    before_slices = dict(module.SIGNAL_SLICES)
    before_dim = module.TOTAL_NODE_DIM
    from tools.research.l50.arm_comparison import _layout_patch

    with _layout_patch({"semantic": (0, 64), "chemical": (64, 319)}):
        assert module.TOTAL_NODE_DIM == 319
        assert module.SIGNAL_SLICES["chemical"] == (64, 319)
    assert module.SIGNAL_SLICES == before_slices
    assert module.TOTAL_NODE_DIM == before_dim


def test_split_is_deterministic() -> None:
    graph = make_graph()
    contract = ComparisonContract(epochs=1)
    first = split_edges(graph, contract)
    second = split_edges(graph, contract)
    assert torch.equal(first["train"][0], second["train"][0])
    assert torch.equal(first["test"][1], second["test"][1])
    assert first["edge_counts"] == second["edge_counts"]


def test_strata_partition_every_test_case() -> None:
    graph = make_graph()
    split = split_edges(graph, ComparisonContract(epochs=1))
    labels = split["strata"]
    assert len(labels) == split["edge_counts"]["test"]
    assert set(labels) <= {STRATUM_REPEATED, STRATUM_UNSEEN}


def test_strata_mark_unseen_targets() -> None:
    graph = HeteroData()
    graph["ingredient"].x = torch.randn(6, EXPECTED_NODE_DIM)
    # Four distinct targets; a 50% train split must leave some target unseen.
    graph["ingredient", "substitutes", "ingredient"].edge_index = torch.tensor(
        [[0, 1, 2, 3, 4, 5], [5, 4, 3, 2, 1, 0]]
    )
    split = split_edges(graph, ComparisonContract(epochs=1, train_fraction=0.5, val_fraction=0.0))
    assert STRATUM_UNSEEN in split["strata"]


def test_candidate_universe_positive_first_and_shared() -> None:
    graph = make_graph()
    contract = ComparisonContract(epochs=1, negatives_per_positive=5)
    split = split_edges(graph, contract)
    test_src, test_dst = split["test"]
    first = build_candidate_universe(graph, contract, test_src, test_dst)
    second = build_candidate_universe(graph, contract, test_src, test_dst)
    assert torch.equal(first, second)
    assert torch.equal(first[:, 0], test_dst)
    for row in range(first.size(0)):
        assert len(set(first[row].tolist())) == first.size(1)


def test_full_catalog_candidates_contain_every_node_per_case() -> None:
    graph = make_graph(num_nodes=17, num_edges=40)
    contract = ComparisonContract(epochs=1, candidate_mode="full_catalog")
    split = split_edges(graph, contract)
    test_src, test_dst = split["test"]
    candidates = build_candidate_universe(graph, contract, test_src, test_dst)

    assert candidates.shape == (len(test_src), 17)
    for row in range(len(test_src)):
        values = candidates[row].tolist()
        assert values[0] == int(test_dst[row])
        assert set(values) == set(range(17))
        assert int(test_src[row]) in values


def test_candidate_mode_validation_rejects_unknown_mode() -> None:
    contract = ComparisonContract(candidate_mode="random_guess")
    with pytest.raises(ValueError, match="candidate_mode"):
        contract.validate()


def test_max_cases_caps_test_split() -> None:
    graph = make_graph()
    split = split_edges(graph, ComparisonContract(epochs=1, max_cases=3))
    assert split["edge_counts"]["test"] == 3
    assert len(split["strata"]) == 3


def test_comparison_runs_both_arms_with_equal_denominators() -> None:
    _require_model()
    graph = make_graph(num_nodes=24, num_edges=40)
    contract = ComparisonContract(epochs=1, max_cases=6, hidden_channels=8, num_heads=2)
    expected_cases = min(contract.max_cases, split_edges(graph, contract)["edge_counts"]["test"])
    receipt = run_comparison(graph, contract)

    assert [arm["name"] for arm in receipt["arms"]] == ["concat", "gated"]
    denominators = {arm["denominator"] for arm in receipt["arms"]}
    assert denominators == {expected_cases}
    for arm in receipt["arms"]:
        assert arm["failures"] == 0
        assert arm["overall"]["n"] == expected_cases
        assert set(arm["by_stratum"]) == {STRATUM_REPEATED, STRATUM_UNSEEN}
        stratum_total = sum(part["n"] for part in arm["by_stratum"].values())
        assert stratum_total == expected_cases
        assert 0.0 <= arm["overall"]["hit@k"]["hit@1"] <= 1.0


def test_gated_arm_reports_gate_weights() -> None:
    _require_model()
    graph = make_graph(num_nodes=24, num_edges=40)
    contract = ComparisonContract(epochs=1, max_cases=4, hidden_channels=8, num_heads=2)
    receipt = run_comparison(graph, contract)
    gated = next(arm for arm in receipt["arms"] if arm["name"] == "gated")
    concat = next(arm for arm in receipt["arms"] if arm["name"] == "concat")
    assert gated["mean_gate_weights"] is not None
    assert len(gated["mean_gate_weights"]) == 3
    assert abs(sum(gated["mean_gate_weights"]) - 1.0) < 1e-4
    assert concat["mean_gate_weights"] is None


def test_comparison_is_deterministic() -> None:
    _require_model()
    graph = make_graph(num_nodes=24, num_edges=40)
    contract = ComparisonContract(epochs=1, max_cases=5, hidden_channels=8, num_heads=2)
    first = run_comparison(graph, contract)
    second = run_comparison(graph, contract)
    for left, right in zip(first["arms"], second["arms"]):
        assert left["overall"] == right["overall"]


def test_receipt_is_never_claim_eligible() -> None:
    _require_model()
    graph = make_graph(num_nodes=24, num_edges=40)
    receipt = run_comparison(graph, ComparisonContract(epochs=1, max_cases=3, hidden_channels=8))
    assert receipt["state"] == "PREPARATION_ONLY_NOT_BENCHMARK"
    assert receipt["claim_eligible"] is False
    assert receipt["claim_blockers"]


def test_cli_returns_three_on_unavailable_graph(tmp_path, capsys) -> None:
    from tools.research.l50.arm_comparison import main

    path = save_graph(make_graph(width=560), tmp_path)
    code = main(["--graph", path])
    assert code == 3
    assert "feature_width_mismatch" in capsys.readouterr().out


def _write_layout_fixture(tmp_path, builder_width: int, builder_comment: str, model_text: str):
    ai_root = os.path.join(str(tmp_path), "ai-service")
    kg_root = os.path.join(str(tmp_path), "kg")
    os.makedirs(os.path.join(ai_root, "src", "research"), exist_ok=True)
    os.makedirs(kg_root, exist_ok=True)
    with open(os.path.join(kg_root, "build_heterodata.py"), "w", encoding="utf-8") as handle:
        handle.write(f"dim_ingredient = {builder_width}\n# The 3-Vector Node combines{builder_comment}\n")
    with open(os.path.join(ai_root, "src", "research", "hgat_model.py"), "w", encoding="utf-8") as handle:
        handle.write(model_text)
    return ai_root, kg_root


def test_signal_layout_flags_width_disagreement(tmp_path) -> None:
    from tools.research.l50.inventory_arms import inspect_signal_layout

    ai_root, kg_root = _write_layout_fixture(
        tmp_path,
        builder_width=560,
        builder_comment=" Epicure (300), FooDB (256), and USDA (4) = 560 dimensions",
        model_text=(
            "TOTAL_NODE_DIM = 511\n"
            'SIGNAL_SLICES = {"semantic": (0, 300), "nutritional": (300, 305), "chemical": (305, 511)}\n'
        ),
    )
    layout = inspect_signal_layout(ai_root, kg_root, graph_width=560)
    assert layout["widths_agree"] is False
    assert layout["builder_declared_width"] == 560
    assert layout["gated_model_declared_width"] == 511
    assert layout["gated_model_slices"]["chemical"] == [305, 511]


def test_signal_layout_agrees_when_widths_match(tmp_path) -> None:
    from tools.research.l50.inventory_arms import inspect_signal_layout

    ai_root, kg_root = _write_layout_fixture(
        tmp_path,
        builder_width=511,
        builder_comment=" Epicure (300), FooDB (206), and USDA (5) = 511 dimensions",
        model_text="TOTAL_NODE_DIM = 511\n",
    )
    layout = inspect_signal_layout(ai_root, kg_root, graph_width=511)
    assert layout["widths_agree"] is True


def test_contract_graph_check_is_false_without_artifact(tmp_path) -> None:
    from tools.research.l50.inventory_arms import check_contracted_graph

    result = check_contracted_graph(str(tmp_path))
    assert result["available"] is False
    assert result["found"] == []


def test_message_passing_graph_excludes_validation_test_and_reverse_edges() -> None:
    from tools.research.l50.arm_comparison import message_passing_graph

    graph = make_graph(num_nodes=12, num_edges=40)
    contract = ComparisonContract(seed=11, epochs=1)
    split = split_edges(graph, contract)
    prepared = message_passing_graph(graph, split)
    edge_index = prepared["graph"]["ingredient", "substitutes", "ingredient"].edge_index
    actual = set(zip(edge_index[0].tolist(), edge_index[1].tolist()))
    held_out = set()
    for portion in (split["validation"], split["test"]):
        if portion is None:
            continue
        src, dst = portion
        for a, b in zip(src.tolist(), dst.tolist()):
            held_out.add((a, b))
            held_out.add((b, a))
    assert actual.isdisjoint(held_out)
    assert prepared["message_passing_edges"] == edge_index.size(1)
    assert prepared["removed_held_out_edges"] >= 0


def test_message_passing_graph_does_not_mutate_source() -> None:
    from tools.research.l50.arm_comparison import message_passing_graph

    graph = make_graph(num_nodes=12, num_edges=40)
    before = graph["ingredient", "substitutes", "ingredient"].edge_index.clone()
    split = split_edges(graph, ComparisonContract(seed=11, epochs=1))
    prepared = message_passing_graph(graph, split)
    assert torch.equal(graph["ingredient", "substitutes", "ingredient"].edge_index, before)
    assert prepared["graph"] is not graph


def test_seed_sweep_summary_is_descriptive_and_counts_direction() -> None:
    from tools.research.l50.seed_sweep import summarize

    runs = [
        {
            "arms": [
                {"name": "concat", "overall": {"hit@k": {"hit@1": 0.20}}},
                {"name": "gated", "overall": {"hit@k": {"hit@1": 0.25}}},
            ],
            "paired": {"gated_vs_concat": {"hit_rate_delta": 0.05}},
        },
        {
            "arms": [
                {"name": "concat", "overall": {"hit@k": {"hit@1": 0.30}}},
                {"name": "gated", "overall": {"hit@k": {"hit@1": 0.25}}},
            ],
            "paired": {"gated_vs_concat": {"hit_rate_delta": -0.05}},
        },
    ]
    result = summarize(runs)
    assert result["concat"]["mean_hit@1"] == pytest.approx(0.25)
    assert result["gated"]["mean_hit@1"] == pytest.approx(0.25)
    assert result["paired_sensitivity"]["gated_vs_concat"]["positive_seed_count"] == 1
    assert result["paired_sensitivity"]["gated_vs_concat"]["negative_seed_count"] == 1
    assert "not an inferential p-value" in result["paired_sensitivity"]["gated_vs_concat"]["interpretation"]


def test_split_seed_is_independent_from_model_seed() -> None:
    graph = make_graph()
    first = split_edges(
        graph,
        ComparisonContract(seed=11, split_seed=20261021, epochs=1),
    )
    second = split_edges(
        graph,
        ComparisonContract(seed=99, split_seed=20261021, epochs=1),
    )
    assert torch.equal(first["train"][0], second["train"][0])
    assert torch.equal(first["train"][1], second["train"][1])
    assert torch.equal(first["test"][0], second["test"][0])
    assert torch.equal(first["test"][1], second["test"][1])


def test_candidate_seed_is_independent_from_model_seed() -> None:
    graph = make_graph()
    split = split_edges(graph, ComparisonContract(split_seed=20261021, epochs=1))
    src, dst = split["test"]
    first = build_candidate_universe(
        graph, ComparisonContract(seed=11, candidate_seed=20261022), src, dst
    )
    second = build_candidate_universe(
        graph, ComparisonContract(seed=99, candidate_seed=20261022), src, dst
    )
    assert torch.equal(first, second)


def test_mcnemar_exact_bounds() -> None:
    from tools.research.l50.arm_comparison import mcnemar_exact

    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(5, 5) == 1.0
    assert mcnemar_exact(10, 0) < 0.01
    assert mcnemar_exact(0, 10) < 0.01
    assert mcnemar_exact(3, 0) > mcnemar_exact(10, 0)


def test_paired_comparison_counts_each_case_once() -> None:
    from tools.research.l50.arm_comparison import ArmResult, paired_comparison

    left = ArmResult(name="gated", kind="gated", denominator=6, ranks=[1, 1, 1, 5, 9, 1])
    right = ArmResult(name="concat", kind="concat", denominator=6, ranks=[1, 5, 9, 9, 1, 2])
    result = paired_comparison(left, right, k=1)
    assert result["comparable"] is True
    assert result["both_hit"] == 1
    assert result["only_gated"] == 3
    assert result["only_concat"] == 1
    assert result["neither_hit"] == 1
    assert result["hit_rate_delta"] == pytest.approx(2 / 6)
    assert 0.0 <= result["mcnemar_exact_p"] <= 1.0


def test_masked_graph_zeroes_only_the_kept_blocks() -> None:
    from tools.research.l50.arm_comparison import _masked_graph

    graph = make_graph(num_nodes=4, width=8)
    masked = _masked_graph(graph, {"a": (0, 3), "b": (3, 8)}, ["a"])
    assert torch.count_nonzero(masked["ingredient"].x[:, 3:]) == 0
    assert torch.equal(masked["ingredient"].x[:, :3], graph["ingredient"].x[:, :3])
    assert torch.equal(masked["ingredient", "substitutes", "ingredient"].edge_index,
                       graph["ingredient", "substitutes", "ingredient"].edge_index)


def test_uniformity_detects_pseudo_random_features() -> None:
    import numpy as np

    from tools.research.l50.inventory_arms import feature_uniformity

    rng = np.random.default_rng(7)
    noise = rng.random((500, 560), dtype=np.float32)
    result = feature_uniformity(noise)
    assert result["uniform_like"] is True
    assert result["columns_with_any_zero"] == 0
    assert result["histogram_max_relative_deviation"] < 0.05


def test_uniformity_accepts_structured_features() -> None:
    import numpy as np

    from tools.research.l50.inventory_arms import feature_uniformity

    rng = np.random.default_rng(7)
    # Sparse binary chemical block + small integer nutrition block: real data
    # shape, not a uniform sample.
    x = np.zeros((500, 560), dtype=np.float32)
    x[:, :300] = (rng.random((500, 300)) < 0.05).astype(np.float32)
    x[:, 300:556] = (rng.random((500, 256)) < 0.02).astype(np.float32)
    x[:, 556:560] = rng.integers(0, 400, size=(500, 4)).astype(np.float32)
    result = feature_uniformity(x)
    assert result["uniform_like"] is False
    assert result["columns_with_any_zero"] > 0


def test_uniformity_rejects_all_zero_matrix() -> None:
    import numpy as np

    from tools.research.l50.inventory_arms import feature_uniformity

    result = feature_uniformity(np.zeros((10, 560), dtype=np.float32))
    assert result["uniform_like"] is False
