"""Regression tests for aggregate-only L36 descriptive sensitivity."""
import unittest

from tools.research.l36.audit_estimand_evaluator import CaseEvaluationResult, CaseValue
from tools.research.l36.joint_cluster_sensitivity import (
    SYNTHETIC_BRIDGE,
    STRATA,
    _feasible_stratum_assignments,
    _weighted_draw_bounds,
    enumerate_aggregate_assignments,
    reconstruct_assignment,
    run_shared_recipe_weight_sensitivity,
    summarize_assignment_envelope,
    weighted_h0_point_bounds,
)


def _row(case_id, stratum, cluster, value):
    lo, hi = {"L": (1, 1), "F": (0, 0), "U": (0, 1)}[value]
    status = CaseValue.SUCCESS if lo else CaseValue.UNKNOWN if hi else CaseValue.FAILURE
    return CaseEvaluationResult(
        case_id=case_id,
        stratum=stratum,
        recipe_cluster_id=cluster,
        case_value=status,
        l_i=lo,
        u_i=hi,
        is_unknown=(value == "U"),
        integrity_passed=True,
    )


class TestAggregateAssignments(unittest.TestCase):
    def test_all_feasible_bridge_and_duplicate_labels_are_enumerated(self):
        self.assertEqual(len(_feasible_stratum_assignments(STRATA[0])), 13)
        self.assertEqual(len(_feasible_stratum_assignments(STRATA[1])), 17)
        assignments = enumerate_aggregate_assignments()
        self.assertEqual(len(assignments), 221)

        # Assignments omitted by the former packed/split reconstruction are retained.
        self.assertTrue(any(
            item.strata[STRATA[0]].bridge == "L"
            and item.strata[STRATA[0]].duplicate_pair == ("F", "F")
            and item.strata[STRATA[1]].bridge == "F"
            and item.strata[STRATA[1]].duplicate_pair == ("U", "U")
            for item in assignments
        ))

    def test_reconstructed_rows_preserve_published_aggregates_and_bridge(self):
        for assignment in enumerate_aggregate_assignments():
            rows = reconstruct_assignment(assignment)
            self.assertEqual(len([r for r in rows if r.stratum == STRATA[0]]), 49)
            self.assertEqual(len([r for r in rows if r.stratum == STRATA[1]]), 48)
            bridges = [r for r in rows if r.recipe_cluster_id == SYNTHETIC_BRIDGE]
            self.assertEqual(len(bridges), 2)
            self.assertEqual({r.stratum for r in bridges}, set(STRATA))
            self.assertEqual(sum(r.l_i for r in rows if r.stratum == STRATA[0]), 38)
            self.assertEqual(sum(r.u_i for r in rows if r.stratum == STRATA[0]), 39)
            self.assertEqual(sum(r.l_i for r in rows if r.stratum == STRATA[1]), 34)
            self.assertEqual(sum(r.u_i for r in rows if r.stratum == STRATA[1]), 36)


class TestSharedRecipeSensitivity(unittest.TestCase):
    def test_unequal_h0_eligibility_uses_weighted_eligible_denominator(self):
        # A has N/n=9 and one eligible success; B has N/n=1 and nine eligible failures.
        rows = [_row("a-success", STRATA[0], "a", "L")]
        rows.extend(_row(f"b-fail-{i}", STRATA[1], f"b-{i}", "F") for i in range(9))
        frames = {STRATA[0]: 90, STRATA[1]: 10}
        samples = {STRATA[0]: 10, STRATA[1]: 10}

        point = weighted_h0_point_bounds(rows, frames, samples)
        self.assertAlmostEqual(point["lower"], 0.5)
        self.assertAlmostEqual(point["upper"], 0.5)
        self.assertEqual(point["weighted_h0_denominator"], 18)

        # The old N_h-weighted mean of stratum rates targets a different quantity (0.9).
        old_formula = (90 * 1.0 + 10 * 0.0) / 100
        self.assertAlmostEqual(old_formula, 0.9)
        self.assertNotAlmostEqual(point["lower"], old_formula)

    def test_bridge_uses_one_multiplicity_for_both_strata(self):
        rows = [
            _row("bridge-p", STRATA[0], SYNTHETIC_BRIDGE, "L"),
            _row("bridge-u", STRATA[1], SYNTHETIC_BRIDGE, "F"),
            _row("other-p", STRATA[0], "other-p", "F"),
            _row("other-u", STRATA[1], "other-u", "L"),
        ]
        frames = {STRATA[0]: 90, STRATA[1]: 10}
        samples = {STRATA[0]: 10, STRATA[1]: 10}
        # A single recipe-keyed weight of 2 applies to both bridge occurrences.
        lower, upper = _weighted_draw_bounds(
            rows, {SYNTHETIC_BRIDGE: 2}, frames, samples
        )
        self.assertAlmostEqual(lower, 0.9)
        self.assertAlmostEqual(upper, 0.9)

    def test_empty_or_zero_weight_draw_is_explicitly_unavailable(self):
        empty = run_shared_recipe_weight_sensitivity([], n_draws=10)
        self.assertEqual(empty["status"], "UNAVAILABLE_ZERO_H0_WEIGHT")
        self.assertIsNone(empty["lower_percentiles"])
        rows = [_row("one", STRATA[0], "one", "L")]
        self.assertEqual(_weighted_draw_bounds(rows, {}, {STRATA[0]: 1}, {STRATA[0]: 1}), (None, None))

    def test_shared_recipe_output_never_emits_inferential_or_decision_language(self):
        rows = [
            _row("p", STRATA[0], "bridge", "L"),
            _row("u", STRATA[1], "bridge", "U"),
        ]
        report = run_shared_recipe_weight_sensitivity(rows, n_draws=50, seed=42)
        self.assertEqual(report["status"], "AVAILABLE_DESCRIPTIVE_ONLY")
        self.assertNotIn("SUPPORT_H1", report.values())
        self.assertNotIn("sensitivity_verdict", report)
        self.assertNotIn("lower_ci_95", report)
        self.assertEqual(report["bridge_clusters"], ["bridge"])
        self.assertGreaterEqual(report["valid_draws"], 1)

    def test_exhaustive_summary_is_only_an_assignment_envelope(self):
        summary = summarize_assignment_envelope(n_draws=40, seed=20261021)
        self.assertEqual(summary["status"], "AVAILABLE_DESCRIPTIVE_ONLY")
        self.assertEqual(summary["feasible_assignment_count"], 221)
        self.assertEqual(summary["evaluated_assignment_count"], 221)
        self.assertIn("not a CI", summary["interpretation"])
        self.assertNotIn("H1_decision", summary)
        self.assertEqual(summary["point_bounds"]["eligible_cases"], 97)


if __name__ == "__main__":
    unittest.main()
