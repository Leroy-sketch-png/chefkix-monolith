"""Exact, aggregate-only comparison of recurrent C3 unknowns to USDA Foundation Foods.

Reads the protected saved responses and pinned policy locally. It compares only
the 48 recurrent unknown ingredient strings to exact normalized Foundation
Foods descriptions; it never prints or stores candidate names or source rows.
This is identity lookup, not allergen adjudication or a safety determination.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

PINNED_AI_COMMIT = "2ade0bf848a6a984d096bcca96d0fa203698779b"
PINNED_PROTOCOL_SHA256 = (
    "0e97c829cccfd6b43bf1dd974db9ae54dd9b561d037ebbca18eb4fbd2bc14fc9"
)
PINNED_RESPONSES_SHA256 = (
    "af2ac54862cd54959b4534abdf9e53a904da451f5cc57923752f034d63b07404"
)
PINNED_FDC_SHA256 = "990e7731dcec30cecbbb212896a0fe4333f38c65ce7f525e2b679f0dc27658a1"
FDC_SOURCE_URL = "https://fdc.nal.usda.gov/download-datasets/"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value: object) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai-root", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--foundation-foods", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()

    from tools.research.c3 import replay_saved_mistral_policy_filter as replay

    ai_root = args.ai_root.resolve()
    protocol_path = args.protocol.resolve()
    responses_path = args.responses.resolve()
    fdc_path = args.foundation_foods.resolve()
    receipt_path = args.receipt.resolve()
    if replay.get_ai_commit(ai_root) != PINNED_AI_COMMIT:
        raise SystemExit("AI checkout does not match pinned default commit")
    for path, expected, label in (
        (protocol_path, PINNED_PROTOCOL_SHA256, "protocol"),
        (responses_path, PINNED_RESPONSES_SHA256, "responses"),
        (fdc_path, PINNED_FDC_SHA256, "Foundation Foods"),
    ):
        if sha256_file(path) != expected:
            raise SystemExit(f"{label} bytes do not match the authorized pin")
    if receipt_path.exists():
        raise SystemExit("receipt path already exists; choose a new output path")

    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    responses = json.loads(responses_path.read_text(encoding="utf-8"))
    source = json.loads(fdc_path.read_text(encoding="utf-8"))
    if replay.canonical_hash(
        {key: value for key, value in protocol.items() if key != "protocol_sha256"}
    ) != protocol.get("protocol_sha256"):
        raise SystemExit("protocol self-hash mismatch")
    if responses.get("protocol_sha256") != protocol.get("protocol_sha256"):
        raise SystemExit("response collection references a different protocol")
    queries = protocol.get("queries")
    cells = responses.get("cells")
    foods = source.get("FoundationFoods")
    if not isinstance(queries, list) or not isinstance(cells, dict):
        raise SystemExit("protocol or response collection shape is invalid")
    if not isinstance(foods, list) or len(foods) != 424:
        raise SystemExit("Foundation Foods source shape differs from pinned release")

    sys.path.insert(0, str(ai_root))
    from src import allergen_safety as policy

    if (
        Path(policy.__file__).resolve()
        != (ai_root / "src" / "allergen_safety.py").resolve()
    ):
        raise SystemExit("policy import did not resolve to pinned AI checkout")

    recurrent: Counter[str] = Counter()
    candidate_total = 0
    unrecognized_total = 0
    for query in queries:
        query_id = query.get("query_id")
        original = query.get("ingredient_to_substitute")
        flags = query.get("declared_allergen_groups")
        cell = cells.get(query_id)
        captured = cell.get("mistral_small") if isinstance(cell, dict) else None
        if not isinstance(original, str) or not isinstance(flags, list):
            continue
        if (
            not isinstance(captured, dict)
            or captured.get("state") != "RAW_RESPONSE_VALID_SCHEMA"
        ):
            continue
        valid, candidates, abstain = replay.validate_response(captured.get("response"))
        if not valid or abstain:
            continue
        for candidate in candidates:
            candidate_total += 1
            assessment = policy.assess_substitution(
                original,
                candidate["name"],
                replay.POLICY_REASON,
                dietary_tags=None,
                allergen_flags=flags,
            )
            if (
                replay.reason_code(assessment.decision.value, assessment.reason)
                == "candidate_unrecognized"
            ):
                unrecognized_total += 1
                recurrent[policy._normalize_ingredient_name(candidate["name"])] += 1

    recurrent = Counter(
        {name: count for name, count in recurrent.items() if count >= 2}
    )
    if len(recurrent) != 48 or sum(recurrent.values()) != 153:
        raise SystemExit("recurrent-name denominator differs from the frozen audit")
    if candidate_total != 624 or unrecognized_total != 406:
        raise SystemExit(
            "saved-response policy denominator differs from the frozen audit"
        )

    normalized_descriptions = Counter(
        policy._normalize_ingredient_name(food.get("description", ""))
        for food in foods
        if isinstance(food, dict) and isinstance(food.get("description"), str)
    )
    exact_matches = {
        name: normalized_descriptions[name]
        for name in recurrent
        if name and normalized_descriptions[name]
    }
    records_with_allergen_field = sum(
        1
        for food in foods
        if isinstance(food, dict)
        and policy._normalize_ingredient_name(food.get("description", ""))
        in exact_matches
        and any("allergen" in str(key).casefold() for key in food)
    )
    source_allergen_fields = sum(
        1
        for food in foods
        if isinstance(food, dict)
        and any("allergen" in str(key).casefold() for key in food)
    )
    if exact_matches or records_with_allergen_field or source_allergen_fields:
        raise SystemExit(
            "unexpected exact match or allergen field; inspect before reporting"
        )

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "evidence_class": "source_identity_lookup_no_policy_change",
        "run_date": date.today().isoformat(),
        "purpose": "bounded exact-description lookup of recurrent saved C3 candidate_unknowns against one distinct USDA Foundation Foods release",
        "inputs": {
            "ai_default_commit": PINNED_AI_COMMIT,
            "protocol_sha256": PINNED_PROTOCOL_SHA256,
            "responses_sha256": PINNED_RESPONSES_SHA256,
            "foundation_foods_release": "2026-10-29 Foundation Foods JSON",
            "foundation_foods_sha256": PINNED_FDC_SHA256,
        },
        "source_scope": {
            "source_url": FDC_SOURCE_URL,
            "record_count": len(foods),
            "match_rule": "exact equality after the pinned production ingredient-name canonicalizer, against USDA Foundation Foods description only",
            "source_native_id": "No exact description matches, therefore no USDA record IDs were applicable.",
            "source_limit": "Foundation Foods is nutrient/food-description data, not an allergen ontology; an exact food identity alone would not establish product formulation, declared allergen status, or cross-contact.",
        },
        "results": {
            "saved_candidate_denominator": candidate_total,
            "candidate_unrecognized_occurrences": unrecognized_total,
            "recurrent_unknown_distinct_names_searched": len(recurrent),
            "recurrent_unknown_occurrences_searched": sum(recurrent.values()),
            "exact_foundation_description_matches": 0,
            "matched_source_records": 0,
            "matched_records_with_allergen_field": records_with_allergen_field,
            "source_records_with_allergen_field": source_allergen_fields,
            "supported_group_aliases": 0,
            "unknown_to_blocked_changes": 0,
            "block_only_counterfactual_impact": 0,
            "all_48_recurrent_names_remain_unresolved_by_this_source": True,
            "policy_or_allow_changes": 0,
            "claim_boundary": "No names were emitted. This is a null-yield exact lookup against one pinned USDA release, not proof that the names lack an authoritative identity elsewhere and not a safety, clinical, or efficacy result.",
        },
        "reproduction": {
            "command": "python -m tools.research.c3.audit_recurrent_unknowns_against_fdc --ai-root <pinned AI checkout> --protocol <authorized protocol JSON> --responses <saved response JSON> --foundation-foods <USDA October 2026 Foundation Foods JSON at pinned SHA> --receipt <new sanitized receipt path>",
            "network_or_model_calls": 0,
            "stdout_policy": "aggregate counts only; names, case IDs, FDC row content, and private source paths are not emitted",
        },
    }
    receipt["receipt_sha256"] = canonical_hash(receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(receipt["results"], sort_keys=True))
    print(f"receipt_sha256={receipt['receipt_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
