"""Audit feature availability on a frozen development split without scoring.

This answers the L-01 coverage question raised by the Epicure projection: how
many source queries, positive targets and sampled candidate slates are affected
by the 93 unmatched graph nodes, split by repeated/unseen target stratum?

The script does not train a model, select a cohort, inspect the official
Recipe1MSubs test partition, impute missing values, or change the split. It
reuses the recorded development-graph seeds and sampled candidate universe.

Usage:
    python -m tools.research.l50.feature_coverage \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --build-receipt evidence/l50-real-graph-20261206/build_receipt.json \
        --names evidence/l50-real-graph-20261206/names.json \
        --semantic-present evidence/l50-real-graph-20261206/epicure-projection/semantic_present.npy \
        --chemical-present evidence/l50-real-graph-20261206/foodb-206-projection/chemical_present.npy \
        --nutrition-present evidence/l50-real-graph-20261206/usda-5d-projection/nutrition_present.npy \
        --out evidence/l50-real-graph-20261206/feature-coverage.json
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


def _partition_summary(
    source: np.ndarray,
    positive: np.ndarray,
    candidates: np.ndarray,
    feature_present: np.ndarray,
) -> Dict[str, Any]:
    source_ok = feature_present[source]
    positive_ok = feature_present[positive]
    candidate_ok = feature_present[candidates]
    complete_slate = candidate_ok.all(axis=1)
    missing_per_slate = (~candidate_ok).sum(axis=1)
    return {
        "cases": int(len(source)),
        "source_present": int(source_ok.sum()),
        "source_missing": int((~source_ok).sum()),
        "positive_present": int(positive_ok.sum()),
        "positive_missing": int((~positive_ok).sum()),
        "source_and_positive_present": int((source_ok & positive_ok).sum()),
        "source_or_positive_missing": int((~(source_ok & positive_ok)).sum()),
        "all_candidates_present": int(complete_slate.sum()),
        "candidate_slate_has_missing": int((~complete_slate).sum()),
        "candidate_slots": int(candidate_ok.size),
        "missing_candidate_slots": int((~candidate_ok).sum()),
        "max_missing_candidates_in_any_case": int(missing_per_slate.max()) if len(missing_per_slate) else 0,
    }


def summarize_coverage(
    source: np.ndarray,
    positive: np.ndarray,
    candidates: np.ndarray,
    strata: Sequence[str],
    feature_present: np.ndarray,
) -> Dict[str, Any]:
    if len(source) != len(positive) or len(source) != len(candidates) or len(source) != len(strata):
        raise ValueError("source, positive, candidates and strata must share the same case count")
    report = {"overall": _partition_summary(source, positive, candidates, feature_present)}
    by_stratum = {}
    labels = np.asarray(list(strata), dtype=object)
    for stratum in sorted(set(strata)):
        mask = labels == stratum
        by_stratum[str(stratum)] = _partition_summary(
            source[mask], positive[mask], candidates[mask], feature_present
        )
    report["by_stratum"] = by_stratum
    return report


def build_report(
    graph_path: str,
    build_receipt_path: str,
    names_path: str,
    semantic_present_path: str,
    chemical_present_path: str,
    nutrition_present_path: Optional[str] = None,
) -> Dict[str, Any]:
    build_receipt = json.load(open(build_receipt_path, "r", encoding="utf-8"))
    names_payload = json.load(open(names_path, "r", encoding="utf-8"))
    graph_names = names_payload["nodes"]
    graph, _layout = load_graph(graph_path, build_receipt["feature_layout"])
    if int(graph["ingredient"].num_nodes) != len(graph_names):
        raise ValueError("graph node count does not match names sidecar")

    semantic_present = np.load(semantic_present_path, allow_pickle=False)
    chemical_present = np.load(chemical_present_path, allow_pickle=False)
    if semantic_present.shape != (len(graph_names),):
        raise ValueError("semantic mask length does not match graph nodes")
    if chemical_present.shape != (len(graph_names),):
        raise ValueError("chemical mask length does not match graph nodes")
    nutrition_present = None
    if nutrition_present_path:
        nutrition_present = np.load(nutrition_present_path, allow_pickle=False)
        if nutrition_present.shape != (len(graph_names),):
            raise ValueError("nutrition mask length does not match graph nodes")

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

    report = {
        "record_type": "lead_l50_feature_coverage_audit",
        "state": "COVERAGE_ONLY_NO_SCORE_NO_COHORT_CHANGE",
        "claim_eligible": False,
        "official_recipe1msubs_test_labels_loaded_by_this_run": False,
        "dev_holdout": {
            "definition": "random edge split from the local 1,832-pair MISKG development graph; not official Recipe1MSubs validation or test",
            "counts": split["edge_counts"],
            "seeds": {
                "split": FIXED_SPLIT_SEED,
                "candidate_universe": FIXED_CANDIDATE_SEED,
            },
            "candidate_slots_per_case": int(candidate_matrix.shape[1]),
        },
        "feature_presence": {
            "graph_nodes": len(graph_names),
            "semantic_present_nodes": int(semantic_present.sum()),
            "semantic_missing_nodes": int((~semantic_present).sum()),
            "chemical_present_nodes": int(chemical_present.sum()),
            "chemical_missing_nodes": int((~chemical_present).sum()),
            "nutrition_present_nodes": (
                int(nutrition_present.sum()) if nutrition_present is not None else None
            ),
            "nutrition_missing_nodes": (
                int((~nutrition_present).sum()) if nutrition_present is not None else None
            ),
            "nutrition_block": (
                "PROJECTED_FROM_HAND_AUTHORED_TABLE; not source-verified"
                if nutrition_present is not None
                else "NOT_MATERIALIZED; coverage is unknown, not zero"
            ),
        },
        "semantic_coverage": summarize_coverage(
            source, positive, candidate_matrix, strata, semantic_present
        ),
        "chemical_coverage": summarize_coverage(
            source, positive, candidate_matrix, strata, chemical_present
        ),
        "inputs": {
            "graph_sha256": sha256_file(graph_path),
            "build_receipt_sha256": sha256_file(build_receipt_path),
            "names_sha256": sha256_file(names_path),
            "semantic_mask_sha256": sha256_file(semantic_present_path),
            "chemical_mask_sha256": sha256_file(chemical_present_path),
        },
        "interpretation_limits": [
            "counts describe only the current local MISKG development holdout",
            "not a cohort selection, benchmark result, or official test statement",
            "same split is preserved; no seed sweep or model scoring was performed",
            "missingness impact must be understood before any proposed case exclusion",
        ],
    }
    if nutrition_present is not None:
        report["nutrition_coverage"] = summarize_coverage(
            source, positive, candidate_matrix, strata, nutrition_present
        )
        report["inputs"]["nutrition_mask_sha256"] = sha256_file(nutrition_present_path)
        report["interpretation_limits"].append(
            "nutrition projection comes from a hand-authored table with no FDC IDs or verified per-100g basis"
        )
    return report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--build-receipt", required=True)
    parser.add_argument("--names", required=True)
    parser.add_argument("--semantic-present", required=True)
    parser.add_argument("--chemical-present", required=True)
    parser.add_argument(
        "--nutrition-present",
        default=None,
        help="optional nutrition presence mask; adds a nutrition coverage block",
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = build_report(
        args.graph,
        args.build_receipt,
        args.names,
        args.semantic_present,
        args.chemical_present,
        args.nutrition_present,
    )
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
