"""Small, allowlisted recorder for M-02 photo-to-visible-suggestion attempts.

The recorder deliberately stores hashes and outcome metadata only. It must not
receive request headers, environment variables, API keys, image bytes, or raw
image paths.
"""

from __future__ import annotations

from collections import Counter
import math
import re
from typing import Any


OUTCOMES = {"suggestion_visible", "no_suggestion", "withheld", "request_error", "timeout"}
VISIBLE_SUGGESTION_KINDS = {"substitute", "recipe_card", "manual_search", "other"}
ERROR_CATEGORIES = {
    "authorization_error",
    "client_timeout",
    "http_error",
    "network_error",
    "policy_withheld",
    "provider_unavailable",
    "unknown",
}
SUPPORTED_CLASSES = {
    "apple", "banana", "beef", "bell pepper", "cabbage", "carrot", "chicken",
    "chili", "crab", "egg", "eggplant", "garlic", "ginger", "jalapeno", "kiwi",
    "lemon", "lettuce", "mango", "mushroom", "onion", "oyster", "pea", "pork",
    "potato", "rice", "salmon", "shrimp", "spinach", "tofu", "tomato",
}
SAFE_FIELDS = {
    "attempt_id",
    "image_sha256",
    "submitted_ms",
    "finished_ms",
    "outcome",
    "http_status",
    "error_category",
    "truth_classes",
    "absent_classes",
    "unknown_classes",
    "predicted_classes",
    "labels_frozen",
    "oos_only",
    "suggestion_count",
    "visible_suggestion_kind",
    "fixture_only",
}


