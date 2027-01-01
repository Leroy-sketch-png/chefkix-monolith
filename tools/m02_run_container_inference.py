"""Run a frozen M-02 image manifest against the local authenticated AI service.

Execute this script inside the service container. The configured service key is
read in-process and is never serialized, printed, or included in exceptions.
"""

from __future__ import annotations

import csv
import json
import os
import time
import urllib.error
import urllib.request
import socket
from collections import Counter
from pathlib import Path


ROOT = Path("/tmp/m02-oi66")
THRESHOLD = 0.20
ENDPOINT = "http://127.0.0.1:8000/api/v1/ingredient-detection?confidence_threshold=0.20"
REQUEST_INTERVAL_SECONDS = 2.5


def main() -> None:
    manifest_path = ROOT / "m02_oi66_frozen_manifest_20261210.csv"
    image_dir = ROOT / "cvdf_images"
    output_path = ROOT / "detector_run.json"
    key = os.environ.get("AI_SERVICE_API_KEY")
    if not key:
        raise SystemExit("local_service_auth_not_configured")

    manifest = list(csv.DictReader(manifest_path.open(encoding="utf-8-sig", newline="")))
    records = []
    outcomes = Counter()
    for index, row in enumerate(manifest):
        image_id = row["image_id"]
        image_path = image_dir / row["file"]
        started = time.perf_counter()
        record = {
            "image_id": image_id,
            "image_sha256": row["sha256"],
            "threshold": THRESHOLD,
            "status": None,
            "request_elapsed_ms": None,
            "detector_outcome": None,
            "detections": [],
            "meta": None,
            "error_category": None,
        }
        try:
            payload = image_path.read_bytes()
            request = urllib.request.Request(
                ENDPOINT,
                data=payload,
                headers={"Content-Type": "image/jpeg", "X-AI-Service-Key": key},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                body = response.read()
                record["status"] = response.status
            record["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            parsed = json.loads(body)
            record["detections"] = parsed.get("detections") or parsed.get("data", {}).get("detections", [])
            record["meta"] = parsed.get("meta")
            record["detector_outcome"] = "empty_success" if not record["detections"] else "detections_returned"
        except urllib.error.HTTPError as exc:
            record["status"] = exc.code
            record["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            record["detector_outcome"] = "request_error"
            record["error_category"] = f"http_{exc.code}"
            exc.close()
        except TimeoutError:
            record["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            record["detector_outcome"] = "timeout"
            record["error_category"] = "client_timeout"
        except urllib.error.URLError as exc:
            record["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            record["detector_outcome"] = "timeout" if isinstance(exc.reason, (TimeoutError, socket.timeout)) else "request_error"
            record["error_category"] = "client_timeout" if record["detector_outcome"] == "timeout" else "url_error"
        except Exception as exc:
            record["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            record["detector_outcome"] = "request_error"
            # Log only the exception type, never request headers or values.
            record["error_category"] = type(exc).__name__

        outcomes[record["detector_outcome"]] += 1
        records.append(record)

        if index + 1 < len(manifest):
            time.sleep(REQUEST_INTERVAL_SECONDS)

    output_path.write_text(json.dumps({
        "threshold": THRESHOLD,
        "attempts": len(records),
        "outcome_counts": dict(sorted(outcomes.items())),
        "records": records,
    }, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "threshold": THRESHOLD,
        "attempts": len(records),
        "outcome_counts": dict(sorted(outcomes.items())),
        "output": str(output_path),
        "service_key_logged": False,
    }, indent=2))


if __name__ == "__main__":
    main()
