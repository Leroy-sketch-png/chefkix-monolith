"""Small, allowlisted recorder for M-02 photo-to-visible-suggestion attempts.

The recorder deliberately stores hashes and outcome metadata only. It must not
receive request headers, environment variables, API keys, image bytes, or raw
image paths.
"""

from __future__ import annotations

from collections import Counter
from typing import Any


OUTCOMES = {"suggestion_visible", "no_suggestion", "withheld", "request_error", "timeout"}
SAFE_FIELDS = {
    "attempt_id",
    "image_sha256",
    "submitted_ms",
    "finished_ms",
    "outcome",
    "http_status",
    "error_category",
    "truth_classes",
    "predicted_classes",
    "suggestion_count",
    "visible_suggestion_kind",
    "fixture_only",
}


def record_attempt(event: dict[str, Any]) -> dict[str, Any]:
    """Validate and return one sanitized attempt record."""
    unknown = set(event) - SAFE_FIELDS
    if unknown:
        raise ValueError(f"unsupported recorder field(s): {', '.join(sorted(unknown))}")

    required = {"attempt_id", "image_sha256", "submitted_ms", "finished_ms", "outcome"}
    missing = required - set(event)
    if missing:
        raise ValueError(f"missing recorder field(s): {', '.join(sorted(missing))}")

    image_hash = event["image_sha256"]
    if not isinstance(image_hash, str) or len(image_hash) != 64 or any(c not in "0123456789abcdef" for c in image_hash.lower()):
        raise ValueError("image_sha256 must be a 64-character SHA-256 hex digest")
    if event["outcome"] not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(sorted(OUTCOMES))}")

    submitted = event["submitted_ms"]
    finished = event["finished_ms"]
    if not isinstance(submitted, (int, float)) or not isinstance(finished, (int, float)) or finished < submitted:
        raise ValueError("timestamps must be numeric and finished_ms must be >= submitted_ms")

    truth = event.get("truth_classes", [])
    predicted = event.get("predicted_classes", [])
    if not isinstance(truth, list) or not isinstance(predicted, list) or not all(isinstance(x, str) for x in truth + predicted):
        raise ValueError("truth_classes and predicted_classes must be lists of class names")

    outcome = event["outcome"]
    suggestion_count = event.get("suggestion_count", 0)
    if not isinstance(suggestion_count, int) or suggestion_count < 0:
        raise ValueError("suggestion_count must be a non-negative integer")
    if (outcome == "suggestion_visible") != (suggestion_count > 0):
        raise ValueError("suggestion_visible requires suggestion_count > 0; other outcomes require 0")

    truth_set, predicted_set = set(truth), set(predicted)
    # A failed/timed-out request has no valid model prediction and must not be
    # scored as an empty successful response.
    scorable = outcome in {"suggestion_visible", "no_suggestion", "withheld"}
    sanitized: dict[str, Any] = {
        "attempt_id": str(event["attempt_id"]),
        "image_sha256": image_hash.lower(),
        "outcome": outcome,
        "elapsed_ms": round(float(finished - submitted), 3),
        "latency_under_3000_ms": outcome == "suggestion_visible" and finished - submitted < 3000,
        "http_status": event.get("http_status"),
        "error_category": event.get("error_category"),
        "suggestion_count": suggestion_count,
        "visible_suggestion_kind": event.get("visible_suggestion_kind"),
        "fixture_only": bool(event.get("fixture_only", False)),
        "scorable": scorable,
        "truth_classes": sorted(truth_set),
        "predicted_classes": sorted(predicted_set) if scorable else [],
        "tp_classes": sorted(truth_set & predicted_set) if scorable else [],
        "fp_classes": sorted(predicted_set - truth_set) if scorable else [],
        "fn_classes": sorted(truth_set - predicted_set) if scorable else [],
    }
    return sanitized


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize outcomes without hiding failures, misses, or false positives."""
    counts = Counter(record["outcome"] for record in records)
    return {
        "attempts": len(records),
        "outcome_counts": {outcome: counts.get(outcome, 0) for outcome in sorted(OUTCOMES)},
        "visible_suggestions_under_3000_ms": sum(r["latency_under_3000_ms"] for r in records),
        "visible_suggestions_over_or_equal_3000_ms": sum(r["outcome"] == "suggestion_visible" and not r["latency_under_3000_ms"] for r in records),
        "tp_image_class_rows": sum(len(r["tp_classes"]) for r in records),
        "fp_image_class_rows": sum(len(r["fp_classes"]) for r in records),
        "fn_image_class_rows": sum(len(r["fn_classes"]) for r in records),
        "failed_or_timed_out_attempts": sum(r["outcome"] in {"request_error", "timeout"} for r in records),
        "all_records_fixture_only": all(r["fixture_only"] for r in records),
    }
