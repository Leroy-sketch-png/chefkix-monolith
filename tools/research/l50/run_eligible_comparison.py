"""Run the matched L-01 comparison on the eligible two-block cohort.

This is the runnable, pinned comparison ARCHITECT asked L-01 to produce: the
same HGAT backbone, the same edge split, the same 5 model seeds and the same
full-catalog candidate universe for four arms:

    concat          ordinary concatenation of both blocks
    gated           feature-adaptive gating
    semantic_only   Epicure-Cooc block only, chemical block zeroed
    chemical_only   FooDB block only, semantic block zeroed

The cohort is the 266-node eligible set built by `build_eligible_graph.py`:
both included blocks present, no imputation, no zero fill. The nutrition block
is absent, so this is a **506-D eligible-input comparison, not the 511-D
contract comparison**. The receipt says so and names the exact input missing.

Every delta names its comparator. Per-seed exact McNemar is descriptive, not a
cross-seed inferential test. `claim_eligible` is always false.

Usage:
    python -m tools.research.l50.run_eligible_comparison \
        --graph evidence/l50-eligible-20261207/graph.pt \
        --feature-layout evidence/l50-eligible-20261207/build_receipt.json \
        --json-out evidence/l50-eligible-20261207/eligible-comparison.json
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
    mcnemar_exact,
    read_layout_argument,
    run_comparison,
)

DEFAULT_MODEL_SEEDS = (20261021, 20261022, 20261023, 20261024, 20261025)
FIXED_SPLIT_SEED = 20261021
FIXED_CANDIDATE_SEED = 20261022
K_LIST = (1, 5, 10)


def _sha256(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _arm_map(run: Dict[str, Any]) -> Dict[str, Any]:
    return {arm["name"]: arm for arm in run["arms"]}


def _mean(values: Sequence[float]) -> float:
    return statistics.mean(values) if values else float("nan")


def _sd(values: Sequence[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def summarize(runs: Sequence[Dict[str, Any]], k_list: Sequence[int]) -> Dict[str, Any]:
    arm_names = [arm["name"] for arm in runs[0]["arms"]]
    per_arm: Dict[str, Any] = {}
    for name in arm_names:
        row: Dict[str, Any] = {}
        for k in k_list:
            values = [
                _arm_map(run)[name]["overall"]["hit@k"][f"hit@{k}"] for run in runs
            ]
            row[f"hit@{k}"] = {
                "mean": _mean(values),
                "sample_sd": _sd(values),
                "min": min(values),
                "max": max(values),
                "per_seed": values,
            }
        mrr = [_arm_map(run)[name]["overall"]["mrr"] for run in runs]
        row["mrr"] = {"mean": _mean(mrr), "sample_sd": _sd(mrr), "per_seed": mrr}
        row["mean_gate_weights"] = [
            _arm_map(run)[name]["mean_gate_weights"] for run in runs
        ]
        per_arm[name] = row

    comparators = {
        "gated_vs_concat": ("gated", "concat"),
        "gated_vs_semantic_only": ("gated", "semantic_only"),
        "semantic_only_vs_concat": ("semantic_only", "concat"),
        "gated_vs_chemical_only": ("gated", "chemical_only"),
        "chemical_only_vs_concat": ("chemical_only", "concat"),
    }
    paired: Dict[str, Any] = {}
    for comparator, (left_name, right_name) in comparators.items():
        if left_name not in arm_names or right_name not in arm_names:
            continue
        entry: Dict[str, Any] = {}
        for k in k_list:
            deltas: List[float] = []
            p_values: List[float] = []
            b_values: List[int] = []
            c_values: List[int] = []
            for run in runs:
                arms = _arm_map(run)
                left = arms[left_name]["ranks"]
                right = arms[right_name]["ranks"]
                b = sum(1 for l_rank, r_rank in zip(left, right) if l_rank <= k < r_rank)
                c = sum(1 for l_rank, r_rank in zip(left, right) if r_rank <= k < l_rank)
                deltas.append((b - c) / len(left))
                b_values.append(b)
                c_values.append(c)
                p_values.append(mcnemar_exact(b, c))
            entry[f"hit@{k}_delta"] = {
                "mean": _mean(deltas),
                "sample_sd": _sd(deltas),
                "seeds_positive": sum(1 for value in deltas if value > 0),
                "seeds_negative": sum(1 for value in deltas if value < 0),
                "seeds_exact_p_below_0_05": sum(1 for p in p_values if p < 0.05),
                "per_seed": deltas,
                "per_seed_exact_p": p_values,
                "per_seed_only_left_hits": b_values,
                "per_seed_only_right_hits": c_values,
            }
        mrr_deltas = [
            _arm_map(run)[left_name]["overall"]["mrr"]
            - _arm_map(run)[right_name]["overall"]["mrr"]
            for run in runs
        ]
        entry["mrr_delta"] = {
            "mean": _mean(mrr_deltas),
            "sample_sd": _sd(mrr_deltas),
            "seeds_positive": sum(1 for value in mrr_deltas if value > 0),
            "per_seed": mrr_deltas,
        }
        entry["left"] = left_name
        entry["right"] = right_name
        paired[comparator] = entry
    return {"per_arm": per_arm, "paired": paired}


def run(
    graph_path: str,
    layout_path: str,
    seeds: Sequence[int],
    epochs: int,
    candidate_mode: str,
    include_ablations: bool,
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
                data_provenance="measured",
                include_ablations=include_ablations,
            )
        )

    summary = summarize(runs, K_LIST)
    paired = summary["paired"]
    gated_vs_concat = paired.get("gated_vs_concat", {}).get("hit@1_delta", {})
    return {
        "record_type": "lead_l50_eligible_comparison",
        "state": "REAL_MEASUREMENT_ELIGIBLE_TWO_BLOCK_COHORT_NOT_CONTRACT",
        "claim_eligible": False,
        "cohort": {
            "definition": (
                "266-node eligible set: Epicure-Cooc semantic block and FooDB chemical "
                "block both present; no imputation; no zero fill"
            ),
            "feature_layout": {name: list(bounds) for name, bounds in layout.items()},
            "feature_width": int(graph["ingredient"].x.shape[1]),
            "nodes": int(graph["ingredient"].num_nodes),
            "omitted_block": "USDA 5-D nutrition (60/359 coverage, hand-authored table)",
            "contract_deviation": (
                "506-D eligible-input comparison, not the 511-D contract comparison"
            ),
        },
        "contract": {
            "model_seeds": [int(seed) for seed in seeds],
            "split_seed": FIXED_SPLIT_SEED,
            "candidate_seed": FIXED_CANDIDATE_SEED,
            "epochs": epochs,
            "candidate_mode": candidate_mode,
            "catalog_size": int(graph["ingredient"].num_nodes),
            "candidates_per_case": int(graph["ingredient"].num_nodes),
            "k_list": list(K_LIST),
            "arms": ["concat", "gated", "semantic_only", "chemical_only"],
        },
        "split": runs[0]["split"],
        "message_passing": runs[0]["message_passing"],
        "strata_counts": runs[0]["strata_counts"],
        "candidate_universe": runs[0]["candidate_universe"],
        "graph": {
            "path": os.path.abspath(graph_path),
            "sha256": _sha256(graph_path),
        },
        "summary": summary,
        "headline": {
            "gated_minus_concat_hit@1_mean": gated_vs_concat.get("mean"),
            "gated_minus_concat_seeds_positive": gated_vs_concat.get("seeds_positive"),
            "gated_minus_concat_seeds_exact_p_below_0_05": gated_vs_concat.get(
                "seeds_exact_p_below_0_05"
            ),
            "note": (
                "one frozen split; per-seed exact McNemar is descriptive. A delta below "
                "the design's minimum detectable difference is directional only."
            ),
        },
        "claim_blockers": [
            "eligible_two_block_cohort_omits_the_nutrition_block",
            "catalog_restricted_to_266_of_359_nodes",
            "development_graph_is_not_the_contracted_six_source_graph",
            "labels_come_from_MISKG_and_are_not_an_independent_case_cohort",
            "MISKG_mirror_to_original_release_lineage_not_verified",
            "MISKG_CC_BY_NC_4.0_restricts_derived_artifacts_to_noncommercial_use",
            "FooDB_fingerprint_commercial_use_requires_permission",
            "single_frozen_split_is_underpowered_for_small_effects",
        ],
        "exact_input_still_missing": [
            "approved USDA ingredient-to-FDC identity/form/unit mapping covering all 359 graph nodes",
            "approved FooDB 206-column manifest proving the model's original feature selection",
            "the contracted six-source graph",
            "candidate-level labels independent of MISKG",
        ],
        "runs": runs,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--feature-layout", required=True)
    parser.add_argument("--ai-service-src", default=os.environ.get("CHEFKIX_AI_SERVICE_SRC"))
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_MODEL_SEEDS)))
    parser.add_argument("--candidate-mode", choices=["full_catalog", "sampled_negatives"], default="full_catalog")
    parser.add_argument("--ablations", action="store_true", default=True)
    parser.add_argument("--no-ablations", dest="ablations", action="store_false")
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        parser.error("--seeds must contain at least two unique model seeds")
    if args.ai_service_src and args.ai_service_src not in sys.path:
        sys.path.insert(0, args.ai_service_src)

    report = run(
        args.graph,
        args.feature_layout,
        seeds,
        args.epochs,
        args.candidate_mode,
        args.ablations,
    )
    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
    print(
        json.dumps(
            {
                "cohort": report["cohort"],
                "split": report["split"],
                "strata_counts": report["strata_counts"],
                "headline": report["headline"],
                "per_arm_hit@1": {
                    name: {
                        "mean": row["hit@1"]["mean"],
                        "sd": row["hit@1"]["sample_sd"],
                    }
                    for name, row in report["summary"]["per_arm"].items()
                },
                "paired_hit@1": {
                    name: {
                        "mean_delta_pp": 100.0 * entry["hit@1_delta"]["mean"],
                        "seeds_positive": entry["hit@1_delta"]["seeds_positive"],
                        "seeds_exact_p_below_0_05": entry["hit@1_delta"]["seeds_exact_p_below_0_05"],
                    }
                    for name, entry in report["summary"]["paired"].items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
