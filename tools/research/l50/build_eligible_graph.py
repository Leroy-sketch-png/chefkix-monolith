"""Build the eligible two-block graph for the L-01 matched comparison.

The model contract asks for `[Epicure 300 | USDA 5 | FooDB 206] = 511`. Two of
those blocks have full coverage on the 359-node development graph and one does
not:

- Epicure-Cooc semantic: 266/359 rows present (93 have no exact vocabulary row);
- FooDB 206 chemical: 359/359 rows present;
- USDA 5 nutritional: 60/359 rows present, from a hand-authored 119-row table.

This tool does not fill, interpolate, or drop silently. It applies one declared
missingness rule: **a node is eligible only if every included block is present**.
With the nutrition block omitted, eligibility is semantic AND chemical present.
That yields 266 nodes. Every edge touching an excluded node is dropped. The
catalog, the cases and the candidate universe are therefore all restricted to
the same eligible set, and the reduced denominator is explicit.

This is a deviation from the 511-D contract and is labeled as such. The exact
input still missing is named in the receipt.

Usage:
    python -m tools.research.l50.build_eligible_graph \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --names evidence/l50-real-graph-20261206/names.json \
        --semantic-features evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_features.npy \
        --semantic-present evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_present.npy \
        --chemical-features evidence/l50-real-graph-20261206/foodb-206-projection/chemical_features.npy \
        --chemical-present evidence/l50-real-graph-20261206/foodb-206-projection/chemical_present.npy \
        --identity-request evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json \
        --out-dir evidence/l50-eligible-20261207
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


SEMANTIC_WIDTH = 300
CHEMICAL_WIDTH = 206
FEATURE_LAYOUT = {"semantic": [0, SEMANTIC_WIDTH], "chemical": [SEMANTIC_WIDTH, SEMANTIC_WIDTH + CHEMICAL_WIDTH]}
EXPECTED_NODES = 266
EXPECTED_EXCLUDED = 93


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_npy(path: str) -> np.ndarray:
    return np.load(path, allow_pickle=False)


def standardize_block(block: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Z-score one feature block across the eligible nodes.

    The two included blocks do not share a scale: before scaling, a FooDB
    fingerprint row has an L2 norm around 11.6 while an Epicure-Cooc embedding
    row is around 1.7, and the mean per-column standard deviation is 0.43 versus
    0.09. On a concatenated vector the larger block dominates, which is a known
    way to make a per-signal gate collapse onto that block. This function
    equalises the per-column scale, not the row norm: a 300-column block still
    has a larger row norm than a 206-column block by construction, and that
    difference is inherent to the width, not to the units.

    A column with zero variance carries no information; it is set to zero and
    counted rather than silently divided by zero.
    """
    if block.size == 0:
        raise ValueError("empty feature block")
    mean = block.mean(axis=0)
    std = block.std(axis=0)
    constant = int((std == 0).sum())
    safe = np.where(std == 0, 1.0, std)
    scaled = ((block - mean) / safe).astype(np.float32)
    if constant:
        scaled[:, std == 0] = 0.0
    if not np.isfinite(scaled).all():
        raise ValueError("standardized block contains non-finite values")
    stats = {
        "columns": int(block.shape[1]),
        "constant_columns_zeroed": constant,
        "row_l2_before_mean": float(np.linalg.norm(block, axis=1).mean()),
        "row_l2_after_mean": float(np.linalg.norm(scaled, axis=1).mean()),
        "max_abs_after": float(np.abs(scaled).max()),
    }
    return scaled, stats


