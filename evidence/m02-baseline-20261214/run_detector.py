"""Replay the frozen bounded M-02 detector cases inside the local AI container.

The runtime key is consumed only in-process and is never printed or serialized.
"""
from __future__ import annotations
import csv
import hashlib
import json
import os
import socket
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/tmp/m02-baseline-20261214')
IMAGE_DIR = ROOT / 'images'
MANIFEST = ROOT / 'frozen-manifest.csv'
RECEIPT = ROOT / 'freeze-receipt.json'
OUTPUT = ROOT / 'detector-run.json'
ENDPOINT = 'http://127.0.0.1:8000/api/v1/ingredient-detection?confidence_threshold=0.20'
THRESHOLD = 0.20
INTERVAL_SECONDS = 2.5
TIMEOUT_SECONDS = 20


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    if OUTPUT.exists():
        raise SystemExit('detector_output_already_exists')
    if not MANIFEST.is_file() or not RECEIPT.is_file():
        raise SystemExit('frozen_manifest_missing')
    receipt = json.loads(RECEIPT.read_text(encoding='utf-8-sig'))
    frozen_hash = sha256_file(MANIFEST)
    if frozen_hash != receipt.get('manifest_sha256'):
        raise SystemExit('frozen_manifest_hash_mismatch')
    key = os.environ.get('AI_SERVICE_API_KEY')
    if not key:
        raise SystemExit('local_service_auth_not_configured')
    with MANIFEST.open(encoding='utf-8-sig', newline='') as handle:
        manifest = sorted(csv.DictReader(handle), key=lambda row: int(row['run_order']))
    if len(manifest) != int(receipt.get('cases', -1)):
        raise SystemExit('case_count_does_not_match_freeze')
    records = []
    started_utc = datetime.now(timezone.utc).isoformat()
    for index, row in enumerate(manifest):
        image_path = IMAGE_DIR / row['file']
        if not image_path.is_file() or sha256_file(image_path) != row['sha256']:
            raise SystemExit(f"input_hash_mismatch:{row['case_id']}")
        started = time.perf_counter()
        record = {
            'run_order': int(row['run_order']),
            'case_id': row['case_id'],
            'file': row['file'],
            'image_sha256': row['sha256'],
            'target_class': row['target_class'],
            'target_truth': row['target_truth'],
            'threshold': THRESHOLD,
            'status': None,
            'request_elapsed_ms': None,
            'detector_outcome': None,
            'detections': [],
            'meta': None,
            'error_category': None,
        }
        try:
            payload = image_path.read_bytes()
            request = urllib.request.Request(
                ENDPOINT, data=payload,
                headers={'Content-Type': 'image/jpeg', 'X-AI-Service-Key': key},
                method='POST',
            )
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read()
                record['status'] = response.status
            parsed = json.loads(body)
            record['detections'] = parsed.get('detections') or parsed.get('data', {}).get('detections', [])
            record['meta'] = parsed.get('meta')
            record['detector_outcome'] = 'empty_success' if not record['detections'] else 'detections_returned'
        except urllib.error.HTTPError as exc:
            record['status'] = exc.code
            record['detector_outcome'] = 'request_error'
            record['error_category'] = f'http_{exc.code}'
            exc.close()
        except TimeoutError:
            record['detector_outcome'] = 'timeout'
            record['error_category'] = 'client_timeout'
        except urllib.error.URLError as exc:
            record['detector_outcome'] = 'timeout' if isinstance(exc.reason, (TimeoutError, socket.timeout)) else 'request_error'
            record['error_category'] = 'client_timeout' if record['detector_outcome'] == 'timeout' else 'url_error'
        except Exception as exc:
            record['detector_outcome'] = 'request_error'
            record['error_category'] = type(exc).__name__
        record['request_elapsed_ms'] = round((time.perf_counter() - started) * 1000, 3)
        records.append(record)
        if index + 1 < len(manifest):
            time.sleep(INTERVAL_SECONDS)
    elapsed = [r['request_elapsed_ms'] for r in records if r['request_elapsed_ms'] is not None]
    outcome_counts = {}
    for record in records:
        name = record['detector_outcome']
        outcome_counts[name] = outcome_counts.get(name, 0) + 1
    output = {
        'run_started_at_utc': started_utc,
        'run_finished_at_utc': datetime.now(timezone.utc).isoformat(),
        'runtime_scope': 'local AI container only; localhost HTTP upload to the detector route; no UI or graph request',
        'container_image_tag': 'chefkix-ai-service:m02-local-02fad9f',
        'threshold': THRESHOLD,
        'manifest_sha256': frozen_hash,
        'attempts': len(records),
        'outcome_counts': dict(sorted(outcome_counts.items())),
        'request_elapsed_ms_summary': {
            'n': len(elapsed), 'min': min(elapsed) if elapsed else None,
            'median': statistics.median(elapsed) if elapsed else None,
            'max': max(elapsed) if elapsed else None,
        },
        'service_key_logged': False,
        'records': records,
    }
    OUTPUT.write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'attempts': len(records), 'outcome_counts': output['outcome_counts'],
        'request_elapsed_ms_summary': output['request_elapsed_ms_summary'],
        'output': str(OUTPUT), 'service_key_logged': False,
    }, indent=2))


if __name__ == '__main__':
    main()
