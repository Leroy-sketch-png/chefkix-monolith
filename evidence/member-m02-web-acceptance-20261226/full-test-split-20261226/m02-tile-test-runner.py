"""Compare full-frame YOLO with full-frame plus four mapped crops, offline."""
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone
import hashlib
import json

from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader

root = Path('/tmp/m02-tiles')
rows = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
if digest != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Detector unavailable')

def predict(image, bounds):
    x0, y0, x1, y1 = bounds
    w, h = image.size
    result = model(image.crop(bounds), imgsz=640, conf=.20, verbose=False)
    boxes = []
    for prediction in result:
        for box in prediction.boxes:
            a, b, c, d = (float(v) for v in box.xyxyn[0].tolist())
            boxes.append({'label': str(model.names[int(box.cls[0])]).casefold(),
                          'confidence': round(float(box.conf[0]), 6),
                          'box': [round((x0+a*(x1-x0))/w, 6), round((y0+b*(y1-y0))/h, 6),
                                  round((x0+c*(x1-x0))/w, 6), round((y0+d*(y1-y0))/h, 6)]})
    return boxes

def iou(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0

def suppress(boxes):
    kept = []
    for box in sorted(boxes, key=lambda b: -b['confidence']):
        if not any(other['label'] == box['label'] and iou(other['box'], box['box']) > .5 for other in kept):
            kept.append(box)
    return kept

base, combined = [], []
for row in rows:
    file = root / row['file']
    if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Image hash mismatch')
    with Image.open(file) as original:
        orientation = original.getexif().get(274, 1)
        image = ImageOps.exif_transpose(original).convert('RGB')
    w, h = image.size
    started = perf_counter()
    full = predict(image, (0, 0, w, h))
    full_ms = (perf_counter()-started)*1000
    started = perf_counter()
    all_boxes = list(full)
    for y0, y1 in ((0, .6), (.4, 1)):
        for x0, x1 in ((0, .6), (.4, 1)):
            all_boxes.extend(predict(image, (int(x0*w), int(y0*h), int(x1*w), int(y1*h))))
    merged = suppress(all_boxes)
    extra_ms = (perf_counter()-started)*1000
    common = {'id': row['id'], 'sha256': row['sha256'], 'orientation': orientation,
              'annotations': row['annotations'], 'otherAnnotationCount': row['otherAnnotationCount']}
    base.append({**common, 'predictions': full, 'inferenceMs': round(full_ms, 2)})
    combined.append({**common, 'predictions': merged, 'inferenceMs': round(full_ms+extra_ms, 2)})
for name, cases in (('full', base), ('combined', combined)):
    result = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'checkpointSha256': digest,
              'imageSize': 640, 'confidenceThreshold': .20, 'cases': cases,
              'scope': 'Exploratory four-crop comparison. Class-aware NMS at IoU > 0.5; annotations not independently adjudicated.'}
    (Path('/tmp') / ('m02-tiles-' + name + '.json')).write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf8')
