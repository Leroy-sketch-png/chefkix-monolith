"""Check detection lineage for the same historical fixtures used in the web UI."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import json
import os
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[3]
IMAGES = ROOT / 'evidence/m02-baseline-20261214/images'
BASE = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
OUT = Path(__file__).with_name('web-fixture-lineage-20261226.json')


def post(path, data, headers):
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.status, json.load(response)


try:
    status, login = post('/api/v1/auth/login', json.dumps({
        'emailOrUsername': os.environ['M02_TEST_USER'], 'password': os.environ['M02_TEST_PASSWORD'],
    }).encode(), {'Content-Type': 'application/json'})
    token = login.get('data', {}).get('accessToken')
    if status != 200 or not token:
        raise SystemExit('Test login did not return an access token')
except urllib.error.HTTPError as error:
    raise SystemExit(f'Test login failed with HTTP {error.code}') from None

cases = []
for name, filename in [('chicken', 'chicken_raw_slices.jpg'), ('rice', 'rice_bowl_raw.jpg'),
                       ('lemon', 'lemon_cut_marble.jpg'), ('butter', 'oos_butter.jpg')]:
    image = (IMAGES / filename).read_bytes()
    boundary = 'm02-' + uuid.uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="fixture.jpg"\r\n'
            'Content-Type: image/jpeg\r\n\r\n').encode() + image + f'\r\n--{boundary}--\r\n'.encode()
    started = perf_counter()
    status, result = post('/api/ingredient-detection?single_ingredient=true', body, {
        'Authorization': 'Bearer ' + token, 'Content-Type': 'multipart/form-data; boundary=' + boundary,
        'Accept': 'application/json',
    })
    elapsed = round((perf_counter() - started) * 1000)
    meta = result.get('meta') or {}
    detections = (result.get('data') or {}).get('detections') or []
    cases.append({'case': name, 'imageSha256': sha256(image).hexdigest(), 'http': status,
        'requestMs': elapsed, 'model': meta.get('model'),
        'detections': [{'name': d.get('name'), 'confidence': d.get('confidence'), 'method': d.get('method'),
                        'detectorEvidence': d.get('detectorEvidence'),
                        'hasMatchingYoloEvidence': bool(
                            (ev := d.get('detectorEvidence') or {}).get('method') == 'yolo'
                            and (ev.get('name') or '').casefold() == (d.get('name') or '').casefold()
                            and (ev.get('boundingBox') or {}).get('width', 0) > 0
                            and (ev.get('boundingBox') or {}).get('height', 0) > 0)}
                       for d in detections]})

report = {'recordedUtc': datetime.now(timezone.utc).isoformat(),
          'scope': 'Authenticated API replay of the historical images used in the web UI. Request time is not UI latency. No deployed SHA attestation.',
          'cases': cases}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print(json.dumps(cases, ensure_ascii=False))
