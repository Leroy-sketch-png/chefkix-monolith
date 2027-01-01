"""Score local M-02 image-class outcomes against the pre-inference label freeze."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "evidence" / "local-only" / "m02-diagnostic-20261210"
CLASSES = [
    "apple", "banana", "beef", "bell pepper", "cabbage", "carrot", "chicken", "chili",
    "crab", "egg", "eggplant", "garlic", "ginger", "jalapeno", "kiwi", "lemon", "lettuce",
    "mango", "mushroom", "onion", "oyster", "pea", "pork", "potato", "rice", "salmon",
    "shrimp", "spinach", "tofu", "tomato",
]


def iou(a: dict, b: dict) -> float:
    ax, ay, aw, ah = (a["x"], a["y"], a["width"], a["height"])
    bx, by, bw, bh = (b["x"], b["y"], b["width"], b["height"])
    left, top = max(ax, bx), max(ay, by)
    right, bottom = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    union = aw * ah + bw * bh - intersection
    return intersection / union if union > 0 else 0.0


def main() -> None:
    image_manifest = {r["image_id"]: r for r in csv.DictReader((ROOT / "m02_oi66_frozen_manifest_20261210.csv").open(encoding="utf-8-sig", newline=""))}
    truth: dict[tuple[str, str], dict] = {}
    for row in csv.DictReader((ROOT / "m02_oi66_frozen_label_matrix_20261210.csv").open(encoding="utf-8-sig", newline="")):
        truth[(row["image_id"], row["class_name"])] = row
    run = json.loads((ROOT / "detector_run.json").read_text(encoding="utf-8"))
    records = {r["image_id"]: r for r in run["records"]}

    per_class = {c: Counter() for c in CLASSES}
    false_predictions = []
    misses = []
    unknown_predictions = []
    oos_predictions = []
    no_suggestion = []
    failures = []
    duplicate_flags = []
    total_boxes = 0

    for image_id, manifest_row in image_manifest.items():
        record = records[image_id]
        detections = record.get("detections", [])
        outcome = record.get("detector_outcome")
        if outcome in {"timeout", "request_error"}:
            failures.append({"image_id": image_id, "image_sha256": manifest_row["sha256"], "outcome": outcome, "status": record.get("status"), "error_category": record.get("error_category"), "elapsed_ms": record.get("request_elapsed_ms")})
            continue

        total_boxes += len(detections)
        class_boxes: dict[str, list[dict]] = defaultdict(list)
        for detection in detections:
            name = str(detection.get("name", "")).strip().lower()
            if name in per_class:
                class_boxes[name].append(detection)
        predicted = set(class_boxes)
        if not detections:
            no_suggestion.append(image_id)

        if manifest_row["form_scope"] == "OOS_FORM" and predicted:
            oos_predictions.append({"image_id": image_id, "predicted_classes": sorted(predicted), "classes": [{"name": d.get("name"), "confidence": d.get("confidence")} for d in detections]})

        for class_name, boxes in class_boxes.items():
            boxes = sorted(boxes, key=lambda d: float(d.get("confidence", 0)), reverse=True)
            for i, higher in enumerate(boxes):
                for lower in boxes[i + 1 :]:
                    box_a = higher.get("boundingBox", {})
                    box_b = lower.get("boundingBox", {})
                    if box_a and box_b and iou(box_a, box_b) >= 0.50:
                        duplicate_flags.append({"image_id": image_id, "class_name": class_name, "higher_confidence": higher.get("confidence"), "lower_confidence": lower.get("confidence"), "iou": round(iou(box_a, box_b), 4)})

        if manifest_row["form_scope"] != "IN_SCOPE_RAW":
            continue
        for class_name in CLASSES:
            label = truth[(image_id, class_name)]["truth_status"]
            was_predicted = class_name in predicted
            counts = per_class[class_name]
            if label == "PRESENT":
                counts["positive_images"] += 1
                if was_predicted:
                    counts["tp"] += 1
                else:
                    counts["fn"] += 1
                    misses.append({"image_id": image_id, "image_sha256": manifest_row["sha256"], "class_name": class_name})
            elif label == "ABSENT":
                counts["verified_negative_images"] += 1
                if was_predicted:
                    counts["fp"] += 1
                    false_predictions.append({"image_id": image_id, "image_sha256": manifest_row["sha256"], "class_name": class_name, "confidences": [d.get("confidence") for d in class_boxes[class_name]]})
            else:
                counts["unknown_images"] += 1
                if was_predicted:
                    unknown_predictions.append({"image_id": image_id, "class_name": class_name, "confidences": [d.get("confidence") for d in class_boxes[class_name]]})

    scored = {}
    evaluable_classes = 0
    for class_name, counts in per_class.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        precision_denom, recall_denom = tp + fp, tp + fn
        counts_out = dict(counts)
        counts_out["precision"] = round(tp / precision_denom, 6) if precision_denom else None
        counts_out["recall"] = round(tp / recall_denom, 6) if recall_denom else None
        counts_out["acceptance_sample_minimum_met"] = counts["positive_images"] >= 50 and counts["verified_negative_images"] >= 50 and precision_denom >= 50
        if counts_out["acceptance_sample_minimum_met"]:
            evaluable_classes += 1
        scored[class_name] = counts_out

    oos_attempts = [image_id for image_id, row in image_manifest.items() if row["form_scope"] == "OOS_FORM"]
    summary = {
        "protocol": "M-02 2026-12-10 local descriptive diagnostic",
        "threshold": 0.20,
        "attempts_expected": len(image_manifest),
        "attempts_received": len(run["records"]),
        "detector_outcomes": run["outcome_counts"],
        "known_label_image_class_counts": {"tp": sum(c["tp"] for c in per_class.values()), "fp": sum(c["fp"] for c in per_class.values()), "fn": sum(c["fn"] for c in per_class.values())},
        "oos_form_images_submitted": len(oos_attempts),
        "oos_form_images_with_any_supported_prediction": len(oos_predictions),
        "oos_form_fpr_descriptive": round(len(oos_predictions) / len(oos_attempts), 6) if oos_attempts else None,
        "images_with_empty_success": len(no_suggestion),
        "request_failures_or_timeouts": len(failures),
        "images_with_at_least_one_same_class_iou_ge_0_50_flag": len({r["image_id"] for r in duplicate_flags}),
        "same_class_iou_ge_0_50_box_pair_flags": len(duplicate_flags),
        "raw_detection_box_count": total_boxes,
        "unknown_class_predictions_not_scored_as_fp": len(unknown_predictions),
        "classes_meeting_full_sample_minimum": evaluable_classes,
        "full_30_class_acceptance_evaluable": evaluable_classes == len(CLASSES) and not failures,
        "full_30_class_acceptance_status": "NOT_EVALUABLE_DIAGNOSTIC_COHORT_BELOW_FROZEN_SAMPLE_MINIMUMS",
        "source_train_independence": "UNKNOWN",
        "per_class": scored,
        "false_predictions": false_predictions,
        "misses": misses,
        "unknown_predictions": unknown_predictions,
        "oos_form_predictions": oos_predictions,
        "timeouts_and_failures": failures,
        "same_class_overlap_flags": duplicate_flags,
        "latency_scope": "AI-service HTTP request only; this is not photo-to-visible-UI latency",
    }
    out = ROOT / "m02_oi66_diagnostic_report.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    compact = {k: summary[k] for k in ("attempts_expected", "attempts_received", "detector_outcomes", "known_label_image_class_counts", "oos_form_images_submitted", "oos_form_images_with_any_supported_prediction", "images_with_empty_success", "request_failures_or_timeouts", "same_class_iou_ge_0_50_box_pair_flags", "raw_detection_box_count", "classes_meeting_full_sample_minimum", "full_30_class_acceptance_status", "source_train_independence", "latency_scope")}
    print(json.dumps({"report": str(out), **compact}, indent=2))


if __name__ == "__main__":
    main()
