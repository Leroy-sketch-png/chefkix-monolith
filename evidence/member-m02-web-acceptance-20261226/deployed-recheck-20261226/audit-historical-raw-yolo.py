"""Run the app's raw YOLO box extraction on the frozen historical fixtures.

Executed inside the isolated AI image. This is not a fresh-cohort evaluation.
"""
import csv
import hashlib
import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps
from src.ml_loader import ml_loader
from src.routers.detection import _detections_from_results

manifest = Path('/tmp/m02-historical.csv')
images = Path('/tmp/m02-images')
output = Path('/tmp/m02-raw-yolo.json')
if output.exists():
    raise SystemExit('Output already exists')
with manifest.open(encoding='utf-8-sig', newline='') as handle:
    rows = sorted(csv.DictReader(handle), key=lambda row: int(row['run_order']))
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Local YOLO model unavailable')

report = {
    'recordedUtc': datetime.now(timezone.utc).isoformat(),
    'scope': 'Frozen historical fixtures, raw YOLO boxes before single-subject checks. Not fresh-cohort or web acceptance.',
    'threshold': 0.20,
    'model': getattr(ml_loader, '_yolo_model_name', None),
    'device': getattr(ml_loader, '_yolo_device', None),
    'manifestSha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
    'cases': [],
}
for row in rows:
    name = row['file']
    if Path(name).name != name:
        raise SystemExit('Invalid fixture name')
    path = images / name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != row['sha256']:
        raise SystemExit('Fixture does not match frozen manifest')
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    with redirect_stdout(io.StringIO()):
        results = list(model(image, conf=0.20, verbose=False))
    boxes = _detections_from_results(results, model)
    report['cases'].append({
        'case': row['case_id'], 'file': name, 'sha256': digest,
        'historicalTarget': row['target_class'], 'role': row['case_role'],
        'form': row['food_form'],
        'boxes': [box.model_dump() for box in boxes],
    })
output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(f'Raw YOLO diagnostic recorded {len(rows)} frozen historical cases')
