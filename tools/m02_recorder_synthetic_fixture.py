"""Exercise the M-02 outcome recorder using synthetic events only."""

from __future__ import annotations

import json
from pathlib import Path

from m02_outcome_recorder import record_attempt, summarize


def main() -> None:
    cases = [
        # Wrong class shown alongside the target miss; latency does not turn it
        # into a successful accuracy result.
        {"attempt_id": "synthetic-wrong", "image_sha256": "1" * 64, "submitted_ms": 0, "finished_ms": 2450, "outcome": "suggestion_visible", "truth_classes": ["tomato"], "predicted_classes": ["apple"], "suggestion_count": 1, "visible_suggestion_kind": "substitute", "fixture_only": True},
        # Successful HTTP response with no detections/suggestion: abstention
        # plus an FN for the known target.
        {"attempt_id": "synthetic-empty", "image_sha256": "2" * 64, "submitted_ms": 10, "finished_ms": 800, "outcome": "no_suggestion", "http_status": 200, "truth_classes": ["lemon"], "predicted_classes": [], "suggestion_count": 0, "fixture_only": True},
        # Detected but policy withheld; keep separate from an empty response.
        {"attempt_id": "synthetic-withheld", "image_sha256": "3" * 64, "submitted_ms": 20, "finished_ms": 3100, "outcome": "withheld", "http_status": 200, "truth_classes": ["lemon"], "predicted_classes": ["lemon"], "suggestion_count": 0, "error_category": "policy_withheld", "fixture_only": True},
        {"attempt_id": "synthetic-error", "image_sha256": "4" * 64, "submitted_ms": 30, "finished_ms": 500, "outcome": "request_error", "http_status": 503, "error_category": "provider_unavailable", "suggestion_count": 0, "fixture_only": True},
        {"attempt_id": "synthetic-timeout", "image_sha256": "5" * 64, "submitted_ms": 40, "finished_ms": 30040, "outcome": "timeout", "error_category": "client_timeout", "suggestion_count": 0, "fixture_only": True},
    ]
    records = [record_attempt(case) for case in cases]
    summary = summarize(records)
    assert summary["attempts"] == 5
    assert summary["outcome_counts"] == {"no_suggestion": 1, "request_error": 1, "suggestion_visible": 1, "timeout": 1, "withheld": 1}
    assert summary["visible_suggestions_under_3000_ms"] == 1
    assert summary["visible_suggestions_over_or_equal_3000_ms"] == 0
    assert summary["tp_image_class_rows"] == 1
    assert summary["fp_image_class_rows"] == 1
    assert summary["fn_image_class_rows"] == 2
    assert summary["failed_or_timed_out_attempts"] == 2
    assert summary["all_records_fixture_only"] is True

    repo = Path(__file__).resolve().parents[1]
    out = repo / "evidence" / "local-only" / "m02-diagnostic-20261210" / "synthetic_recorder_fixture.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "records": records}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"fixture": "synthetic_only", "output": str(out), "summary": summary}, indent=2))


if __name__ == "__main__":
    main()
