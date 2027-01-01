"""Check M-02 intake metadata and local hashes. Human evidence review remains necessary."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from m02_prospective_score import CLASSES, HASH, IMAGE_ID, instant

TRUTH = ["truth_" + c.replace(" ", "_") for c in CLASSES]
EXTRA = ["capture_provenance_ref", "label_review_ref", "dedup_review_ref"]
FIELDS = ["image_id", "local_file_token", "sha256", "capture_datetime_iso8601_with_offset",
          "capture_source_type", "source_use_status", "source_use_basis_ref", "capture_origin",
          "capture_group_id", "representative_selected", "near_duplicate_review_status",
          "form_scope", "oos_target_description", "oos_target_verified",
          "labeler_blind_to_predictions", "adjudication_status", "label_freeze_utc"] + TRUTH + EXTRA


def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit(manifest, checkpoint_time=None, time_basis_ref=None, image_root=None, excluded_hashes=None):
    cutoff = instant(checkpoint_time) if checkpoint_time else None
    if checkpoint_time and datetime.fromisoformat(checkpoint_time.replace("Z", "+00:00")).replace(
            tzinfo=None) != datetime.fromisoformat("2026-01-28T08:08:52.767217"):
        raise ValueError("checkpoint time must preserve the recorded wall time and supply its verified offset")
    root = Path(image_root).resolve() if image_root else None
    excluded = set(excluded_hashes) if excluded_hashes is not None else None
    if excluded is not None and any(not HASH.fullmatch(h) for h in excluded):
        raise ValueError("exclusion list must contain lowercase SHA-256 hashes")
    with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(FIELDS) <= set(reader.fieldnames or []):
            raise ValueError("missing intake columns; use the v2 template")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("duplicate intake column")
        rows = list(reader)
    selected = [r for r in rows if r["representative_selected"] == "true"]
    ids = Counter(r["image_id"] for r in rows)
    hashes = Counter(r["sha256"] for r in selected)
    groups = Counter(r["capture_group_id"] for r in selected)
    issues, eligible, oos_only, unknown = Counter(), 0, 0, 0
    issues["invalid_selection_flag"] = sum(r["representative_selected"] not in {"true", "false"} for r in rows)
    positives, negatives = Counter(), Counter()
    for row in selected:
        problems = set()
        ident, sha, group = row["image_id"], row["sha256"], row["capture_group_id"]
        if not IMAGE_ID.fullmatch(ident) or not ident.startswith("m02-") or ids[ident] != 1:
            problems.add("invalid_or_duplicate_real_id")
        if not HASH.fullmatch(sha) or hashes[sha] != 1:
            problems.add("invalid_or_duplicate_hash")
        if not group or groups[group] != 1:
            problems.add("missing_or_duplicate_selected_group")
        if (row["capture_source_type"] != "original_photo" or row["capture_origin"] != "original"
                or row["source_use_status"] != "permitted" or not row["source_use_basis_ref"]
                or not row["capture_provenance_ref"]):
            problems.add("source_or_capture_evidence_missing")
        if row["near_duplicate_review_status"] != "reviewed" or not row["dedup_review_ref"]:
            problems.add("dedup_review_missing")
        if (row["labeler_blind_to_predictions"] != "true" or not row["label_review_ref"]
                or row["adjudication_status"] not in {"resolved", "unknown_retained"}):
            problems.add("blind_label_review_missing")
        try:
            captured = instant(row["capture_datetime_iso8601_with_offset"])
            frozen = instant(row["label_freeze_utc"])
            if frozen < captured:
                problems.add("label_freeze_before_capture")
            if cutoff is None or not time_basis_ref:
                problems.add("checkpoint_time_basis_missing")
            elif captured <= cutoff:
                problems.add("capture_not_after_checkpoint")
        except (ValueError, TypeError):
            problems.add("invalid_timestamp")
        if excluded is not None and sha in excluded:
            problems.add("historical_hash_match")
        labels = [row[c] for c in TRUTH]
        if not set(labels) <= {"present", "absent", "unknown"}:
            problems.add("invalid_labels")
        oos = row["oos_target_verified"]
        has_present = "present" in labels
        if oos == "true":
            expected_scope = ("mixed" if has_present else "oos_only" if set(labels) == {"absent"}
                              else "uncertain")
        else:
            expected_scope = ("raw_supported" if has_present else "negative_only"
                              if set(labels) == {"absent"} else "uncertain")
        if (oos not in {"true", "false"} or row["form_scope"] != expected_scope
                or (oos == "true" and not row["oos_target_description"])):
            problems.add("form_or_oos_inconsistent")
        # Read bytes only after the source and metadata checks pass.
        if root is None:
            problems.add("local_hash_verification_missing")
        elif not problems:
            token = row["local_file_token"]
            if not token or Path(token).name != token or token in {".", ".."}:
                problems.add("invalid_local_token")
            else:
                path = (root / token).resolve()
                if path.parent != root or not path.is_file():
                    problems.add("local_file_missing_or_outside_root")
                elif sha256_file(path) != sha:
                    problems.add("local_hash_mismatch")
        if problems:
            issues.update(problems)
            continue
        eligible += 1
        oos_only += expected_scope == "oos_only"
        unknown += labels.count("unknown")
        for c, label in zip(CLASSES, labels):
            if label == "present":
                positives[c] += 1
            elif label == "absent":
                negatives[c] += 1
    return {
        "scope": "mechanical_metadata_check_only", "rows": len(rows),
        "selected_rows": len(selected), "mechanically_eligible": eligible,
        "unselected_rows": len(rows) - len(selected), "issue_counts": dict(issues),
        "historical_hash_comparison": "NOT_SUPPLIED" if excluded is None else "SUPPLIED_HASHES_ONLY",
        "oos_only": {"count": oos_only, "shortfall": max(0, 60 - oos_only)},
        "unknown_cells": unknown,
        "per_class": {c: {"positive": positives[c], "negative": negatives[c],
                          "positive_shortfall": max(0, 50 - positives[c]),
                          "negative_shortfall": max(0, 50 - negatives[c])} for c in CLASSES},
        "admission_decision": "NOT_DETERMINED",
        "limitations": ["Evidence references and permission are not authenticated by this tool.",
                        "Historical hashes do not detect derivatives. Review source ancestry and groups.",
                        "Runtime, class order and final frozen manifest require separate verification.",
                        "Predicted-positive minimums can only be assessed after inference."],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True)
    p.add_argument("--checkpoint-time", help="Checkpoint wall time with independently verified offset")
    p.add_argument("--time-basis-ref", help="Protected reference documenting the timestamp interpretation")
    p.add_argument("--image-root", help="Approved local folder containing files named by local_file_token")
    p.add_argument("--excluded-hashes", help="Approved historical SHA-256 list, one lowercase hash per line")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    excluded = None
    if a.excluded_hashes:
        excluded = {line.strip() for line in Path(a.excluded_hashes).read_text(encoding="utf-8").splitlines()
                    if line.strip()}
    result = audit(a.manifest, a.checkpoint_time, a.time_basis_ref, a.image_root, excluded)
    Path(a.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
