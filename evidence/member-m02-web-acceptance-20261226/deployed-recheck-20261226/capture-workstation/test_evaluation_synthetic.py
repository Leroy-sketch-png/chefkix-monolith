"""Explicit synthetic-only Docker integration test. Never produces cohort evidence."""
import csv
import json
import struct
import tempfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

import run_evaluation as evaluator


def test_pipeline():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

    with tempfile.TemporaryDirectory(prefix="m02-synthetic-pipeline-") as tmp:
        root = Path(tmp)
        data, output = root / "data", root / "output"
        (data / "exports").mkdir(parents=True)
        output.mkdir()
        raw = data / "synthetic.png"
        raw.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 64, 64, 8, 2, 0, 0, 0))
                        + chunk(b"IDAT", zlib.compress((b"\x00" + b"\x22\x44\x66" * 64) * 64))
                        + chunk(b"IEND", b""))
        runtime = evaluator.cohort.read_json(evaluator.PROTOCOL / "local-cpu-runtime-pinned.json")
        runtime["fixture_only"] = True
        (data / "fixture-runtime.json").write_text(json.dumps(runtime), encoding="utf-8")
        now = datetime.now(timezone.utc).isoformat()
        row = {"image_id": "synthetic-only", "sha256": evaluator.cohort.digest(raw),
               "local_file_token": raw.name, "capture_group_id": "synthetic-only",
               "capture_source_type": "original_capture", "source_use_status": "permitted",
               "source_use_basis_ref": "synthetic-fixture-only", "capture_origin": "synthetic-fixture-only",
               "representative_selected": "yes", "near_duplicate_review_status": "reviewed",
               "labeler_blind_to_predictions": "yes", "adjudication_status": "independently_reviewed",
               "labeler_token": "fixture-a", "reviewer_token": "fixture-b", "form_scope": "supported_raw",
               "capture_datetime_iso8601_with_offset": now, "label_freeze_utc": now}
        row.update({evaluator.cohort.truth_column(c): "present" if c == "apple" else "absent"
                    for c in evaluator.cohort.CLASSES})
        with (data / "exports/fixture.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
        common = ["--runtime", "/data/fixture-runtime.json", "--manifest", "/data/exports/fixture.csv",
                  "--raw-root", "/data", "--excluded", "/protocol/excluded-historical-sha256.txt"]
        commands = [
            ["/protocol/m02_fresh_cohort.py", "freeze", *common, "--receipt", "/tmp/m02-out/freeze.json"],
            ["/protocol/run_local_yolo.py", "run", *common, "--checkpoint", "/app/models/yolov8_food_ingredients.pt",
             "--receipt", "/tmp/m02-out/freeze.json", "--output", "/tmp/m02-out/predictions.jsonl"],
            ["/protocol/m02_fresh_cohort.py", "score", *common, "--receipt", "/tmp/m02-out/freeze.json",
             "--predictions", "/tmp/m02-out/predictions.jsonl", "--output", "/tmp/m02-out/scores.json"],
        ]
        code = ("import pathlib,subprocess,sys;pathlib.Path('/tmp/m02-out').mkdir();commands=" + repr(commands) +
                ";[subprocess.run([sys.executable,*c],check=True) for c in commands]")
        evaluator.in_container(evaluator.check_image(), code, data=data, output=output, timeout=300)
        scores = evaluator.cohort.read_json(output / "scores.json")
        assert scores["fixture_only"] and scores["detector_status"] == "FIXTURE_ONLY"
        assert scores["attempt_status_counts"].get("ok") == 1
        print("Synthetic pipeline passed; all temporary inputs and results removed.")


if __name__ == "__main__":
    test_pipeline()
