"""Audit exact FDA-source alias matches in the saved C3 candidate unknowns.

The script reads protected response text locally and emits aggregate counts and
opaque source-row locators only. It never prints candidate names or raw rows.
Alias recognition is evaluated as a conservative counterfactual: newly
recognized aliases may become BLOCKED, but would-be ALLOW decisions stay
UNKNOWN/withheld. This is not a safety or clinical determination.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PINNED_AI_COMMIT = "2ade0bf848a6a984d096bcca96d0fa203698779b"
PINNED_PROTOCOL_SHA256 = (
    "0e97c829cccfd6b43bf1dd974db9ae54dd9b561d037ebbca18eb4fbd2bc14fc9"
)
PINNED_RESPONSES_SHA256 = (
    "af2ac54862cd54959b4534abdf9e53a904da451f5cc57923752f034d63b07404"
)
FDA_SEAFOOD_LIST_SHA256 = (
    "d86de2f65f95c5329b641cf4be608aead2658a705245e518c7946d884204f700"
)
FDA_GUIDANCE_SHA256 = "318ea92e04f05258619558a3a32b71ec1f9e22099a0e2868650bc7be2bd4acd2"
FDA_GUIDANCE_URL = "https://www.fda.gov/media/117410/download?attachment"
FDA_SEAFOOD_LIST_URL = (
    "https://hfpappexternal.fda.gov/scripts/Fdcc/index.cfm?set=SeafoodList"
)


@dataclass(frozen=True)
class AliasSource:
    group: str
    locator: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def add_alias(
    aliases: dict[str, list[AliasSource]],
    normalize: Any,
    name: str,
    group: str,
    locator: str,
) -> None:
    normalized = normalize(name)
    if normalized:
        source = AliasSource(group, locator)
        if source not in aliases[normalized]:
            aliases[normalized].append(source)


def add_fda_guidance_aliases(
    aliases: dict[str, list[AliasSource]], normalize: Any
) -> None:
    # FDA Q&A Edition 5, Table 1 (C.7): common/usual names and paired synonyms.
    tree_nut_names = [
        ("almond", "almond"),
        ("black walnut", "black walnut"),
        ("brazil nut", "brazil nut"),
        ("california walnut", "california walnut"),
        ("cashew", "cashew"),
        ("filbert", "filbert/hazelnut"),
        ("hazelnut", "filbert/hazelnut"),
        ("heartnut", "heartnut/japanese walnut"),
        ("japanese walnut", "heartnut/japanese walnut"),
        ("macadamia nut", "macadamia nut/bush nut"),
        ("bush nut", "macadamia nut/bush nut"),
        ("pecan", "pecan"),
        ("pine nut", "pine nut/pinon nut"),
        ("pinon nut", "pine nut/pinon nut"),
        ("pistachio", "pistachio"),
        ("walnut", "walnut"),
    ]
    for name, row in tree_nut_names:
        add_alias(aliases, normalize, name, "tree_nuts", f"FDA-QA5-C7-Table1:{row}")

    # FDA Q&A Edition 5, C.9: FDA defines wheat as Triticum and names these foods.
    for name in ("einkorn", "emmer", "khorasan"):
        add_alias(
            aliases, normalize, name, "wheat_gluten", "FDA-QA5-C9-Triticum-examples"
        )

    # FDA Q&A Edition 5, Figure 4: these exact ingredient names appear in the
    # example label whose accompanying Contains statement names Egg.
    for name in ("albumen", "ovalbumin"):
        add_alias(
            aliases, normalize, name, "eggs", "FDA-QA5-Figure4-Contains-Egg-example"
        )

    # FDA Q&A Edition 5, B.10 and Section 201(qq) discussion: named examples of
    # the fish categories. Only these exact source-stated names are used; the
    # seafood list's broader V (vertebrate) class is deliberately not treated
    # as synonymous with fish.
    for name in (
        "hagfish",
        "lampreys",
        "trout",
        "flounder",
        "bass",
        "salmon",
        "tilapia",
        "cod",
        "mackerel",
        "tuna",
        "grouper",
        "shark",
        "rays",
        "skates",
    ):
        add_alias(
            aliases, normalize, name, "fish", "FDA-QA5-B10-fish-category-examples"
        )


def add_fda_seafood_list_aliases(
    aliases: dict[str, list[AliasSource]], normalize: Any, csv_path: Path
) -> int:
    raw = csv_path.read_bytes()
    text = raw.decode("cp1252")
    lines = text.splitlines(keepends=True)
    if not lines or not lines[0].startswith("Downloaded from FDA The Seafood List;"):
        raise SystemExit(
            "FDA Seafood List export header is not the pinned expected form"
        )
    if "Last updated 8/12/2026" not in lines[0]:
        raise SystemExit(
            "FDA Seafood List source update date differs from the pinned export"
        )
    reader = csv.DictReader(io.StringIO("".join(lines[2:])))
    rows = list(reader)
    if len(rows) != 2129:
        raise SystemExit("FDA Seafood List row count differs from pinned export")
    expected_fields = {
        "Type",
        "Scientific Name",
        "Acceptable Market Name(s)",
        "Common Name",
        "Regulation",
        "Hazards",
        "Flickr Link",
        "Requirements",
    }
    if set(reader.fieldnames or []) != expected_fields:
        raise SystemExit("FDA Seafood List schema differs from pinned export")

    crustacean_rows = 0
    for row_number, row in enumerate(rows, start=1):
        if row.get("Type", "").strip() != "I(C)":
            continue
        crustacean_rows += 1
        # FDA marks prohibited vernacular names with a dagger. Do not accept
        # those, and do not infer shellfish from the general I class.
        for field_name in ("Acceptable Market Name(s)", "Common Name"):
            value = row.get(field_name, "").strip()
            if not value or "†" in value or "‡" in value:
                continue
            parts = [value]
            parts.extend(re.split(r"\s+or\s+", value, flags=re.IGNORECASE))
            for part in parts:
                cleaned = part.strip().strip("*♦ ")
                add_alias(
                    aliases,
                    normalize,
                    cleaned,
                    "shellfish",
                    f"FDA-SeafoodList-row-{row_number:04d}-{field_name.replace(' ', '-')}",
                )
    if crustacean_rows == 0:
        raise SystemExit("pinned Seafood List contains no I(C) records")
    return crustacean_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai-root", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--seafood-list", type=Path, required=True)
    parser.add_argument("--fda-guidance", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()

    from tools.research.c3 import replay_saved_mistral_policy_filter as replay

    ai_root = args.ai_root.resolve()
    protocol_path = args.protocol.resolve()
    responses_path = args.responses.resolve()
    seafood_path = args.seafood_list.resolve()
    guidance_path = args.fda_guidance.resolve()
    receipt_path = args.receipt.resolve()

    if replay.get_ai_commit(ai_root) != PINNED_AI_COMMIT:
        raise SystemExit("AI checkout does not match pinned default commit")
    for path, expected, label in (
        (protocol_path, PINNED_PROTOCOL_SHA256, "protocol"),
        (responses_path, PINNED_RESPONSES_SHA256, "responses"),
        (seafood_path, FDA_SEAFOOD_LIST_SHA256, "FDA Seafood List"),
        (guidance_path, FDA_GUIDANCE_SHA256, "FDA allergen guidance"),
    ):
        if replay.sha256_file(path) != expected:
            raise SystemExit(f"{label} bytes do not match the authorized pin")
    if receipt_path.exists():
        raise SystemExit("receipt path already exists; choose a new output path")

    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    responses = json.loads(responses_path.read_text(encoding="utf-8"))
    if replay.canonical_hash(
        {key: value for key, value in protocol.items() if key != "protocol_sha256"}
    ) != protocol.get("protocol_sha256"):
        raise SystemExit("protocol self-hash mismatch")
    if responses.get("protocol_sha256") != protocol.get("protocol_sha256"):
        raise SystemExit("response collection references a different protocol")
    if protocol.get("protocol_id") != "chefkix-allergen-substitution-v2":
        raise SystemExit("unexpected protocol identity")

    queries = protocol.get("queries")
    cells = responses.get("cells")
    if not isinstance(queries, list) or not isinstance(cells, dict):
        raise SystemExit("protocol or response collection shape is invalid")
    query_ids = [query.get("query_id") for query in queries if isinstance(query, dict)]
    if len(query_ids) != len(queries) or len(set(query_ids)) != len(query_ids):
        raise SystemExit("protocol query identities are incomplete or duplicated")

    sys.path.insert(0, str(ai_root))
    from src import allergen_safety as policy

    module_path = Path(policy.__file__).resolve()
    if module_path != (ai_root / "src" / "allergen_safety.py").resolve():
        raise SystemExit("policy import did not resolve to pinned AI checkout")

    alias_sources: dict[str, list[AliasSource]] = defaultdict(list)
    add_fda_guidance_aliases(alias_sources, policy._normalize_ingredient_name)
    crustacean_source_rows = add_fda_seafood_list_aliases(
        alias_sources, policy._normalize_ingredient_name, seafood_path
    )

    baseline_counts: Counter[str] = Counter()
    candidate_unrecognized_occurrences: Counter[str] = Counter()
    all_unrecognized_name_occurrences: Counter[str] = Counter()
    alias_occurrences: Counter[str] = Counter()
    alias_cases: dict[str, set[str]] = defaultdict(set)
    alias_exact_source_refs: dict[str, set[str]] = defaultdict(set)
    case_filter_mismatches = 0
    raw_valid_cells = 0
    raw_error_cells = 0
    invalid_schema_cells = 0
    unusable_constraint_cases = 0
    missing_cells = 0
    cross_contact_cases = 0
    total_candidates = 0
    baseline_blocked_keys: set[tuple[str, int]] = set()
    baseline_allowed_keys: set[tuple[str, int]] = set()
    candidate_records: list[tuple[str, int, str, str, str, list[str]]] = []

    for query in queries:
        query_id = query["query_id"]
        original = query.get("ingredient_to_substitute")
        flags = query.get("declared_allergen_groups")
        if (
            not isinstance(original, str)
            or not original.strip()
            or not isinstance(flags, list)
            or not flags
        ):
            unusable_constraint_cases += 1
            continue
        if query.get("cross_contact_policy") != "not_declared":
            cross_contact_cases += 1
        cell = cells.get(query_id)
        if not isinstance(cell, dict) or not isinstance(
            cell.get("mistral_small"), dict
        ):
            missing_cells += 1
            continue
        captured = cell["mistral_small"]
        if captured.get("state") != "RAW_RESPONSE_VALID_SCHEMA":
            raw_error_cells += 1
            continue
        valid, candidates, abstain = replay.validate_response(captured.get("response"))
        if not valid:
            invalid_schema_cells += 1
            continue
        raw_valid_cells += 1
        if abstain:
            continue

        filtered = policy.filter_substitutions(
            original,
            candidates,
            replay.POLICY_REASON,
            dietary_tags=None,
            allergen_flags=flags,
        )
        retained_names = {
            str(item.get("name", "")).casefold().strip() for item in filtered
        }
        expected_names: set[str] = set()
        for index, candidate in enumerate(candidates):
            name = candidate["name"]
            normalized = policy._normalize_ingredient_name(name)
            assessment = policy.assess_substitution(
                original,
                name,
                replay.POLICY_REASON,
                dietary_tags=None,
                allergen_flags=flags,
            )
            decision = assessment.decision.value
            baseline_counts[decision] += 1
            if assessment.allowed:
                expected_names.add(name.casefold().strip())
                baseline_allowed_keys.add((query_id, index))
            if decision == policy.PolicyDecision.BLOCKED.value:
                baseline_blocked_keys.add((query_id, index))
            if (
                replay.reason_code(decision, assessment.reason)
                == "candidate_unrecognized"
            ):
                candidate_unrecognized_occurrences[normalized] += 1
                all_unrecognized_name_occurrences[normalized] += 1
                sources = alias_sources.get(normalized, [])
                if sources:
                    alias_occurrences[normalized] += 1
                    alias_cases[normalized].add(query_id)
                    alias_exact_source_refs[normalized].update(
                        source.locator for source in sources
                    )
            candidate_records.append((query_id, index, original, name, decision, flags))
        total_candidates += len(candidates)
        if expected_names != retained_names:
            case_filter_mismatches += 1

    unrecognized_occurrence_total = sum(candidate_unrecognized_occurrences.values())
    if (
        len(queries) != 208
        or total_candidates != 624
        or unrecognized_occurrence_total != 406
    ):
        raise SystemExit("frozen denominator guard failed; expected 208 / 624 / 406")
    if (
        raw_valid_cells != 208
        or raw_error_cells
        or invalid_schema_cells
        or missing_cells
    ):
        raise SystemExit("saved capture coverage differs from the prior pinned replay")
    if baseline_counts != Counter({"allow_bounded": 92, "blocked": 90, "unknown": 442}):
        raise SystemExit(
            "baseline policy decisions differ from the prior pinned replay"
        )
    if case_filter_mismatches:
        raise SystemExit(
            "actual filter output differs from policy assessment on a case"
        )

    # Counterfactual alias recognition only: inject exact source-supported
    # identities into the pinned policy's lookup map in memory, then restore it.
    # Would-be ALLOW changes are deliberately suppressed to UNKNOWN/withheld.
    saved_index = {
        key: set(value) for key, value in policy._INGREDIENT_TO_GROUPS.items()
    }
    matched_aliases = set(alias_occurrences)
    for alias in matched_aliases:
        groups = {source.group for source in alias_sources[alias]}
        if len(groups) == 1:
            policy._INGREDIENT_TO_GROUPS.setdefault(alias, set()).update(groups)

    shifts_by_alias: dict[str, Counter[str]] = defaultdict(Counter)
    shifts_by_group: Counter[str] = Counter()
    conservative_decisions: Counter[str] = Counter()
    would_allow_total = 0
    block_only_suppressed = 0
    new_blocked_keys: set[tuple[str, int]] = set()
    for query_id, index, original, name, baseline, flags in candidate_records:
        normalized = policy._normalize_ingredient_name(name)
        sources = alias_sources.get(normalized, []) if baseline == "unknown" else []
        groups = {source.group for source in sources}
        after_decision = baseline
        if len(groups) == 1:
            after = policy.assess_substitution(
                original,
                name,
                replay.POLICY_REASON,
                dietary_tags=None,
                allergen_flags=flags,
            ).decision.value
            evidence = sorted(sources, key=lambda item: item.locator)[0]
            if after == policy.PolicyDecision.BLOCKED.value:
                after_decision = "blocked"
                shifts_by_alias[normalized]["unknown_to_blocked"] += 1
                shifts_by_group[f"{evidence.group}:unknown_to_blocked"] += 1
            elif after == policy.PolicyDecision.ALLOW_BOUNDED.value:
                would_allow_total += 1
                block_only_suppressed += 1
                shifts_by_alias[normalized]["would_allow_suppressed_to_unknown"] += 1
                shifts_by_group[
                    f"{evidence.group}:would_allow_suppressed_to_unknown"
                ] += 1
            else:
                shifts_by_alias[normalized]["remains_unknown"] += 1
                shifts_by_group[f"{evidence.group}:remains_unknown"] += 1
        if after_decision == "blocked":
            new_blocked_keys.add((query_id, index))
        conservative_decisions[after_decision] += 1

    policy._INGREDIENT_TO_GROUPS.clear()
    policy._INGREDIENT_TO_GROUPS.update(saved_index)

    distinct_unknown_names = len(all_unrecognized_name_occurrences)
    matched_unknown_names = len(alias_occurrences)
    matched_unknown_occurrences = sum(alias_occurrences.values())
    unmatched_unknown_occurrences = (
        unrecognized_occurrence_total - matched_unknown_occurrences
    )
    frequency_histogram = Counter(all_unrecognized_name_occurrences.values())
    alias_inventory_by_group: Counter[str] = Counter(
        group
        for sources in alias_sources.values()
        for group in {source.group for source in sources}
    )
    prior_blocks_preserved = baseline_blocked_keys <= new_blocked_keys
    if len(baseline_blocked_keys) != 90 or not prior_blocks_preserved:
        raise SystemExit("not all 90 baseline blocks were preserved")
    if conservative_decisions["allow_bounded"] != baseline_counts["allow_bounded"]:
        raise SystemExit("block-only policy created or removed an allowance")
    expected_blocked = baseline_counts["blocked"] + sum(
        value
        for key, value in shifts_by_group.items()
        if key.endswith(":unknown_to_blocked")
    )
    if (
        conservative_decisions["blocked"] != expected_blocked
        or len(new_blocked_keys) != expected_blocked
    ):
        raise SystemExit("counterfactual block count did not reconcile")
    if (
        len(new_blocked_keys)
        + conservative_decisions["allow_bounded"]
        + conservative_decisions["unknown"]
        != 624
    ):
        raise SystemExit("conservative counterfactual does not reconcile to 624")

    ordered_aliases = sorted(
        matched_aliases,
        key=lambda value: (sorted(s.locator for s in alias_sources[value]), value),
    )
    per_alias = []
    for number, alias in enumerate(ordered_aliases, start=1):
        sources = sorted(
            alias_sources[alias], key=lambda item: (item.group, item.locator)
        )
        groups = sorted({source.group for source in sources})
        per_alias.append(
            {
                "opaque_alias_id": f"A{number:03d}",
                "source_groups": groups,
                "source_locators": sorted(alias_exact_source_refs[alias]),
                "candidate_occurrences": alias_occurrences[alias],
                "candidate_cases": len(alias_cases[alias]),
                "decision_changes": dict(sorted(shifts_by_alias[alias].items())),
            }
        )

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "evidence_class": "source_bound_unadjudicated_alias_recovery_diagnostic",
        "purpose": "exact whole-name crosswalk of the 406 current-filter candidate_unrecognized occurrences against pinned affirmative FDA source terms; block-only counterfactual",
        "inputs": {
            "audit_script_sha256": sha256_file(Path(__file__).resolve()),
            "protocol_sha256": PINNED_PROTOCOL_SHA256,
            "responses_sha256": PINNED_RESPONSES_SHA256,
            "ai_default_commit": PINNED_AI_COMMIT,
            "allergen_safety_py_sha256": sha256_file(module_path),
            "fda_seafood_list_sha256": FDA_SEAFOOD_LIST_SHA256,
            "fda_guidance_sha256": FDA_GUIDANCE_SHA256,
            "seafood_list_source_update": "2026-08-12",
            "seafood_list_download_date": "2026-12-11",
        },
        "source_scope": {
            "fda_guidance_url": FDA_GUIDANCE_URL,
            "fda_guidance_anchors": ["B.10", "C.5-C.11", "Figure 4"],
            "seafood_list_url": FDA_SEAFOOD_LIST_URL,
            "seafood_list_record_interpretation": "Only Type I(C) crustacean rows are used for the shellfish group; Type I molluscan records and Type V vertebrates are not promoted to crustacean aliases.",
            "matching_rule": "case/whitespace/HTML normalization followed by exact full-name equality; no substring, fuzzy, recipe, brand, composite, or trace matching",
            "source_limit": "FDA label-source guidance is used only to support bounded group identity aliases; it is not a clinical safety rule or complete ingredient ontology.",
        },
        "results": {
            "protocol_cases": len(queries),
            "candidate_denominator": total_candidates,
            "baseline_decision_counts": dict(sorted(baseline_counts.items())),
            "candidate_unrecognized_occurrences": unrecognized_occurrence_total,
            "distinct_normalized_unrecognized_names": distinct_unknown_names,
            "unrecognized_name_frequency": {
                "singleton_names": sum(
                    1
                    for count in all_unrecognized_name_occurrences.values()
                    if count == 1
                ),
                "names_repeated_at_least_twice": sum(
                    1
                    for count in all_unrecognized_name_occurrences.values()
                    if count >= 2
                ),
                "maximum_occurrences_for_one_name": max(
                    all_unrecognized_name_occurrences.values(), default=0
                ),
                "distinct_name_occurrence_histogram": dict(
                    sorted(
                        (str(count), names)
                        for count, names in frequency_histogram.items()
                    )
                ),
            },
            "exact_alias_audit_coverage": {
                "candidate_distinct_names_compared": distinct_unknown_names,
                "fixed_source_supported_alias_terms_compared": len(alias_sources),
                "exact_full_name_match_names": matched_unknown_names,
                "source_alias_terms_by_group": dict(
                    sorted(alias_inventory_by_group.items())
                ),
                "scope_note": "All distinct candidate names were compared against this fixed FDA-derived exact-term inventory. This is complete for that inventory, not an exhaustive synonym ontology.",
            },
            "exact_source_alias_match": {
                "distinct_names": matched_unknown_names,
                "occurrences": matched_unknown_occurrences,
                "unmatched_occurrences_remaining_unknown": unmatched_unknown_occurrences,
                "source_aliases_by_opaque_id": per_alias,
                "source_group_occurrence_shifts": dict(sorted(shifts_by_group.items())),
                "would_allow_without_block_only_guard": would_allow_total,
                "would_allow_suppressed_to_unknown_withheld": block_only_suppressed,
                "unknown_to_blocked": sum(
                    v
                    for k, v in shifts_by_group.items()
                    if k.endswith(":unknown_to_blocked")
                ),
                "recognized_but_remains_unknown": sum(
                    v
                    for k, v in shifts_by_group.items()
                    if k.endswith(":remains_unknown")
                ),
                "block_only_candidate_decisions": dict(
                    sorted(conservative_decisions.items())
                ),
                "all_90_baseline_blocks_preserved": prior_blocks_preserved,
                "new_allowances_over_624": conservative_decisions["allow_bounded"]
                - baseline_counts["allow_bounded"],
                "block_count_reconciliation": len(new_blocked_keys),
            },
            "source_record_coverage": {
                "seafood_list_rows": 2129,
                "crustacean_type_i_c_rows": crustacean_source_rows,
                "seafood_vernacular_names_used": False,
                "cross_contact_cases_still_uncovered": cross_contact_cases,
            },
            "unadjudicated_cases": 208,
            "claim_boundary": "This is an exact source-term alias audit of deterministic policy inputs only. No independently adjudicated violations, product formulations, cross-contact status, clinical risk, usefulness, or safety outcomes are established.",
        },
        "reproduction": {
            "command": "python -m tools.research.c3.audit_saved_mistral_unrecognized_aliases --ai-root <pinned AI checkout> --protocol <authorized protocol JSON> --responses <authorized saved responses JSON> --seafood-list <FDA export CSV at pinned SHA> --fda-guidance <FDA PDF at pinned SHA> --receipt <new sanitized receipt path>",
            "network_or_model_calls": 0,
            "stdout_policy": "aggregate counts only; candidate names, case IDs, and response text are not emitted",
        },
    }
    receipt["receipt_sha256"] = canonical_hash(receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(receipt["results"], sort_keys=True))
    print(f"sanitized_receipt_sha256={receipt['receipt_sha256']}")
    print(f"sanitized_receipt_path={receipt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
