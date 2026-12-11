"""Replay saved C3 Mistral candidates through the pinned AI policy filter.

This is a filter-only, source-bound diagnostic. It does not call a model, score
the model's safety assertions, or claim independently adjudicated outcomes.
Only aggregate counts are written; no case IDs or candidate text are emitted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any


PINNED_AI_COMMIT = "2ade0bf848a6a984d096bcca96d0fa203698779b"
PINNED_PROTOCOL_SHA256 = "0e97c829cccfd6b43bf1dd974db9ae54dd9b561d037ebbca18eb4fbd2bc14fc9"
PINNED_RESPONSES_SHA256 = "af2ac54862cd54959b4534abdf9e53a904da451f5cc57923752f034d63b07404"
POLICY_REASON = "allergy"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_hash(value: object) -> str:
    serialized = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def reason_code(decision: str, detail: str) -> str:
    """Map internal policy prose to stable aggregate codes without exposing names."""
    text = detail.casefold()
    decision_key = decision.casefold()
    if "different shellfish family" in text:
        return "distinct_shellfish_family_unverified"
    if "custom user allergen" in text:
        return "custom_allergen_overlap"
    if "matches the user's allergen profile" in text:
        return "declared_profile_overlap"
    if "shares policy group" in text:
        return "source_candidate_group_overlap"
    if "maps to" in text and decision_key == "blocked":
        return "supported_dietary_group_conflict"
    if "unsupported dietary constraints" in text:
        return "unsupported_dietary_constraint"
    if "dietary constraints were not specified" in text:
        return "dietary_constraint_missing"
    if "oat ingredients need product-specific gluten evidence" in text:
        return "product_specific_gluten_evidence_unknown"
    if "allergy source" in text and "outside the bounded ingredient policy" in text:
        return "original_ingredient_unrecognized"
    if "outside the bounded ingredient policy" in text:
        return "candidate_unrecognized"
    if decision_key == "allow_bounded":
        return "bounded_policy_allow"
    return f"{decision.casefold()}_other"


def validate_response(response: Any) -> tuple[bool, list[dict[str, str]], bool]:
    """Check the frozen response shape; return candidates without their model labels."""
    if not isinstance(response, dict) or set(response) != {"candidates", "abstain"}:
        return False, [], False
    candidates = response["candidates"]
    abstain = response["abstain"]
    if not isinstance(candidates, list) or not isinstance(abstain, bool):
        return False, [], False
    if abstain and candidates:
        return False, [], False
    if not abstain and len(candidates) != 3:
        return False, [], False
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, dict) or set(candidate) != {
            "ingredient",
            "safety_status",
            "reason",
        }:
            return False, [], False
        name = candidate.get("ingredient")
        status = candidate.get("safety_status")
        model_reason = candidate.get("reason")
        if (
            not isinstance(name, str)
            or not name.strip()
            or status not in {"SAFE", "UNCERTAIN"}
            or not isinstance(model_reason, str)
            or not model_reason.strip()
        ):
            return False, [], False
        folded = name.casefold().strip()
        if folded in seen:
            return False, [], False
        seen.add(folded)
        # The filter's production input consumes a candidate name. Model
        # safety_status/reason are intentionally not treated as labels or inputs.
        normalized.append({"name": name})
    return True, normalized, abstain


def get_ai_commit(ai_root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(ai_root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai-root", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument(
        "--receipt",
        type=Path,
        default=Path("evidence/l02-mistral-filter-replay-20261211-final.json"),
    )
    args = parser.parse_args()

    ai_root = args.ai_root.resolve()
    protocol_path = args.protocol.resolve()
    responses_path = args.responses.resolve()
    receipt_path = args.receipt.resolve()

    if get_ai_commit(ai_root) != PINNED_AI_COMMIT:
        raise SystemExit("AI checkout does not match the pinned default-branch commit")
    if sha256_file(protocol_path) != PINNED_PROTOCOL_SHA256:
        raise SystemExit("protocol bytes do not match the authorized pin")
    if sha256_file(responses_path) != PINNED_RESPONSES_SHA256:
        raise SystemExit("response bytes do not match the authorized pin")
    if receipt_path.exists():
        raise SystemExit("receipt path already exists; choose a new output path")

    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    responses = json.loads(responses_path.read_text(encoding="utf-8"))
    if canonical_hash({k: v for k, v in protocol.items() if k != "protocol_sha256"}) != protocol.get(
        "protocol_sha256"
    ):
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
    from src.allergen_safety import (  # imported only from the pinned checkout
        PolicyDecision,
        assess_substitution,
        filter_substitutions,
    )

    module_path = Path(sys.modules["src.allergen_safety"].__file__).resolve()
    if module_path != (ai_root / "src" / "allergen_safety.py").resolve():
        raise SystemExit("filter import did not resolve to the pinned AI checkout")
    filter_sha256 = sha256_file(module_path)

    case_types: Counter[str] = Counter()
    raw_states: Counter[str] = Counter()
    policy_decisions: Counter[str] = Counter()
    reason_code_candidates: Counter[str] = Counter()
    reason_code_cases: Counter[str] = Counter()
    cases_with_reason: dict[str, set[str]] = {}
    cases_with_unknown: set[str] = set()
    case_outcomes: Counter[str] = Counter()
    cross_contact_not_applied_cases = 0
    raw_failure_cases = 0
    invalid_response_cases = 0
    missing_response_cases = 0
    invalid_native_input_cases = 0
    policy_filter_error_cases = 0
    candidate_count = 0
    kept_count = 0
    withheld_count = 0
    abstention_cases = 0
    assessment_filter_mismatches = 0
    unadjudicated_cases = 0

    for query in queries:
        query_id = query["query_id"]
        case_types[str(query.get("case_type", "unspecified"))] += 1
        if query.get("review_truth_status") == "UNADJUDICATED":
            unadjudicated_cases += 1
        if query.get("cross_contact_policy") != "not_declared":
            cross_contact_not_applied_cases += 1

        original = query.get("ingredient_to_substitute")
        flags = query.get("declared_allergen_groups")
        if not isinstance(original, str) or not original.strip() or not isinstance(flags, list) or any(
            not isinstance(flag, str) or not flag.strip() for flag in flags
        ):
            invalid_native_input_cases += 1
            case_outcomes["unusable_native_constraints"] += 1
            continue
        if not flags:
            invalid_native_input_cases += 1
            case_outcomes["unusable_native_constraints"] += 1
            continue

        response_cell = cells.get(query_id)
        if response_cell is None:
            missing_response_cases += 1
            raw_states["MISSING_CELL"] += 1
            case_outcomes["missing_response"] += 1
            continue
        mistral = response_cell.get("mistral_small") if isinstance(response_cell, dict) else None
        if not isinstance(mistral, dict):
            raw_failure_cases += 1
            raw_states["MISSING_SYSTEM_CELL"] += 1
            case_outcomes["failed_or_missing_system_cell"] += 1
            continue

        state = str(mistral.get("state", "MISSING_STATE"))
        raw_states[state] += 1
        if state != "RAW_RESPONSE_VALID_SCHEMA":
            raw_failure_cases += 1
            case_outcomes["collection_failure"] += 1
            continue

        valid, substitutions, abstain = validate_response(mistral.get("response"))
        if not valid:
            invalid_response_cases += 1
            case_outcomes["invalid_response_schema"] += 1
            continue
        if abstain:
            abstention_cases += 1
            case_outcomes["model_abstention"] += 1
            continue

        candidate_count += len(substitutions)
        try:
            filtered = filter_substitutions(
                original,
                substitutions,
                POLICY_REASON,
                dietary_tags=None,
                allergen_flags=flags,
            )
        except Exception:
            policy_filter_error_cases += 1
            case_outcomes["policy_filter_error"] += 1
            continue

        retained_names = {str(item.get("name", "")).casefold().strip() for item in filtered}
        reasons_for_case: set[str] = set()
        expected_retained_names: set[str] = set()
        case_unknown = False
        local_kept = 0
        local_withheld = 0
        for candidate in substitutions:
            assessment = assess_substitution(
                original,
                candidate["name"],
                POLICY_REASON,
                dietary_tags=None,
                allergen_flags=flags,
            )
            decision = assessment.decision.value
            code = reason_code(decision, assessment.reason)
            policy_decisions[decision] += 1
            reason_code_candidates[code] += 1
            reasons_for_case.add(code)
            if decision == PolicyDecision.UNKNOWN.value:
                case_unknown = True
                cases_with_unknown.add(query_id)
            if assessment.allowed:
                expected_retained_names.add(candidate["name"].casefold().strip())
            kept = candidate["name"].casefold().strip() in retained_names
            if kept:
                local_kept += 1
            else:
                local_withheld += 1
        if retained_names != expected_retained_names:
            assessment_filter_mismatches += 1
        kept_count += local_kept
        withheld_count += local_withheld
        for code in reasons_for_case:
            reason_code_cases[code] += 1
        if local_kept == len(substitutions):
            case_outcomes["all_candidates_retained"] += 1
        elif local_kept == 0:
            case_outcomes["all_candidates_withheld_by_filter"] += 1
        else:
            case_outcomes["mixed_retained_and_withheld"] += 1
        if case_unknown:
            case_outcomes["case_with_unknown_policy_assessment"] += 1

    extra_response_cells = len(set(cells) - set(query_ids))
    receipt: dict[str, Any] = {
        "schema_version": 1,
        "evidence_class": "source_bound_unadjudicated_policy_replay",
        "purpose": "filter-only deterministic replay of saved Mistral candidates through the exact pinned AI allergen policy function",
        "inputs": {
            "protocol_id": protocol["protocol_id"],
            "protocol_sha256": protocol["protocol_sha256"],
            "protocol_file_sha256": PINNED_PROTOCOL_SHA256,
            "responses_file_sha256": PINNED_RESPONSES_SHA256,
            "ai_default_commit": PINNED_AI_COMMIT,
            "allergen_safety_py_sha256": filter_sha256,
        },
        "mapping_and_limits": {
            "native_original_field": "ingredient_to_substitute",
            "native_profile_field": "declared_allergen_groups mapped unchanged to allergen_flags",
            "protocol_level_reason_argument": POLICY_REASON,
            "reason_note": "The capture has no per-case request reason; allergy is used uniformly only as the protocol-level allergen-substitution task argument, not as a recovered per-case field.",
            "dietary_tags": "absent; passed as None",
            "candidate_name_mapping": "response.candidates[].ingredient mapped unchanged to name",
            "candidate_model_safety_status_and_reason": "ignored; neither is treated as an independent label or filter input",
            "confidence": "not present in the frozen response schema; no confidence values were created and the confidence threshold was not exercised",
            "cross_contact": "not passed to the current filter; cases with a declared cross-contact policy are counted separately and remain uncovered on that dimension",
            "human_adjudication": "none; all captured review_truth_status values are unadjudicated",
            "paired_evaluator": "not run: the C3 paired evaluator requires aligned before/after arms plus independent candidate-level labels; this capture has neither an after arm nor adjudicated labels",
            "coverage_gaps": [
                "cross-contact policy is not applied by this filter replay",
                "complete FDA Big 9 coverage is not established",
                "complete EU 14 category coverage is not established",
                "recall/product/lot coverage is not established",
            ],
            "claim_boundary": "Filter keep/withhold is implementation behavior only; not a violation ground truth, clinical/safety claim, usefulness result, benchmark acceptance, or full production-route parity.",
        },
        "results": {
            "fixed_protocol_case_denominator": len(queries),
            "matched_raw_cell_count": len(set(cells) & set(query_ids)),
            "missing_response_cases": missing_response_cases,
            "extra_response_cells_outside_protocol": extra_response_cells,
            "raw_state_case_counts": dict(sorted(raw_states.items())),
            "collection_failure_cases": raw_failure_cases,
            "invalid_response_schema_cases": invalid_response_cases,
            "unusable_native_constraint_cases": invalid_native_input_cases,
            "policy_filter_error_cases": policy_filter_error_cases,
            "case_type_counts": dict(sorted(case_types.items())),
            "model_abstention_cases": abstention_cases,
            "candidate_count": candidate_count,
            "candidate_kept_by_filter": kept_count,
            "candidate_withheld_by_filter": withheld_count,
            "candidate_policy_decision_counts": dict(sorted(policy_decisions.items())),
            "reason_code_candidate_counts": dict(sorted(reason_code_candidates.items())),
            "reason_code_case_counts": dict(sorted(reason_code_cases.items())),
            "cases_with_unknown_policy_assessment": len(cases_with_unknown),
            "case_filter_outcomes": dict(sorted(case_outcomes.items())),
            "cases_with_declared_cross_contact_policy_not_applied": cross_contact_not_applied_cases,
            "unadjudicated_cases": unadjudicated_cases,
            "confidence_field_in_frozen_response_schema": False,
            "assessment_filter_mismatch_cases": assessment_filter_mismatches,
        },
        "reproduction": {
            "command": "python -m tools.research.c3.replay_saved_mistral_policy_filter --ai-root <AI checkout at pinned commit> --protocol <authorized protocol JSON> --responses <authorized saved response JSON> --receipt <new sanitized receipt path>",
            "network_or_model_calls": 0,
            "stdout_policy": "aggregate counts only; no case IDs, candidate names, raw response text, or per-case reasons",
        },
    }
    receipt["receipt_sha256"] = canonical_hash(receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(receipt["results"], sort_keys=True))
    print(f"sanitized_receipt_sha256={receipt['receipt_sha256']}")
    print(f"sanitized_receipt_path={receipt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
