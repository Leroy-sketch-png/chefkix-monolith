"""Summarize observed M-02 browser receipts without scoring detector accuracy.

The input is the local browser audit format. This is separate from the frozen,
blind-label cohort recorder and cannot establish cohort acceptance.
"""

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

OUTCOMES = (
    "suggestion_visible", "no_suggestion", "withheld", "request_error",
    "timeout", "unclassified",
)


def duration(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Timing values must be numbers")
    if not math.isfinite(value) or value < 0:
        raise ValueError("Timing values must be finite and nonnegative")
    return value


def summarize_case(row):
    name = row.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        raise ValueError("Case names must be short, non-identifying labels")
    if not isinstance(row.get("passed"), bool):
        raise ValueError("Each case must record its assertion result")
    graph = row.get("graph") or {}
    if not isinstance(graph, dict):
        raise ValueError("Invalid graph receipt")
    timing = row.get("appTimingMs")
    result = {"case": name, "assertions_passed": row["passed"], "outcome": "unclassified",
              "timing_ms": None, "under_3000_ms": False}

    if timing is not None and row.get("firstVisibleCandidate"):
        if not isinstance(timing, dict):
            raise ValueError("Invalid timing receipt")
        total = duration(timing["m02.scan_to_visible"])
        wait = duration(timing["m02.confirmation_wait"])
        active = duration(timing["active"])
        if wait > total or abs(total - wait - active) > 2:
            raise ValueError("Inconsistent visible timing")
        candidates = graph.get("candidates") or []
        if not any(c.get("resolved") is True and c.get("usableSourceCount", 0) > 0
                   for c in candidates):
            raise ValueError("Visible card has no resolved source-backed candidate")
        result.update(outcome="suggestion_visible",
                      timing_ms={"scan_to_visible": total, "confirmation_wait": wait, "active": active},
                      under_3000_ms=active < 3000)
    elif row.get("withheld") is True:
        result["outcome"] = "withheld"
    elif (row.get("correctionHandled") is True and row.get("renderedCardCount") == 0
          and any(c.get("usableSourceCount") == 0 for c in graph.get("candidates") or [])):
        result["outcome"] = "withheld"
    elif row["passed"] and graph.get("status") in {"no_match", "no_suggestion"}:
        result["outcome"] = "no_suggestion"
    elif not row["passed"]:
        # Preserve categories only. Error text may contain local paths.
        error = str(row.get("error") or "")
        statuses = [part.get("http") for part in (row.get("detection") or {}, graph)]
        if "TimeoutError" in error:
            result["outcome"] = "timeout"
        elif any(isinstance(s, int) and s >= 400 for s in statuses) or "network error" in error.lower():
            result["outcome"] = "request_error"
    return result


def summarize(receipts):
    rows = []
    for index, receipt in enumerate(receipts, 1):
        cases = receipt.get("cases")
        if not isinstance(cases, list):
            raise ValueError("Each receipt must contain a cases list")
        for case in cases:
            rows.append({"run": index, **summarize_case(case)})
    counts = Counter(row["outcome"] for row in rows)
    return {
        "scope": "Observed browser diagnostics only. No frozen-label accuracy or deployed acceptance claim.",
        "attempts": len(rows),
        "outcome_counts": {key: counts[key] for key in OUTCOMES},
        "assertion_failures": sum(not row["assertions_passed"] for row in rows),
        "visible_under_3000_ms": sum(row["under_3000_ms"] for row in rows),
        "visible_at_or_over_3000_ms": sum(
            row["outcome"] == "suggestion_visible" and not row["under_3000_ms"] for row in rows),
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = summarize([json.loads(path.read_text(encoding="utf-8-sig")) for path in args.receipts])
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
