"""Quantify whether each candidate L-01 design can detect the effect it targets.

The five-seed sweep measured a direction, not a resolved comparison. Before any
new score run, this tool asks a narrower question: with the case counts each
design can actually supply, what paired effect is detectable at 80% power, and
what does catalog restriction do to the metric's denominator?

It reads only stored artifacts:

- `seed-sweep.json` for per-case ranks and the frozen split;
- `feature-coverage.json` for candidate-slot coverage;
- `identity-decisiveness.json` for the eligible-case counts per design.

No model is trained and no score is produced. Every number here is an analysis
of measurements that already exist, plus an explicit power approximation whose
assumptions are stated in the receipt.

Usage:
    python -m tools.research.l50.design_feasibility \
        --sweep evidence/l50-real-graph-20261206/seed-sweep.json \
        --coverage evidence/l50-real-graph-20261206/feature-coverage.json \
        --decisiveness evidence/l50-real-graph-20261206/identity-decisiveness.json \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --build-receipt evidence/l50-real-graph-20261206/build_receipt.json \
        --out evidence/l50-real-graph-20261206/design-feasibility.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tools.research.l50.arm_comparison import (
    ComparisonContract,
    load_graph,
    split_edges,
)

ALPHA = 0.05
TARGET_POWER = 0.80
Z_ALPHA = 1.959963984540054
Z_BETA = 0.8416212335729143


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normal_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def mde_paired(discordance: float, n_pairs: int) -> float:
    """Minimum detectable paired difference in proportions (McNemar, 2-sided).

    Approximation: delta = (z_{1-alpha/2} + z_{1-beta}) * sqrt(pi_d / n), where
    pi_d is the proportion of discordant pairs. This is the standard McNemar
    sample-size relation inverted; it is approximate, not exact.
    """
    if n_pairs <= 0 or discordance <= 0:
        return float("inf")
    return (Z_ALPHA + Z_BETA) * math.sqrt(discordance / n_pairs)


def power_paired(delta: float, discordance: float, n_pairs: int) -> float:
    """Approximate power of a two-sided McNemar test at effect `delta`."""
    if n_pairs <= 0 or discordance <= 0:
        return 0.0
    noncentrality = abs(delta) * math.sqrt(n_pairs / discordance)
    power = normal_cdf(noncentrality - Z_ALPHA) + normal_cdf(-noncentrality - Z_ALPHA)
    return min(1.0, max(0.0, power))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value (binomial test on discordant pairs)."""
    n = b + c
    if n == 0:
        return 1.0
    tail = min(b, c)
    total = sum(math.comb(n, i) for i in range(0, tail + 1))
    return min(1.0, 2.0 * total / (2.0 ** n))


def paired_counts(left: Sequence[int], right: Sequence[int], k: int) -> Tuple[int, int]:
    b = sum(1 for l_rank, r_rank in zip(left, right) if l_rank <= k < r_rank)
    c = sum(1 for l_rank, r_rank in zip(left, right) if r_rank <= k < l_rank)
    return b, c


def _strata_from_split(
    graph_path: str,
    build_receipt_path: str,
    contract_data: Dict[str, Any],
) -> Tuple[List[str], Dict[str, int]]:
    build_receipt = json.load(open(build_receipt_path, "r", encoding="utf-8"))
    graph, _layout = load_graph(graph_path, build_receipt["feature_layout"])
    contract = ComparisonContract(
        seed=int(contract_data["seed"]),
        split_seed=int(contract_data["split_seed"]),
        candidate_seed=int(contract_data["candidate_seed"]),
        train_fraction=float(contract_data["train_fraction"]),
        val_fraction=float(contract_data["val_fraction"]),
        negatives_per_positive=int(contract_data["negatives_per_positive"]),
        epochs=int(contract_data["epochs"]),
        k_list=tuple(contract_data["k_list"]),
        max_cases=contract_data["max_cases"],
    )
    split = split_edges(graph, contract)

    edge_index = graph["ingredient", "substitutes", "ingredient"].edge_index
    undirected = {
        tuple(sorted((int(src), int(dst))))
        for src, dst in zip(edge_index[0].tolist(), edge_index[1].tolist())
    }
    directed = int(edge_index.shape[1])
    substitution_counts = {
        "directed_edges": directed,
        "unique_undirected_pairs": len(undirected),
        "reciprocal_duplicates": directed - len(undirected),
    }
    return list(split["strata"]), substitution_counts


