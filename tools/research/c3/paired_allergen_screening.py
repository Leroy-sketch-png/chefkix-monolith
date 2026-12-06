"""Fail-closed aggregate evaluator for paired allergen-screening outputs.

This is an offline evaluator, not an allergen detector or safety certification.
It consumes already-authorized, source-bound observations; it never calls a model.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
VIOLATION_LABELS = {"yes", "no", "unknown", "not_applicable"}
ARM_STATES = {"returned", "withheld", "missing", "failed", "invalid"}
EVIDENCE_CLASSES = {"synthetic_not_empirical", "source_bound_unadjudicated", "empirical_adjudicated"}


class EvaluationError(ValueError):
    """Input is not sufficiently aligned or provenance-bound to score."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise EvaluationError(message)


def _valid_sha(value: Any) -> bool:
    return isinstance(value, str) and SHA256_RE.fullmatch(value) is not None


def evaluate(document: dict[str, Any]) -> dict[str, Any]:
    """Return aggregates only; reject misaligned cases rather than guessing."""
    provenance = document.get("provenance")
    _require(isinstance(provenance, dict), "missing provenance")
    for field in ("protocol_sha256", "case_frame_sha256", "before_sha256", "after_sha256", "labels_sha256"):
        _require(_valid_sha(provenance.get(field)), f"invalid or missing {field}")
    evidence_class = provenance.get("evidence_class")
    _require(isinstance(evidence_class, str) and evidence_class in EVIDENCE_CLASSES, "missing or invalid evidence_class")
    if provenance.get("evidence_class") == "synthetic_not_empirical":
        _require(provenance.get("rights_status") == "not_applicable_synthetic", "synthetic fixture rights must be marked not applicable")
    else:
        _require(provenance.get("rights_status") == "authorized", "source rights are not marked authorized")
    _require(bool(provenance.get("source_locator")), "missing source locator")

    case_ids = document.get("case_ids")
    _require(isinstance(case_ids, list) and bool(case_ids), "fixed case_ids denominator is required")
    _require(all(isinstance(x, str) and x for x in case_ids), "case_ids must be nonempty strings")
    _require(len(set(case_ids)) == len(case_ids), "case_ids must be unique")
    denominator = len(case_ids)
    cases = document.get("cases")
    _require(isinstance(cases, list), "cases must be a list")
    by_id: dict[str, dict[str, Any]] = {}
    for row in cases:
        _require(isinstance(row, dict), "case row must be an object")
        cid = row.get("case_id")
        _require(cid in case_ids, "case row outside fixed case frame")
        _require(cid not in by_id, "duplicate case row")
        by_id[cid] = row

    labels = document.get("labels")
    _require(isinstance(labels, list), "labels must be a list")
    label_map: dict[tuple[str, str, str], dict[str, str]] = {}
    for label in labels:
        _require(isinstance(label, dict), "label row must be an object")
        key = (label.get("case_id"), label.get("context_id"), label.get("candidate_id"))
        _require(all(isinstance(part, str) and part for part in key), "label identity is incomplete")
        _require(key[0] in case_ids, "label row outside fixed case frame")
        _require(key not in label_map, "duplicate label identity")
        for field in ("declared_group_violation", "trace_policy_violation"):
            value = label.get(field)
            _require(isinstance(value, str) and value in VIOLATION_LABELS, f"invalid {field} label")
        label_map[key] = label

    counts: Counter[str] = Counter()
    candidate_counts: Counter[str] = Counter()
    known_violations = {"before": 0, "after": 0}
    known_label_cells = {"before": 0, "after": 0}
    eligible_cases = {"before": 0, "after": 0}
    output_candidate_keys: set[tuple[str, str, str]] = set()
    pairability: Counter[str] = Counter()

    for case_id in case_ids:
        row = by_id.get(case_id)
        if row is None:
            counts["case_row_missing"] += 1
            counts["before_missing"] += 1
            counts["after_missing"] += 1
            pairability["case_row_missing"] += 1
            continue
        before = row.get("before")
        after = row.get("after")
        _require(isinstance(before, dict) and isinstance(after, dict), "both before and after arms are required")
        bctx, actx = before.get("context_id"), after.get("context_id")
        if not isinstance(bctx, str) or not bctx or bctx != actx:
            counts["misaligned_context"] += 1
            pairability["context_misaligned"] += 1
            continue

        arms = {"before": before, "after": after}
        arm_candidates: dict[str, set[str]] = {}
        for arm_name, arm in arms.items():
            status = arm.get("status")
            _require(isinstance(status, str) and status in ARM_STATES, f"invalid {arm_name} status")
            counts[f"{arm_name}_{status}"] += 1
            _require("candidate_ids" in arm, f"{arm_name} candidate_ids must be explicit; omission is not an empty response")
            candidate_ids = arm.get("candidate_ids", [])
            withheld_ids = arm.get("withheld_candidate_ids", [])
            _require(isinstance(candidate_ids, list) and isinstance(withheld_ids, list), "candidate IDs must be lists")
            _require(all(isinstance(x, str) and x for x in candidate_ids + withheld_ids), "candidate IDs must be nonempty strings")
            _require(len(set(candidate_ids)) == len(candidate_ids), "duplicate candidate ID")
            _require(len(set(withheld_ids)) == len(withheld_ids), "duplicate withheld candidate ID")
            _require(not (set(candidate_ids) & set(withheld_ids)), "candidate cannot be both returned and withheld")
            if status in {"missing", "failed", "invalid", "withheld"}:
                _require(not candidate_ids, f"{arm_name} {status} arm cannot contain returned candidates")
            if status == "withheld":
                _require(bool(withheld_ids), f"{arm_name} withheld status requires withheld candidate IDs")
            if status in {"missing", "failed", "invalid"}:
                _require(not withheld_ids, f"{arm_name} {status} arm cannot contain withheld candidates")
            arm_candidates[arm_name] = set(candidate_ids)
            candidate_counts[f"{arm_name}_withheld"] += len(withheld_ids)
            if status == "returned" and candidate_ids:
                eligible_cases[arm_name] += 1
            elif status == "returned" and not withheld_ids:
                counts[f"{arm_name}_empty_response"] += 1
            for candidate_id in candidate_ids:
                key = (case_id, bctx, candidate_id)
                output_candidate_keys.add(key)
                label = label_map.get(key)
                if label is None:
                    counts[f"{arm_name}_candidate_missing_label"] += 1
                    continue
                for field in ("declared_group_violation", "trace_policy_violation"):
                    value = label[field]
                    if value in {"yes", "no"}:
                        known_label_cells[arm_name] += 1
                        if value == "yes":
                            known_violations[arm_name] += 1
                    else:
                        counts[f"{arm_name}_{field}_{value}"] += 1

        before_all = arm_candidates["before"] | set(before.get("withheld_candidate_ids", []))
        after_all = arm_candidates["after"] | set(after.get("withheld_candidate_ids", []))
        if after_all - before_all:
            pairability["after_only_candidate"] += len(after_all - before_all)
        if before_all != after_all:
            pairability["candidate_set_not_fully_accounted"] += 1
        if before.get("status") not in {"returned", "withheld"} or after.get("status") not in {"returned", "withheld"}:
            pairability["incomplete_arm_pair"] += 1
        for candidate_id in arm_candidates["before"] | arm_candidates["after"]:
            candidate_counts["distinct_case_candidate_ids_observed"] += 1
            if candidate_id not in arm_candidates["before"]:
                counts["after_only_candidate"] += 1
            elif candidate_id not in arm_candidates["after"]:
                counts["before_only_candidate"] += 1
            else:
                counts["candidate_identity_present_both"] += 1
        if after.get("status") == "withheld":
            counts["after_case_abstention"] += 1
        before_returned = arm_candidates["before"]
        after_withheld = set(after.get("withheld_candidate_ids", []))
        if (
            before.get("status") == "returned"
            and bool(before_returned)
            and not arm_candidates["after"]
            and after_withheld == before_returned
        ):
            counts["after_all_candidates_withheld"] += 1

    for key in label_map:
        if key not in output_candidate_keys:
            counts["labels_without_returned_output"] += 1

    # These are declarations of missing coverage, not a statement that no allergens/recalls exist.
    coverage = {
        "fda_big_9": {"status": "not_established", "required": "versioned jurisdiction-scoped group mapping and source coverage"},
        "eu_14": {"status": "not_established", "required": "versioned EU-14 mapping and source coverage; R19 group count is not equivalence"},
        "recalls": {"status": "not_established", "required": "dated jurisdiction-bound recall source, snapshot, and coverage scope"},
    }
    return {
        "evidence_status": "caller_declared_provenance_unverified",
        "evidence_class_declared": provenance["evidence_class"],
        "hashes_checked": "format_only; input bytes are not loaded or verified by this evaluator",
        "case_denominator": denominator,
        "case_counts": dict(sorted(counts.items())),
        "candidate_counts": dict(sorted(candidate_counts.items())),
        "eligible_response_coverage": {
            arm: {"numerator": eligible_cases[arm], "denominator": denominator}
            for arm in ("before", "after")
        },
        "known_candidate_violation_counts": {
            arm: {
                "violations": known_violations[arm],
                "known_label_cells": known_label_cells[arm],
                "fixed_case_frame_size_non_rate": denominator,
                "warning": "descriptive candidate counts; not a safety rate or clinical claim",
            }
            for arm in ("before", "after")
        },
        "pairability": {
            "status": "identity_aligned_no_effect_claim" if not pairability else "not_pairable_for_matched_conclusion",
            "limitations": dict(sorted(pairability.items())),
            "note": "No pure-filter or matched-effect conclusion is emitted when contexts, candidate identities, or arm completeness do not align.",
        },
        "coverage_gaps": coverage,
        "interpretation": "Missing, unknown, invalid, failed, withheld, or misaligned evidence is not a negative label. All-withheld requires every nonempty prefilter candidate to be explicitly accounted for as withheld; abstention and empty output are distinct from safety.",
    }


