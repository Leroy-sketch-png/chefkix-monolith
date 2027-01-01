"""Synthetic metadata and temporary byte files only."""

import csv
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from m02_inventory_audit import FIELDS, TRUTH, audit


class InventoryAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "manifest.csv"
        self.data = b"synthetic test bytes"
        (self.root / "sample.bin").write_bytes(self.data)
        self.row = {
            "image_id": "m02-0123456789abcdef", "local_file_token": "sample.bin",
            "sha256": hashlib.sha256(self.data).hexdigest(),
            "capture_datetime_iso8601_with_offset": "2026-12-01T10:00:00Z",
            "capture_source_type": "original_photo", "source_use_status": "permitted",
            "source_use_basis_ref": "synthetic-ref", "capture_origin": "original",
            "capture_group_id": "synthetic-group", "representative_selected": "true",
            "near_duplicate_review_status": "reviewed", "form_scope": "raw_supported",
            "oos_target_description": "", "oos_target_verified": "false",
            "labeler_blind_to_predictions": "true", "adjudication_status": "resolved",
            "label_freeze_utc": "2026-12-02T10:00:00Z",
            "capture_provenance_ref": "synthetic-capture", "label_review_ref": "synthetic-label",
            "dedup_review_ref": "synthetic-dedup",
            **{c: "absent" for c in TRUTH},
        }
        self.row["truth_apple"] = "present"
        self.write([self.row])

    def write(self, rows):
        with self.manifest.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def run_audit(self, **kwargs):
        options = {"checkpoint_time": "2026-01-28T08:08:52.767217+00:00",
                   "time_basis_ref": "synthetic-time-basis", "image_root": self.root,
                   "excluded_hashes": set()}
        options.update(kwargs)
        return audit(self.manifest, **options)

    def test_counts_verified_hash_without_claiming_admission(self):
        result = self.run_audit()
        self.assertEqual(result["mechanically_eligible"], 1)
        self.assertEqual(result["per_class"]["apple"]["positive"], 1)
        self.assertEqual(result["per_class"]["banana"]["negative"], 1)
        self.assertEqual(result["admission_decision"], "NOT_DETERMINED")

    def test_no_read_when_source_not_permitted(self):
        self.row["source_use_status"] = "unknown"
        self.write([self.row])
        with patch("m02_inventory_audit.sha256_file", side_effect=AssertionError("unexpected read")):
            result = self.run_audit()
        self.assertEqual(result["mechanically_eligible"], 0)
        self.assertIn("source_or_capture_evidence_missing", result["issue_counts"])

    def test_duplicate_group_and_historical_hash(self):
        other = dict(self.row, image_id="m02-abcdef0123456789")
        self.write([self.row, other])
        result = self.run_audit(excluded_hashes={self.row["sha256"]})
        self.assertEqual(result["mechanically_eligible"], 0)
        self.assertEqual(result["issue_counts"]["historical_hash_match"], 2)
        self.assertEqual(result["issue_counts"]["missing_or_duplicate_selected_group"], 2)

    def test_mismatch_path_and_missing_evidence(self):
        (self.root / "sample.bin").write_bytes(b"changed")
        self.assertIn("local_hash_mismatch", self.run_audit()["issue_counts"])
        self.row["local_file_token"] = "../sample.bin"
        self.write([self.row])
        self.assertIn("invalid_local_token", self.run_audit()["issue_counts"])
        self.assertEqual(self.run_audit(excluded_hashes=None)["historical_hash_comparison"], "NOT_SUPPLIED")

    def test_timestamps_and_unknown_labels(self):
        self.row["truth_banana"] = "unknown"
        self.row["capture_datetime_iso8601_with_offset"] = "2025-12-01T10:00:00Z"
        self.write([self.row])
        self.assertIn("capture_not_after_checkpoint", self.run_audit()["issue_counts"])
        self.row["capture_datetime_iso8601_with_offset"] = "2026-12-01T10:00:00Z"
        self.write([self.row])
        result = self.run_audit()
        self.assertEqual(result["unknown_cells"], 1)
        self.assertEqual(result["per_class"]["banana"]["negative"], 0)
        with self.assertRaises(ValueError):
            self.run_audit(checkpoint_time="2026-01-01T08:08:52.767217+00:00")

    def test_oos_requires_all_supported_absent(self):
        self.row.update(oos_target_verified="true", oos_target_description="synthetic form",
                        form_scope="oos_only")
        self.write([self.row])
        self.assertIn("form_or_oos_inconsistent", self.run_audit()["issue_counts"])
        self.row["truth_apple"] = "absent"
        self.write([self.row])
        self.assertEqual(self.run_audit()["oos_only"]["count"], 1)

    def test_uncertain_form_is_not_silently_negative(self):
        self.row.update(truth_apple="unknown", form_scope="uncertain")
        self.write([self.row])
        result = self.run_audit()
        self.assertEqual(result["mechanically_eligible"], 1)
        self.assertEqual(result["per_class"]["apple"]["negative"], 0)
        self.assertEqual(result["unknown_cells"], 1)


if __name__ == "__main__":
    unittest.main()
