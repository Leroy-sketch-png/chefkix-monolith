"""Score a frozen M-02 manifest. This does not establish source permission or run inference."""

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from m02_score_local_diagnostic import CLASSES

CHECKPOINT = "06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f"
PROTOCOL = "cc9e73a39842efd446c122965f56cd6118c9d0e6112eee92a63b2d72e1330cf0"
HASH = re.compile(r"[0-9a-f]{64}")
IMAGE_ID = re.compile(r"(?:m02-[0-9a-f]{16}|synthetic-[a-z0-9-]{1,48})")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def instant(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be an ISO 8601 string with offset")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include an offset")
    return parsed.astimezone(timezone.utc)


def boolean(value):
    if value not in ("true", "false"):
        raise ValueError("CSV booleans must be true or false")
    return value == "true"


def proportion(n, d):
    if not d:
        return {"numerator": n, "denominator": d, "value": None, "wilson95": None}
    z = 1.959963984540054
    p = n / d
    scale = 1 + z * z / d
    center = (p + z * z / (2 * d)) / scale
    half = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / scale
    return {"numerator": n, "denominator": d, "value": p,
            "wilson95": [max(0, center - half), min(1, center + half)]}


def load_manifest(path, frozen_at, fixture):
    images, hashes, groups = {}, set(), set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"image_id", "sha256", "capture_group_id", "representative_selected",
                    "oos_target_verified", "label_freeze_utc"}
        required.update("truth_" + c.replace(" ", "_") for c in CLASSES)
        if not required <= set(reader.fieldnames or []):
            raise ValueError("manifest missing required columns")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("duplicate manifest column")
        for row in reader:
            ident, sha, group = row["image_id"], row["sha256"], row["capture_group_id"]
            if not IMAGE_ID.fullmatch(ident) or ident.startswith("synthetic-") != fixture:
                raise ValueError("invalid image ID or fixture mode mismatch")
            if not HASH.fullmatch(sha) or not group or not boolean(row["representative_selected"]):
                raise ValueError("invalid hash, group or unselected representative")
            if ident in images or sha in hashes or group in groups:
                raise ValueError("duplicate image, bytes or capture group")
            if instant(row["label_freeze_utc"]) > frozen_at:
                raise ValueError("labels frozen after receipt")
            labels = {c: row["truth_" + c.replace(" ", "_")] for c in CLASSES}
            if not set(labels.values()) <= {"present", "absent", "unknown"}:
                raise ValueError("invalid class label")
            oos = boolean(row["oos_target_verified"])
            images[ident] = {"sha": sha, "labels": labels, "oos": oos,
                             "oos_only": oos and set(labels.values()) == {"absent"}}
            hashes.add(sha)
            groups.add(group)
    if not images:
        raise ValueError("empty manifest")
    return images


