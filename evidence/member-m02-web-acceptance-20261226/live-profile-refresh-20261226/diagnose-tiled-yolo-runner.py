"""Exploratory local YOLO tile diagnostic. Does not change the serving pipeline."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import time

from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader

root = Path('/tmp/m02-tiled')
manifest = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
if digest != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Local detector unavailable')

def boxes(image, bounds):
    left, top, right, bottom = bounds
    width, height = image.size
    started = time.monotonic()
    predictions = model(image.crop(bounds), imgsz=640, conf=.20, verbose=False)
    found = []
    for prediction in predictions:
        for box in prediction.boxes:
            x1, y1, x2, y2 = (float(v) for v in box.xyxyn[0].tolist())
            found.append({'label': str(model.names[int(box.cls[0])]),
                          'confidence': round(float(box.conf[0]), 4),
                          'box': [round((left + x1*(right-left))/width, 5),
                                  round((top + y1*(bottom-top))/height, 5),
                                  round((left + x2*(right-left))/width, 5),
                                  round((top + y2*(bottom-top))/height, 5)]})
    return found, round((time.monotonic() - started)*1000)

cases = []
for item in manifest:
    path = root / item['file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Image mismatch')
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    w, h = image.size
    if min(w, h) < 32:
        raise SystemExit('Image too small')
    base, base_ms = boxes(image, (0, 0, w, h))
    tiles, tile_ms = [], 0
    for y0, y1 in ((0, .60), (.40, 1)):
        for x0, x1 in ((0, .60), (.40, 1)):
            found, elapsed = boxes(image, (int(x0*w), int(y0*h), int(x1*w), int(y1*h)))
            tiles.extend(found)
            tile_ms += elapsed
    cases.append({'id': item['id'], 'target': item['target'], 'fullFrameMs': base_ms,
                  'fourTilesMs': tile_ms, 'fullFrameBoxes': base, 'tileBoxes': tiles})
out = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'checkpointSha256': digest,
       'scope': 'Exploratory existing-image diagnostic. Fixed 0.20 confidence and 640 input. '
                'Four overlapping 60% crops. No independent labels or web latency claim.',
       'cases': cases}
Path('/tmp/m02-tiled-result.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf8')
