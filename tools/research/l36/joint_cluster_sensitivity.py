"""Aggregate-only shared-recipe-weight sensitivity for L36 (descriptive only).

This opt-in tool is not the frozen evaluator and cannot accept C1-G5 or issue an
H1 decision. It reconstructs the published H=0 category totals and public
cluster shape, exhaustively varies the feasible category assignments to the
bridge and within-stratum duplicate clusters, then reports an envelope of
empirical shared-recipe resampling percentiles.

Interpretation and limits
-------------------------
- The estimand is conditional on H=0 (gold absent from the frozen top five).
  It is not the full unseen-frame estimand and not the prespecified H1 test.
- The pooled ratio in each draw weights eligible H=0 outcomes and the H=0
  denominator by N_h/n_h. One global recipe-cluster multiplicity is applied
  to every stratum occurrence of a recipe, preserving bridge dependence.
- Resampling all observed H=0 recipe clusters globally is an empirical
  sensitivity model, not the stratified design-based bootstrap. Its percentiles
  are descriptive summaries, not confidence intervals or acceptance criteria.
- The 255 reconstructed assignments are exhaustive only under the published
  aggregate category counts and recorded shape (one shared bridge, one
  size-two within-stratum cluster per stratum, remaining cases singleton).
  No private case labels are loaded. Any unrecorded cluster structure remains
  outside this envelope.

Published aggregate/source provenance: hash-bound receipt dated 2026-11-22;
public cluster structure is recorded below. This code does not authenticate
those receipts or establish linkage to private per-case labels.
"""
from __future__ import annotations

import argparse
import dataclasses
import itertools
import random
from collections import Counter
from typing import Dict, List, Mapping, Sequence, Tuple

from tools.research.l36.audit_estimand_evaluator import (
    BOOTSTRAP_DRAWS,
    FROZEN_FRAME_SIZES,
    FROZEN_SAMPLE_SIZES,
    CaseEvaluationResult,
    CaseValue,
    linear_quantile,
)

SEED = 20261021
STRATA = ("unseen_profiled", "unseen_unprofiled")
CATEGORIES = ("L", "F", "U")

# Published aggregate for the 97 H=0 unseen cases, hash-bound receipt 2026-11-22.
PUBLISHED_AGGREGATE = {
    "unseen_profiled": dict(succ=38, fail=10, unk=1),
    "unseen_unprofiled": dict(succ=34, fail=12, unk=2),
}

# Aggregate structure only; identifiers are neutral synthetic aliases because
# their actual values have no analytical role beyond cluster equality.
SYNTHETIC_DUP = {
    "unseen_profiled": "synthetic:within-profiled",
    "unseen_unprofiled": "synthetic:within-unprofiled",
}
SYNTHETIC_BRIDGE = "synthetic:shared-bridge"


@dataclasses.dataclass(frozen=True)
class StratumAssignment:
    bridge: str
    duplicate_pair: Tuple[str, str]
    singleton_categories: Tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class AggregateAssignment:
    strata: Mapping[str, StratumAssignment]


def _category_counts(stratum: str) -> Dict[str, int]:
    counts = PUBLISHED_AGGREGATE[stratum]
    return {"L": counts["succ"], "F": counts["fail"], "U": counts["unk"]}


def _feasible_stratum_assignments(stratum: str) -> List[StratumAssignment]:
    """Enumerate bridge/pair labels; singleton permutations are exchangeable."""
    counts = _category_counts(stratum)
    assignments: List[StratumAssignment] = []
    pairs = list(itertools.combinations_with_replacement(CATEGORIES, 2))
    for bridge in CATEGORIES:
        if counts[bridge] < 1:
            continue
        for pair in pairs:
            used = Counter((bridge, *pair))
            remaining = {category: counts[category] - used[category] for category in CATEGORIES}
            if any(value < 0 for value in remaining.values()):
                continue
            singletons = tuple(
                category
                for category in CATEGORIES
                for _ in range(remaining[category])
            )
            assignments.append(StratumAssignment(bridge, pair, singletons))
    return assignments


def enumerate_aggregate_assignments() -> List[AggregateAssignment]:
    """All assignments feasible under the recorded aggregate counts/cluster shape."""
    by_stratum = {stratum: _feasible_stratum_assignments(stratum) for stratum in STRATA}
    return [
        AggregateAssignment({STRATA[0]: left, STRATA[1]: right})
        for left, right in itertools.product(by_stratum[STRATA[0]], by_stratum[STRATA[1]])
    ]


