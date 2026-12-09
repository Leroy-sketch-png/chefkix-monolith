from contextlib import redirect_stderr
import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tools.research.l49.audit_case_candidate_availability import audit_case_candidate_availability
from tools.research.l49 import operator_cli


class OperatorCliInventoryTest(unittest.TestCase):
    @staticmethod
    def _write_archive(directory, *, broken_link=False, invalid_record=None, omit_profile_pair=False):
        source_rows = {"Food.json": [], "Compound.json": [], "Content.json": []}
        cases = []
        profiles = {}
        for index in range(1, 13):
            food_id = index
            compound_id = 100 + index
            content_record_id = 1000 + index
            food_public_id = f"FOOD{food_id:05d}"
            compound_public_id = f"FDB{compound_id:06d}"
            food_name = f"food {index}"
            compound_name = f"compound {index}"
            source_rows["Food.json"].append({
                "id": food_id, "public_id": food_public_id, "name": food_name,
                "export_to_foodb": True,
            })
            source_rows["Compound.json"].append({
                "id": compound_id, "public_id": compound_public_id, "name": compound_name,
            })
            profiles[food_name] = [
                {"name": "unlinked compound" if omit_profile_pair and index == 1 else compound_name}
            ]
            content = {
                "id": content_record_id, "food_id": food_id,
                "source_id": compound_id + (1 if broken_link and index == 1 else 0),
                "source_type": "Compound", "export": 1,
                "orig_food_common_name": f"source food {index}",
                "orig_content": "12.5", "orig_unit": "mg/100 g",
                "citation": "Example database", "orig_citation": "Original citation",
            }
            if invalid_record and index == 1:
                content.update(invalid_record)
            source_rows["Content.json"].append(content)
            cases.append({
                "case_id": f"case-{index:02d}",
                "food_id": food_id,
                "food_public_id": food_public_id,
                "food_name": food_name,
                "ingredient_label": f"nguyên liệu {index}",
                "compound_id": compound_id,
                "compound_public_id": compound_public_id,
                "compound_name": compound_name,
                "compound_label": f"hợp chất {index}",
                "content_record_id": content_record_id,
                "profile_identity": f"{food_public_id}|{compound_public_id}",
                "record_food_name": content["orig_food_common_name"],
                "record_value": content["orig_content"],
                "record_unit": content["orig_unit"],
                "record_citation_field": "citation",
                "record_citation": content["citation"],
                "context_basis": "FROZEN_NEUTRAL",
                "recipe_context": operator_cli.FROZEN_NEUTRAL_CONTEXT,
                "case_review_status": "CLEARED",
                "case_review_reference": "private-review/case-set.md",
                "reviewed_by": "reviewer-1",
                "reviewed_at": "2026-12-09T12:00:00+00:00",
            })

        prefix = operator_cli.SOURCE_MEMBER_PREFIX
        member_bytes = {
            name: b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows)
            for name, rows in source_rows.items()
        }
        archive_path = Path(directory) / "source.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            for name, payload in member_bytes.items():
                archive.writestr(prefix + name, payload)
        member_hashes = {
            name: hashlib.sha256(payload).hexdigest()
            for name, payload in member_bytes.items()
        }
        profile_path = Path(directory) / "profile.json"
        profile_raw = json.dumps(profiles, sort_keys=True).encode("utf-8")
        profile_path.write_bytes(profile_raw)
        profile_hash = hashlib.sha256(profile_raw).hexdigest()
        archive_hash = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        provenance = {
            "data_sha256": profile_hash,
            "authority": operator_cli.SOURCE_PROFILE_AUTHORITY,
            "license": operator_cli.SOURCE_PROFILE_LICENSE,
            "semantics": operator_cli.SOURCE_PROFILE_SEMANTICS,
            "archive_sha256": archive_hash,
            "food_json_sha256": member_hashes["Food.json"],
            "compound_json_sha256": member_hashes["Compound.json"],
            "content_json_sha256": member_hashes["Content.json"],
            "indexed_food_name_count": len(profiles),
            "resolved_named_compound_count": len({row["name"] for values in profiles.values() for row in values}),
            "indexed_food_compound_links": sum(len(values) for values in profiles.values()),
        }
        provenance_path = Path(directory) / "profile-provenance.json"
        provenance_raw = json.dumps(provenance, sort_keys=True).encode("utf-8")
        provenance_path.write_bytes(provenance_raw)
        provenance_hash = hashlib.sha256(provenance_raw).hexdigest()
        source = {
            "release": operator_cli.SOURCE_RELEASE,
            "license": operator_cli.SOURCE_LICENSE,
            "attribution": "FooDB",
            "archive_sha256": archive_hash,
            "profile_sha256": profile_hash,
            "profile_provenance_sha256": provenance_hash,
            "food_json_sha256": member_hashes["Food.json"],
            "compound_json_sha256": member_hashes["Compound.json"],
            "content_json_sha256": member_hashes["Content.json"],
        }
        inventory = {
            "schema": operator_cli.CASE_INVENTORY_SCHEMA,
            "source": source,
            "cases": cases,
        }
        return archive_path, profile_path, provenance_path, member_hashes, inventory

    @staticmethod
    def _write_inventory(directory, inventory):
        path = Path(directory) / "inventory.json"
        raw = json.dumps(inventory, sort_keys=True).encode("utf-8")
        path.write_bytes(raw)
        return path, hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _load_cases(path, digest, archive, profile, provenance, member_hashes, inventory):
        provenance_data = json.loads(provenance.read_text())
        profile_counts = {
            key: provenance_data[key]
            for key in operator_cli.SOURCE_PROFILE_COUNTS
        }
        with patch.multiple(
            operator_cli,
            SOURCE_ARCHIVE_SHA256=inventory["source"]["archive_sha256"],
            SOURCE_MEMBER_SHA256=member_hashes,
            SOURCE_PROFILE_SHA256=inventory["source"]["profile_sha256"],
            SOURCE_PROFILE_PROVENANCE_SHA256=inventory["source"]["profile_provenance_sha256"],
            SOURCE_PROFILE_COUNTS=profile_counts,
        ):
            return operator_cli.load_cases(path, digest, archive, profile, provenance)

    def test_refuses_legacy_inventory_without_source_record_and_context_binding(self):
        inventory = {
            "cases": [
                {
                    "food_id": index,
                    "food_name": f"food {index}",
                    "compound_name": f"compound {index}",
                    "relation": "PRESENT",
                    "export_filter_state": "EXPORT_ELIGIBLE",
                }
                for index in range(1, 13)
            ]
        }
        raw = json.dumps(inventory).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_bytes(raw)

            with self.assertRaisesRegex(ValueError, "inventory_schema_mismatch"):
                operator_cli.load_cases(
                    path, digest, Path(directory) / "unused.zip",
                    Path(directory) / "unused-profile.json", Path(directory) / "unused-provenance.json",
                )

    def test_refuses_offline_participant_issuance_without_consent_withdrawal_flow(self):
        argv = [
            "operator_cli", "issue", "--inventory", "inventory.json",
            "--inventory-sha256", "0" * 64, "--source-archive", "source.zip",
            "--profile", "profile.json", "--profile-provenance", "provenance.json",
            "--seed", "1", "--schedule-sha256", "1" * 64,
        ]
        stderr = io.StringIO()
        with patch.object(sys, "argv", argv), redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as result:
                operator_cli.main()
        self.assertEqual(result.exception.code, 2)
        self.assertIn("offline_participant_issuance_disabled", stderr.getvalue())

    def test_loads_cases_only_after_binding_them_to_exact_source_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(directory)
            path, digest = self._write_inventory(directory, inventory)
            cases = self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

        self.assertEqual(len(cases), 12)
        self.assertIn("FOOD00001", cases[0].source)
        self.assertIn("FDB000101", cases[0].source)
        self.assertIn("Content record 1001", cases[0].source)
        self.assertIn("source food 1: compound 1 = 12.5 mg/100 g", cases[0].record)
        self.assertIn("citation: Example database", cases[0].record)
        self.assertEqual(cases[0].context, operator_cli.FROZEN_NEUTRAL_CONTEXT)

    def test_rejects_a_content_record_linked_to_different_source_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(directory, broken_link=True)
            path, digest = self._write_inventory(directory, inventory)
            with self.assertRaisesRegex(ValueError, "source_relation_mismatch"):
                self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_rejects_a_profile_identity_not_matching_its_exact_source_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(directory)
            inventory["cases"][0]["profile_identity"] = "different-profile"
            path, digest = self._write_inventory(directory, inventory)
            with self.assertRaisesRegex(ValueError, "inventory_profile_identity_mismatch"):
                self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_rejects_missing_or_unsupported_source_citation(self):
        for mutation, error_code in (
            ("empty_source", "inventory_schema_mismatch"),
            ("unsupported_field", "source_record_not_qualifying"),
        ):
            with self.subTest(mutation=mutation):
                with tempfile.TemporaryDirectory() as directory:
                    archive, profile, provenance, member_hashes, inventory = self._write_archive(directory)
                    if mutation == "empty_source":
                        inventory["cases"][0]["record_citation"] = ""
                    else:
                        inventory["cases"][0]["record_citation_field"] = "unapproved_citation"
                    path, digest = self._write_inventory(directory, inventory)
                    with self.assertRaisesRegex(ValueError, error_code):
                        self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_rejects_context_that_is_not_the_frozen_neutral_field(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(directory)
            inventory["cases"][0]["recipe_context"] = "A fictional baking recipe."
            path, digest = self._write_inventory(directory, inventory)
            with self.assertRaisesRegex(ValueError, "recipe_context_not_frozen"):
                self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_rejects_record_value_that_differs_from_the_exact_source_row(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(directory)
            inventory["cases"][0]["record_value"] = "different value"
            path, digest = self._write_inventory(directory, inventory)
            with self.assertRaisesRegex(ValueError, "source_relation_mismatch"):
                self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_rejects_food_compound_pair_not_in_the_hash_pinned_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, profile, provenance, member_hashes, inventory = self._write_archive(
                directory, omit_profile_pair=True
            )
            path, digest = self._write_inventory(directory, inventory)
            with self.assertRaisesRegex(ValueError, "source_profile_pair_missing"):
                self._load_cases(path, digest, archive, profile, provenance, member_hashes, inventory)

    def test_candidate_audit_counts_only_exact_profile_and_content_links(self):
        for omit_profile_pair, expected_foods in ((False, 12), (True, 11)):
            with self.subTest(omit_profile_pair=omit_profile_pair):
                with tempfile.TemporaryDirectory() as directory:
                    archive, profile, provenance, member_hashes, inventory = self._write_archive(
                        directory, omit_profile_pair=omit_profile_pair
                    )
                    provenance_data = json.loads(provenance.read_text())
                    profile_counts = {
                        key: provenance_data[key]
                        for key in operator_cli.SOURCE_PROFILE_COUNTS
                    }
                    with patch.multiple(
                        operator_cli,
                        SOURCE_ARCHIVE_SHA256=inventory["source"]["archive_sha256"],
                        SOURCE_MEMBER_SHA256=member_hashes,
                        SOURCE_PROFILE_SHA256=inventory["source"]["profile_sha256"],
                        SOURCE_PROFILE_PROVENANCE_SHA256=inventory["source"]["profile_provenance_sha256"],
                        SOURCE_PROFILE_COUNTS=profile_counts,
                    ):
                        summary = audit_case_candidate_availability(archive, profile, provenance)
                    self.assertEqual(
                        summary["distinct_food_profiles_with_exact_exported_records"],
                        expected_foods,
                    )
                    self.assertEqual(summary["at_least_12_distinct_food_candidates"], not omit_profile_pair)


if __name__ == "__main__":
    unittest.main()