def record_attempt(event: dict[str, Any]) -> dict[str, Any]:
    """Validate and return one sanitized attempt record."""
    unknown = set(event) - SAFE_FIELDS
    if unknown:
        raise ValueError(f"unsupported recorder field(s): {', '.join(sorted(unknown))}")

    required = {
        "attempt_id", "image_sha256", "submitted_ms", "finished_ms", "outcome",
        "truth_classes", "absent_classes", "unknown_classes", "labels_frozen", "oos_only",
    }
    missing = required - set(event)
    if missing:
        raise ValueError(f"missing recorder field(s): {', '.join(sorted(missing))}")

    attempt_id = event["attempt_id"]
    if not isinstance(attempt_id, str) or re.fullmatch(
        r"(?:synthetic-[a-z0-9-]{1,48}|m02-[0-9a-f]{16})", attempt_id
    ) is None:
        raise ValueError("attempt_id must be a synthetic fixture ID or an opaque m02-<16 hex> ID")

    image_hash = event["image_sha256"]
    if not isinstance(image_hash, str) or len(image_hash) != 64 or any(c not in "0123456789abcdef" for c in image_hash.lower()):
        raise ValueError("image_sha256 must be a 64-character SHA-256 hex digest")
    outcome = event["outcome"]
    if not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(sorted(OUTCOMES))}")

    submitted = event["submitted_ms"]
    finished = event["finished_ms"]
    if (
        isinstance(submitted, bool)
        or isinstance(finished, bool)
        or not isinstance(submitted, (int, float))
        or not isinstance(finished, (int, float))
        or not math.isfinite(submitted)
        or not math.isfinite(finished)
        or finished < submitted
    ):
        raise ValueError("timestamps must be numeric and finished_ms must be >= submitted_ms")

    truth = event.get("truth_classes", [])
    absent = event.get("absent_classes", [])
    unknown = event.get("unknown_classes", [])
    predicted = event.get("predicted_classes", [])
    if (
        not isinstance(truth, list)
        or not isinstance(absent, list)
        or not isinstance(unknown, list)
        or not isinstance(predicted, list)
        or not all(isinstance(x, str) for x in truth + absent + unknown + predicted)
    ):
        raise ValueError("truth_classes, absent_classes, unknown_classes and predicted_classes must be lists of class names")

    truth_set, absent_set, unknown_set, predicted_set = set(truth), set(absent), set(unknown), set(predicted)
    if (truth_set | absent_set | unknown_set | predicted_set) - SUPPORTED_CLASSES:
        raise ValueError("class lists must use the pinned 30-class checkpoint vocabulary")
    if truth_set & absent_set or truth_set & unknown_set or absent_set & unknown_set:
        raise ValueError("a class cannot have more than one present/absent/unknown label")
    if truth_set | absent_set | unknown_set != SUPPORTED_CLASSES:
        raise ValueError("present, absent and unknown labels must cover the complete pinned 30-class vocabulary")
    if event.get("labels_frozen") is not True:
        raise ValueError("labels_frozen must be true before inference")
    oos_only = event.get("oos_only")
    if not isinstance(oos_only, bool):
        raise ValueError("oos_only must be a boolean from the frozen label manifest")
    if oos_only and (truth_set or unknown_set):
        raise ValueError("oos_only requires every supported class to be verified absent")

    suggestion_count = event.get("suggestion_count", 0)
    if isinstance(suggestion_count, bool) or not isinstance(suggestion_count, int) or suggestion_count < 0:
        raise ValueError("suggestion_count must be a non-negative integer")
    suggestion_kind = event.get("visible_suggestion_kind")
    if (outcome == "suggestion_visible") != (suggestion_count > 0):
        raise ValueError("suggestion_visible requires suggestion_count > 0; other outcomes require 0")
    if outcome == "suggestion_visible":
        if not isinstance(suggestion_kind, str) or suggestion_kind not in VISIBLE_SUGGESTION_KINDS:
            raise ValueError(f"visible suggestion kind must be one of {', '.join(sorted(VISIBLE_SUGGESTION_KINDS))}")
    elif suggestion_kind is not None:
        raise ValueError("visible_suggestion_kind must be empty when no suggestion was shown")

    http_status = event.get("http_status")
    if http_status is not None and (
        isinstance(http_status, bool) or not isinstance(http_status, int) or not 100 <= http_status <= 599
    ):
        raise ValueError("http_status must be an HTTP status code or null")
    error_category = event.get("error_category")
    if error_category is not None and (
        not isinstance(error_category, str) or error_category not in ERROR_CATEGORIES
    ):
        raise ValueError(f"error_category must be one of {', '.join(sorted(ERROR_CATEGORIES))} or null")
    if outcome in {"request_error", "timeout"} and error_category is None:
        raise ValueError("request_error and timeout outcomes require an allowlisted error_category")
    fixture_only = event.get("fixture_only", False)
    if not isinstance(fixture_only, bool):
        raise ValueError("fixture_only must be a boolean")
    if fixture_only != attempt_id.startswith("synthetic-"):
        raise ValueError("synthetic IDs must be fixture-only and real run IDs must use the opaque m02- prefix")

    # A failed/timed-out request has no valid model prediction and must not be
    # scored as an empty successful response.
    scorable = outcome in {"suggestion_visible", "no_suggestion", "withheld"}
    elapsed = float(finished - submitted)
    actual_substitute_visible = outcome == "suggestion_visible" and suggestion_kind == "substitute"
    eligible_positive_substitute = (
        actual_substitute_visible and not oos_only and bool(truth_set & predicted_set)
    )
    sanitized: dict[str, Any] = {
        "attempt_id": attempt_id,
        "image_sha256": image_hash.lower(),
        "outcome": outcome,
        "elapsed_ms": round(elapsed, 3),
        "latency_under_3000_ms": eligible_positive_substitute and elapsed < 3000,
        "http_status": http_status,
        "error_category": error_category,
        "suggestion_count": suggestion_count,
        "visible_suggestion_kind": suggestion_kind,
        "fixture_only": fixture_only,
        "labels_frozen": True,
        "oos_only": oos_only,
        "scorable": scorable,
        "truth_classes": sorted(truth_set),
        "absent_classes": sorted(absent_set),
        "unknown_classes": sorted(unknown_set),
        "predicted_classes": sorted(predicted_set) if scorable else [],
        "tp_classes": sorted(truth_set & predicted_set) if scorable else [],
        "fp_classes": sorted(predicted_set & absent_set) if scorable else [],
        "fn_classes": sorted(truth_set - predicted_set) if scorable else [],
    }
    return sanitized


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize outcomes without hiding failures, misses, or false positives."""
    counts = Counter(record["outcome"] for record in records)
    oos_only_records = [record for record in records if record["oos_only"]]
    return {
        "attempts": len(records),
        "outcome_counts": {outcome: counts.get(outcome, 0) for outcome in sorted(OUTCOMES)},
        "actual_substitutes_under_3000_ms": sum(r["latency_under_3000_ms"] for r in records),
        "actual_substitutes_over_or_equal_3000_ms": sum(
            r["outcome"] == "suggestion_visible"
            and r["visible_suggestion_kind"] == "substitute"
            and not r["oos_only"]
            and bool(set(r["truth_classes"]) & set(r["predicted_classes"]))
            and not r["latency_under_3000_ms"]
            for r in records
        ),
        "visible_non_substitute_suggestions": sum(
            r["outcome"] == "suggestion_visible" and r["visible_suggestion_kind"] != "substitute"
            for r in records
        ),
        "visible_substitutes_without_true_detection": sum(
            r["outcome"] == "suggestion_visible"
            and r["visible_suggestion_kind"] == "substitute"
            and (r["oos_only"] or not bool(set(r["truth_classes"]) & set(r["predicted_classes"])))
            for r in records
        ),
        "tp_image_class_rows": sum(len(r["tp_classes"]) for r in records),
        "fp_image_class_rows": sum(len(r["fp_classes"]) for r in records),
        "fn_image_class_rows": sum(len(r["fn_classes"]) for r in records),
        "failed_or_timed_out_attempts": sum(r["outcome"] in {"request_error", "timeout"} for r in records),
        "oos_only_images_submitted": len(oos_only_records),
        "oos_only_false_positive_images": sum(bool(r["predicted_classes"]) for r in oos_only_records),
        "oos_only_image_fpr": (
            sum(bool(r["predicted_classes"]) for r in oos_only_records) / len(oos_only_records)
            if oos_only_records
            else None
        ),
        "all_records_fixture_only": all(r["fixture_only"] for r in records),
    }
