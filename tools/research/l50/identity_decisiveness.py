"""Measure whether resolving unmatched Epicure nodes is decisive for evaluation.

The 359-node development graph has 93 names without an exact Epicure vocabulary
row. Before assigning identity work, this tool asks a narrower question: if a
node were resolved, how many evaluation cases would become eligible, overall and
by repeated/unseen stratum?

Two eligibility views are reported:

- full-catalog: source and positive target both have a semantic vector;
- sampled-slate: all 21 sampled candidates have a semantic vector.

Marginal counts are computed one node at a time. They identify which rows could
change the comparison and which are merely numerological cleanup. This is a
coverage diagnostic only; no identity is assigned and no model is trained.

Usage:
    python -m tools.research.l50.identity_decisiveness \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --build-receipt evidence/l50-real-graph-20261206/build_receipt.json \
        --names evidence/l50-real-graph-20261206/names.json \
        --semantic-present evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_present.npy \
        --identity-request evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json \
        --out evidence/l50-real-graph-20261206/identity-decisiveness.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from tools.research.l50.arm_comparison import (
    ComparisonContract,
    build_candidate_universe,
    load_graph,
    read_layout_argument,
    split_edges,
)

FIXED_SPLIT_SEED = 20261021
FIXED_CANDIDATE_SEED = 20261022


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _counts(
    present: np.ndarray,
    source: np.ndarray,
    positive: np.ndarray,
    candidates: np.ndarray,
    strata: Sequence[str],
) -> Dict[str, Any]:
    source_ok = present[source]
    positive_ok = present[positive]
    both = source_ok & positive_ok
    complete_slate = present[candidates].all(axis=1)
    by_stratum = {}
    labels = np.asarray(list(strata), dtype=object)
    for stratum in sorted(set(strata)):
        mask = labels == stratum
        by_stratum[stratum] = {
            "cases": int(mask.sum()),
            "source_and_positive_present": int(both[mask].sum()),
            "full_sampled_slates": int(complete_slate[mask].sum()),
        }
    return {
        "cases": int(len(source)),
        "source_present": int(source_ok.sum()),
        "positive_present": int(positive_ok.sum()),
        "source_and_positive_present": int(both.sum()),
        "full_sampled_slates": int(complete_slate.sum()),
        "by_stratum": by_stratum,
    }


def build_report(
    graph_path: str,
    build_receipt_path: str,
    names_path: str,
    semantic_present_path: str,
    identity_request_path: str,
) -> Dict[str, Any]:
    build_receipt = json.load(open(build_receipt_path, "r", encoding="utf-8"))
    names = json.load(open(names_path, "r", encoding="utf-8"))["nodes"]
    graph, _layout = load_graph(graph_path, build_receipt["feature_layout"])
    present = np.load(semantic_present_path, allow_pickle=False)
    if present.shape != (len(names),):
        raise ValueError("semantic mask length does not match graph nodes")

    contract = ComparisonContract(
        seed=FIXED_SPLIT_SEED,
        split_seed=FIXED_SPLIT_SEED,
        candidate_seed=FIXED_CANDIDATE_SEED,
    )
    split = split_edges(graph, contract)
    test_src, test_dst = split["test"]
    candidates = build_candidate_universe(graph, contract, test_src, test_dst)
    source = test_src.numpy()
    positive = test_dst.numpy()
    candidate_matrix = candidates.numpy()
    strata = split["strata"]

    request = json.load(open(identity_request_path, "r", encoding="utf-8"))
    unmatched = request["unmatched_nodes"]
    missing_indices = [int(row["graph_node_index"]) for row in unmatched]
    if present[missing_indices].any():
        raise ValueError("identity request includes nodes already marked present")

    baseline = _counts(present, source, positive, candidate_matrix, strata)

    def with_resolved(indices: Sequence[int]) -> Dict[str, Any]:
        extended = present.copy()
        extended[list(indices)] = True
        return _counts(extended, source, positive, candidate_matrix, strata)

    by_status: Dict[str, Dict[str, Any]] = {}
    for status in sorted({row["status"] for row in unmatched}):
        indices = [int(row["graph_node_index"]) for row in unmatched if row["status"] == status]
        by_status[status] = {
            "nodes": len(indices),
            "resolved_all": with_resolved(indices),
        }

    all_resolved = with_resolved(missing_indices)

    per_node = []
    for row in unmatched:
        index = int(row["graph_node_index"])
        alone = with_resolved([index])
        per_node.append(
            {
                "graph_node_index": index,
                "graph_name": row["graph_name"],
                "status": row["status"],
                "as_source": int((source == index).sum()),
                "as_positive": int((positive == index).sum()),
                "appears_in_sampled_slates": int((candidate_matrix == index).any(axis=1).sum()),
                "marginal_eligible_cases": alone["source_and_positive_present"] - baseline["source_and_positive_present"],
                "marginal_full_slates": alone["full_sampled_slates"] - baseline["full_sampled_slates"],
            }
        )
    per_node.sort(
        key=lambda item: (
            item["as_source"] + item["as_positive"],
            item["appears_in_sampled_slates"],
            item["graph_name"],
        ),
        reverse=True,
    )

    decisive = [
        item
        for item in per_node
        if item["as_source"] or item["as_positive"] or item["marginal_full_slates"] > 0
    ]

    eighteen = by_status.get("epicure_name_exact_cosine_below_one", {})
    return {
        "record_type": "l50_identity_decisiveness",
        "state": "COVERAGE_DIAGNOSTIC_ONLY_NO_IDENTITY_ASSIGNED",
        "claim_eligible": False,
        "baseline": baseline,
        "if_all_18_candidate_rows_resolved": {
            "nodes": eighteen.get("nodes", 0),
            **eighteen.get("resolved_all", {}),
        },
        "if_all_93_resolved": all_resolved,
        "by_status": by_status,
        "decisive_node_count": len(decisive),
        "decisive_nodes": decisive,
        "per_node": per_node,
        "inputs": {
            "graph_sha256": sha256_file(graph_path),
            "build_receipt_sha256": sha256_file(build_receipt_path),
            "names_sha256": sha256_file(names_path),
            "semantic_present_sha256": sha256_file(semantic_present_path),
            "identity_request_sha256": sha256_file(identity_request_path),
        },
        "limits": [
            "counts describe the frozen 184-case development holdout only",
            "marginal counts are one-node-at-a-time and do not sum to the group effect",
            "no identity, alias, or vector was assigned",
            "a resolved row is assumed present; the real row still needs review",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--build-receipt", required=True)
    parser.add_argument("--names", required=True)
    parser.add_argument("--semantic-present", required=True)
    parser.add_argument("--identity-request", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = build_report(
        args.graph,
        args.build_receipt,
        args.names,
        args.semantic_present,
        args.identity_request,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({
        "baseline": report["baseline"],
        "if_all_18": report["if_all_18_candidate_rows_resolved"],
        "if_all_93": report["if_all_93_resolved"],
        "decisive_node_count": report["decisive_node_count"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
