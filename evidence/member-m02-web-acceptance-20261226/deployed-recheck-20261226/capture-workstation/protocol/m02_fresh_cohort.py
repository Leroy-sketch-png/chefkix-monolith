"""Offline intake and scoring for the frozen M-02 descriptive photo protocol.

No inference, network access, training or access to credentials is performed.
See FRESH-COHORT.md for input formats and the limits of these checks.
"""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

CLASSES = (
    "apple", "banana", "beef", "bell pepper", "cabbage", "carrot", "chicken",
    "chili", "crab", "egg", "eggplant", "garlic", "ginger", "jalapeno",
    "kiwi", "lemon", "lettuce", "mango", "mushroom", "onion", "oyster",
    "pea", "pork", "potato", "rice", "salmon", "shrimp", "spinach",
    "tofu", "tomato",
)
CHECKPOINT = "06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f"
RUN_TIMESTAMP = datetime(2026, 1, 28, 8, 8, 52, 767217)
HERE = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def instant(value):
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timestamp requires an explicit offset")
    return dt.astimezone(timezone.utc)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_new(path, obj):
    with Path(path).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def truth_column(name):
    return "truth_" + name.replace(" ", "_")


def runtime_check(runtime, require_pin=True):
    if runtime.get("checkpoint_sha256") != CHECKPOINT:
        raise ValueError("checkpoint does not match frozen SHA-256")
    if runtime.get("class_order") != list(CLASSES):
        raise ValueError("class order does not match checkpoint")
    if runtime.get("confidence_threshold") != 0.20:
        raise ValueError("confidence threshold must be 0.20")
    for key in ("source_revision", "endpoint", "preprocessing", "nms", "runtime_versions"):
        if not runtime.get(key):
            raise ValueError("missing runtime field: " + key)
    if type(runtime.get("fixture_only")) is not bool:
        raise ValueError("runtime must declare fixture_only")
    if require_pin:
        instant(runtime["pinned_at_utc"])
        if runtime.get("checkpoint_bytes_verified") is not True:
            raise ValueError("runtime pin must verify the local checkpoint bytes")


def intake(manifest, raw_root, excluded, runtime_pinned_at=None):
    root = Path(raw_root).resolve()
    banned = {line.strip().lower() for line in Path(excluded).read_text(
        encoding="utf-8-sig").splitlines() if line.strip()}
    if any(not re.fullmatch(r"[0-9a-f]{64}", x) for x in banned) or not banned:
        raise ValueError("invalid or empty exclusion list")
    with Path(manifest).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("empty manifest")
    ids, hashes, groups = set(), set(), set()
    counts = {c: Counter() for c in CLASSES}
    scopes = Counter()
    for row in rows:
        image_id = (row.get("image_id") or "").strip()

        def require(condition, message):
            if not condition:
                raise ValueError((image_id or "missing_image_id") + ": " + message)

        sha = (row.get("sha256") or "").lower()
        group = (row.get("capture_group_id") or "").strip()
        require(image_id and image_id not in ids, "missing or duplicate image ID")
        require(re.fullmatch(r"[0-9a-f]{64}", sha), "invalid SHA-256")
        require(sha not in banned and sha not in hashes, "excluded or duplicate SHA-256")
        require(group and group not in groups, "missing or duplicate capture group")
        require(row.get("capture_source_type") == "original_capture", "not an original capture")
        require(row.get("source_use_status") == "permitted" and row.get("source_use_basis_ref"),
                "source/use permission not documented")
        require(row.get("capture_origin"), "capture origin missing")
        require(not (row.get("parent_image_id") or "").strip(), "derived image")
        require(row.get("representative_selected") == "yes", "manifest must contain selected images only")
        require(row.get("near_duplicate_review_status") == "reviewed", "duplicate review missing")
        require(row.get("labeler_blind_to_predictions") == "yes", "blind labeling not documented")
        require(row.get("adjudication_status") == "independently_reviewed", "independent review missing")
        a, b = row.get("labeler_token"), row.get("reviewer_token")
        require(a and b and a != b, "distinct labeler and reviewer tokens required")
        captured = instant(row["capture_datetime_iso8601_with_offset"])
        labeled = instant(row["label_freeze_utc"])
        if runtime_pinned_at:
            require(captured >= instant(runtime_pinned_at), "capture predates runtime pin")
        # The embedded run timestamp has no zone. Flag the ambiguous window for review.
        latest_possible_run = (RUN_TIMESTAMP + timedelta(hours=14)).replace(tzinfo=timezone.utc)
        require(captured > latest_possible_run, "capture not clearly after zone-unknown run timestamp")
        require(captured <= labeled <= datetime.now(timezone.utc), "invalid capture/label chronology")
        token = (row.get("local_file_token") or "").strip()
        require(token and not Path(token).is_absolute(), "relative local file token required")
        path = (root / token).resolve()
        require(path.is_relative_to(root) and path.is_file(), "file missing or outside raw root")
        require(digest(path) == sha, "file hash mismatch")
        labels = {c: row.get(truth_column(c)) for c in CLASSES}
        require(all(v in ("present", "absent", "unknown") for v in labels.values()),
                "all 30 labels must be present/absent/unknown")
        scope = row.get("form_scope")
        require(scope in ("supported_raw", "mixed", "oos_only", "unknown"), "invalid form scope")
        if scope in ("supported_raw", "mixed"):
            require("present" in labels.values(), "supported scope without a visible supported class")
        if scope in ("mixed", "oos_only"):
            require(row.get("oos_target_verified") == "yes" and row.get("oos_target_description"),
                    "OOS target not verified")
        if scope == "oos_only":
            require(all(v == "absent" for v in labels.values()), "OOS-only needs 30 verified absences")
        for c, label in labels.items():
            counts[c][label] += 1
        scopes[scope] += 1
        ids.add(image_id)
        hashes.add(sha)
        groups.add(group)
    return rows, {
        "selected_images": len(rows), "scope_counts": dict(scopes),
        "class_truth_counts": {c: dict(counts[c]) for c in CLASSES},
    }


