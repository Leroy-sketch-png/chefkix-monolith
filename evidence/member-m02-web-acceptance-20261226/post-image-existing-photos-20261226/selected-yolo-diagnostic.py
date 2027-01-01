"""Runs inside the isolated, pinned AI image. No private vision service is called."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import time

from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader

root = Path('/tmp/m02-selected')
rows = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
checkpoint_hash = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
if checkpoint_hash != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint hash mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Local YOLO unavailable')
names = model.names
report = {'recordedUtc': datetime.now(timezone.utc).isoformat(),
          'scope': 'Selected existing images, raw local YOLO only. Not web or cohort acceptance.',
          'imageId': 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f',
          'checkpointSha256': checkpoint_hash,
          'cases': []}
for row in rows:
    file = root / row['file']
    if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Image hash mismatch')
    with Image.open(file) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    case = {'id': row['id'], 'target': row['target'], 'sha256': row['sha256'], 'runs': []}
    for size, threshold in ((640, .20), (960, .20)):
        start = time.monotonic()
        result = model(image, imgsz=size, conf=threshold, verbose=False)
        boxes = []
        for prediction in result:
            for box in prediction.boxes:
                label = names[int(box.cls[0])]
                boxes.append({'label': label, 'confidence': round(float(box.conf[0]), 4)})
        target = [b['confidence'] for b in boxes if b['label'].casefold() == row['target'].casefold()]
        case['runs'].append({'imageSize': size, 'threshold': threshold,
                             'elapsedMs': round((time.monotonic() - start) * 1000),
                             'targetMaxConfidence': max(target) if target else None,
                             'boxes': boxes})
    report['cases'].append(case)
Path('/tmp/m02-selected-result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
