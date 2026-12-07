"""L50: matched arm comparison for the contracted HGAT-vs-concatenation question.

The Lead board asks for one comparison: HGAT with feature-adaptive gating
against ordinary concatenation, on the same approved inputs, seeds, split,
candidate universe and evaluator. This module is the comparison harness. It is
preparation, not a result.

What it does
------------
1. Loads one heterogeneous graph and refuses it unless it matches the model
   contract (node type, edge type, feature width).
2. Splits substitution edges into train/validation/test with one seed.
3. Builds one candidate universe per test case and reuses it for both arms.
4. Trains both arms with the same seed, optimizer, epochs and objective.
5. Reports Hit@1/5/10 and MRR overall and by repeated/unseen stratum, with the
   full case count as the fixed denominator.

What it refuses
---------------
- A graph whose ingredient feature width is not the width the model class
  hardcodes. Padding the input would silently change the architecture, so the
  harness raises instead.
- A graph without a substitution edge type.
- Any receipt that would imply a claim. `claim_eligible` is always false here;
  the receipt names the reasons.

Strata are predeclared, not chosen after scoring:
    repeated  the test case's target ingredient appears as a training target
    unseen    the test case's target ingredient never appears in training

Both strata are reported. Neither is dropped.

Usage:
    python -m tools.research.l50.arm_comparison --graph path/to/graph.pt
    python -m tools.research.l50.arm_comparison --graph ... --json-out receipt.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_SEED = 20261021
DEFAULT_K_LIST: Tuple[int, ...] = (1, 5, 10)
EXPECTED_NODE_DIM = 511
MAX_FULL_CATALOG_CELLS = 100_000_000
DEFAULT_LAYOUT: Dict[str, Tuple[int, int]] = {
    "semantic": (0, 300),
    "nutritional": (300, 305),
    "chemical": (305, 511),
}
NODE_TYPE = "ingredient"
SUBSTITUTION_EDGE = ("ingredient", "substitutes", "ingredient")

STRATUM_REPEATED = "repeated"
STRATUM_UNSEEN = "unseen"
STRATA = (STRATUM_REPEATED, STRATUM_UNSEEN)


class ArmUnavailable(RuntimeError):
    """Raised when an input cannot support the comparison.

    The reason code is stable so a receipt can be read without prose.
    """

    def __init__(self, reason: str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True)
class ComparisonContract:
    """Everything that must be identical across arms, frozen before scoring."""

    seed: int = DEFAULT_SEED
    split_seed: int = DEFAULT_SEED
    candidate_seed: int = DEFAULT_SEED + 1
    k_list: Tuple[int, ...] = DEFAULT_K_LIST
    train_fraction: float = 0.8
    val_fraction: float = 0.1
    epochs: int = 5
    learning_rate: float = 0.01
    hidden_channels: int = 32
    num_heads: int = 2
    negatives_per_positive: int = 20
    candidate_mode: str = "sampled_negatives"
    max_cases: Optional[int] = None

    def validate(self) -> None:
        if not 0.0 < self.train_fraction < 1.0:
            raise ValueError("train_fraction must be in (0, 1)")
        if not 0.0 <= self.val_fraction < 1.0:
            raise ValueError("val_fraction must be in [0, 1)")
        if self.train_fraction + self.val_fraction >= 1.0:
            raise ValueError("train_fraction + val_fraction must leave a test split")
        if self.negatives_per_positive < 1:
            raise ValueError("negatives_per_positive must be >= 1")
        if self.candidate_mode not in ("sampled_negatives", "full_catalog"):
            raise ValueError("candidate_mode must be sampled_negatives or full_catalog")
        if not self.k_list:
            raise ValueError("k_list must not be empty")


@dataclass
class ArmResult:
    name: str
    kind: str
    overall: Dict[str, Any] = field(default_factory=dict)
    by_stratum: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    failures: int = 0
    denominator: int = 0
    mean_gate_weights: Optional[List[float]] = None
    train_loss_last_epoch: Optional[float] = None
    ranks: List[int] = field(default_factory=list)


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wilson_interval(hits: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Exact two-sided Wilson score interval for a proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = hits / total
    denominator = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def validate_layout(layout: Dict[str, Any], width: int) -> Dict[str, Tuple[int, int]]:
    """Accept a declared signal layout only if it tiles [0, width) exactly.

    A layout that leaves a gap, overlaps, or stops short would let the gated arm
    gate column ranges that do not correspond to the blocks it names. Refusing
    is the point.
    """
    parsed: Dict[str, Tuple[int, int]] = {}
    for name, bounds in layout.items():
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            raise ArmUnavailable("layout_malformed", f"{name!r} -> {bounds!r}")
        start, end = int(bounds[0]), int(bounds[1])
        if not 0 <= start < end <= width:
            raise ArmUnavailable(
                "layout_out_of_range", f"{name!r} -> [{start}, {end}) for width {width}"
            )
        parsed[str(name)] = (start, end)

    if not parsed:
        raise ArmUnavailable("layout_empty", "no signal blocks declared")

    ordered = sorted(parsed.items(), key=lambda item: item[1][0])
    cursor = 0
    for name, (start, end) in ordered:
        if start != cursor:
            raise ArmUnavailable(
                "layout_not_contiguous",
                f"{name!r} starts at {start}, expected {cursor}",
            )
        cursor = end
    if cursor != width:
        raise ArmUnavailable("layout_incomplete", f"layout covers 0..{cursor}, width is {width}")
    return parsed


def load_graph(path: str, feature_layout: Optional[Dict[str, Any]] = None) -> Tuple[Any, Dict[str, Tuple[int, int]]]:
    """Load and validate the graph against the declared model contract.

    Raises ArmUnavailable with a stable reason code on any mismatch.
    """
    try:
        import torch
        from torch_geometric.data import HeteroData
        from torch_geometric.data.storage import (
            BaseStorage,
            EdgeStorage,
            GlobalStorage,
            NodeStorage,
        )
    except ImportError as exc:
        raise ArmUnavailable("torch_geometric_unavailable", str(exc)) from exc

    if not os.path.isfile(path):
        raise ArmUnavailable("graph_missing", path)

    try:
        with torch.serialization.safe_globals(
            [HeteroData, BaseStorage, EdgeStorage, GlobalStorage, NodeStorage]
        ):
            graph = torch.load(path, map_location="cpu", weights_only=True)
    except Exception as exc:  # noqa: BLE001
        raise ArmUnavailable("graph_unreadable", type(exc).__name__) from exc

    if not isinstance(graph, HeteroData):
        raise ArmUnavailable("graph_not_heterodata", type(graph).__name__)

    if NODE_TYPE not in graph.node_types:
        raise ArmUnavailable("node_type_missing", f"{NODE_TYPE} not in {list(graph.node_types)}")

    features = getattr(graph[NODE_TYPE], "x", None)
    if features is None:
        raise ArmUnavailable("node_features_missing", f"{NODE_TYPE}.x is absent")
    width = int(features.shape[1])
    if not torch.isfinite(features).all():
        raise ArmUnavailable(
            "non_finite_node_features",
            "node feature matrix contains NaN or infinity; missing feature rows must be resolved or excluded by a frozen cohort rule",
        )

    if feature_layout is None:
        if width != EXPECTED_NODE_DIM:
            raise ArmUnavailable(
                "feature_width_mismatch",
                f"graph ingredient width {width} != model width {EXPECTED_NODE_DIM}; "
                "pass --feature-layout to declare the blocks the graph actually has",
            )
        layout = dict(DEFAULT_LAYOUT)
    else:
        layout = validate_layout(feature_layout, width)

    if SUBSTITUTION_EDGE not in graph.edge_types:
        raise ArmUnavailable(
            "substitution_edge_missing",
            f"{SUBSTITUTION_EDGE} not in {['|'.join(map(str, e)) for e in graph.edge_types]}",
        )

    return graph, layout


def split_edges(graph: Any, contract: ComparisonContract) -> Dict[str, Any]:
    """Deterministic edge split plus predeclared strata labels for test cases."""
    import torch

    edge_index = graph[SUBSTITUTION_EDGE].edge_index
    src, dst = edge_index[0], edge_index[1]
    keep = src != dst
    src, dst = src[keep], dst[keep]
    total = int(src.numel())
    if total < 3:
        raise ArmUnavailable("too_few_edges", f"{total} substitution edges")

    generator = torch.Generator().manual_seed(contract.split_seed)
    order = torch.randperm(total, generator=generator)
    n_train = int(total * contract.train_fraction)
    n_val = int(total * contract.val_fraction)
    n_train = max(n_train, 1)
    n_val = max(n_val, 1) if contract.val_fraction > 0 else 0
    if n_train + n_val >= total:
        n_val = max(total - n_train - 1, 0)

    train_idx = order[:n_train]
    val_idx = order[n_train : n_train + n_val]
    test_idx = order[n_train + n_val :]

    if test_idx.numel() == 0:
        raise ArmUnavailable("empty_test_split", f"{total} edges, split leaves no test case")

    train_targets = set(dst[train_idx].tolist())
    test_src = src[test_idx]
    test_dst = dst[test_idx]
    strata = [
        STRATUM_REPEATED if int(target) in train_targets else STRATUM_UNSEEN
        for target in test_dst.tolist()
    ]

    if contract.max_cases is not None and test_src.numel() > contract.max_cases:
        test_src = test_src[: contract.max_cases]
        test_dst = test_dst[: contract.max_cases]
        strata = strata[: contract.max_cases]

    return {
        "train": (src[train_idx], dst[train_idx]),
        "validation": (src[val_idx], dst[val_idx]) if n_val else None,
        "test": (test_src, test_dst),
        "strata": strata,
        "edge_counts": {"train": int(n_train), "validation": int(n_val), "test": int(test_src.numel())},
    }


def build_candidate_universe(
    graph: Any, contract: ComparisonContract, test_src: Any, test_dst: Any
) -> Any:
    """One fixed candidate matrix, positive at column 0, shared by every arm.

    `full_catalog` ranks every ingredient node (same catalog for every case);
    `sampled_negatives` is a development fallback and is always labeled as such.
    Full-catalog construction is guarded against unbounded matrix allocation.
    """
    import torch

    num_nodes = int(graph[NODE_TYPE].num_nodes)
    if contract.candidate_mode == "full_catalog":
        cells = int(test_src.numel()) * num_nodes
        if cells > MAX_FULL_CATALOG_CELLS:
            raise ArmUnavailable(
                "full_catalog_matrix_too_large",
                f"{test_src.numel()} cases × {num_nodes} nodes = {cells:,} cells exceeds "
                f"the local allocation guard {MAX_FULL_CATALOG_CELLS:,}",
            )
        candidates = torch.arange(num_nodes, dtype=torch.long).unsqueeze(0).repeat(test_src.numel(), 1)
        for row, positive in enumerate(test_dst.tolist()):
            positive = int(positive)
            pos = int(torch.nonzero(candidates[row] == positive, as_tuple=False)[0].item())
            candidates[row, 0], candidates[row, pos] = candidates[row, pos].clone(), candidates[row, 0].clone()
        return candidates

    generator = torch.Generator().manual_seed(contract.candidate_seed)
    candidates = torch.empty((test_src.numel(), contract.negatives_per_positive + 1), dtype=torch.long)
    for row in range(test_src.numel()):
        positive = int(test_dst[row])
        negative_set: List[int] = []
        seen = {positive, int(test_src[row])}
        while len(negative_set) < contract.negatives_per_positive:
            draw = int(torch.randint(0, num_nodes, (1,), generator=generator).item())
            if draw in seen:
                continue
            seen.add(draw)
            negative_set.append(draw)
        candidates[row, 0] = positive
        candidates[row, 1:] = torch.tensor(negative_set, dtype=torch.long)
    return candidates


def _forward(model: Any, kind: str, graph: Any, src: Any, candidates: Any) -> Tuple[Any, Any]:
    if kind == "gated":
        scores, gates = model(graph.x_dict, graph.edge_index_dict, src, candidates)
        return scores, gates
    scores = model(graph.x_dict, graph.edge_index_dict, src, candidates)
    return scores, None


def _encode_graph(model: Any, kind: str, graph: Any) -> Tuple[Any, Any]:
    """Encode the graph once so evaluation does not re-encode per case."""
    import torch

    with torch.no_grad():
        if kind == "gated":
            return model.encode(graph.x_dict, graph.edge_index_dict)
        return model.encode(graph.x_dict, graph.edge_index_dict), None


def _score_from_encoding(model: Any, encoding: Any, src: Any, candidates: Any) -> Any:
    import torch

    hidden = encoding[NODE_TYPE]
    src_emb = hidden[src]
    cand_emb = hidden[candidates]
    src_expanded = src_emb.unsqueeze(1).expand_as(cand_emb)
    flat = model.scorer(
        src_expanded.reshape(-1, src_expanded.size(-1)),
        cand_emb.reshape(-1, cand_emb.size(-1)),
    )
    return flat.reshape(src.size(0), -1)


def message_passing_graph(graph: Any, split: Dict[str, Any]) -> Dict[str, Any]:
    """Keep training positives out of held-out message-passing edges.

    Validation/test edges are labels, not graph context. Remove them and their
    reverse directions from the substitution relation. Other relations, such as
    measured co-occurrence, remain unchanged. The returned graph is a clone; the
    source artifact is not mutated.
    """
    import torch

    train_src, train_dst = split["train"]
    held_out = [split["validation"], split["test"]]
    excluded = set()
    for portion in held_out:
        if portion is None:
            continue
        src, dst = portion
        for left, right in zip(src.tolist(), dst.tolist()):
            excluded.add((int(left), int(right)))
            excluded.add((int(right), int(left)))

    keep = [
        (int(left), int(right)) not in excluded
        for left, right in zip(train_src.tolist(), train_dst.tolist())
    ]
    mask = torch.tensor(keep, dtype=torch.bool)
    train_edges = torch.stack([train_src[mask], train_dst[mask]])

    prepared = graph.clone()
    prepared[SUBSTITUTION_EDGE].edge_index = train_edges
    return {
        "graph": prepared,
        "source_train_edges": int(train_src.numel()),
        "message_passing_edges": int(train_edges.size(1)),
        "removed_held_out_edges": int(train_src.numel() - train_edges.size(1)),
        "excluded_held_out_pairs_in_both_directions": len(excluded),
    }


def _build_arm(kind: str, graph: Any, contract: ComparisonContract) -> Any:
    """Instantiate the named arm class.

    `research.hgat_model` reads `TOTAL_NODE_DIM` and `SIGNAL_SLICES` from module
    globals at construction and at forward time. `_layout_patch` sets them from
    the graph's declared layout, so the arm really is the class the proposal
    names, configured for the blocks the graph actually has.
    """
    try:
        from research.hgat_model import SignalAdaptiveGatingHGAT, SubstitutionHGAT
    except ImportError as exc:
        raise ArmUnavailable("model_module_unavailable", str(exc)) from exc

    import torch

    torch.manual_seed(contract.seed)
    metadata = graph.metadata()
    kwargs = dict(
        hidden_channels=contract.hidden_channels,
        out_channels=1,
        metadata=metadata,
        num_heads=contract.num_heads,
    )
    if kind == "gated":
        return SignalAdaptiveGatingHGAT(**kwargs)
    if kind == "concat":
        return SubstitutionHGAT(**kwargs)
    raise ArmUnavailable("unknown_arm_kind", kind)


class _layout_patch:
    """Temporarily set the model module's declared feature layout."""

    def __init__(self, layout: Dict[str, Tuple[int, int]]):
        self.layout = dict(layout)

    def __enter__(self):
        import research.hgat_model as module

        self._module = module
        self._old_slices = getattr(module, "SIGNAL_SLICES", None)
        self._old_dim = getattr(module, "TOTAL_NODE_DIM", None)
        module.SIGNAL_SLICES = dict(self.layout)
        module.TOTAL_NODE_DIM = max(end for _start, end in self.layout.values())
        return module

    def __exit__(self, *_exc):
        if self._old_slices is not None:
            self._module.SIGNAL_SLICES = self._old_slices
        if self._old_dim is not None:
            self._module.TOTAL_NODE_DIM = self._old_dim
        return False


