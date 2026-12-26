"""Measure read-only detection requests and retain only numeric stage metadata."""
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
import hashlib
import json
import os
import urllib.error
import urllib.request
import uuid
import argparse

base = os.environ['M02_LIVE_URL'].rstrip('/')
if not base.startswith('https://'):
    raise SystemExit('HTTPS deployment required')
parser = argparse.ArgumentParser()
parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name('live-fixtures.json'))
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
manifest = json.loads(args.manifest.read_text(encoding='utf8'))['cases']

def post(path, body, headers):
    req = urllib.request.Request(base + path, data=body, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.status, json.load(response)

status, login = post('/api/v1/auth/login', json.dumps({
    'emailOrUsername': os.environ['M02_TEST_USER'], 'password': os.environ['M02_TEST_PASSWORD'],
}).encode(), {'Content-Type': 'application/json'})
token = (login.get('data') or {}).get('accessToken')
if status != 200 or not token:
    raise SystemExit('Test login failed')

report = {'scope': 'Authenticated detection API through the deployed web. No server revision attestation. '
                    'Unattributed server time is not a direct private-provider measurement.',
          'origin': base, 'cases': []}
for trial in range(1, 4):
    for ident in ('CHICKEN-01', 'RICE-01', 'LEMON-01'):
        item = next(c for c in manifest if c['id'] == ident)
        image = (args.manifest.parent / item['file']).read_bytes()
        if hashlib.sha256(image).hexdigest() != item['sha256']:
            raise SystemExit('Fixture hash mismatch')
        boundary = 'm02-' + uuid.uuid4().hex
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="fixture.jpg"\r\n'
                'Content-Type: image/jpeg\r\n\r\n').encode() + image + f'\r\n--{boundary}--\r\n'.encode()
        row = {'id': ident, 'trial': trial}
        started = perf_counter()
        try:
            status, result = post('/api/ingredient-detection?single_ingredient=true', body, {
                'Authorization': 'Bearer ' + token, 'Content-Type': 'multipart/form-data; boundary=' + boundary,
                'Accept': 'application/json'})
            meta = result.get('meta') or {}
            speed = meta.get('speed') or {}
            numeric = {k: v for k, v in speed.items() if isinstance(v, (int, float))}
            row.update({'http': status, 'speedMs': numeric, 'model': meta.get('model'),
                        'detections': [{'name': d.get('name'), 'method': d.get('method'),
                                        'hasYoloEvidence': bool(d.get('detectorEvidence') or d.get('method') == 'yolo')}
                                       for d in (result.get('data') or {}).get('detections', [])]})
            if 'total_ms' in numeric and 'inference_ms' in numeric:
                row['serverTimeOutsideYoloInferenceMs'] = round(max(0, numeric['total_ms'] -
                    numeric['inference_ms'] - numeric.get('preprocess_ms', 0) - numeric.get('postprocess_ms', 0)), 2)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            row['error'] = type(exc).__name__
        row['requestMs'] = round((perf_counter() - started) * 1000, 2)
        report['cases'].append(row)
        report['recordedUtc'] = datetime.now(timezone.utc).isoformat()
        args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
print(json.dumps({'requests': len(report['cases']),
                  'errors': sum('error' in c for c in report['cases']),
                  'withStageTiming': sum(bool(c.get('speedMs')) for c in report['cases'])}))
