"""Run the frozen M-02 cohort through a pinned local YOLO model. No network calls.

This is an offline detector diagnostic. It cannot certify the deployed web flow.
Read FRESH-COHORT.md and LOCAL-YOLO.md before use.
"""
import argparse
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import m02_fresh_cohort as cohort


def describe(source_revision, fixture_only=False):
    if not re.fullmatch(r"[0-9a-f]{40}", source_revision):
        raise ValueError("source revision must be a full lowercase Git commit")
    versions = {"python": platform.python_version(), "platform": platform.platform()}
    for package in ("ultralytics", "torch", "torchvision", "Pillow", "numpy", "opencv-python"):
        versions[package] = importlib.metadata.version(package)
    return {
        "checkpoint_sha256": cohort.CHECKPOINT,
        "class_order": list(cohort.CLASSES),
        "confidence_threshold": 0.20,
        "source_revision": source_revision,
        "endpoint": "local-offline://ultralytics-yolov8",
        "preprocessing": {"image": "PIL EXIF transpose then RGB", "imgsz": 640,
                          "rect": True, "device": "cpu"},
        "nms": {"iou": 0.7, "agnostic_nms": False, "max_det": 300},
        "runtime_versions": versions,
        "runner_sha256": cohort.digest(Path(__file__)),
        "scorer_sha256": cohort.digest(Path(cohort.__file__)),
        "fixture_only": fixture_only,
    }


def validate_inputs(args):
    runtime = cohort.read_json(args.runtime)
    cohort.runtime_check(runtime)
    expected = describe(runtime["source_revision"], runtime["fixture_only"])
    if any(runtime.get(k) != v for k, v in expected.items()):
        raise ValueError("runtime differs from this local runner or installed versions")
    if cohort.digest(args.checkpoint) != cohort.CHECKPOINT:
        raise ValueError("checkpoint bytes do not match the frozen SHA-256")
    rows, _ = cohort.intake(args.manifest, args.raw_root, args.excluded, runtime["pinned_at_utc"])
    receipt = cohort.read_json(args.receipt)
    hashes = {"manifest_sha256": cohort.digest(args.manifest),
              "runtime_sha256": cohort.digest(args.runtime),
              "excluded_sha256": cohort.digest(args.excluded),
              "checkpoint_sha256": cohort.CHECKPOINT}
    if any(receipt.get(k) != v for k, v in hashes.items()) or receipt.get("fixture_only") != runtime["fixture_only"]:
        raise ValueError("freeze receipt does not match current inputs")
    if cohort.instant(receipt["frozen_at_utc"]) < cohort.instant(runtime["pinned_at_utc"]):
        raise ValueError("freeze receipt predates runtime pin")
    return rows, receipt


def extract_boxes(results, names):
    boxes = []
    for result in results:
        if result.boxes is None:
            raise ValueError("model returned no box collection")
        for box in result.boxes:
            class_id = float(box.cls[0])
            if not class_id.is_integer() or not 0 <= class_id < len(names):
                raise ValueError("invalid model class index")
            x1, y1, x2, y2 = (float(v) for v in box.xyxyn[0].tolist())
            item = {"class": names[int(class_id)], "confidence": float(box.conf[0]),
                    "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1}
            cohort.box_check(item)
            boxes.append(item)
    return boxes


def write_predictions(rows, receipt, raw_root, output, infer):
    root = Path(raw_root).resolve()
    # A new file preserves every attempt, including failures, without overwriting prior runs.
    with Path(output).open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            path = (root / row["local_file_token"]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("image path changed after intake")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != row["sha256"].lower():
                raise ValueError("image bytes changed after intake")
            started = datetime.now(timezone.utc).isoformat()
            if cohort.instant(started) < cohort.instant(receipt["frozen_at_utc"]):
                raise ValueError("inference predates freeze")
            tick = time.perf_counter()
            record = {"image_id": row["image_id"], "image_sha256": row["sha256"].lower(),
                      "manifest_sha256": receipt["manifest_sha256"],
                      "runtime_sha256": receipt["runtime_sha256"],
                      "checkpoint_sha256": cohort.CHECKPOINT, "inference_started_utc": started}
            try:
                boxes = infer(data)
                for box in boxes:
                    cohort.box_check(box)
                record.update(status="ok", boxes=boxes)
            except Exception as exc:
                record.update(status="error", boxes=[], error_type=type(exc).__name__)
            record["local_elapsed_ms"] = round((time.perf_counter() - tick) * 1000, 2)
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()


def run(args):
    rows, receipt = validate_inputs(args)
    if args.output.exists():
        raise ValueError("output already exists")
    # Keep Ultralytics settings isolated from the user's normal configuration.
    with tempfile.TemporaryDirectory(prefix="m02-yolo-") as config:
        os.environ["YOLO_CONFIG_DIR"] = config
        os.environ["YOLO_AUTOINSTALL"] = "false"
        from PIL import Image, ImageOps
        from ultralytics import YOLO
        model = YOLO(str(args.checkpoint.resolve()))
        names = model.names
        if isinstance(names, dict):
            names = [names[i] for i in range(len(names))]
        if list(names) != list(cohort.CLASSES):
            raise ValueError("loaded model class order differs from the frozen order")

        def infer(data):
            with Image.open(io.BytesIO(data)) as raw:
                image = ImageOps.exif_transpose(raw).convert("RGB")
            results = model(image, conf=0.20, imgsz=640, rect=True, device="cpu",
                            iou=0.7, agnostic_nms=False, max_det=300, verbose=False)
            return extract_boxes(results, names)

        write_predictions(rows, receipt, args.raw_root, args.output, infer)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    desc = commands.add_parser("describe")
    desc.add_argument("--source-revision", required=True)
    desc.add_argument("--fixture-only", action="store_true")
    desc.add_argument("--output", type=Path, required=True)
    execute = commands.add_parser("run")
    for name in ("runtime", "checkpoint", "manifest", "raw-root", "receipt", "output"):
        execute.add_argument("--" + name, type=Path, required=True)
    execute.add_argument("--excluded", type=Path, default=cohort.HERE / "excluded-historical-sha256.txt")
    args = parser.parse_args()
    try:
        if args.action == "describe":
            cohort.write_new(args.output, describe(args.source_revision, args.fixture_only))
        else:
            run(args)
    except (ValueError, KeyError, TypeError, OSError, ImportError) as exc:
        parser.exit(2, "Local YOLO run failed: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
