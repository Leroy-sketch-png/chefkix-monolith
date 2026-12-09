"""Run or score the private, local H4 operator flow with pinned inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from dataclasses import asdict
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from threading import Event

from .operator_flow import AssignedCase, serve
from .operator_scoring import assigned_store, score_saved
from .operator_standalone import import_return


SOURCE_RELEASE = "FooDB 1.0 JSON 2020-04-07"
SOURCE_LICENSE = "CC BY-NC 4.0"
SOURCE_ARCHIVE_SHA256 = "3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c"
SOURCE_PROFILE_SHA256 = "8490cd6adadc5bad0e59f5f4edd8d05020b941b987ca47e38ac0cc80d85a04ac"
SOURCE_PROFILE_PROVENANCE_SHA256 = "5117b791bd825b5c7c87f4f816342ff4bc65100b74502a8652157a989ed9d208"
SOURCE_PROFILE_AUTHORITY = "FooDB 1.0 official JSON download"
SOURCE_PROFILE_LICENSE = "CC BY-NC 4.0; commercial use requires permission from FooDB authors"
SOURCE_PROFILE_SEMANTICS = (
    "Presence-only profiles over named Compound-authority rows within the 255 globally most "
    "documented Content source IDs; no concentration, flavor, functional-equivalence, or safety claim"
)
SOURCE_PROFILE_COUNTS = {
    "indexed_food_name_count": 971,
    "resolved_named_compound_count": 206,
    "indexed_food_compound_links": 125992,
}
SOURCE_MEMBER_PREFIX = "foodb_2020_04_07_json/"
SOURCE_MEMBER_SHA256 = {
    "Food.json": "c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e",
    "Compound.json": "c0ae95bfb179336299fb2d3e54b49336abb86cb01af4aafc65495f6f926de072",
    "Content.json": "d0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed",
}
CASE_INVENTORY_SCHEMA = "chefkix.h4.source-case-inventory.v1"
FROZEN_NEUTRAL_CONTEXT = "Nguyên liệu này là một thành phần trong công thức đang xét."
CASE_FIELDS = {
    "case_id", "food_id", "food_public_id", "food_name", "ingredient_label",
    "compound_id", "compound_public_id", "compound_name", "compound_label",
    "content_record_id", "profile_identity", "record_food_name",
    "record_value", "record_unit", "record_citation_field", "record_citation",
    "context_basis", "recipe_context", "case_review_status", "case_review_reference",
    "reviewed_by", "reviewed_at",
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _required_text(row: dict, field: str) -> str:
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("inventory_schema_mismatch")
    return value


def _required_id(row: dict, field: str) -> int:
    value = row.get(field)
    if type(value) is not int or value <= 0:
        raise ValueError("inventory_schema_mismatch")
    return value


def _read_source_rows(archive: zipfile.ZipFile, member: str, expected_ids: set[int]) -> dict[int, dict]:
    path = SOURCE_MEMBER_PREFIX + member
    if archive.namelist().count(path) != 1:
        raise ValueError("source_member_missing_or_duplicated")
    digest = hashlib.sha256()
    rows = {}
    with archive.open(path) as stream:
        for line in stream:
            digest.update(line)
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("source_record_invalid")
            record_id = row.get("id")
            if type(record_id) is int and record_id in expected_ids:
                if record_id in rows:
                    raise ValueError("source_record_duplicated")
                rows[record_id] = row
    if digest.hexdigest() != SOURCE_MEMBER_SHA256[member]:
        raise ValueError("source_member_pin_mismatch")
    if rows.keys() != expected_ids:
        raise ValueError("source_record_missing")
    return rows


def load_pinned_profile(profile_path: Path, provenance_path: Path) -> dict[str, set[str]]:
    if _sha256_file(profile_path) != SOURCE_PROFILE_SHA256:
        raise ValueError("source_profile_pin_mismatch")
    if _sha256_file(provenance_path) != SOURCE_PROFILE_PROVENANCE_SHA256:
        raise ValueError("source_profile_provenance_pin_mismatch")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    if (not isinstance(profile, dict) or not profile
            or not isinstance(provenance, dict)
            or provenance.get("data_sha256") != SOURCE_PROFILE_SHA256
            or provenance.get("authority") != SOURCE_PROFILE_AUTHORITY
            or provenance.get("license") != SOURCE_PROFILE_LICENSE
            or provenance.get("semantics") != SOURCE_PROFILE_SEMANTICS
            or provenance.get("archive_sha256") != SOURCE_ARCHIVE_SHA256
            or provenance.get("food_json_sha256") != SOURCE_MEMBER_SHA256["Food.json"]
            or provenance.get("compound_json_sha256") != SOURCE_MEMBER_SHA256["Compound.json"]
            or provenance.get("content_json_sha256") != SOURCE_MEMBER_SHA256["Content.json"]
            or any(provenance.get(key) != value for key, value in SOURCE_PROFILE_COUNTS.items())):
        raise ValueError("source_profile_provenance_mismatch")
    profiles = {}
    for food_name, compound_rows in profile.items():
        key = food_name.lower().strip() if isinstance(food_name, str) else ""
        if not key or key in profiles or not isinstance(compound_rows, list) or not compound_rows:
            raise ValueError("source_profile_invalid")
        compound_names = set()
        for compound in compound_rows:
            name = compound.get("name") if isinstance(compound, dict) else None
            if not isinstance(name, str) or not name.strip():
                raise ValueError("source_profile_invalid")
            normalized = name.lower().strip()
            if normalized in compound_names:
                raise ValueError("source_profile_invalid")
            compound_names.add(normalized)
        profiles[key] = compound_names
    if (len(profiles) != SOURCE_PROFILE_COUNTS["indexed_food_name_count"]
            or sum(len(names) for names in profiles.values())
            != SOURCE_PROFILE_COUNTS["indexed_food_compound_links"]
            or len(set.union(*profiles.values()))
            != SOURCE_PROFILE_COUNTS["resolved_named_compound_count"]):
        raise ValueError("source_profile_count_mismatch")
    return profiles


def _verify_profile(profile_path: Path, provenance_path: Path, rows: list[dict]) -> None:
    profiles = load_pinned_profile(profile_path, provenance_path)
    for row in rows:
        profile_compounds = profiles.get(row["food_name"].lower().strip())
        if profile_compounds is None or row["compound_name"].lower().strip() not in profile_compounds:
            raise ValueError("source_profile_pair_missing")


def _verify_source_archive(path: Path, rows: list[dict]) -> None:
    if _sha256_file(path) != SOURCE_ARCHIVE_SHA256:
        raise ValueError("source_archive_pin_mismatch")
    food_ids = {row["food_id"] for row in rows}
    compound_ids = {row["compound_id"] for row in rows}
    content_ids = {row["content_record_id"] for row in rows}
    try:
        with zipfile.ZipFile(path) as archive:
            foods = _read_source_rows(archive, "Food.json", food_ids)
            compounds = _read_source_rows(archive, "Compound.json", compound_ids)
            content_rows = _read_source_rows(archive, "Content.json", content_ids)
    except zipfile.BadZipFile as exc:
        raise ValueError("invalid_source_archive") from exc

    for row in rows:
        food = foods[row["food_id"]]
        compound = compounds[row["compound_id"]]
        content = content_rows[row["content_record_id"]]
        if (food.get("public_id") != row["food_public_id"]
                or food.get("name") != row["food_name"]
                or food.get("export_to_foodb") is not True):
            raise ValueError("source_food_identity_mismatch")
        if (compound.get("public_id") != row["compound_public_id"]
                or compound.get("name") != row["compound_name"]):
            raise ValueError("source_compound_identity_mismatch")
        if (content.get("source_type") != "Compound"
                or type(content.get("food_id")) is not int
                or content.get("food_id") != row["food_id"]
                or type(content.get("source_id")) is not int
                or content.get("source_id") != row["compound_id"]
                or type(content.get("export")) is not int
                or content.get("export") != 1
                or content.get("orig_food_common_name") != row["record_food_name"]
                or content.get("orig_content") != row["record_value"]
                or content.get("orig_unit") != row["record_unit"]
                or row["record_citation_field"] not in {"citation", "orig_citation"}
                or content.get(row["record_citation_field"]) != row["record_citation"]):
            raise ValueError("source_relation_mismatch")
        if not all(row[field].strip() for field in ("record_food_name", "record_value", "record_unit", "record_citation")):
            raise ValueError("source_record_not_qualifying")


def load_cases(
        path: Path,
        expected_sha256: str,
        source_archive: Path,
        profile_path: Path,
        provenance_path: Path,
) -> list[AssignedCase]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("inventory_pin_mismatch")
    inventory = json.loads(raw)
    if (not isinstance(inventory, dict)
            or set(inventory) != {"schema", "source", "cases"}
            or inventory.get("schema") != CASE_INVENTORY_SCHEMA):
        raise ValueError("inventory_schema_mismatch")
    source = inventory["source"]
    expected_source = {
        "release": SOURCE_RELEASE,
        "license": SOURCE_LICENSE,
        "attribution": "FooDB",
        "archive_sha256": SOURCE_ARCHIVE_SHA256,
        "profile_sha256": SOURCE_PROFILE_SHA256,
        "profile_provenance_sha256": SOURCE_PROFILE_PROVENANCE_SHA256,
        "food_json_sha256": SOURCE_MEMBER_SHA256["Food.json"],
        "compound_json_sha256": SOURCE_MEMBER_SHA256["Compound.json"],
        "content_json_sha256": SOURCE_MEMBER_SHA256["Content.json"],
    }
    if not isinstance(source, dict) or source != expected_source:
        raise ValueError("inventory_source_pin_mismatch")
    rows = inventory["cases"]
    if not isinstance(rows, list) or len(rows) != 12:
        raise ValueError("expected_12_distinct_source_cases")
    if any(not isinstance(row, dict) or set(row) != CASE_FIELDS for row in rows):
        raise ValueError("inventory_schema_mismatch")
    for row in rows:
        case_id = _required_text(row, "case_id")
        if ":" in case_id:
            raise ValueError("inventory_schema_mismatch")
        food_id = _required_id(row, "food_id")
        food_public_id = _required_text(row, "food_public_id")
        _required_text(row, "food_name")
        _required_text(row, "ingredient_label")
        compound_id = _required_id(row, "compound_id")
        compound_public_id = _required_text(row, "compound_public_id")
        _required_text(row, "compound_name")
        _required_text(row, "compound_label")
        _required_id(row, "content_record_id")
        _required_text(row, "record_food_name")
        _required_text(row, "record_value")
        _required_text(row, "record_unit")
        citation_field = _required_text(row, "record_citation_field")
        if citation_field not in {"citation", "orig_citation"}:
            raise ValueError("source_record_not_qualifying")
        _required_text(row, "record_citation")
        if (row["context_basis"] != "FROZEN_NEUTRAL"
                or row["recipe_context"] != FROZEN_NEUTRAL_CONTEXT):
            raise ValueError("recipe_context_not_frozen")
        if (row["case_review_status"] != "CLEARED"
                or not _required_text(row, "case_review_reference").strip()
                or not _required_text(row, "reviewed_by").strip()):
            raise ValueError("case_review_incomplete")
        reviewed_at = _required_text(row, "reviewed_at")
        try:
            review_time = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("case_review_incomplete") from None
        if review_time.tzinfo is None:
            raise ValueError("case_review_incomplete")
        if row["profile_identity"] != f"{food_public_id}|{compound_public_id}":
            raise ValueError("inventory_profile_identity_mismatch")
        row["food_id"] = food_id
        row["compound_id"] = compound_id
    if (len({row["case_id"] for row in rows}) != 12
            or len({row["food_id"] for row in rows}) != 12
            or len({row["content_record_id"] for row in rows}) != 12):
        raise ValueError("expected_12_distinct_source_cases")
    _verify_source_archive(source_archive, rows)
    _verify_profile(profile_path, provenance_path, rows)
    return [
        AssignedCase(
            row["case_id"], "", row["ingredient_label"], row["compound_label"],
            (f"FooDB 1.0 ({SOURCE_LICENSE}; foodb.ca); Food {row['food_public_id']}; "
             f"Compound {row['compound_public_id']}; Content record {row['content_record_id']}"),
            (f"{row['record_food_name']}: {row['compound_name']} = "
             f"{row['record_value']} {row['record_unit']} "
             f"(citation: {row['record_citation']}; Content #{row['content_record_id']})."),
            row["recipe_context"],
        )
        for row in rows
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("serve", "score", "issue", "import", "withdraw"))
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--profile-provenance", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--schedule-sha256", required=True)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--participant")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--return-file", type=Path)
    parser.add_argument("--enrollment-config", type=Path)
    args = parser.parse_args()
    if args.action == "issue":
        parser.error("offline_participant_issuance_disabled_without_consent_and_withdrawal_flow")
    try:
        cases = load_cases(
            args.inventory, args.inventory_sha256, args.source_archive,
            args.profile, args.profile_provenance,
        )
        if not args.ledger:
            raise ValueError("ledger_path_required")
        if args.ledger.resolve() == args.inventory.resolve():
            raise ValueError("ledger_must_not_overwrite_the_inventory")
        if not args.ledger.parent.is_dir():
            raise ValueError("ledger_requires_an_existing_private_directory")
        store = assigned_store(cases, args.seed, args.schedule_sha256, str(args.ledger))
        if args.action == "score":
            result = score_saved(cases, args.seed, args.schedule_sha256, str(args.ledger))
            print(json.dumps(asdict(result), sort_keys=True))
            return
        if args.action == "withdraw":
            if not args.enrollment_config:
                raise ValueError("withdraw_requires_enrollment_config")
            config = json.loads(args.enrollment_config.read_text(encoding="utf-8"))
            if (config["inventory_sha256"] != args.inventory_sha256
                    or config["schedule_sha256"] != args.schedule_sha256):
                raise ValueError("enrollment_pin_mismatch")
            deadline = datetime.fromisoformat(config["withdrawal_deadline"])
            if deadline.tzinfo is None or datetime.now(timezone.utc) > deadline:
                raise ValueError("withdrawal_deadline_passed_or_invalid")
            participant = store.withdraw(getpass("Withdrawal code: ").strip())
            print(json.dumps({"withdrawn": True, "participant_slot": participant}))
            return
        if args.action == "import":
            if not args.return_file or args.return_file.resolve() == args.ledger.resolve():
                raise ValueError("separate_return_file_required")
            print(json.dumps({"imported": import_return(store, args.return_file, args.ledger)}))
            return
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"H4 refused: {exc}\n")
    server = serve(store, sequential_only=True)
    print(f"http://127.0.0.1:{server.server_port}/", flush=True)
    try:
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