def reconstruct_assignment(assignment: AggregateAssignment) -> List[CaseEvaluationResult]:
    """Create aggregate-derived rows; these are not private case records."""
    rows: List[CaseEvaluationResult] = []
    for stratum in STRATA:
        labels = assignment.strata[stratum]
        cluster_labels: List[Tuple[str, str]] = [(SYNTHETIC_BRIDGE, labels.bridge)]
        cluster_labels.extend((SYNTHETIC_DUP[stratum], label) for label in labels.duplicate_pair)
        cluster_labels.extend(
            (f"{stratum}:single:{index}", label)
            for index, label in enumerate(labels.singleton_categories)
        )
        for index, (cluster_id, category) in enumerate(cluster_labels):
            lower, upper = {"L": (1, 1), "F": (0, 0), "U": (0, 1)}[category]
            value = CaseValue.SUCCESS if lower else CaseValue.UNKNOWN if upper else CaseValue.FAILURE
            rows.append(CaseEvaluationResult(
                case_id=f"aggregate:{stratum}:{index}",
                stratum=stratum,
                recipe_cluster_id=cluster_id,
                case_value=value,
                l_i=lower,
                u_i=upper,
                is_unknown=(category == "U"),
                integrity_passed=True,
            ))
    return rows


def weighted_h0_point_bounds(
    eval_results: Sequence[CaseEvaluationResult],
    frame_sizes: Mapping[str, int] = FROZEN_FRAME_SIZES,
    sample_sizes: Mapping[str, int] = FROZEN_SAMPLE_SIZES,
) -> Dict[str, float | int | str | None]:
    """Weighted descriptive point bounds among the supplied H=0 cases only."""
    denominator = lower_numerator = upper_numerator = 0.0
    eligible_cases = 0
    for row in eval_results:
        if row.stratum not in STRATA:
            continue
        if sample_sizes[row.stratum] <= 0:
            raise ValueError(f"Nonpositive sample size for {row.stratum}")
        weight = frame_sizes[row.stratum] / sample_sizes[row.stratum]
        denominator += weight
        lower_numerator += weight * row.l_i
        upper_numerator += weight * row.u_i
        eligible_cases += 1
    if denominator == 0.0:
        return {
            "status": "UNAVAILABLE_ZERO_H0_WEIGHT",
            "lower": None,
            "upper": None,
            "weighted_h0_denominator": 0.0,
            "eligible_cases": 0,
        }
    return {
        "status": "AVAILABLE_DESCRIPTIVE_ONLY",
        "lower": lower_numerator / denominator,
        "upper": upper_numerator / denominator,
        "weighted_h0_denominator": denominator,
        "eligible_cases": eligible_cases,
    }


def _weighted_draw_bounds(
    rows: Sequence[CaseEvaluationResult],
    recipe_weights: Mapping[str, int],
    frame_sizes: Mapping[str, int],
    sample_sizes: Mapping[str, int],
) -> Tuple[float | None, float | None]:
    denominator = lower_numerator = upper_numerator = 0.0
    for row in rows:
        multiplicity = recipe_weights.get(row.recipe_cluster_id, 0)
        if multiplicity == 0:
            continue
        weight = frame_sizes[row.stratum] / sample_sizes[row.stratum]
        weighted_case = multiplicity * weight
        denominator += weighted_case
        lower_numerator += weighted_case * row.l_i
        upper_numerator += weighted_case * row.u_i
    if denominator == 0.0:
        return None, None
    return lower_numerator / denominator, upper_numerator / denominator


