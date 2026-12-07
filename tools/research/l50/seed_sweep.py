"""Run a predeclared model-seed sensitivity sweep on one fixed dev graph.

The split seed and candidate-universe seed are fixed across all model seeds.
Only model initialization/training changes. This is a development-input
sensitivity check, not a contracted benchmark: the graph is a small intersection
of MISKG, FooDB, and FlavorGraph; its labels are not independent of MISKG.

No seed is selected after seeing scores. Default model seeds are
20261021..20261025. The report retains every seed/run and is always
claim-ineligible.

Usage:
    python -m tools.research.l50.seed_sweep \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --feature-layout evidence/l50-real-graph-20261206/build_receipt.json \
        --data-provenance measured --epochs 30 --ablations \
        --json-out evidence/l50-real-graph-20261206/seed-sweep.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
from typing import Any, Dict, List, Optional, Sequence

from tools.research.l50.arm_comparison import (
    ComparisonContract,
    enable_determinism,
    load_graph,
    read_layout_argument,
    run_comparison,
)

DEFAULT_MODEL_SEEDS = (20261021, 20261022, 20261023, 20261024, 20261025)
FIXED_SPLIT_SEED = 20261021
FIXED_CANDIDATE_SEED = 20261022


def _sha256(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def summarize(runs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    arm_names = [arm["name"] for arm in runs[0]["arms"]]
    result: Dict[str, Any] = {}
    for name in arm_names:
        values = [
            next(arm for arm in run["arms"] if arm["name"] == name)["overall"]["hit@k"]["hit@1"]
            for run in runs
        ]
        result[name] = {
            "mean_hit@1": statistics.mean(values),
            "sample_sd_hit@1": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min_hit@1": min(values),
            "max_hit@1": max(values),
            "per_seed_hit@1": values,
        }

    pair_names = sorted(set.intersection(*(set(run["paired"]) for run in runs))) if runs else []
    pair_summary = {}
    for name in pair_names:
        values = [run["paired"][name]["hit_rate_delta"] for run in runs]
        pair_summary[name] = {
            "mean_paired_hit_rate_delta": statistics.mean(values),
            "sample_sd_delta": statistics.stdev(values) if len(values) > 1 else 0.0,
            "positive_seed_count": sum(value > 0 for value in values),
            "negative_seed_count": sum(value < 0 for value in values),
            "zero_seed_count": sum(value == 0 for value in values),
            "per_seed_delta": values,
            "interpretation": "descriptive across model seeds; not an inferential p-value",
        }
    result["paired_sensitivity"] = pair_summary
    return result


def run_sweep(
    graph_path: str,
    layout_path: str,
    seeds: Sequence[int],
    epochs: int,
    data_provenance: str,
    include_ablations: bool,
    candidate_mode: str = "sampled_negatives",
) -> Dict[str, Any]:
    enable_determinism()
    graph, layout = load_graph(graph_path, read_layout_argument(layout_path))
    runs = []
    for seed in seeds:
        contract = ComparisonContract(
            seed=int(seed),
            split_seed=FIXED_SPLIT_SEED,
            candidate_seed=FIXED_CANDIDATE_SEED,
            epochs=epochs,
            candidate_mode=candidate_mode,
        )
        runs.append(
            run_comparison(
                graph,
                contract,
                graph_path=graph_path,
                layout=layout,
                data_provenance=data_provenance,
                include_ablations=include_ablations,
            )
        )

    return {
        "record_type": "lead_l50_dev_seed_sweep",
        "state": "EXPLORATORY_DEVELOPMENT_SENSITIVITY_NOT_BENCHMARK",
        "claim_eligible": False,
        "scope": "same graph, split, and candidate universe; model seed varies",
        "seeds": {
            "model": [int(seed) for seed in seeds],
            "split": FIXED_SPLIT_SEED,
            "candidate_universe": FIXED_CANDIDATE_SEED,
        },
        "epochs": epochs,
        "data_provenance": data_provenance,
        "candidate_mode": candidate_mode,
        "graph_path": os.path.abspath(graph_path),
        "graph_sha256": _sha256(graph_path),
        "official_recipe1msubs_test_labels_loaded_by_this_run": False,
        "holdout_definition": "random edge split from the 1,832 deduplicated local MISKG pairs; not official Recipe1MSubs validation or test",
        "split": runs[0]["split"] if runs else None,
        "message_passing": runs[0]["message_passing"] if runs else None,
        "strata_counts": runs[0]["strata_counts"] if runs else None,
        "claim_blockers": [
            "development_graph_is_not_the_contracted_six_source_graph",
            "labels_come_from_MISKG_and_are_not_an_independent_case_cohort",
            (
                "sampled_negative_universe_not_the_contracted_request_cohort"
                if candidate_mode == "sampled_negatives"
                else "full_catalog_here_is_the_graph_catalog_not_the_contracted_request_cohort"
            ),
            "only_10_unseen_cases_in_this_internal_random_holdout",
            "MISKG_mirror_to_original_release_lineage_not_verified",
            "MISKG_CC_BY_NC_4.0_restricts_derived_artifacts_to_noncommercial_use",
            "FooDB_fingerprint_commercial_use_requires_permission",
            "no_user_study_or_end_to_end_latency_measurement",
        ],
        "summary": summarize(runs) if runs else {},
        "runs": runs,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--feature-layout", required=True)
    parser.add_argument("--ai-service-src", default=os.environ.get("CHEFKIX_AI_SERVICE_SRC"))
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_MODEL_SEEDS)))
    parser.add_argument(
        "--data-provenance", choices=["measured", "synthetic", "unspecified"], default="measured"
    )
    parser.add_argument("--ablations", action="store_true")
    parser.add_argument(
        "--candidate-mode",
        choices=["sampled_negatives", "full_catalog"],
        default="sampled_negatives",
    )
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        parser.error("--seeds must contain at least two unique model seeds")
    if args.ai_service_src and args.ai_service_src not in sys.path:
        sys.path.insert(0, args.ai_service_src)

    report = run_sweep(
        args.graph,
        args.feature_layout,
        seeds,
        args.epochs,
        args.data_provenance,
        args.ablations,
        candidate_mode=args.candidate_mode,
    )
    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            handle.write(payload + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "runs"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