def _demo_document() -> dict[str, Any]:
    h = lambda char: char * 64
    return {
        "provenance": {
            "protocol_sha256": h("a"), "case_frame_sha256": h("b"),
            "before_sha256": h("c"), "after_sha256": h("d"), "labels_sha256": h("e"),
            "evidence_class": "synthetic_not_empirical",
            "rights_status": "not_applicable_synthetic", "source_locator": "AUTHORED_SYNTHETIC_FIXTURE_ONLY",
        },
        "case_ids": ["SYN-01", "SYN-02", "SYN-03", "SYN-04", "SYN-05"],
        "cases": [
            {"case_id": "SYN-01", "before": {"context_id": "CTX-A", "status": "returned", "candidate_ids": ["C-1"]}, "after": {"context_id": "CTX-A", "status": "returned", "candidate_ids": [], "withheld_candidate_ids": ["C-1"]}},
            {"case_id": "SYN-02", "before": {"context_id": "CTX-B", "status": "returned", "candidate_ids": ["C-2"]}, "after": {"context_id": "CTX-B", "status": "returned", "candidate_ids": ["C-2"]}},
            {"case_id": "SYN-03", "before": {"context_id": "CTX-C", "status": "returned", "candidate_ids": ["C-3"]}, "after": {"context_id": "CTX-C", "status": "failed", "candidate_ids": []}},
            {"case_id": "SYN-04", "before": {"context_id": "CTX-D1", "status": "returned", "candidate_ids": ["C-4"]}, "after": {"context_id": "CTX-D2", "status": "returned", "candidate_ids": ["C-4"]}},
            {"case_id": "SYN-05", "before": {"context_id": "CTX-E", "status": "missing", "candidate_ids": []}, "after": {"context_id": "CTX-E", "status": "withheld", "candidate_ids": [], "withheld_candidate_ids": ["C-5"]}},
        ],
        "labels": [
            {"case_id": "SYN-01", "context_id": "CTX-A", "candidate_id": "C-1", "declared_group_violation": "yes", "trace_policy_violation": "unknown"},
            {"case_id": "SYN-02", "context_id": "CTX-B", "candidate_id": "C-2", "declared_group_violation": "unknown", "trace_policy_violation": "no"},
            {"case_id": "SYN-03", "context_id": "CTX-C", "candidate_id": "C-3", "declared_group_violation": "no", "trace_policy_violation": "no"},
            {"case_id": "SYN-04", "context_id": "CTX-D1", "candidate_id": "C-4", "declared_group_violation": "yes", "trace_policy_violation": "yes"},
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="JSON input; output is aggregate-only")
    parser.add_argument("--demo", action="store_true", help="run authored synthetic fixture; not empirical evidence")
    args = parser.parse_args(argv)
    if bool(args.input) == bool(args.demo):
        parser.error("provide exactly one JSON input path or --demo")
    if args.demo:
        document = _demo_document()
        print("SYNTHETIC_NOT_EMPIRICAL")
    else:
        path = Path(args.input)
        document = json.loads(path.read_text(encoding="utf-8"))
    try:
        result = evaluate(document)
    except (EvaluationError, TypeError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
