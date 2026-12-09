import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from h4_counterbalance_schedule import generate_schedule
from operator_flow import AssignedCase
from operator_scoring import assigned_store, score_saved


class OperatorScoringTest(unittest.TestCase):
    def test_saved_responses_replay_against_exact_assignments(self):
        cases = [
            AssignedCase(f"c{i}", "", f"ingredient {i}", f"compound {i}", "fixture", "PRESENT")
            for i in range(12)
        ]
        frozen = generate_schedule()
        args = (cases, frozen.seed, frozen.schedule_sha256)
        with tempfile.TemporaryDirectory() as directory:
            ledger = str(Path(directory) / "coded.jsonl")
            with self.assertRaisesRegex(ValueError, "response_ledger_missing"):
                score_saved(*args, ledger)
            store = assigned_store(*args, ledger)
            for trial in frozen.trials:
                pid = trial.participant_id
                case_id = cases[trial.case_index].case_id
                if pid == "P24":
                    continue
                option = "1" if trial.condition == "DISPLAYED" else "8"
                if pid == "P23" and trial.position == 0:
                    option = None
                if pid == "P22" and trial.condition == "WITHHELD":
                    option = "7"
                store.submit(pid, case_id, trial.condition.lower(), {"answer": option})

            result = score_saved(*args, ledger)
            self.assertEqual(result.total_randomized, 24)
            self.assertEqual(result.complete_participants_count, 22)
            self.assertEqual(result.participants_with_missing_count, 2)
            self.assertEqual(result.total_overread_trials_withheld, 6)
            self.assertEqual(result.status_summary, "ESTIMATE_AVAILABLE")

            altered = [replace(cases[0], record="CHANGED"), *cases[1:]]
            with self.assertRaisesRegex(ValueError, "ledger_assignment_mismatch"):
                score_saved(altered, frozen.seed, frozen.schedule_sha256, ledger)
            with self.assertRaisesRegex(ValueError, "schedule_pin_mismatch"):
                score_saved(cases, frozen.seed, "wrong", ledger)

            path = Path(ledger)
            original = path.read_text(encoding="utf-8")
            first = original.splitlines()[0]
            path.write_text(original + first + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate_submission"):
                score_saved(*args, ledger)

            wrong = json.loads(first)
            wrong["condition"] = "withheld" if wrong["condition"] == "displayed" else "displayed"
            path.write_text(json.dumps(wrong) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "assignment_mismatch"):
                score_saved(*args, ledger)
