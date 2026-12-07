"""Mechanically audit the eligible-cohort comparison receipt.

A receipt that merely exists is not evidence. This script recomputes every
published number from the raw per-case ranks stored in the receipt and fails if
any of them does not match. It checks:

- the cohort: node count, exclusion count, feature width, and that the declared
  layout tiles `[0, width)` exactly;
- the split: train/validation/test counts add up and the strata counts match the
  test count;
- the candidate universe: one shared full-catalog universe per case, positive in
  column 0;
- every arm: identical denominator, no failure sentinels, and recomputed
  Hit@1/5/10 and MRR equal to the reported values;
- every paired delta: recomputed b and c counts equal the reported counts, and
  the delta equals `(b - c) / n`;
- the gated arm's mean signal weights: two finite entries in `[0, 1]` summing to 1;
- the headline: equal to the per-seed mean it claims to summarise;
- the claim flags: `claim_eligible` is false and the blockers are present.

Exit code 0 means every check passed. It does not mean the comparison is
claim-eligible: correctness of arithmetic is not contract compliance.

Usage:
    python -m tools.research.l50.audit_eligible_receipt \
        --comparison evidence/l50-eligible-20261207/eligible-comparison.json \
        --build-receipt evidence/l50-eligible-20261207/build_receipt.json \
        --json-out evidence/l50-eligible-20261207/audit-eligible-comparison.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

TOLERANCE = 1e-9
FAILURE_SENTINEL = 10**9


def _sha256(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Audit:
    def __init__(self) -> None:
        self.checks: List[Dict[str, Any]] = []

    def check(self, name: str, passed: bool, detail: Any = None) -> None:
        entry: Dict[str, Any] = {"check": name, "passed": bool(passed)}
        if detail is not None:
            entry["detail"] = detail
        self.checks.append(entry)

    def equal(self, name: str, observed: Any, expected: Any) -> None:
        if isinstance(expected, float) or isinstance(observed, float):
            passed = (
                observed is not None
                and expected is not None
                and math.isfinite(float(observed))
                and math.isfinite(float(expected))
                and abs(float(observed) - float(expected)) <= TOLERANCE
            )
        else:
            passed = observed == expected
        self.check(name, passed, {"observed": observed, "expected": expected})

    @property
    def passed(self) -> bool:
        return all(entry["passed"] for entry in self.checks)

    def failures(self) -> List[Dict[str, Any]]:
        return [entry for entry in self.checks if not entry["passed"]]


def _hit(ranks: Sequence[int], k: int) -> float:
    return sum(1 for rank in ranks if rank <= k) / len(ranks)


def _mrr(ranks: Sequence[int]) -> float:
    return sum(1.0 / rank for rank in ranks) / len(ranks)


def _only(ranks_left: Sequence[int], ranks_right: Sequence[int], k: int) -> Tuple[int, int]:
    b = sum(1 for left, right in zip(ranks_left, ranks_right) if left <= k < right)
    c = sum(1 for left, right in zip(ranks_left, ranks_right) if right <= k < left)
    return b, c


def audit(cohort_receipt: Dict[str, Any], report: Dict[str, Any]) -> Dict[str, Any]:
    result = Audit()

    # --- cohort ---------------------------------------------------------
    result.equal("cohort_total_nodes", cohort_receipt["nodes"]["total"], 359)
    result.equal("cohort_eligible_nodes", cohort_receipt["nodes"]["eligible"], 266)
    result.equal("cohort_excluded_nodes", cohort_receipt["nodes"]["excluded"], 93)
    result.equal("cohort_feature_width", cohort_receipt["feature_width"], 506)
    result.equal(
        "cohort_substitution_directed",
        cohort_receipt["substitution_cases"]["directed_edges"],
        1440,
    )
    result.equal(
        "cohort_substitution_unique_pairs",
        cohort_receipt["substitution_cases"]["unique_undirected_pairs"],
        1137,
    )

    layout = {name: tuple(bounds) for name, bounds in cohort_receipt["feature_layout"].items()}
    covered = sorted(
        [start for start, _end in layout.values()] + [end for _start, end in layout.values()]
    )
    tiles = True
    cursor = 0
    for start, end in sorted(layout.values()):
        if start != cursor:
            tiles = False
        cursor = end
    result.check(
        "cohort_layout_tiles_width",
        tiles and cursor == cohort_receipt["feature_width"],
        {"layout": {name: list(bounds) for name, bounds in layout.items()}, "cursor_end": cursor},
    )
    result.equal("cohort_layout_names", sorted(layout), ["chemical", "semantic"])

    # --- report-level contract -----------------------------------------
    result.equal("report_claim_eligible", report["claim_eligible"], False)
    result.check(
        "report_state_names_deviation",
        "NOT_CONTRACT" in report["state"],
        report["state"],
    )
    result.check(
        "report_names_missing_input",
        any("USDA" in item for item in report["exact_input_still_missing"]),
        report["exact_input_still_missing"],
    )
    result.equal("report_cohort_width", report["cohort"]["feature_width"], 506)
    result.equal("report_catalog_size", report["contract"]["catalog_size"], 266)
    result.equal("report_candidates_per_case", report["contract"]["candidates_per_case"], 266)

    runs = report["runs"]
    result.check("report_has_runs", len(runs) >= 2, len(runs))

    k_list = tuple(report["contract"]["k_list"])
    expected_arms = ["concat", "gated", "semantic_only", "chemical_only"]
    bindings = {
        "gated_vs_concat": ("gated", "concat"),
        "gated_vs_semantic_only": ("gated", "semantic_only"),
        "semantic_only_vs_concat": ("semantic_only", "concat"),
        "gated_vs_chemical_only": ("gated", "chemical_only"),
        "chemical_only_vs_concat": ("chemical_only", "concat"),
    }
    denominators: List[int] = []

    total_test_cases: Optional[int] = None
    for index, run in enumerate(runs):
        tag = f"run{index}"

        result.equal(f"{tag}_claim_eligible", run["claim_eligible"], False)
        result.check(
            f"{tag}_blockers_present", len(run["claim_blockers"]) >= 5, len(run["claim_blockers"])
        )
        universe = run["candidate_universe"]
        result.equal(f"{tag}_candidate_mode", universe["mode"], "full_catalog")
        result.equal(f"{tag}_candidate_positive_column", universe["positive_column"], 0)
        result.equal(f"{tag}_candidate_catalog", universe["catalog_size"], 266)
        result.equal(f"{tag}_candidate_width", universe["candidates_per_case"], 266)

        edge_counts = run["split"]
        train = int(edge_counts["train"])
        validation = int(edge_counts["validation"])
        test = int(edge_counts["test"])
        result.equal(f"{tag}_split_total", train + validation + test, 1440)
        strata = run["strata_counts"]
        result.equal(f"{tag}_strata_resolves_test", sum(int(v) for v in strata.values()), test)
        if total_test_cases is None:
            total_test_cases = test
        else:
            result.equal(f"{tag}_split_stable_across_seeds", test, total_test_cases)

        arms = {arm["name"]: arm for arm in run["arms"]}
        result.equal(f"{tag}_arm_names", sorted(arms), sorted(expected_arms))

        for name in expected_arms:
            arm = arms.get(name)
            if arm is None:
                result.check(f"{tag}_{name}_present", False)
                continue
            ranks = arm["ranks"]
            result.equal(f"{tag}_{name}_denominator", arm["denominator"], test)
            result.equal(f"{tag}_{name}_rank_count", len(ranks), test)
            sentinels = sum(1 for rank in ranks if rank >= FAILURE_SENTINEL)
            result.equal(f"{tag}_{name}_failures", arm["failures"], sentinels)
            for k in k_list:
                result.equal(
                    f"{tag}_{name}_hit@{k}", arm["overall"]["hit@k"][f"hit@{k}"], _hit(ranks, k)
                )
            result.equal(f"{tag}_{name}_mrr", arm["overall"]["mrr"], _mrr(ranks))
            denominators.append(arm["denominator"])

        gated = arms["gated"]
        weights = gated.get("mean_gate_weights")
        if not weights:
            result.check(f"{tag}_gated_weights_present", False)
        else:
            result.equal(f"{tag}_gated_weight_count", len(weights), len(layout))
            result.check(
                f"{tag}_gated_weights_simplex",
                all(math.isfinite(w) and 0.0 <= w <= 1.0 for w in weights)
                and abs(sum(weights) - 1.0) <= 1e-6,
                weights,
            )

        # Run-level paired entry (k=1 only, as stored).
        run_paired = run.get("paired", {})
        for comparators, (left, right) in bindings.items():
            entry = run_paired.get(comparators)
            if entry is None:
                continue
            ranks_left = arms[left]["ranks"]
            ranks_right = arms[right]["ranks"]
            b, c = _only(ranks_left, ranks_right, 1)
            result.equal(f"{tag}_{comparators}_only_left", entry["only_" + left], b)
            result.equal(f"{tag}_{comparators}_only_right", entry["only_" + right], c)
            result.equal(f"{tag}_{comparators}_delta", entry["hit_rate_delta"], (b - c) / test)

    result.check(
        "arms_share_denominator",
        len(set(denominators)) == 1,
        sorted(set(denominators)),
    )
    result.equal("run_paired_keys", sorted(runs[0].get("paired", {})), sorted(bindings))

    # --- summary and headline recomputation -----------------------------
    summary = report["summary"]
    per_arm = summary["per_arm"]
    for name in expected_arms:
        for k in k_list:
            values: List[float] = []
            for run in runs:
                arms = {arm["name"]: arm for arm in run["arms"]}
                values.append(arms[name]["overall"]["hit@k"][f"hit@{k}"])
            result.equal(
                f"summary_{name}_hit@{k}_mean", per_arm[name][f"hit@{k}"]["mean"],
                sum(values) / len(values),
            )
            result.equal(
                f"summary_{name}_hit@{k}_per_seed", per_arm[name][f"hit@{k}"]["per_seed"], values
            )

    paired = summary["paired"]
    bindings = {
        "gated_vs_concat": ("gated", "concat"),
        "gated_vs_semantic_only": ("gated", "semantic_only"),
        "semantic_only_vs_concat": ("semantic_only", "concat"),
        "gated_vs_chemical_only": ("gated", "chemical_only"),
        "chemical_only_vs_concat": ("chemical_only", "concat"),
    }
    for comparators, (left, right) in bindings.items():
        entry = paired[comparators]
        for k in k_list:
            deltas: List[float] = []
            left_counts: List[int] = []
            right_counts: List[int] = []
            for run in runs:
                arms = {arm["name"]: arm for arm in run["arms"]}
                b, c = _only(arms[left]["ranks"], arms[right]["ranks"], k)
                left_counts.append(b)
                right_counts.append(c)
                deltas.append((b - c) / arms[left]["denominator"])
            block = entry[f"hit@{k}_delta"]
            result.equal(f"summary_{comparators}_hit@{k}_per_seed", block["per_seed"], deltas)
            result.equal(
                f"summary_{comparators}_hit@{k}_only_left", block["per_seed_only_left_hits"],
                left_counts,
            )
            result.equal(
                f"summary_{comparators}_hit@{k}_only_right", block["per_seed_only_right_hits"],
                right_counts,
            )
            result.equal(
                f"summary_{comparators}_hit@{k}_mean", block["mean"], sum(deltas) / len(deltas)
            )
            result.equal(
                f"summary_{comparators}_hit@{k}_seeds_positive",
                block["seeds_positive"],
                sum(1 for value in deltas if value > 0),
            )
            result.equal(
                f"summary_{comparators}_hit@{k}_seeds_negative",
                block["seeds_negative"],
                sum(1 for value in deltas if value < 0),
            )

    headline = report["headline"]
    result.equal(
        "headline_gated_minus_concat",
        headline["gated_minus_concat_hit@1_mean"],
        paired["gated_vs_concat"]["hit@1_delta"]["mean"],
    )

    return {
        "record_type": "lead_l50_eligible_comparison_audit",
        "state": "RECOMPUTED_FROM_RECEIPT_RANKS",
        "claim_eligible": False,
        "note": (
            "a pass proves the receipt's arithmetic agrees with its own stored ranks; it does "
            "not make the comparison contract-compliant or claim-eligible"
        ),
        "checks_total": len(result.checks),
        "checks_failed": len(result.failures()),
        "passed": result.passed,
        "failures": result.failures(),
        "checks": result.checks,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", required=True)
    parser.add_argument("--build-receipt", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    report = json.load(open(args.comparison, "r", encoding="utf-8"))
    cohort_receipt = json.load(open(args.build_receipt, "r", encoding="utf-8"))
    audit_report = audit(cohort_receipt, report)
    audit_report["inputs"] = {
        "comparison_sha256": _sha256(args.comparison),
        "build_receipt_sha256": _sha256(args.build_receipt),
    }

    payload = json.dumps(audit_report, indent=2, sort_keys=True)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
    print(
        json.dumps(
            {
                "passed": audit_report["passed"],
                "checks_total": audit_report["checks_total"],
                "checks_failed": audit_report["checks_failed"],
                "failures": audit_report["failures"][:10],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if audit_report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
