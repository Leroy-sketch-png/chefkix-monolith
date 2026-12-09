import json
import tempfile
import unittest
from pathlib import Path

from tools.research.l49.operator_flow import AssignedCase, FlowStore
from tools.research.l49.operator_standalone import SCHEMA, import_return, standalone_page


class StandaloneTest(unittest.TestCase):
    def setUp(self):
        self.assignments = {
            f"P01:c{i}": AssignedCase(
                f"c{i}", "displayed" if i % 2 == 0 else "withheld",
                f"food{i}", f"compound{i}", "source", f"RECORD-{i:02d}</script>",
            )
            for i in range(12)
        }
        self.store = FlowStore(self.assignments)

    def test_hidden_record_is_not_in_offline_file(self):
        page = standalone_page(self.store, "P01")
        self.assertIn("RECORD-00\\u003c/script>", page)
        self.assertNotIn("RECORD-01", page)
        self.assertNotIn("fetch(", page)
        self.assertIn("Bối cảnh công thức", page)
        self.assertIn("Bạn sẽ xem lần lượt các tình huống ngắn.", page)
        self.assertIn("comment:fields.get('comment')||null", page)

    def test_partial_return_and_atomic_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = Path(d) / "ledger.jsonl"
            reply = Path(d) / "return.json"
            packet = {"schema": SCHEMA, "participant": "P01",
                      "assignmentSha256": self.store.assignment_sha256,
                      "answers": [{"caseId": "c0", "answer": None, "usefulness": 4,
                                   "confidence": None, "comment": ""}]}
            reply.write_text(json.dumps(packet))
            self.assertEqual(import_return(self.store, reply, ledger), 1)
            saved = ledger.read_bytes()
            store = FlowStore(self.assignments, str(ledger))
            self.assertIsNone(store.answers["P01", "c0"]["answer"])
            with self.assertRaisesRegex(ValueError, "duplicate_submission"):
                import_return(store, reply, ledger)
            packet["answers"][0]["caseId"] = "c9"
            reply.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, "return_sequence_mismatch"):
                import_return(store, reply, ledger)
            self.assertEqual(ledger.read_bytes(), saved)
