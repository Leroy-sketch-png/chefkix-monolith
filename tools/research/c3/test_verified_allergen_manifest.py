import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.research.c3.paired_allergen_screening import EvaluationError, evaluate
from tools.research.c3.verified_allergen_manifest import load_manifest


def _write(path: Path, value: object) -> tuple[str, bytes]:
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest(), data


def make_manifest(root: Path) -> tuple[Path, dict, dict]:
    protocol_sha, _ = _write(root / "protocol.json", {"protocol": "synthetic-fixture-v1"})
    case_ids = ["SYN-1"]
    frame_sha, _ = _write(root / "frame.json", {"case_ids": case_ids, "context_ids": {"SYN-1": "CTX-1"}})
    scope = {"protocol_sha256": protocol_sha, "case_frame_sha256": frame_sha, "case_ids": case_ids}
    before_sha, _ = _write(root / "before.json", {"scope": scope, "records": [{"case_id": "SYN-1", "context_id": "CTX-1", "status": "returned", "candidate_ids": ["C-1"]}]})
    after_sha, _ = _write(root / "after.json", {"scope": scope, "records": [{"case_id": "SYN-1", "context_id": "CTX-1", "status": "withheld", "candidate_ids": [], "withheld_candidate_ids": ["C-1"]}]})
    labels_sha, _ = _write(root / "labels.json", {"scope": scope, "labels": [{"case_id": "SYN-1", "context_id": "CTX-1", "candidate_id": "C-1", "declared_group_violation": "yes", "trace_policy_violation": "unknown"}]})
    manifest = {
        "schema_version": 1,
        "evidence_class": "synthetic_not_empirical",
        "rights_status": "not_applicable_synthetic",
        "adjudication_status": "not_applicable_synthetic",
        "source_locator": "AUTHORED_TEST_FIXTURE_ONLY",
        "scope": scope,
        "artifacts": {
            "protocol": {"path": "protocol.json", "sha256": protocol_sha},
            "case_frame": {"path": "frame.json", "sha256": frame_sha},
            "before": {"path": "before.json", "sha256": before_sha},
            "after": {"path": "after.json", "sha256": after_sha},
            "labels": {"path": "labels.json", "sha256": labels_sha},
        },
    }
    manifest_path = root / "manifest.json"
    _write(manifest_path, manifest)
    return manifest_path, manifest, scope


class VerifiedAllergenManifestTests(unittest.TestCase):
    def test_verified_bytes_and_synthetic_class_are_reported_distinctly(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest_path, _, _ = make_manifest(Path(temp))
            document, receipt = load_manifest(manifest_path)
            report = evaluate(document)
        self.assertEqual(receipt["manifest_status"], "referenced_bytes_verified")
        self.assertEqual(receipt["evidence_class"], "synthetic_not_empirical")
        self.assertEqual(receipt["scientific_or_clinical_validation"], "not_performed")
        self.assertEqual(report["evidence_class_declared"], "synthetic_not_empirical")
        self.assertEqual(report["case_denominator"], 1)

    def test_documented_module_cli_emits_aggregate_and_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest_path, _, _ = make_manifest(Path(temp))
            result = subprocess.run(
                [sys.executable, "-m", "tools.research.c3.verified_allergen_manifest", str(manifest_path)],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["manifest_receipt"]["manifest_status"], "referenced_bytes_verified")
        self.assertEqual(output["aggregate_report"]["evidence_class_declared"], "synthetic_not_empirical")

    def test_one_byte_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, _ = make_manifest(root)
            protocol_path = root / "protocol.json"
            data = protocol_path.read_bytes()
            protocol_path.write_bytes(data[:-1] + (b" " if data[-1:] != b" " else b"!"))
            with self.assertRaisesRegex(EvaluationError, "byte hash mismatch"):
                load_manifest(manifest_path)

    def test_artifact_scope_mismatch_is_rejected_even_when_hash_is_updated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, scope = make_manifest(root)
            wrong_scope = {**scope, "case_ids": ["SYN-OTHER"]}
            before_sha, _ = _write(root / "before.json", {"scope": wrong_scope, "records": []})
            manifest["artifacts"]["before"]["sha256"] = before_sha
            _write(manifest_path, manifest)
            with self.assertRaisesRegex(EvaluationError, "before artifact scope mismatch"):
                load_manifest(manifest_path)

    def test_arm_context_must_match_independent_case_frame(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, scope = make_manifest(root)
            bad_before = {"scope": scope, "records": [{"case_id": "SYN-1", "context_id": "CTX-WRONG", "status": "returned", "candidate_ids": ["C-1"]}]}
            before_sha, _ = _write(root / "before.json", bad_before)
            manifest["artifacts"]["before"]["sha256"] = before_sha
            _write(manifest_path, manifest)
            with self.assertRaisesRegex(EvaluationError, "does not match independent case_frame"):
                load_manifest(manifest_path)

    def test_empirical_adjudicated_requires_a_bound_adjudication_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, scope = make_manifest(root)
            manifest["evidence_class"] = "empirical_adjudicated"
            manifest["rights_status"] = "authorized"
            manifest["adjudication_status"] = "completed"
            manifest["artifacts"].pop("adjudication", None)
            _write(manifest_path, manifest)
            with self.assertRaisesRegex(EvaluationError, "requires a byte-bound adjudication artifact"):
                load_manifest(manifest_path)

    def test_source_bound_unadjudicated_is_not_promoted_to_empirical(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, _ = make_manifest(root)
            manifest["evidence_class"] = "source_bound_unadjudicated"
            manifest["rights_status"] = "authorized"
            manifest["adjudication_status"] = "not_adjudicated"
            _write(manifest_path, manifest)
            _, receipt = load_manifest(manifest_path)
        self.assertEqual(receipt["evidence_class"], "source_bound_unadjudicated")

    def test_adjudication_receipt_is_bound_to_exact_labels_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, scope = make_manifest(root)
            labels_sha = manifest["artifacts"]["labels"]["sha256"]
            adjudication_sha, _ = _write(root / "adjudication.json", {"scope": scope, "status": "completed", "labels_sha256": labels_sha})
            manifest["evidence_class"] = "empirical_adjudicated"
            manifest["rights_status"] = "authorized"
            manifest["adjudication_status"] = "completed"
            manifest["artifacts"]["adjudication"] = {"path": "adjudication.json", "sha256": adjudication_sha}
            changed_labels_sha, _ = _write(root / "labels.json", {"scope": scope, "labels": []})
            manifest["artifacts"]["labels"]["sha256"] = changed_labels_sha
            _write(manifest_path, manifest)
            with self.assertRaisesRegex(EvaluationError, "adjudication artifact scope/status mismatch"):
                load_manifest(manifest_path)

    def test_paths_cannot_escape_manifest_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, manifest, _ = make_manifest(root)
            manifest["artifacts"]["protocol"]["path"] = "../protocol.json"
            _write(manifest_path, manifest)
            with self.assertRaises(EvaluationError):
                load_manifest(manifest_path)


if __name__ == "__main__":
    unittest.main()