def _train_arm(model: Any, kind: str, graph: Any, split: Dict[str, Any], contract: ComparisonContract) -> Optional[float]:
    import torch
    import torch.nn.functional as F

    # Dropout draws from the global RNG. Reseed here so training is reproducible
    # no matter how many random draws model construction consumed.
    torch.manual_seed(contract.seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=contract.learning_rate)
    train_src, train_dst = split["train"]
    generator = torch.Generator().manual_seed(contract.seed + 2)
    batch_size = 64
    last_loss = None
    model.train()
    for _epoch in range(contract.epochs):
        order = torch.randperm(train_src.numel(), generator=generator)
        total_loss = 0.0
        batches = 0
        for start in range(0, order.numel(), batch_size):
            idx = order[start : start + batch_size]
            src = train_src[idx]
            dst = train_dst[idx]
            negatives = torch.randint(
                0,
                int(graph[NODE_TYPE].num_nodes),
                (src.numel(), contract.negatives_per_positive),
                generator=generator,
            )
            candidates = torch.cat([dst.unsqueeze(1), negatives], dim=1)
            scores, _ = _forward(model, kind, graph, src, candidates)
            labels = torch.zeros(scores.size(0), dtype=torch.long)
            loss = F.cross_entropy(scores, labels)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())
            batches += 1
        last_loss = total_loss / max(batches, 1)
    return last_loss