def build(
    graph_path: str,
    names_path: str,
    semantic_features_path: str,
    semantic_present_path: str,
    chemical_features_path: str,
    chemical_present_path: str,
    identity_request_path: str,
    out_dir: str,
    standardize: bool = False,
) -> Dict[str, Any]:
    import torch

    graph = torch.load(graph_path, map_location="cpu", weights_only=False)
    names = json.load(open(names_path, "r", encoding="utf-8"))["nodes"]
    semantic = _load_npy(semantic_features_path)
    semantic_present = _load_npy(semantic_present_path).astype(bool)
    chemical = _load_npy(chemical_features_path)
    chemical_present = _load_npy(chemical_present_path).astype(bool)

    total = len(names)
    if semantic.shape != (total, SEMANTIC_WIDTH):
        raise ValueError(f"semantic features {semantic.shape} != ({total}, {SEMANTIC_WIDTH})")
    if chemical.shape != (total, CHEMICAL_WIDTH):
        raise ValueError(f"chemical features {chemical.shape} != ({total}, {CHEMICAL_WIDTH})")
    if semantic_present.shape != (total,) or chemical_present.shape != (total,):
        raise ValueError("presence masks do not match the node count")

    keep = semantic_present & chemical_present
    kept_indices = np.flatnonzero(keep)
    excluded_indices = np.flatnonzero(~keep)
    if len(kept_indices) != EXPECTED_NODES:
        raise ValueError(f"expected {EXPECTED_NODES} eligible nodes; got {len(kept_indices)}")
    if len(excluded_indices) != EXPECTED_EXCLUDED:
        raise ValueError(f"expected {EXPECTED_EXCLUDED} excluded nodes; got {len(excluded_indices)}")

    old_to_new = np.full(total, -1, dtype=np.int64)
    old_to_new[kept_indices] = np.arange(len(kept_indices), dtype=np.int64)

    features = np.concatenate([semantic[kept_indices], chemical[kept_indices]], axis=1).astype(np.float32)
    scaling: Dict[str, Any] = {"mode": "none"}
    if standardize:
        semantic_scaled, semantic_stats = standardize_block(semantic[kept_indices])
        chemical_scaled, chemical_stats = standardize_block(chemical[kept_indices])
        features = np.concatenate([semantic_scaled, chemical_scaled], axis=1).astype(np.float32)
        scaling = {
            "mode": "per_block_zscore_over_eligible_nodes",
            "transductive": True,
            "blocks": {"semantic": semantic_stats, "chemical": chemical_stats},
            "note": (
                "statistics are computed over all 266 eligible nodes, including test nodes; "
                "this uses node features only, never labels"
            ),
        }
    if not np.isfinite(features).all():
        raise ValueError("eligible feature matrix contains non-finite values")
    if features.shape != (EXPECTED_NODES, SEMANTIC_WIDTH + CHEMICAL_WIDTH):
        raise ValueError(f"unexpected eligible feature shape {features.shape}")

    from torch_geometric.data import HeteroData

    eligible = HeteroData()
    eligible["ingredient"].x = torch.from_numpy(features)
    eligible["ingredient"].num_nodes = EXPECTED_NODES

    edge_counts = {}
    for edge_type in graph.edge_types:
        src, dst = graph[edge_type].edge_index
        src_np = src.numpy()
        dst_np = dst.numpy()
        mask = keep[src_np] & keep[dst_np]
        mapped_src = old_to_new[src_np[mask]]
        mapped_dst = old_to_new[dst_np[mask]]
        eligible[edge_type].edge_index = torch.from_numpy(
            np.stack([mapped_src, mapped_dst], axis=0).astype(np.int64)
        )
        edge_counts["|".join(map(str, edge_type))] = {
            "before": int(src.numel()),
            "after": int(mask.sum()),
            "dropped": int(src.numel() - mask.sum()),
        }

    substitution = eligible["ingredient", "substitutes", "ingredient"].edge_index
    undirected = {
        tuple(sorted((int(a), int(b))))
        for a, b in zip(substitution[0].tolist(), substitution[1].tolist())
        if int(a) != int(b)
    }

    os.makedirs(out_dir, exist_ok=True)
    graph_out = os.path.join(out_dir, "graph.pt")
    names_out = os.path.join(out_dir, "names.json")
    receipt_out = os.path.join(out_dir, "build_receipt.json")

    torch.save(eligible, graph_out)
    with open(names_out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"nodes": [names[int(i)] for i in kept_indices]}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    identity_request = json.load(open(identity_request_path, "r", encoding="utf-8"))
    status_counts = identity_request["counts"]["unmatched_by_status"]

    receipt = {
        "record_type": "l50_eligible_graph_build",
        "state": "ELIGIBLE_TWO_BLOCK_COHORT_NO_NUTRITION_BLOCK",
        "claim_eligible": False,
        "missingness_rule": (
            "a node is eligible only if every included feature block is present; "
            "no imputation, no zero fill, no fuzzy identity; nodes without a block are "
            "excluded from the catalog and every edge touching them is dropped"
        ),
        "included_blocks": ["semantic: Epicure-Cooc 300-D", "chemical: FooDB 206-D"],
        "omitted_blocks": [
            {
                "block": "nutritional: USDA 5-D",
                "reason": (
                    "60/359 nodes present from a hand-authored 119-row table; "
                    "no approved ingredient-to-FDC identity, form or unit mapping"
                ),
            }
        ],
        "contract_deviation": (
            "the 511-D model contract is not met: the nutrition block is omitted, so this "
            "is a 506-D eligible-input comparison, not the 511-D contract comparison"
        ),
        "exact_input_still_missing": [
            "approved USDA ingredient-to-FDC identity/form/unit mapping covering all 359 graph nodes",
            "approved FooDB 206-column manifest proving the model's original feature selection",
            "the contracted six-source graph",
            "candidate-level labels independent of MISKG",
        ],
        "nodes": {
            "total": total,
            "eligible": int(len(kept_indices)),
            "excluded": int(len(excluded_indices)),
            "excluded_by_status": status_counts,
            "excluded_names_first_20": [names[int(i)] for i in excluded_indices[:20]],
        },
        "edges": edge_counts,
        "substitution_cases": {
            "directed_edges": int(substitution.shape[1]),
            "unique_undirected_pairs": len(undirected),
        },
        "feature_layout": FEATURE_LAYOUT,
        "feature_width": SEMANTIC_WIDTH + CHEMICAL_WIDTH,
        "feature_scaling": scaling,
        "inputs": {
            "graph_sha256": sha256_file(graph_path),
            "names_sha256": sha256_file(names_path),
            "semantic_features_sha256": sha256_file(semantic_features_path),
            "semantic_present_sha256": sha256_file(semantic_present_path),
            "chemical_features_sha256": sha256_file(chemical_features_path),
            "chemical_present_sha256": sha256_file(chemical_present_path),
            "identity_request_sha256": sha256_file(identity_request_path),
        },
        "outputs": {
            "graph_sha256": sha256_file(graph_out),
            "names_sha256": sha256_file(names_out),
        },
        "limits": [
            "the eligible cohort is smaller than the graph; it is not the full catalog",
            "no nutrition signal is present, so no claim about USDA is possible from this graph",
            "the semantic block is Epicure-Cooc, a context-NPMI embedding, not Epicure-Core",
            (
                "per-block z-scoring uses all eligible nodes, including test nodes; it is "
                "transductive feature scaling, not label leakage"
                if standardize
                else "no feature scaling is applied; the two blocks differ in row norm"
            ),
        ],
    }
    with open(receipt_out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    return receipt


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--names", required=True)
    parser.add_argument("--semantic-features", required=True)
    parser.add_argument("--semantic-present", required=True)
    parser.add_argument("--chemical-features", required=True)
    parser.add_argument("--chemical-present", required=True)
    parser.add_argument("--identity-request", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--standardize-blocks",
        action="store_true",
        help="z-score each included feature block across eligible nodes before concatenation",
    )
    args = parser.parse_args(argv)

    receipt = build(
        args.graph,
        args.names,
        args.semantic_features,
        args.semantic_present,
        args.chemical_features,
        args.chemical_present,
        args.identity_request,
        args.out_dir,
        standardize=args.standardize_blocks,
    )
    print(
        json.dumps(
            {
                "nodes": receipt["nodes"],
                "edges": receipt["edges"],
                "substitution_cases": receipt["substitution_cases"],
                "feature_width": receipt["feature_width"],
                "outputs": receipt["outputs"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
