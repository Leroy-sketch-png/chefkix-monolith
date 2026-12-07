from __future__ import annotations

import json

import numpy as np
import pytest
import torch
from torch_geometric.data import HeteroData

from tools.research.l50 import build_eligible_graph


def _write_inputs(tmp_path, total=6):
    rng = np.random.default_rng(0)
    semantic = rng.normal(size=(total, build_eligible_graph.SEMANTIC_WIDTH)).astype(np.float32)
    chemical = rng.normal(size=(total, build_eligible_graph.CHEMICAL_WIDTH)).astype(np.float32)
    semantic_present = np.array([True, True, False, True, True, False])
    chemical_present = np.ones(total, dtype=bool)
    # Excluded rows may contain NaN; the eligibility filter must drop them.
    semantic[semantic_present == False] = np.nan

    graph = HeteroData()
    graph["ingredient"].x = torch.zeros((total, 1), dtype=torch.float32)
    graph["ingredient"].num_nodes = total
    graph["ingredient", "substitutes", "ingredient"].edge_index = torch.tensor(
        [[0, 1, 3, 5], [1, 2, 4, 0]], dtype=torch.long
    )
    graph["ingredient", "co_occurs", "ingredient"].edge_index = torch.tensor(
        [[0, 1], [2, 3]], dtype=torch.long
    )

    graph_path = tmp_path / "graph.pt"
    torch.save(graph, graph_path)
    names_path = tmp_path / "names.json"
    names_path.write_text(json.dumps({"nodes": [f"n{i}" for i in range(total)]}), encoding="utf-8")
    semantic_path = tmp_path / "semantic.npy"
    np.save(semantic_path, semantic)
    semantic_present_path = tmp_path / "semantic_present.npy"
    np.save(semantic_present_path, semantic_present)
    chemical_path = tmp_path / "chemical.npy"
    np.save(chemical_path, chemical)
    chemical_present_path = tmp_path / "chemical_present.npy"
    np.save(chemical_present_path, chemical_present)
    identity_request_path = tmp_path / "identity_request.json"
    identity_request_path.write_text(
        json.dumps({"counts": {"unmatched_by_status": {"absent": 2}}}), encoding="utf-8"
    )
    return {
        "graph": str(graph_path),
        "names": str(names_path),
        "semantic_features": str(semantic_path),
        "semantic_present": str(semantic_present_path),
        "chemical_features": str(chemical_path),
        "chemical_present": str(chemical_present_path),
        "identity_request": str(identity_request_path),
    }


def test_eligibility_filter_drops_nodes_and_remaps_edges(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(build_eligible_graph, "EXPECTED_NODES", 4)
    monkeypatch.setattr(build_eligible_graph, "EXPECTED_EXCLUDED", 2)
    inputs = _write_inputs(tmp_path)

    receipt = build_eligible_graph.build(
        inputs["graph"],
        inputs["names"],
        inputs["semantic_features"],
        inputs["semantic_present"],
        inputs["chemical_features"],
        inputs["chemical_present"],
        inputs["identity_request"],
        str(tmp_path / "out"),
    )

    assert receipt["nodes"]["eligible"] == 4
    assert receipt["nodes"]["excluded"] == 2
    assert receipt["edges"]["ingredient|substitutes|ingredient"]["after"] == 2
    assert receipt["edges"]["ingredient|co_occurs|ingredient"]["after"] == 1
    assert receipt["feature_width"] == build_eligible_graph.SEMANTIC_WIDTH + build_eligible_graph.CHEMICAL_WIDTH

    graph = torch.load(tmp_path / "out" / "graph.pt", map_location="cpu", weights_only=False)
    x = graph["ingredient"].x
    assert x.shape == (4, receipt["feature_width"])
    assert torch.isfinite(x).all()
    assert graph["ingredient", "substitutes", "ingredient"].edge_index.tolist() == [[0, 2], [1, 3]]
    assert json.loads((tmp_path / "out" / "names.json").read_text(encoding="utf-8"))["nodes"] == [
        "n0",
        "n1",
        "n3",
        "n4",
    ]


def test_unexpected_eligible_count_is_refused(tmp_path) -> None:
    inputs = _write_inputs(tmp_path)
    with pytest.raises(ValueError):
        build_eligible_graph.build(
            inputs["graph"],
            inputs["names"],
            inputs["semantic_features"],
            inputs["semantic_present"],
            inputs["chemical_features"],
            inputs["chemical_present"],
            inputs["identity_request"],
            str(tmp_path / "out"),
        )


def test_standardize_block_gives_zero_mean_unit_variance() -> None:
    rng = np.random.default_rng(0)
    block = rng.normal(loc=5.0, scale=3.0, size=(50, 4)).astype(np.float32)
    scaled, stats = build_eligible_graph.standardize_block(block)
    assert np.allclose(scaled.mean(axis=0), 0.0, atol=1e-5)
    assert np.allclose(scaled.std(axis=0), 1.0, atol=1e-5)
    assert stats["constant_columns_zeroed"] == 0
    assert stats["row_l2_after_mean"] > 0


def test_standardize_block_zeroes_constant_columns() -> None:
    block = np.ones((10, 3), dtype=np.float32)
    block[:, 0] = np.arange(10, dtype=np.float32)
    scaled, stats = build_eligible_graph.standardize_block(block)
    assert stats["constant_columns_zeroed"] == 2
    assert np.all(scaled[:, 1:] == 0.0)
    assert np.allclose(scaled[:, 0].mean(), 0.0, atol=1e-5)


def test_standardize_option_balances_the_two_block_norms(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(build_eligible_graph, "EXPECTED_NODES", 4)
    monkeypatch.setattr(build_eligible_graph, "EXPECTED_EXCLUDED", 2)
    inputs = _write_inputs(tmp_path)
    receipt = build_eligible_graph.build(
        inputs["graph"],
        inputs["names"],
        inputs["semantic_features"],
        inputs["semantic_present"],
        inputs["chemical_features"],
        inputs["chemical_present"],
        inputs["identity_request"],
        str(tmp_path / "out"),
        standardize=True,
    )
    assert receipt["feature_scaling"]["mode"] == "per_block_zscore_over_eligible_nodes"
    graph = torch.load(tmp_path / "out" / "graph.pt", map_location="cpu", weights_only=False)
    x = graph["ingredient"].x
    semantic = x[:, : build_eligible_graph.SEMANTIC_WIDTH]
    chemical = x[:, build_eligible_graph.SEMANTIC_WIDTH :]
    assert torch.allclose(semantic.mean(dim=0), torch.zeros_like(semantic.mean(dim=0)), atol=1e-5)
    assert torch.allclose(chemical.mean(dim=0), torch.zeros_like(chemical.mean(dim=0)), atol=1e-5)
    assert torch.allclose(
        semantic.std(dim=0, unbiased=False), torch.ones_like(semantic.std(dim=0, unbiased=False)), atol=1e-4
    )
    assert torch.allclose(
        chemical.std(dim=0, unbiased=False), torch.ones_like(chemical.std(dim=0, unbiased=False)), atol=1e-4
    )
    assert torch.isfinite(x).all()