def _rank_of_positive(scores: Any) -> Any:
    import torch

    positive = scores[:, 0]
    return (scores >= positive.unsqueeze(1)).sum(dim=1)


def _summarise(ranks: Sequence[int], k_list: Sequence[int]) -> Dict[str, Any]:
    total = len(ranks)
    if total == 0:
        return {"n": 0, "hit@k": {f"hit@{k}": None for k in k_list}, "mrr": None, "hit@1_ci": [0.0, 0.0]}
    hits = {k: sum(1 for rank in ranks if rank <= k) for k in k_list}
    reciprocal = sum(1.0 / rank for rank in ranks) / total
    lower, upper = wilson_interval(hits[k_list[0]], total)
    return {
        "n": total,
        "hit@k": {f"hit@{k}": hits[k] / total for k in k_list},
        "hit_counts": {f"hit@{k}": hits[k] for k in k_list},
        "mrr": reciprocal,
        "hit@1_ci": [lower, upper],
    }


def _evaluate_arm(
    model: Any,
    name: str,
    kind: str,
    graph: Any,
    candidates: Any,
    test_src: Any,
    strata: Sequence[str],
    k_list: Sequence[int],
    train_loss: Optional[float],
) -> ArmResult:
    import torch

    model.eval()
    encoding, gates = _encode_graph(model, kind, graph)
    ranks: List[int] = []
    failures = 0
    batch_size = 256
    with torch.no_grad():
        for start in range(0, test_src.numel(), batch_size):
            batch_src = test_src[start : start + batch_size]
            batch_candidates = candidates[start : start + batch_size]
            try:
                scores = _score_from_encoding(model, encoding, batch_src, batch_candidates)
                if not torch.isfinite(scores).all():
                    raise ValueError("non_finite_score")
                ranks.extend(int(rank) for rank in _rank_of_positive(scores).tolist())
            except Exception:  # noqa: BLE001 - a failure is an outcome, not a crash
                failures += batch_src.numel()
                ranks.extend([10**9] * batch_src.numel())

    result = ArmResult(
        name=name,
        kind=kind,
        failures=failures,
        denominator=len(ranks),
        train_loss_last_epoch=train_loss,
        ranks=ranks,
    )
    result.overall = _summarise(ranks, k_list)
    for stratum in STRATA:
        stratum_ranks = [rank for rank, label in zip(ranks, strata) if label == stratum]
        result.by_stratum[stratum] = _summarise(stratum_ranks, k_list)
    if gates is not None:
        result.mean_gate_weights = [float(value) for value in gates.mean(dim=0).tolist()]
    return result