def score(manifest_path, receipt, events):
    """One event per planned image. Missing and failed requests remain visible."""
    if receipt.get("checkpoint_sha256") != CHECKPOINT or receipt.get("protocol_sha256") != PROTOCOL:
        raise ValueError("checkpoint or protocol differs from frozen protocol")
    if receipt.get("confidence") != 0.20:
        raise ValueError("confidence must be 0.20")
    if receipt.get("manifest_sha256") != digest(manifest_path):
        raise ValueError("manifest hash mismatch")
    runtime = receipt.get("runtime_fingerprint_sha256", "")
    if not isinstance(runtime, str) or not HASH.fullmatch(runtime):
        raise ValueError("runtime fingerprint hash required")
    fixture = receipt.get("fixture_only")
    if not isinstance(fixture, bool):
        raise ValueError("explicit fixture_only required")
    frozen_at = instant(receipt["frozen_at_utc"])
    images = load_manifest(manifest_path, frozen_at, fixture)
    observed = {}
    for event in events:
        ident = event.get("image_id")
        if ident not in images or ident in observed:
            raise ValueError("unknown or duplicate event image")
        if (event.get("image_sha256") != images[ident]["sha"]
                or event.get("manifest_sha256") != receipt["manifest_sha256"]
                or event.get("checkpoint_sha256") != CHECKPOINT
                or event.get("runtime_fingerprint_sha256") != runtime
                or event.get("confidence") != 0.20):
            raise ValueError("event binding differs from freeze")
        if instant(event["started_utc"]) < frozen_at:
            raise ValueError("inference started before freeze")
        status = event.get("detector_status")
        disposition = event.get("disposition")
        if status not in {"success", "request_error", "timeout"}:
            raise ValueError("invalid detector status")
        if disposition not in {"normal", "abstention", "withheld", "request_error", "timeout"}:
            raise ValueError("invalid disposition")
        predicted = event.get("predicted_classes")
        if status == "success":
            if (not isinstance(predicted, list) or not all(isinstance(c, str) for c in predicted)
                    or not set(predicted) <= set(CLASSES)):
                raise ValueError("successful response requires explicit supported predictions")
            boxes = event.get("box_count")
            if isinstance(boxes, bool) or not isinstance(boxes, int) or boxes < len(set(predicted)):
                raise ValueError("successful response requires a valid box count")
            if not predicted and boxes != 0:
                raise ValueError("boxes without predicted classes")
        elif predicted is not None or event.get("box_count") is not None:
            raise ValueError("failed response cannot be scored as an empty prediction")
        observed[ident] = event

    counts = {c: Counter() for c in CLASSES}
    statuses, dispositions = Counter(), Counter()
    oos_total = oos_fp = mixed_total = mixed_fp = mixed_fp_cells = boxes = 0
    all_oos_total = all_oos_observed = all_oos_fp = all_oos_fp_cells = 0
    empty_successes = positive_empty_successes = 0
    for ident, image in images.items():
        event = observed.get(ident)
        status = event["detector_status"] if event else "missing"
        statuses[status] += 1
        if event:
            dispositions[event["disposition"]] += 1
        predictions = set(event["predicted_classes"]) if status == "success" else None
        if predictions is not None:
            boxes += event["box_count"]
            if not predictions:
                empty_successes += 1
                positive_empty_successes += "present" in image["labels"].values()
        mixed = image["oos"] and "present" in image["labels"].values()
        oos_total += image["oos_only"]
        mixed_total += mixed
        all_oos_total += image["oos"]
        if image["oos"] and predictions is not None:
            all_oos_observed += 1
            false = sum(image["labels"][c] == "absent" for c in predictions)
            all_oos_fp += bool(false)
            all_oos_fp_cells += false
        if predictions is not None and image["oos_only"] and predictions:
            oos_fp += 1
        if predictions is not None and mixed:
            false = sum(image["labels"][c] == "absent" for c in predictions)
            mixed_fp += bool(false)
            mixed_fp_cells += false
        for c, label in image["labels"].items():
            cell = counts[c]
            cell["frozen_" + label] += 1
            if predictions is None:
                cell["unobserved_" + label] += 1
            elif label == "unknown":
                cell["unknown_predictions"] += c in predictions
            elif label == "present":
                cell["tp" if c in predictions else "fn"] += 1
            elif c in predictions:
                cell["fp"] += 1
            else:
                cell["tn"] += 1

    per_class = {}
    for c, n in counts.items():
        tp, fp, fn = n["tp"], n["fp"], n["fn"]
        reasons = []
        if n["frozen_present"] < 50:
            reasons.append("fewer_than_50_positives")
        if n["frozen_absent"] < 50:
            reasons.append("fewer_than_50_verified_negatives")
        if tp + fp < 50:
            reasons.append("fewer_than_50_known_predicted_positives")
        if n["unobserved_present"] or n["unobserved_absent"]:
            reasons.append("unobserved_known_labels")
        per_class[c] = {
            "counts": dict(n), "precision": proportion(tp, tp + fp),
            "recall": proportion(tp, tp + fn), "not_evaluable_reasons": reasons,
        }
    all_classes = all(not r["not_evaluable_reasons"] for r in per_class.values())
    def exact(metric):
        return sum((Fraction(r[metric]["numerator"], r[metric]["denominator"])
                    for r in per_class.values()), Fraction()) / len(CLASSES)
    macro_p = exact("precision") if all_classes else None
    macro_r = exact("recall") if all_classes else None
    incomplete = any(statuses[s] for s in ("missing", "request_error", "timeout"))
    # A withheld UI result is not a detector failure, but remains in disposition counts.
    ui_failure = any(dispositions[s] for s in ("request_error", "timeout"))
    oos_observed = sum(1 for ident, image in images.items() if image["oos_only"]
                       and observed.get(ident, {}).get("detector_status") == "success")
    oos_fpr = proportion(oos_fp, oos_total) if oos_observed == oos_total else None
    evaluable = all_classes and oos_total >= 60 and not incomplete and not ui_failure
    gates = None if not evaluable else {
        "macro_precision": macro_p >= Fraction(9, 10), "macro_recall": macro_r >= Fraction(9, 10),
        "every_class_precision_recall": all(
            r[m]["numerator"] * 5 >= r[m]["denominator"] * 4
            for r in per_class.values() for m in ("precision", "recall")),
        "oos_only_fpr": oos_fp * 20 <= oos_total,
    }
    return {
        "fixture_only": fixture, "scope": "descriptive_scoring_only_source_admission_not_verified",
        "status": "NOT_EVALUABLE" if gates is None else ("THRESHOLDS_MET" if all(gates.values()) else "THRESHOLDS_NOT_MET"),
        "planned_images": len(images), "detector_status_counts": dict(statuses),
        "disposition_counts": dict(dispositions), "successful_box_count": boxes,
        "successful_empty_responses": empty_successes,
        "successful_empty_responses_with_positive_label": positive_empty_successes,
        "macro_precision": float(macro_p) if macro_p is not None else None,
        "macro_recall": float(macro_r) if macro_r is not None else None, "gates": gates,
        "oos_only": {"planned": oos_total, "successful": oos_observed,
                     "false_positive_images_observed": oos_fp, "fpr": oos_fpr},
        "mixed_oos": {"planned": mixed_total, "false_positive_images_observed": mixed_fp,
                      "false_positive_image_class_observations": mixed_fp_cells},
        "all_oos": {"planned": all_oos_total, "successful": all_oos_observed,
                    "false_positive_images_observed": all_oos_fp,
                    "false_positive_image_class_observations": all_oos_fp_cells},
        "per_class": per_class,
        "limitations": ["No source, rights, blind-label or deduplication evidence is authenticated here.",
                        "Box overlap and localization require a separate diagnostic.",
                        "Thresholds describe this cohort only; no training independence or product acceptance claim."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--events", required=True, help="JSONL, one detector attempt per image")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    with Path(args.events).open(encoding="utf-8-sig") as stream:
        result = score(args.manifest, receipt, (json.loads(line) for line in stream if line.strip()))
    Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
