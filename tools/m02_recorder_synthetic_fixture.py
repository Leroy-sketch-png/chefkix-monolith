"""Exercise the M-02 outcome recorder using synthetic events only."""

from __future__ import annotations

import json
from pathlib import Path

from m02_outcome_recorder import SUPPORTED_CLASSES, record_attempt, summarize


def expect_rejection(name: str, event: dict) -> None:
    try:
        record_attempt(event)
    except ValueError:
        return
    raise AssertionError(f"invalid synthetic case was accepted: {name}")


def main() -> None:
    cases = [
        # Wrong class shown alongside the target miss; latency does not turn it
        # into a successful accuracy result.
        {"attempt_id": "synthetic-wrong", "image_sha256": "1" * 64, "submitted_ms": 0, "finished_ms": 2450, "outcome": "suggestion_visible", "truth_classes": ["tomato"], "predicted_classes": ["apple"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # Only a correctly detected positive with an actual substitute counts
        # toward the positive-path latency gate.
        {"attempt_id": "synthetic-correct", "image_sha256": "6" * 64, "submitted_ms": 1, "finished_ms": 2801, "outcome": "suggestion_visible", "truth_classes": ["lemon"], "predicted_classes": ["lemon"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # Recipe cards and manual search can be visible quickly, but neither is
        # the actual substitute required by the latency acceptance rule.
        {"attempt_id": "synthetic-card", "image_sha256": "7" * 64, "submitted_ms": 2, "finished_ms": 2202, "outcome": "suggestion_visible", "truth_classes": ["tomato"], "predicted_classes": ["tomato"], "suggestion_count": 1, "visible_suggestion_kind": "recipe_card", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        {"attempt_id": "synthetic-search", "image_sha256": "8" * 64, "submitted_ms": 3, "finished_ms": 2303, "outcome": "suggestion_visible", "truth_classes": ["banana"], "predicted_classes": ["banana"], "suggestion_count": 1, "visible_suggestion_kind": "manual_search", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # A prediction for an unknown label is not counted as a false positive.
        {"attempt_id": "synthetic-unknown", "image_sha256": "9" * 64, "submitted_ms": 4, "finished_ms": 2404, "outcome": "suggestion_visible", "truth_classes": ["lemon"], "unknown_classes": ["apple"], "predicted_classes": ["apple"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # Successful HTTP response with no detections/suggestion: abstention
        # plus an FN for the known target.
        {"attempt_id": "synthetic-empty", "image_sha256": "2" * 64, "submitted_ms": 10, "finished_ms": 800, "outcome": "no_suggestion", "http_status": 200, "truth_classes": ["lemon"], "predicted_classes": [], "suggestion_count": 0, "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # Detected but policy withheld; keep separate from an empty response.
        {"attempt_id": "synthetic-withheld", "image_sha256": "3" * 64, "submitted_ms": 20, "finished_ms": 3100, "outcome": "withheld", "http_status": 200, "truth_classes": ["lemon"], "predicted_classes": ["lemon"], "suggestion_count": 0, "error_category": "policy_withheld", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # Exactly 3,000 ms fails the strict '< 3 seconds' target.
        {"attempt_id": "synthetic-slow", "image_sha256": "a" * 64, "submitted_ms": 20, "finished_ms": 3020, "outcome": "suggestion_visible", "truth_classes": ["mango"], "predicted_classes": ["mango"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "labels_frozen": True, "oos_only": False, "fixture_only": True},
        {"attempt_id": "synthetic-error", "image_sha256": "4" * 64, "submitted_ms": 30, "finished_ms": 500, "outcome": "request_error", "http_status": 503, "error_category": "provider_unavailable", "suggestion_count": 0, "labels_frozen": True, "oos_only": False, "fixture_only": True},
        {"attempt_id": "synthetic-timeout", "image_sha256": "5" * 64, "submitted_ms": 40, "finished_ms": 30040, "outcome": "timeout", "error_category": "client_timeout", "suggestion_count": 0, "labels_frozen": True, "oos_only": False, "fixture_only": True},
        # All supported classes are verified absent; this prediction remains an
        # OOS-only image false positive, not a successful positive-path latency.
        {"attempt_id": "synthetic-oos-fp", "image_sha256": "b" * 64, "submitted_ms": 50, "finished_ms": 2600, "outcome": "suggestion_visible", "truth_classes": [], "unknown_classes": [], "predicted_classes": ["chili"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "labels_frozen": True, "oos_only": True, "fixture_only": True},
    ]
    for case in cases:
        case.setdefault("truth_classes", [])
        case.setdefault("unknown_classes", [])
        present = set(case.get("truth_classes", []))
        unknown = set(case.get("unknown_classes", []))
        case["absent_classes"] = sorted(SUPPORTED_CLASSES - present - unknown)
    records = [record_attempt(case) for case in cases]
    summary = summarize(records)
    assert summary["attempts"] == 11
    assert summary["outcome_counts"] == {"no_suggestion": 1, "request_error": 1, "suggestion_visible": 7, "timeout": 1, "withheld": 1}
    assert summary["actual_substitutes_under_3000_ms"] == 1
    assert summary["actual_substitutes_over_or_equal_3000_ms"] == 1
    assert summary["visible_non_substitute_suggestions"] == 2
    assert summary["visible_substitutes_without_true_detection"] == 3
    assert summary["tp_image_class_rows"] == 5
    assert summary["fp_image_class_rows"] == 2
    assert summary["fn_image_class_rows"] == 3
    assert summary["failed_or_timed_out_attempts"] == 2
    assert summary["oos_only_images_submitted"] == 1
    assert summary["oos_only_false_positive_images"] == 1
    assert summary["oos_only_image_fpr"] == 1.0
    assert summary["all_records_fixture_only"] is True
    assert records[4]["fp_classes"] == []  # The apple label was explicitly unknown.

    invalid_events = [
        ("uncontrolled attempt ID", dict(cases[0], attempt_id="C:\\Users\\Alice\\lemon.jpg")),
        ("synthetic ID marked as real", dict(cases[0], attempt_id="m02-0123456789abcdef", fixture_only=True)),
        ("free-form error text", dict(cases[0], attempt_id="synthetic-reject", error_category="api-key-should-not-pass")),
        ("boolean timestamp", dict(cases[0], attempt_id="synthetic-bool-time", submitted_ms=True)),
        ("non-finite timestamp", dict(cases[0], attempt_id="synthetic-nan-time", finished_ms=float("nan"))),
        ("malformed HTTP status", dict(cases[5], attempt_id="synthetic-bad-status", http_status="200")),
        ("malformed fixture flag", dict(cases[0], attempt_id="synthetic-bad-fixture", fixture_only="true")),
        ("malformed label-freeze flag", dict(cases[0], attempt_id="synthetic-bad-freeze", labels_frozen=1)),
        ("malformed OOS flag", dict(cases[0], attempt_id="synthetic-bad-oos", oos_only="false")),
        ("incomplete all-class labels", dict(cases[0], attempt_id="synthetic-incomplete-labels", absent_classes=cases[0]["absent_classes"][:-1])),
        ("non-string error category", dict(cases[0], attempt_id="synthetic-bad-category-type", error_category={"raw": "value"})),
        ("non-string suggestion kind", dict(cases[0], attempt_id="synthetic-bad-kind-type", visible_suggestion_kind=["substitute"])),
        ("missing request error category", dict(cases[8], attempt_id="synthetic-missing-error-category", error_category=None)),
    ]
    for name, event in invalid_events:
        expect_rejection(name, event)

    repo = Path(__file__).resolve().parents[1]
    out = repo / "evidence" / "local-only" / "m02-diagnostic-20261211" / "synthetic_recorder_fixture.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "records": records}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"fixture": "synthetic_only", "output": str(out), "summary": summary}, indent=2))


if __name__ == "__main__":
    main()