def wilson(k, n):
    if not n:
        return None
    z = 1.959963984540054
    p = k / n
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    delta = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0, center - delta), min(1, center + delta)]


def proportion(k, n):
    return {"numerator": k, "denominator": n, "value": k / n if n else None,
            "wilson_95": wilson(k, n)}


def box_check(box):
    c = box.get("class")
    values = [box.get(k) for k in ("confidence", "x", "y", "width", "height")]
    if c not in CLASSES or any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
        raise ValueError("invalid box class or numeric fields")
    conf, x, y, w, h = values
    if not (0.20 <= conf <= 1 and 0 <= x < 1 and 0 <= y < 1 and w > 0 and h > 0
            and x + w <= 1.0001 and y + h <= 1.0001):
        raise ValueError("invalid confidence or normalized box")


def iou(a, b):
    ax, ay, aw, ah = (a[k] for k in ("x", "y", "width", "height"))
    bx, by, bw, bh = (b[k] for k in ("x", "y", "width", "height"))
    inter = max(0, min(ax + aw, bx + bw) - max(ax, bx)) * max(0, min(ay + ah, by + bh) - max(ay, by))
    return inter / (aw * ah + bw * bh - inter)


def score_rows(rows, records, receipt):
    by_id = {r["image_id"]: r for r in rows}
    results = {}
    for record in records:
        image_id = record.get("image_id")
        if image_id not in by_id or image_id in results:
            raise ValueError("unknown or duplicate prediction image ID")
        if record.get("image_sha256", "").lower() != by_id[image_id]["sha256"].lower():
            raise ValueError("prediction image hash mismatch")
        for key in ("manifest_sha256", "runtime_sha256"):
            if record.get(key) != receipt[key]:
                raise ValueError("prediction " + key + " mismatch")
        if record.get("checkpoint_sha256") != CHECKPOINT:
            raise ValueError("prediction checkpoint mismatch")
        if instant(record["inference_started_utc"]) < instant(receipt["frozen_at_utc"]):
            raise ValueError("inference predates freeze receipt")
        status = record.get("status")
        boxes = record.get("boxes")
        if status not in ("ok", "error", "timeout", "withheld") or not isinstance(boxes, list):
            raise ValueError("invalid status or boxes")
        if status != "ok" and boxes:
            raise ValueError("non-successful result cannot contain scored boxes")
        for box in boxes:
            box_check(box)
        results[image_id] = record
    status_counts = Counter(r["status"] for r in results.values())
    status_counts["missing"] = len(rows) - len(results)
    status_counts["successful_empty"] = sum(r["status"] == "ok" and not r["boxes"] for r in results.values())
    metrics = {c: Counter() for c in CLASSES}
    oos_n = oos_any = oos_submitted = 0
    oos_fp_images = oos_fp_classes = mixed_fp_images = mixed_fp_classes = 0
    boxes_total = overlap_flags = 0
    for row in rows:
        record = results.get(row["image_id"])
        ok = record is not None and record["status"] == "ok"
        boxes = record["boxes"] if ok else []
        predicted = {b["class"] for b in boxes}
        boxes_total += len(boxes)
        for c in predicted:
            ranked = sorted((b for b in boxes if b["class"] == c),
                            key=lambda b: b["confidence"], reverse=True)
            overlap_flags += sum(any(a["confidence"] > b["confidence"] and iou(b, a) >= .50
                                     for a in ranked[:i])
                                 for i, b in enumerate(ranked) if i)
        scope = row["form_scope"]
        if scope == "oos_only":
            oos_n += 1
            if record is not None:
                oos_submitted += 1
            if ok and predicted:
                oos_any += 1
        false_classes = {c for c in predicted if row[truth_column(c)] == "absent"}
        if scope == "oos_only" and ok:
            oos_fp_images += bool(false_classes)
            oos_fp_classes += len(false_classes)
        if scope == "mixed" and ok:
            mixed_fp_images += bool(false_classes)
            mixed_fp_classes += len(false_classes)
        for c in CLASSES:
            label = row[truth_column(c)]
            m = metrics[c]
            m["planned_" + label] += 1
            if not ok:
                continue
            m[label] += 1
            if label == "unknown":
                if c in predicted:
                    m["unknown_predicted"] += 1
            else:
                m[("TP" if c in predicted else "FN") if label == "present"
                  else ("FP" if c in predicted else "TN")] += 1
    complete = all(r["status"] == "ok" for r in results.values()) and not status_counts["missing"]
    per_class = {}
    for c, m in metrics.items():
        tp, fp, fn = m["TP"], m["FP"], m["FN"]
        eligible = complete and m["planned_present"] >= 50 and m["planned_absent"] >= 50 and tp + fp >= 50
        per_class[c] = {
            "counts": dict(m), "precision": proportion(tp, tp + fp), "recall": proportion(tp, tp + fn),
            "status": "EVALUABLE" if eligible else "NOT_EVALUABLE",
        }
    all_classes = all(v["status"] == "EVALUABLE" for v in per_class.values())
    macro_p = sum(v["precision"]["value"] for v in per_class.values()) / 30 if all_classes else None
    macro_r = sum(v["recall"]["value"] for v in per_class.values()) / 30 if all_classes else None
    if not complete or not all_classes or oos_n < 60:
        status = "NOT_EVALUABLE"
    else:
        passed = (macro_p >= .90 and macro_r >= .90 and oos_any / oos_n <= .05
                  and all(v["precision"]["value"] >= .80 and v["recall"]["value"] >= .80
                          for v in per_class.values()))
        status = "PASS" if passed else "FAIL"
    return {
        "scope": "frozen descriptive detector metrics only; not M-02 product acceptance",
        "detector_status": status, "fixture_only": receipt["fixture_only"],
        "planned_images": len(rows), "attempt_status_counts": dict(status_counts),
        "per_class": per_class, "macro_precision": macro_p, "macro_recall": macro_r,
        "oos_only_fpr": proportion(oos_any, oos_n) if complete else None,
        "oos_only_planned": oos_n, "oos_only_submitted": oos_submitted,
        "oos_only_false_prediction_images": oos_fp_images, "oos_only_false_image_classes": oos_fp_classes,
        "mixed_false_prediction_images": mixed_fp_images, "mixed_false_image_classes": mixed_fp_classes,
        "raw_box_count": boxes_total, "lower_confidence_same_class_overlap_flags_iou_ge_050": overlap_flags,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("pin-runtime", "audit", "freeze", "score"))
    p.add_argument("--manifest", type=Path)
    p.add_argument("--raw-root", type=Path)
    p.add_argument("--runtime", required=True, type=Path)
    p.add_argument("--checkpoint", type=Path)
    p.add_argument("--excluded", type=Path, default=HERE / "excluded-historical-sha256.txt")
    p.add_argument("--receipt", type=Path)
    p.add_argument("--predictions", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        runtime = read_json(args.runtime)
        if args.action == "pin-runtime":
            runtime_check(runtime, require_pin=False)
            if not args.output or not args.checkpoint:
                raise ValueError("--output and --checkpoint required")
            if digest(args.checkpoint) != CHECKPOINT:
                raise ValueError("checkpoint file hash does not match frozen SHA-256")
            runtime["pinned_at_utc"] = datetime.now(timezone.utc).isoformat()
            runtime["checkpoint_bytes_verified"] = True
            write_new(args.output, runtime)
            print("Runtime pin created.")
            return
        runtime_check(runtime)
        if not args.manifest or not args.raw_root:
            raise ValueError("--manifest and --raw-root required")
        rows, inventory = intake(args.manifest, args.raw_root, args.excluded, runtime["pinned_at_utc"])
        hashes = {"manifest_sha256": digest(args.manifest), "runtime_sha256": digest(args.runtime),
                  "excluded_sha256": digest(args.excluded), "checkpoint_sha256": CHECKPOINT}
        if args.action == "audit":
            print(json.dumps(inventory, indent=2))
            return
        if not args.receipt:
            raise ValueError("--receipt required")
        if args.action == "freeze":
            receipt = {**hashes, "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
                       "fixture_only": runtime["fixture_only"], "inventory": inventory}
            write_new(args.receipt, receipt)
            print("Freeze receipt created.")
            return
        if not args.predictions or not args.output:
            raise ValueError("--predictions and --output required")
        receipt = read_json(args.receipt)
        if any(receipt.get(k) != v for k, v in hashes.items()) or receipt.get("fixture_only") != runtime["fixture_only"]:
            raise ValueError("freeze receipt does not match current inputs")
        with args.predictions.open(encoding="utf-8-sig") as f:
            records = [json.loads(line) for line in f if line.strip()]
        result = score_rows(rows, records, receipt)
        result.update(hashes)
        result["predictions_sha256"] = digest(args.predictions)
        if receipt["fixture_only"]:
            result["detector_status"] = "FIXTURE_ONLY"
        write_new(args.output, result)
        print(result["detector_status"])
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as e:
        p.exit(2, "Validation failed: " + str(e) + "\n")


if __name__ == "__main__":
    main()
