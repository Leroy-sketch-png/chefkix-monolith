"""Count exact FooDB source records that could be reviewed for H4 cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from . import operator_cli


def _iter_member_rows(archive: zipfile.ZipFile, member: str):
    member_path = operator_cli.SOURCE_MEMBER_PREFIX + member
    if archive.namelist().count(member_path) != 1:
        raise ValueError("source_member_missing_or_duplicated")
    digest = hashlib.sha256()
    with archive.open(member_path) as stream:
        for line in stream:
            digest.update(line)
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("source_record_invalid")
                yield row
    if digest.hexdigest() != operator_cli.SOURCE_MEMBER_SHA256[member]:
        raise ValueError("source_member_pin_mismatch")


def _index_by_id(rows: list[dict]) -> dict[int, dict]:
    indexed = {}
    for row in rows:
        record_id = row.get("id")
        if type(record_id) is not int or record_id <= 0 or record_id in indexed:
            raise ValueError("source_identity_id_invalid_or_duplicated")
        indexed[record_id] = row
    return indexed


def _name_index(rows: dict[int, dict]) -> dict[str, set[int]]:
    names = defaultdict(set)
    for record_id, row in rows.items():
        name = row.get("name")
        if isinstance(name, str) and name.strip():
            names[name.lower().strip()].add(record_id)
    return names


def audit_case_candidate_availability(
        archive_path: Path,
        profile_path: Path,
        provenance_path: Path,
) -> dict[str, int | bool | str]:
    if operator_cli._sha256_file(archive_path) != operator_cli.SOURCE_ARCHIVE_SHA256:
        raise ValueError("source_archive_pin_mismatch")
    profiles = operator_cli.load_pinned_profile(profile_path, provenance_path)
    try:
        with zipfile.ZipFile(archive_path) as archive:
            foods = _index_by_id(list(_iter_member_rows(archive, "Food.json")))
            compounds = _index_by_id(list(_iter_member_rows(archive, "Compound.json")))
            food_names = _name_index(foods)
            compound_names = _name_index(compounds)
            eligible_food_ids = set()
            eligible_pairs = set()
            eligible_record_ids = set()
            for content in _iter_member_rows(archive, "Content.json"):
                food_id = content.get("food_id")
                compound_id = content.get("source_id")
                record_id = content.get("id")
                if (content.get("source_type") != "Compound"
                        or type(content.get("export")) is not int
                        or content.get("export") != 1
                        or type(food_id) is not int
                        or type(compound_id) is not int
                        or type(record_id) is not int):
                    continue
                food = foods.get(food_id)
                compound = compounds.get(compound_id)
                if (food is None or compound is None
                        or food.get("export_to_foodb") is not True
                        or not isinstance(food.get("public_id"), str)
                        or not food["public_id"].strip()
                        or not isinstance(compound.get("public_id"), str)
                        or not compound["public_id"].strip()):
                    continue
                food_name = food.get("name")
                compound_name = compound.get("name")
                if not isinstance(food_name, str) or not isinstance(compound_name, str):
                    continue
                food_key = food_name.lower().strip()
                compound_key = compound_name.lower().strip()
                if (len(food_names[food_key]) != 1 or len(compound_names[compound_key]) != 1
                        or compound_key not in profiles.get(food_key, set())):
                    continue
                citation_field = next(
                    (field for field in ("citation", "orig_citation")
                     if isinstance(content.get(field), str) and content[field].strip()),
                    None,
                )
                if not all(
                    isinstance(content.get(field), str) and content[field].strip()
                    for field in ("orig_food_common_name", "orig_content", "orig_unit")
                ) or citation_field is None:
                    continue
                eligible_food_ids.add(food_id)
                eligible_pairs.add((food_id, compound_id))
                eligible_record_ids.add(record_id)
    except zipfile.BadZipFile as exc:
        raise ValueError("invalid_source_archive") from exc

    profile_links = sum(len(compounds_for_food) for compounds_for_food in profiles.values())
    return {
        "archive_sha256": operator_cli.SOURCE_ARCHIVE_SHA256,
        "profile_sha256": operator_cli.SOURCE_PROFILE_SHA256,
        "profile_food_count": len(profiles),
        "profile_link_count": profile_links,
        "distinct_food_profiles_with_exact_exported_records": len(eligible_food_ids),
        "distinct_food_compound_pairs_with_exact_exported_records": len(eligible_pairs),
        "distinct_exported_content_records": len(eligible_record_ids),
        "at_least_12_distinct_food_candidates": len(eligible_food_ids) >= 12,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = audit_case_candidate_availability(args.archive, args.profile, args.provenance)
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"H4 source audit refused: {exc}\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()