"""Offline diagnostic on selected existing test-split images in a pinned AI image."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader

root = Path('/tmp/m02-roboflow')
rows = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
if digest != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint hash mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Local detector unavailable')

def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    intersection = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    union = max(0, ax2-ax1) * max(0, ay2-ay1) + max(0, bx2-bx1) * max(0, by2-by1) - intersection
    return intersection / union if union else 0

results = []
for row in rows:
    path = root / row['file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Image hash mismatch')
    with Image.open(path) as original:
        orientation = original.getexif().get(274, 1)
        image = ImageOps.exif_transpose(original).convert('RGB')
    predictions = model(image, imgsz=640, conf=0.20, verbose=False)
    matches = []
    for prediction in predictions:
        for box in prediction.boxes:
            if str(model.names[int(box.cls[0])]).casefold() != row['target'].casefold():
                continue
            coords = [float(v) for v in box.xyxyn[0].tolist()]
            overlap = max((iou(coords, b) for b in row['boxes']), default=0) if orientation == 1 else None
            matches.append({'confidence': round(float(box.conf[0]), 4),
                            'iou': round(overlap, 6) if overlap is not None else None,
                            'meetsIoU50': overlap >= .5 if overlap is not None else None})
    results.append({'case': row['id'], 'target': row['target'],
                    'orientation': orientation, 'matchingBoxes': matches})
out = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'checkpointSha256': digest,
       'scope': 'Existing annotated test-split sample. No verified independence or adjudication.',
       'imageSize': 640, 'confidenceThreshold': 0.20, 'cases': results}
Path('/tmp/m02-roboflow-result.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf8')
