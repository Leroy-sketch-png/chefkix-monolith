"""Network-isolated YOLO inference for a frozen, de-identified test manifest."""
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
import hashlib
import json

from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader

root = Path('/tmp/m02-full-test')
rows = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
if digest != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Detector unavailable')
results = []
for row in rows:
    file = root / row['file']
    if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Image hash mismatch')
    with Image.open(file) as original:
        orientation = original.getexif().get(274, 1)
        image = ImageOps.exif_transpose(original).convert('RGB')
    started = perf_counter()
    predictions = model(image, imgsz=640, conf=0.20, verbose=False)
    elapsed = round((perf_counter() - started) * 1000, 2)
    boxes = []
    for prediction in predictions:
        for box in prediction.boxes:
            boxes.append({'label': str(model.names[int(box.cls[0])]).casefold(),
                          'confidence': round(float(box.conf[0]), 6),
                          'box': [round(float(v), 6) for v in box.xyxyn[0].tolist()]})
    results.append({'id': row['id'], 'sha256': row['sha256'], 'orientation': orientation,
                    'annotations': row['annotations'], 'otherAnnotationCount': row['otherAnnotationCount'],
                    'predictions': boxes, 'inferenceMs': elapsed})
out = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'checkpointSha256': digest,
       'imageSize': 640, 'confidenceThreshold': 0.20,
       'scope': 'Existing test-split annotations only; no independent human adjudication or checkpoint lineage.',
       'cases': results}
(Path('/tmp') / 'm02-full-test-result.json').write_text(json.dumps(out, separators=(',', ':')) + '\n', encoding='utf8')