def run_shared_recipe_weight_sensitivity(
    eval_results: Sequence[CaseEvaluationResult],
    n_draws: int = BOOTSTRAP_DRAWS,
    seed: int = SEED,
    frame_sizes: Mapping[str, int] = FROZEN_FRAME_SIZES,
    sample_sizes: Mapping[str, int] = FROZEN_SAMPLE_SIZES,
) -> Dict[str, object]:
    """Descriptive global recipe-cluster resampling with shared bridge weights.

    Each draw samples the observed unique H=0 recipe clusters globally, then
    applies that one recipe multiplicity to every case/stratum occurrence.
    Draws return weighted ratios over eligible H=0 cases. This is explicitly
    not a design-based stratified interval and never returns an H1 verdict.
    """
    rows = [row for row in eval_results if row.stratum in STRATA]
    if any(sample_sizes[row.stratum] <= 0 for row in rows):
        raise ValueError("Sample sizes must be positive")
    point = weighted_h0_point_bounds(rows, frame_sizes, sample_sizes)
    cluster_ids = sorted({row.recipe_cluster_id for row in rows})
    if not rows or not cluster_ids:
        return {
            "status": "UNAVAILABLE_ZERO_H0_WEIGHT",
            "estimand": "conditional H=0 descriptive sensitivity",
            "point_bounds": point,
            "lower_percentiles": None,
            "upper_percentiles": None,
            "requested_draws": n_draws,
            "valid_draws": 0,
            "unavailable_draws": n_draws,
            "unique_recipe_clusters": len(cluster_ids),
            "bridge_clusters": [],
        }

    rng = random.Random(seed)
    lower_draws: List[float] = []
    upper_draws: List[float] = []
    unavailable_draws = 0
    for _ in range(n_draws):
        drawn = [rng.choice(cluster_ids) for _ in cluster_ids]
        weights = Counter(drawn)
        lower, upper = _weighted_draw_bounds(rows, weights, frame_sizes, sample_sizes)
        if lower is None or upper is None:
            unavailable_draws += 1
            continue
        lower_draws.append(lower)
        upper_draws.append(upper)

    bridge_ids = sorted(
        set(row.recipe_cluster_id for row in rows if row.stratum == STRATA[0])
        & set(row.recipe_cluster_id for row in rows if row.stratum == STRATA[1])
    )
    if not lower_draws:
        return {
            "status": "UNAVAILABLE_ZERO_H0_WEIGHT",
            "estimand": "conditional H=0 descriptive sensitivity",
            "point_bounds": point,
            "lower_percentiles": None,
            "upper_percentiles": None,
            "requested_draws": n_draws,
            "valid_draws": 0,
            "unavailable_draws": unavailable_draws,
            "unique_recipe_clusters": len(cluster_ids),
            "bridge_clusters": bridge_ids,
        }
    return {
        "status": "AVAILABLE_DESCRIPTIVE_ONLY",
        "estimand": "conditional H=0 descriptive sensitivity",
        "point_bounds": point,
        "lower_percentiles": (
            linear_quantile(lower_draws, 0.025),
            linear_quantile(lower_draws, 0.975),
        ),
        "upper_percentiles": (
            linear_quantile(upper_draws, 0.025),
            linear_quantile(upper_draws, 0.975),
        ),
        "requested_draws": n_draws,
        "valid_draws": len(lower_draws),
        "unavailable_draws": unavailable_draws,
        "unique_recipe_clusters": len(cluster_ids),
        "bridge_clusters": bridge_ids,
    }


def summarize_assignment_envelope(n_draws: int = BOOTSTRAP_DRAWS, seed: int = SEED) -> Dict[str, object]:
    """Exhaustively envelope descriptive resampling percentiles over feasible maps."""
    assignments = enumerate_aggregate_assignments()
    lower_q025: List[float] = []
    upper_q975: List[float] = []
    unavailable = 0
    point_bounds = None
    bridge_labels = Counter()
    for assignment in assignments:
        rows = reconstruct_assignment(assignment)
        # Common random numbers keep assignment differences separate from draw noise.
        report = run_shared_recipe_weight_sensitivity(rows, n_draws=n_draws, seed=seed)
        if report["status"] != "AVAILABLE_DESCRIPTIVE_ONLY":
            unavailable += report["unavailable_draws"]
            continue
        point_bounds = report["point_bounds"]
        lower_q025.append(report["lower_percentiles"][0])
        upper_q975.append(report["upper_percentiles"][1])
        for stratum in STRATA:
            bridge_labels[(stratum, assignment.strata[stratum].bridge)] += 1
    return {
        "status": "AVAILABLE_DESCRIPTIVE_ONLY" if lower_q025 else "UNAVAILABLE_ZERO_H0_WEIGHT",
        "conditioning": "H=0 only; not the full unseen-frame H1 estimand",
        "assignment_scope": "all label-count allocations to one shared bridge and one within-stratum duplicate pair per stratum; singleton permutations exchangeable",
        "feasible_assignment_count": len(assignments),
        "evaluated_assignment_count": len(lower_q025),
        "unavailable_draws": unavailable,
        "point_bounds": point_bounds,
        "descriptive_percentile_envelope": {
            "lower_2_5th_percentile": (min(lower_q025), max(lower_q025)) if lower_q025 else None,
            "upper_97_5th_percentile": (min(upper_q975), max(upper_q975)) if upper_q975 else None,
        },
        "bridge_label_allocations": {
            f"{stratum}:{label}": count
            for (stratum, label), count in sorted(bridge_labels.items())
        },
        "interpretation": "descriptive empirical resampling envelope only; not a CI, H1 decision, or confirmatory result",
    }


def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=BOOTSTRAP_DRAWS)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    report = summarize_assignment_envelope(n_draws=args.draws, seed=args.seed)
    print("L36 H=0 shared-recipe-weight sensitivity (DESCRIPTIVE ONLY)")
    print(f"status={report['status']} assignments={report['evaluated_assignment_count']}/{report['feasible_assignment_count']}")
    print(f"point_bounds={report['point_bounds']}")
    print(f"descriptive_percentile_envelope={report['descriptive_percentile_envelope']}")
    print(f"conditioning={report['conditioning']}")
    print(f"interpretation={report['interpretation']}")


if __name__ == "__main__":
    _main()
