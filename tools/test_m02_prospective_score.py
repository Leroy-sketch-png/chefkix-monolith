"""Synthetic unit tests only. No model, images or private data are used."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from m02_prospective_score import CHECKPOINT, CLASSES, PROTOCOL, digest, proportion, score


class ProspectiveScoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "manifest.csv"
        self.rows = []
        for i in range(110):
            self.rows.append({
                "image_id": f"synthetic-image-{i}", "sha256": hashlib.sha256(str(i).encode()).hexdigest(),
                "capture_group_id": f"group-{i}", "representative_selected": "true",
                "oos_target_verified": "false" if i < 50 else "true",
                "label_freeze_utc": "2026-12-01T10:00:00Z",
                **{"truth_" + c.replace(" ", "_"): "present" if i < 50 else "absent" for c in CLASSES},
            })
        self.write_manifest()

    def write_manifest(self):
        with self.path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(self.rows[0]))
            writer.writeheader()
            writer.writerows(self.rows)
        self.receipt = {
            "checkpoint_sha256": CHECKPOINT, "protocol_sha256": PROTOCOL,
            "confidence": .20, "manifest_sha256": digest(self.path),
            "runtime_fingerprint_sha256": "a" * 64, "fixture_only": True,
            "frozen_at_utc": "2026-12-01T11:00:00Z",
        }
        self.events = [{
            "image_id": row["image_id"], "image_sha256": row["sha256"],
            "manifest_sha256": self.receipt["manifest_sha256"], "checkpoint_sha256": CHECKPOINT,
            "runtime_fingerprint_sha256": "a" * 64, "confidence": .20,
            "started_utc": "2026-12-01T12:00:00Z", "detector_status": "success",
            "disposition": "normal" if row["truth_apple"] == "present" else "abstention",
            "predicted_classes": list(CLASSES) if row["truth_apple"] == "present" else [],
            "box_count": len(CLASSES) if row["truth_apple"] == "present" else 0,
        } for row in self.rows]

    def test_full_synthetic_thresholds_and_counts(self):
        result = score(self.path, self.receipt, self.events)
        self.assertTrue(result["fixture_only"])
        self.assertEqual(result["status"], "THRESHOLDS_MET")
        self.assertEqual(result["oos_only"]["fpr"]["denominator"], 60)
        self.assertEqual(result["per_class"]["apple"]["precision"]["numerator"], 50)
        self.assertEqual(result["macro_recall"], 1)

    def test_failed_missing_and_empty_are_distinct(self):
        self.events[0].update(detector_status="timeout", disposition="timeout",
                              predicted_classes=None, box_count=None)
        self.events[1].update(predicted_classes=[], box_count=0, disposition="abstention")
        self.events.pop()
        result = score(self.path, self.receipt, self.events)
        self.assertEqual(result["status"], "NOT_EVALUABLE")
        self.assertEqual(result["detector_status_counts"]["missing"], 1)
        self.assertEqual(result["per_class"]["apple"]["counts"]["fn"], 1)
        self.assertIsNone(result["oos_only"]["fpr"])

    def test_unknown_and_duplicate_boxes_do_not_inflate_metrics(self):
        self.rows[0]["truth_apple"] = "unknown"
        self.write_manifest()
        self.events[0]["predicted_classes"].append("apple")
        self.events[0]["box_count"] += 1
        result = score(self.path, self.receipt, self.events)
        apple = result["per_class"]["apple"]
        self.assertEqual(apple["counts"]["unknown_predictions"], 1)
        self.assertEqual(apple["precision"]["denominator"], 49)
        self.assertEqual(result["status"], "NOT_EVALUABLE")

    def test_oos_and_mixed_false_positives(self):
        self.rows[0]["oos_target_verified"] = "true"
        self.rows[0]["truth_apple"] = "absent"
        self.write_manifest()
        self.events[0].update(predicted_classes=["apple"], box_count=1, disposition="normal")
        self.events[50].update(predicted_classes=["apple"], box_count=1, disposition="normal")
        result = score(self.path, self.receipt, self.events)
        self.assertEqual(result["oos_only"]["false_positive_images_observed"], 1)
        self.assertEqual(result["mixed_oos"]["false_positive_image_class_observations"], 1)
        self.assertEqual(result["per_class"]["apple"]["counts"]["fp"], 2)

    def test_threshold_failure(self):
        for event in self.events[50:54]:
            event.update(predicted_classes=["apple"], box_count=1, disposition="normal")
        result = score(self.path, self.receipt, self.events)
        self.assertEqual(result["status"], "THRESHOLDS_NOT_MET")
        self.assertFalse(result["gates"]["oos_only_fpr"])

    def test_exact_threshold_boundary(self):
        for i in range(50):
            self.rows.append({**self.rows[i], "image_id": f"synthetic-extra-{i}",
                              "sha256": hashlib.sha256(f"extra-{i}".encode()).hexdigest(),
                              "capture_group_id": f"extra-{i}"})
        self.write_manifest()
        for event in self.events[:10]:
            event.update(predicted_classes=[], box_count=0, disposition="abstention")
        for event in self.events[50:53]:
            event.update(predicted_classes=["apple"], box_count=1, disposition="normal")
        result = score(self.path, self.receipt, self.events)
        self.assertEqual(result["macro_recall"], .90)
        self.assertTrue(result["gates"]["macro_recall"])
        self.assertTrue(result["gates"]["oos_only_fpr"])
        self.assertEqual(result["successful_empty_responses_with_positive_label"], 10)

    def test_rejects_tampering_and_duplicate_events(self):
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, self.events + [self.events[0]])
        self.events[0]["started_utc"] = "2026-12-01T09:00:00Z"
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, self.events)
        self.receipt["manifest_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, [])

    def test_rejects_duplicate_groups_and_unbound_runtime(self):
        self.rows[1]["capture_group_id"] = self.rows[0]["capture_group_id"]
        self.write_manifest()
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, self.events)
        self.rows[1]["capture_group_id"] = "group-1"
        self.write_manifest()
        self.events[0]["runtime_fingerprint_sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, self.events)

    def test_rejects_failure_as_empty_and_fixture_mismatch(self):
        self.events[0].update(detector_status="request_error", predicted_classes=[], box_count=0)
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, self.events)
        self.receipt["fixture_only"] = False
        with self.assertRaises(ValueError):
            score(self.path, self.receipt, [])

    def test_wilson_boundaries(self):
        self.assertIsNone(proportion(0, 0)["wilson95"])
        self.assertAlmostEqual(proportion(0, 60)["wilson95"][0], 0)
        self.assertGreater(proportion(0, 60)["wilson95"][1], 0)
        self.assertAlmostEqual(proportion(60, 60)["wilson95"][1], 1)

    def test_cli_round_trip(self):
        folder = Path(self.temp.name)
        receipt, events, output = (folder / name for name in ("receipt.json", "events.jsonl", "score.json"))
        receipt.write_text(json.dumps(self.receipt), encoding="utf-8")
        events.write_text("\n".join(json.dumps(e) for e in self.events), encoding="utf-8")
        script = Path(__file__).with_name("m02_prospective_score.py")
        subprocess.run([sys.executable, str(script), "--manifest", str(self.path), "--receipt", str(receipt),
                        "--events", str(events), "--output", str(output)], check=True, capture_output=True)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "THRESHOLDS_MET")


if __name__ == "__main__":
    unittest.main()