def build_report(
    sweep_path: str,
    coverage_path: str,
    decisiveness_path: str,
    graph_path: str,
    build_receipt_path: str,
) -> Dict[str, Any]:
    sweep = json.load(open(sweep_path, "r", encoding="utf-8"))
    coverage = json.load(open(coverage_path, "r", encoding="utf-8"))
    decisiveness = json.load(open(decisiveness_path, "r", encoding="utf-8"))

    runs = sweep["runs"]
    contract_data = runs[0]["contract"]
    strata, substitution_counts = _strata_from_split(graph_path, build_receipt_path, contract_data)
    if len(strata) != 184:
        raise ValueError(f"expected 184 test cases from the frozen split; got {len(strata)}")
    expected = sweep["strata_counts"]
    actual = {label: strata.count(label) for label in set(strata)}
    if actual != expected:
        raise ValueError(f"recomputed strata {actual} do not match receipt {expected}")

    repeated_positions = [i for i, label in enumerate(strata) if label == "repeated"]

    comparators = {
        "gated_vs_concat": ("gated", "concat"),
        "gated_vs_semantic_only": ("gated", "semantic_only"),
    }

    per_seed: List[Dict[str, Any]] = []
    repeated_discordance: Dict[str, List[float]] = {name: [] for name in comparators}
    repeated_delta: Dict[str, List[float]] = {name: [] for name in comparators}

    for run in runs:
        seed = int(run["contract"]["seed"])
        by_name = {arm["name"]: arm for arm in run["arms"]}
        for comparator, (left_name, right_name) in comparators.items():
            left = by_name[left_name]["ranks"]
            right = by_name[right_name]["ranks"]
            if len(left) != len(strata) or len(right) != len(strata):
                raise ValueError("rank vector length does not match strata")

            left_rep = [left[i] for i in repeated_positions]
            right_rep = [right[i] for i in repeated_positions]
            b, c = paired_counts(left_rep, right_rep, 1)
            n = len(repeated_positions)
            delta = (b - c) / n
            discordance = (b + c) / n
            per_seed.append(
                {
                    "seed": seed,
                    "comparator": comparator,
                    "stratum": "repeated",
                    "n": n,
                    "gated_only_hits": b,
                    "baseline_only_hits": c,
                    "delta_hit1": delta,
                    "discordant_pairs": b + c,
                    "discordance_rate": discordance,
                    "mcnemar_exact_p": mcnemar_exact(b, c),
                }
            )
            repeated_discordance[comparator].append(discordance)
            repeated_delta[comparator].append(delta)

    def mean(values: Sequence[float]) -> float:
        return sum(values) / len(values) if values else float("nan")

    observed = {
        comparator: {
            "seeds": len(repeated_delta[comparator]),
            "mean_delta_hit1": mean(repeated_delta[comparator]),
            "min_delta_hit1": min(repeated_delta[comparator]),
            "max_delta_hit1": max(repeated_delta[comparator]),
            "seeds_with_positive_delta": sum(1 for d in repeated_delta[comparator] if d > 0),
            "mean_discordance_rate": mean(repeated_discordance[comparator]),
            "seeds_with_exact_p_below_0_05": sum(
                1
                for row in per_seed
                if row["comparator"] == comparator and row["mcnemar_exact_p"] < ALPHA
            ),
        }
        for comparator in comparators
    }

    semantic = coverage["semantic_coverage"]["overall"]
    repeated_cov = coverage["semantic_coverage"]["by_stratum"]["repeated"]
    unseen_cov = coverage["semantic_coverage"]["by_stratum"]["unseen"]

    designs: List[Dict[str, Any]] = [
        {
            "design": "frozen_single_split_repeated",
            "description": "the existing frozen split, repeated stratum only",
            "n_pairs": repeated_cov["cases"],
            "catalog_nodes": 359,
        },
        {
            "design": "frozen_single_split_all",
            "description": "the existing frozen split, repeated plus unseen",
            "n_pairs": semantic["cases"],
            "catalog_nodes": 359,
        },
        {
            "design": "D1_reduced_catalog_repeated_eligible",
            "description": "reduced 266-node catalog, repeated cases with source+positive present",
            "n_pairs": decisiveness["baseline"]["by_stratum"]["repeated"]["source_and_positive_present"],
            "catalog_nodes": 266,
        },
        {
            "design": "D1_reduced_catalog_all_eligible",
            "description": "reduced 266-node catalog, all cases with source+positive present",
            "n_pairs": decisiveness["baseline"]["source_and_positive_present"],
            "catalog_nodes": 266,
        },
        {
            "design": "D5_kfold_pooled_5fold",
            "description": "proposal: 5-fold cross-fitting over all directed MISKG cases, pooled paired predictions",
            "n_pairs": substitution_counts["directed_edges"],
            "catalog_nodes": 359,
        },
        {
            "design": "D5_kfold_unique_undirected",
            "description": "proposal: same folds, but one case per undirected pair (drops reciprocal duplicates)",
            "n_pairs": substitution_counts["unique_undirected_pairs"],
            "catalog_nodes": 359,
        },
    ]

    discordance_assumptions = [0.10, 0.20, 0.30]
    observed_concat_discordance = observed["gated_vs_concat"]["mean_discordance_rate"]
    observed_concat_delta = observed["gated_vs_concat"]["mean_delta_hit1"]

    power_table: List[Dict[str, Any]] = []
    for design in designs:
        for assumption in [observed_concat_discordance] + discordance_assumptions:
            power_table.append(
                {
                    "design": design["design"],
                    "n_pairs": design["n_pairs"],
                    "discordance_assumption": assumption,
                    "minimum_detectable_delta_pp": 100.0 * mde_paired(assumption, design["n_pairs"]),
                    "power_at_observed_gated_minus_concat": power_paired(
                        observed_concat_delta, assumption, design["n_pairs"]
                    ),
                }
            )

    catalog = {
        "full_catalog_nodes": 359,
        "reduced_catalog_nodes": 266,
        "null_hit1_full_catalog": 1.0 / 359.0,
        "null_hit1_reduced_catalog": 1.0 / 266.0,
        "semantic_candidate_slots": semantic["candidate_slots"],
        "semantic_missing_candidate_slots": semantic["missing_candidate_slots"],
        "missing_slot_share": semantic["missing_candidate_slots"] / semantic["candidate_slots"],
        "candidate_slots_per_case": 21,
        "note": (
            "restricting the catalog to 266 nodes removes the candidate slots that "
            "the 93 missing nodes occupy; Hit@K on the reduced catalog is not on the "
            "same denominator as Hit@K on the 359-node catalog"
        ),
    }

    single_split = next(d for d in designs if d["design"] == "frozen_single_split_repeated")
    kfold_directed = next(d for d in designs if d["design"] == "D5_kfold_pooled_5fold")
    kfold_unique = next(d for d in designs if d["design"] == "D5_kfold_unique_undirected")
    mde_single = 100.0 * mde_paired(observed_concat_discordance, single_split["n_pairs"])
    mde_kfold_directed = 100.0 * mde_paired(observed_concat_discordance, kfold_directed["n_pairs"])
    mde_kfold_unique = 100.0 * mde_paired(observed_concat_discordance, kfold_unique["n_pairs"])
    power_single = power_paired(observed_concat_delta, observed_concat_discordance, single_split["n_pairs"])
    power_kfold_directed = power_paired(
        observed_concat_delta, observed_concat_discordance, kfold_directed["n_pairs"]
    )
    power_kfold_unique = power_paired(
        observed_concat_delta, observed_concat_discordance, kfold_unique["n_pairs"]
    )

    verdict = {
        "single_split_can_detect": False,
        "single_split_mde_pp_at_observed_discordance": mde_single,
        "single_split_power_at_observed_delta": power_single,
        "kfold_mde_pp_at_observed_discordance": mde_kfold_unique,
        "kfold_power_at_observed_delta": power_kfold_unique,
        "kfold_directed_case_mde_pp": mde_kfold_directed,
        "kfold_directed_case_power": power_kfold_directed,
        "kfold_unique_pair_mde_pp": mde_kfold_unique,
        "kfold_unique_pair_power": power_kfold_unique,
        "statement": (
            "At the observed discordance, a single 174-case repeated split can only "
            f"resolve differences of about {mde_single:.1f} percentage points or more at "
            f"80% power. The measured gated-minus-concat delta was "
            f"{100.0 * observed_concat_delta:.2f} pp, giving about "
            f"{100.0 * power_single:.0f}% power. Pooling 5-fold out-of-fold predictions "
            f"over {substitution_counts['directed_edges']} directed cases lowers the detectable "
            f"difference to about {mde_kfold_directed:.1f} pp; counting only the "
            f"{substitution_counts['unique_undirected_pairs']} unique undirected pairs, which "
            f"removes {substitution_counts['reciprocal_duplicates']} reciprocal duplicates, "
            f"gives about {mde_kfold_unique:.1f} pp. Power at the same delta is about "
            f"{100.0 * power_kfold_directed:.0f}% and {100.0 * power_kfold_unique:.0f}% "
            f"respectively."
        ),
        "not_a_prior": (
            "the measured delta came from a 64-D FlavorGraph spectral block plus 255 FooDB "
            "columns; it is not Epicure, not USDA, and not the 511-D contract. It may not be "
            "used as an expected effect size for a contract run."
        ),
    }

    return {
        "record_type": "l50_design_feasibility",
        "state": "ANALYSIS_OF_STORED_ARTIFACTS_NO_SCORE_RUN",
        "claim_eligible": False,
        "prior_measurement": {
            "feature_layout": runs[0]["graph"]["feature_layout"],
            "feature_width": runs[0]["graph"]["feature_width"],
            "substitution_cases": substitution_counts,
            "explicit_note": verdict["not_a_prior"],
        },
        "observed_paired": {
            "alpha": ALPHA,
            "per_seed": per_seed,
            "summary": observed,
        },
        "power": {
            "method": "McNemar normal approximation; delta = (z_alpha/2 + z_beta) * sqrt(pi_d / n)",
            "alpha_two_sided": ALPHA,
            "target_power": TARGET_POWER,
            "assumptions": [
                "paired binary hit outcomes on the same cases",
                "discordance rate pi_d known or assumed, not estimated from the future run",
                "one analysis, no interim peeking, no optional stopping",
                "the effect is a constant shift, not heterogeneous across strata",
            ],
            "designs": designs,
            "table": power_table,
        },
        "catalog": catalog,
        "verdict": verdict,
        "inputs": {
            "sweep_path": os.path.abspath(sweep_path),
            "sweep_sha256": sha256_file(sweep_path),
            "coverage_sha256": sha256_file(coverage_path),
            "decisiveness_sha256": sha256_file(decisiveness_path),
            "graph_sha256": sha256_file(graph_path),
            "build_receipt_sha256": sha256_file(build_receipt_path),
        },
        "limits": [
            "no model was trained and no score was produced",
            "power figures are approximations, not exact McNemar power",
            "the 5-fold design is a proposal; it has not been implemented or run",
            "the 1,832 directed cases include 351 reciprocal duplicates, so 1,481 unique undirected pairs is the conservative case count; the k-fold detectable difference is a lower bound, not a promise",
            "the observed delta is from a different feature stack and is not a contract prior",
            "a low-power result is a limit of the design, not evidence that gating does nothing",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep", required=True)
    parser.add_argument("--coverage", required=True)
    parser.add_argument("--decisiveness", required=True)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--build-receipt", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = build_report(
        args.sweep,
        args.coverage,
        args.decisiveness,
        args.graph,
        args.build_receipt,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(report["verdict"], ensure_ascii=False, indent=2))
    print(
        json.dumps(
            {
                comparator: {
                    "mean_delta_hit1_pp": round(100.0 * row["mean_delta_hit1"], 2),
                    "mean_discordance": round(row["mean_discordance_rate"], 4),
                    "seeds_positive": row["seeds_with_positive_delta"],
                    "seeds_exact_p_below_0_05": row["seeds_with_exact_p_below_0_05"],
                }
                for comparator, row in report["observed_paired"]["summary"].items()
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
