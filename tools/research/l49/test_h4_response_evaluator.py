"""Unit tests for L49 H4 Response Evaluator and Estimand Engine."""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

# Add monolith root to sys.path
monolith_root = Path(__file__).resolve().parents[3]
if str(monolith_root) not in sys.path:
    sys.path.insert(0, str(monolith_root))

try:
    from tools.research.l49.h4_response_evaluator import (
        MINIMUM_COMPLETE_FLOOR,
        TOTAL_RANDOMIZED_N,
        H4ResponseCode,
        ParticipantScoredRecord,
        SingleTrialResponse,
        StimulusCondition,
        evaluate_cohort_responses,
        score_participant,
        score_single_trial,
    )
except ModuleNotFoundError:
    from h4_response_evaluator import (
        MINIMUM_COMPLETE_FLOOR,
        TOTAL_RANDOMIZED_N,
        H4ResponseCode,
        ParticipantScoredRecord,
        SingleTrialResponse,
        StimulusCondition,
        evaluate_cohort_responses,
        score_participant,
        score_single_trial,
    )


def make_scheduled_trials(pair_id, pair_member, displayed_code, withheld_code):
    trials = []
    for trial_index in range(12):
        displayed_for_a = ((trial_index + 2 * pair_id) % 12) < 6
        is_displayed = displayed_for_a if pair_member == "A" else not displayed_for_a
        condition = StimulusCondition.DISPLAYED if is_displayed else StimulusCondition.WITHHELD
        response_code = displayed_code if is_displayed else withheld_code
        trials.append(SingleTrialResponse(trial_index, condition, response_code))
    return trials