def _masked_graph(graph: Any, layout: Dict[str, Tuple[int, int]], keep: Sequence[str]) -> Any:
    """Copy the graph with every block outside `keep` set to zero.

    Used for ablations. Zeroing is not the same as removing the block: the
    linear projection still has those parameters and still carries its bias.
    The receipt names the ablation accordingly.
    """
    import torch

    width = int(graph[NODE_TYPE].x.shape[1])
    mask = torch.zeros(width, dtype=torch.float32)
    for name in keep:
        start, end = layout[name]
        mask[start:end] = 1.0
    masked = graph.clone()
    masked[NODE_TYPE].x = graph[NODE_TYPE].x * mask.unsqueeze(0)
    return masked


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar test for paired binary outcomes."""
    total = b + c
    if total == 0:
        return 1.0
    tail = sum(math.comb(total, k) for k in range(0, min(b, c) + 1)) / (2.0 ** total)
    return min(1.0, 2.0 * tail)


def paired_comparison(left: ArmResult, right: ArmResult, k: int = 1) -> Dict[str, Any]:
    """Compare two arms case by case on the same test cases."""
    if left.denominator != right.denominator:
        return {"comparable": False, "reason": "denominators differ"}
    left_hits = [rank <= k for rank in left.ranks]
    right_hits = [rank <= k for rank in right.ranks]
    both = sum(1 for a, b in zip(left_hits, right_hits) if a and b)
    only_left = sum(1 for a, b in zip(left_hits, right_hits) if a and not b)
    only_right = sum(1 for a, b in zip(left_hits, right_hits) if b and not a)
    neither = sum(1 for a, b in zip(left_hits, right_hits) if not a and not b)
    return {
        "comparable": True,
        "k": k,
        "n": left.denominator,
        "both_hit": both,
        "only_" + left.name: only_left,
        "only_" + right.name: only_right,
        "neither_hit": neither,
        "hit_rate_delta": (only_left - only_right) / left.denominator,
        "mcnemar_exact_p": mcnemar_exact(only_left, only_right),
    }


def run_comparison(
    graph: Any,
    contract: ComparisonContract,
    graph_path: Optional[str] = None,
    layout: Optional[Dict[str, Tuple[int, int]]] = None,
    data_provenance: str = "unspecified",
    include_ablations: bool = False,
) -> Dict[str, Any]:
    """Run both arms on one graph and one candidate universe. Returns a receipt."""
    contract.validate()
    resolved_layout = dict(layout or DEFAULT_LAYOUT)
    split = split_edges(graph, contract)
    message_graph_info = message_passing_graph(graph, split)
    comparison_graph = message_graph_info["graph"]
    test_src, test_dst = split["test"]
    candidates = build_candidate_universe(graph, contract, test_src, test_dst)

    plans: List[Tuple[str, str, Any]] = [
        ("concat", "concat", comparison_graph),
        ("gated", "gated", comparison_graph),
    ]
    if include_ablations:
        for block in resolved_layout:
            plans.append(
                (
                    f"{block}_only",
                    "concat",
                    _masked_graph(comparison_graph, resolved_layout, [block]),
                )
            )

    arms: List[ArmResult] = []
    with _layout_patch(resolved_layout):
        for name, kind, arm_graph in plans:
            model = _build_arm(kind, arm_graph, contract)
            train_loss = _train_arm(model, kind, arm_graph, split, contract)
            arms.append(
                _evaluate_arm(
                    model,
                    name,
                    kind,
                    arm_graph,
                    candidates,
                    test_src,
                    split["strata"],
                    contract.k_list,
                    train_loss,
                )
            )

    by_name = {arm.name: arm for arm in arms}
    paired = {}
    if "concat" in by_name and "gated" in by_name:
        paired["gated_vs_concat"] = paired_comparison(by_name["gated"], by_name["concat"])
    for block in resolved_layout:
        ablation = f"{block}_only"
        if ablation in by_name:
            paired[f"gated_vs_{ablation}"] = paired_comparison(by_name["gated"], by_name[ablation])
            paired[f"{ablation}_vs_concat"] = paired_comparison(by_name[ablation], by_name["concat"])

    substitution = graph[NODE_TYPE, "substitutes", NODE_TYPE].edge_index
    directed_cases = int(substitution.shape[1])
    unique_pairs = len(
        {
            tuple(sorted((int(left), int(right))))
            for left, right in zip(substitution[0].tolist(), substitution[1].tolist())
        }
    )

    real_data = data_provenance == "measured"
    claim_blockers = [
        "graph_is_not_the_contracted_six_source_graph",
        "no_approved_case_labels_beyond_recorded_substitution_edges",
        "training_and_test_labels_share_one_source",
        "MISKG_mirror_to_original_release_lineage_not_verified",
        "MISKG_CC_BY_NC_4.0_restricts_derived_artifacts_to_noncommercial_use",
        "no_independent_test_partition_freeze",
    ]
    if contract.candidate_mode == "sampled_negatives":
        claim_blockers.insert(0, "candidate_universe_is_sampled_negatives_not_the_contracted_request_cohort")

    receipt = {
        "record_type": "lead_l50_arm_comparison",
        "state": (
            "REAL_DATA_MEASUREMENT_NOT_CONTRACT_BENCHMARK"
            if real_data
            else "PREPARATION_ONLY_NOT_BENCHMARK"
        ),
        "claim_eligible": False,
        "claim_blockers": claim_blockers,
        "data_provenance": data_provenance,
        "evaluation_scope": (
            "random edge holdout from this development graph; not the official Recipe1MSubs split"
        ),
        "holdout_definition": (
            "random edge split of the substitution relation on this graph: "
            f"{directed_cases} directed cases, {unique_pairs} unique undirected pairs"
        ),
        "official_recipe1msubs_test_labels_loaded_by_this_run": False,
        "graph": {
            "path": graph_path,
            "sha256": _sha256(graph_path) if graph_path and os.path.isfile(graph_path) else None,
            "node_types": list(graph.node_types),
            "edge_types": ["|".join(map(str, edge)) for edge in graph.edge_types],
            "node_sizes": {
                node_type: int(graph[node_type].num_nodes) for node_type in graph.node_types
            },
            "feature_width": int(graph[NODE_TYPE].x.shape[1]),
            "feature_layout": {name: list(bounds) for name, bounds in resolved_layout.items()},
        },
        "contract": asdict(contract),
        "split": split["edge_counts"],
        "message_passing": {
            key: value
            for key, value in message_graph_info.items()
            if key != "graph"
        },
        "candidate_universe": {
            "mode": contract.candidate_mode,
            "catalog_size": int(graph[NODE_TYPE].num_nodes),
            "candidates_per_case": int(candidates.shape[1]),
            "positive_column": 0,
            "source_node_included": contract.candidate_mode == "full_catalog",
            "candidate_seed": contract.candidate_seed if contract.candidate_mode == "sampled_negatives" else None,
            "allocation_guard_cells": MAX_FULL_CATALOG_CELLS if contract.candidate_mode == "full_catalog" else None,
        },
        "strata_counts": {
            stratum: sum(1 for label in split["strata"] if label == stratum) for stratum in STRATA
        },
        "arms": [asdict(arm) for arm in arms],
        "paired": paired,
    }
    return receipt


def read_layout_argument(value: Optional[str]) -> Optional[Dict[str, Any]]:
    """Accept a JSON object, or a path to one, or a build receipt that holds one."""
    if not value:
        return None
    text = value.strip()
    if text.startswith("{"):
        return json.loads(text)
    with open(text, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict) and "feature_layout" in payload:
        return payload["feature_layout"]
    return payload


def enable_determinism() -> None:
    """Make repeated runs of the same command produce the same numbers.

    Single-threaded CPU plus deterministic kernels removes the two sources of
    run-to-run variation that would otherwise make a receipt irreproducible.
    """
    import torch

    torch.set_num_threads(1)
    try:
        torch.use_deterministic_algorithms(True, warn_only=True)
    except Exception:  # noqa: BLE001 - older torch without the flag
        pass


def main(argv: Optional[List[str]] = None) -> int:
    enable_determinism()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True, help="path to a PyG HeteroData graph")
    parser.add_argument("--json-out", help="write the receipt to this path")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="model initialization/training seed")
    parser.add_argument("--split-seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--candidate-seed", type=int, default=DEFAULT_SEED + 1)
    parser.add_argument(
        "--candidate-mode",
        choices=["sampled_negatives", "full_catalog"],
        default="sampled_negatives",
        help="evaluation candidate universe; full_catalog evaluates every graph node per case",
    )
    parser.add_argument("--epochs", type=int, default=ComparisonContract.epochs)
    parser.add_argument("--max-cases", type=int, default=None)
    parser.add_argument(
        "--feature-layout",
        default=None,
        help=(
            "JSON object mapping signal name to [start, end), or a path to such a file, "
            "or a path to a build receipt containing feature_layout"
        ),
    )
    parser.add_argument(
        "--data-provenance",
        default="unspecified",
        choices=["unspecified", "measured", "synthetic"],
        help="what the graph's numbers came from; recorded in the receipt",
    )
    parser.add_argument(
        "--ablations",
        action="store_true",
        help="also run one concat arm per signal block, with the other blocks zeroed",
    )
    parser.add_argument(
        "--ai-service-src",
        default=os.environ.get("CHEFKIX_AI_SERVICE_SRC"),
        help="path to chefkix-ai-service/src so research.hgat_model imports",
    )
    args = parser.parse_args(argv)

    if args.ai_service_src and args.ai_service_src not in sys.path:
        sys.path.insert(0, args.ai_service_src)

    feature_layout = read_layout_argument(args.feature_layout)

    contract = ComparisonContract(
        seed=args.seed,
        split_seed=args.split_seed,
        candidate_seed=args.candidate_seed,
        candidate_mode=args.candidate_mode,
        epochs=args.epochs,
        max_cases=args.max_cases,
    )
    try:
        graph, layout = load_graph(args.graph, feature_layout)
    except ArmUnavailable as exc:
        receipt = {
            "record_type": "lead_l50_arm_comparison",
            "state": "ARMS_UNAVAILABLE",
            "reason": exc.reason,
            "detail": exc.detail,
            "graph_path": args.graph,
            "claim_eligible": False,
        }
        payload = json.dumps(receipt, indent=2, sort_keys=True)
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as handle:
                handle.write(payload + "\n")
        print(payload)
        return 3

    try:
        receipt = run_comparison(
            graph,
            contract,
            graph_path=args.graph,
            layout=layout,
            data_provenance=args.data_provenance,
            include_ablations=args.ablations,
        )
    except ArmUnavailable as exc:
        receipt = {
            "record_type": "lead_l50_arm_comparison",
            "state": "ARMS_UNAVAILABLE",
            "reason": exc.reason,
            "detail": exc.detail,
            "graph_path": args.graph,
            "candidate_mode": contract.candidate_mode,
            "claim_eligible": False,
        }
        payload = json.dumps(receipt, indent=2, sort_keys=True)
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as handle:
                handle.write(payload + "\n")
        print(payload)
        return 3

    payload = json.dumps(receipt, indent=2, sort_keys=True)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            handle.write(payload + "\n")
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