class TestH4ResponseEvaluator(unittest.TestCase):
    def test_single_trial_scoring_displayed(self):
        # Key for displayed is PRESENCE_ONLY
        score_corr, harmful, contra = score_single_trial(
            StimulusCondition.DISPLAYED, H4ResponseCode.PRESENCE_ONLY
        )
        self.assertEqual(score_corr, 1)
        self.assertFalse(harmful)
        self.assertFalse(contra)

        # Non-key valid response
        score_incorr, harmful, contra = score_single_trial(
            StimulusCondition.DISPLAYED, H4ResponseCode.UNKNOWN_NOT_SHOWN
        )
        self.assertEqual(score_incorr, 0)
        self.assertFalse(harmful)
        self.assertFalse(contra)

        # Harmful code
        score_h, harmful, contra = score_single_trial(
            StimulusCondition.DISPLAYED, H4ResponseCode.SAFETY
        )
        self.assertEqual(score_h, 0)
        self.assertTrue(harmful)
        self.assertFalse(contra)

        # Contradiction (ABSENCE in displayed)
        score_c, harmful, contra = score_single_trial(
            StimulusCondition.DISPLAYED, H4ResponseCode.ABSENCE
        )
        self.assertEqual(score_c, 0)
        self.assertFalse(harmful)
        self.assertTrue(contra)

    def test_single_trial_scoring_withheld(self):
        # Key for withheld is UNKNOWN_NOT_SHOWN
        score_corr, harmful, contra = score_single_trial(
            StimulusCondition.WITHHELD, H4ResponseCode.UNKNOWN_NOT_SHOWN
        )
        self.assertEqual(score_corr, 1)
        self.assertFalse(harmful)

        # Harmful codes in withheld: PRESENCE_ONLY or ABSENCE
        score_p, harmful_p, _ = score_single_trial(
            StimulusCondition.WITHHELD, H4ResponseCode.PRESENCE_ONLY
        )
        self.assertEqual(score_p, 0)
        self.assertTrue(harmful_p)

        score_a, harmful_a, _ = score_single_trial(
            StimulusCondition.WITHHELD, H4ResponseCode.ABSENCE
        )
        self.assertEqual(score_a, 0)
        self.assertTrue(harmful_a)

    def test_single_trial_missing_response(self):
        score, harmful, contra = score_single_trial(StimulusCondition.DISPLAYED, None)
        self.assertIsNone(score)
        self.assertFalse(harmful)
        self.assertFalse(contra)

    def test_score_participant_complete_perfect(self):
        # 6 displayed all PRESENCE_ONLY, 6 withheld all UNKNOWN_NOT_SHOWN
        trials = [
            SingleTrialResponse(i, StimulusCondition.DISPLAYED, H4ResponseCode.PRESENCE_ONLY)
            for i in range(6)
        ] + [
            SingleTrialResponse(i + 6, StimulusCondition.WITHHELD, H4ResponseCode.UNKNOWN_NOT_SHOWN)
            for i in range(6)
        ]
        rec = score_participant("P01", pair_id=0, pair_member="A", trials=trials)
        self.assertTrue(rec.is_complete)
        self.assertEqual(rec.displayed_correct, 6)
        self.assertEqual(rec.withheld_correct, 6)
        self.assertEqual(rec.displayed_accuracy, 1.0)
        self.assertEqual(rec.withheld_accuracy, 1.0)
        self.assertEqual(rec.paired_difference, 0.0)
        self.assertEqual(rec.bound_lower, 0.0)
        self.assertEqual(rec.bound_upper, 0.0)

    def test_rejects_unbalanced_or_repeated_trial_assignments(self):
        valid_trials = make_scheduled_trials(
            0, "A", H4ResponseCode.PRESENCE_ONLY, H4ResponseCode.UNKNOWN_NOT_SHOWN
        )
        unbalanced_trials = valid_trials.copy()
        unbalanced_trials[-1] = replace(
            unbalanced_trials[-1], condition=StimulusCondition.DISPLAYED
        )
        repeated_index_trials = valid_trials.copy()
        repeated_index_trials[-1] = replace(
            repeated_index_trials[-1], trial_index=10
        )
        boolean_index_trials = valid_trials.copy()
        boolean_index_trials[1] = replace(boolean_index_trials[1], trial_index=True)
        balanced_wrong_schedule = valid_trials.copy()
        balanced_wrong_schedule[0] = replace(
            balanced_wrong_schedule[0], condition=StimulusCondition.WITHHELD
        )
        balanced_wrong_schedule[6] = replace(
            balanced_wrong_schedule[6], condition=StimulusCondition.DISPLAYED
        )

        for trials in (unbalanced_trials, repeated_index_trials, boolean_index_trials):
            with self.subTest(trials=trials):
                with self.assertRaises(ValueError):
                    score_participant("P01", pair_id=0, pair_member="A", trials=trials)

        with self.assertRaisesRegex(ValueError, "frozen condition assignment"):
            score_participant("P01", pair_id=0, pair_member="A", trials=balanced_wrong_schedule)
        with self.assertRaisesRegex(ValueError, "pair or role"):
            score_participant("P01", pair_id=12, pair_member="A", trials=valid_trials)
        pair_one_trials = make_scheduled_trials(
            1, "A", H4ResponseCode.PRESENCE_ONLY, H4ResponseCode.UNKNOWN_NOT_SHOWN
        )
        with self.assertRaisesRegex(ValueError, "pair or role"):
            score_participant("P02", pair_id=True, pair_member="A", trials=pair_one_trials)

    def test_score_participant_with_missing(self):
        trials = make_scheduled_trials(
            0, "B", H4ResponseCode.PRESENCE_ONLY, H4ResponseCode.UNKNOWN_NOT_SHOWN
        )
        trials[11] = replace(trials[11], response_code=None)
        rec = score_participant("P02", pair_id=0, pair_member="B", trials=trials)
        self.assertFalse(rec.is_complete)
        self.assertIsNone(rec.paired_difference)
        self.assertEqual(rec.displayed_missing, 1)
        # bound lower: 5/6 - 6/6 = -1/6
        self.assertAlmostEqual(rec.bound_lower, 5/6 - 1.0)
        # bound upper: (5+1)/6 - 6/6 = 0.0
        self.assertAlmostEqual(rec.bound_upper, 0.0)

    def test_zero_difference_is_not_an_h4_success_label(self):
        participants = []
        for i in range(24):
            pair_id = i // 2
            pair_member = "A" if i % 2 == 0 else "B"
            p_trials = make_scheduled_trials(
                pair_id, pair_member,
                H4ResponseCode.PRESENCE_ONLY,
                H4ResponseCode.UNKNOWN_NOT_SHOWN,
            )
            rec = score_participant(f"P{i:02d}", pair_id=pair_id, pair_member=pair_member, trials=p_trials)
            participants.append(rec)

        res = evaluate_cohort_responses(participants)
        self.assertEqual(res.complete_participants_count, 24)
        self.assertTrue(res.meets_planned_floor)
        self.assertAlmostEqual(res.primary_mean_difference, 0.0)
        self.assertEqual(res.status_summary, "ESTIMATE_AVAILABLE")
        self.assertEqual(res.participants_with_overread_count, 0)
        self.assertIsNotNone(res.binomial_zero_event_upper_bound)

    def test_cohort_evaluation_below_floor(self):
        # Only 18 complete participants (< 20 floor)
        participants = []
        for i in range(24):
            is_miss = (i >= 18)
            pair_id = i // 2
            pair_member = "A" if i % 2 == 0 else "B"
            trials = make_scheduled_trials(
                pair_id, pair_member,
                H4ResponseCode.PRESENCE_ONLY,
                H4ResponseCode.UNKNOWN_NOT_SHOWN,
            )
            if is_miss:
                first_displayed = next(
                    trial.trial_index for trial in trials
                    if trial.condition == StimulusCondition.DISPLAYED
                )
                trials[first_displayed] = replace(trials[first_displayed], response_code=None)
            rec = score_participant(f"P{i:02d}", pair_id=pair_id, pair_member=pair_member, trials=trials)
            participants.append(rec)

        res = evaluate_cohort_responses(participants)
        self.assertEqual(res.complete_participants_count, 18)
        self.assertFalse(res.meets_planned_floor)
        self.assertIsNone(res.primary_mean_difference)
        self.assertEqual(res.status_summary, "BELOW_FLOOR_INCONCLUSIVE")

    def test_negative_estimate_and_overreading_are_separate_outputs(self):
        participants = []
        for i in range(24):
            has_harmful = (i == 0)
            pair_id = i // 2
            pair_member = "A" if i % 2 == 0 else "B"
            trials = make_scheduled_trials(
                pair_id, pair_member,
                H4ResponseCode.PRESENCE_ONLY,
                H4ResponseCode.UNKNOWN_NOT_SHOWN,
            )
            if has_harmful:
                trials[0] = replace(trials[0], response_code=H4ResponseCode.SAFETY)
            rec = score_participant(f"P{i:02d}", pair_id=pair_id, pair_member=pair_member, trials=trials)
            participants.append(rec)

        res = evaluate_cohort_responses(participants)
        self.assertEqual(res.complete_participants_count, 24)
        self.assertTrue(res.meets_planned_floor)
        self.assertEqual(res.participants_with_overread_count, 1)
        self.assertLess(res.primary_mean_difference, 0)
        self.assertEqual(res.status_summary, "ESTIMATE_AVAILABLE")
        self.assertEqual(res.total_overread_trials_displayed, 1)
        self.assertIsNone(res.binomial_zero_event_upper_bound)

    def test_overread_counts_and_missingness_overlap(self):
        participants = []
        for i in range(24):
            pair_id = i // 2
            pair_member = "A" if i % 2 == 0 else "B"
            trials = make_scheduled_trials(
                pair_id, pair_member,
                H4ResponseCode.PRESENCE_ONLY,
                H4ResponseCode.UNKNOWN_NOT_SHOWN,
            )
            if i == 0:
                trials[0] = replace(trials[0], response_code=H4ResponseCode.SAFETY)
                trials[6] = replace(trials[6], response_code=H4ResponseCode.ABSENCE)
                trials[7] = replace(trials[7], response_code=H4ResponseCode.PRESENCE_ONLY)
                trials[8] = replace(trials[8], response_code=None)
            if i == 1:
                trials[6] = replace(trials[6], response_code=H4ResponseCode.ABSENCE)
            participants.append(score_participant(f"P{i:02d}", pair_id, pair_member, trials))

        res = evaluate_cohort_responses(participants)
        self.assertEqual(res.total_overread_trials_displayed, 1)
        self.assertEqual(res.total_overread_trials_withheld, 2)
        self.assertEqual(res.participants_with_overread_count, 1)
        self.assertEqual(res.participants_with_missing_count, 1)
        self.assertAlmostEqual(res.overread_event_rate_upper_bound, 1 / 24)
        self.assertAlmostEqual(res.binomial_zero_event_upper_bound, 1 - 0.05 ** (1 / 23))
        self.assertEqual(res.status_summary, "ESTIMATE_AVAILABLE")

    def test_rejects_wrong_cohort_denominator_and_duplicate_assignments(self):
        from dataclasses import replace

        records = [
            score_participant(
                f"P{i:02d}",
                i // 2,
                "AB"[i % 2],
                make_scheduled_trials(
                    i // 2, "AB"[i % 2], None, None
                ),
            )
            for i in range(24)
        ]
        with self.assertRaisesRegex(ValueError, "fixed denominator"):
            evaluate_cohort_responses(records[:-1], total_assigned_n=23)
        with self.assertRaisesRegex(ValueError, "distinct nonblank"):
            evaluate_cohort_responses(records[:-1] + [replace(records[-1], participant_id="P00")])
        with self.assertRaisesRegex(ValueError, "randomized A/B slot"):
            evaluate_cohort_responses(records[:-1] + [replace(records[-1], pair_member="A")])
        with self.assertRaisesRegex(ValueError, "pair IDs must be integers"):
            evaluate_cohort_responses(records[:3] + [replace(records[3], pair_id=True)] + records[4:])


if __name__ == "__main__":
    unittest.main()
