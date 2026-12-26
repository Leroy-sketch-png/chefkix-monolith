"""Offline exploratory comparison on frozen historical fixtures only."""
import hashlib
import json
from contextlib import redirect_stdout
import io
from pathlib import Path
from time import perf_counter

from PIL import Image, ImageOps
from src.ml_loader import ml_loader

manifest = json.loads(Path('/tmp/m02-cases.json').read_text(encoding='utf8'))
with redirect_stdout(io.StringIO()):
    model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Pinned local detector unavailable')

report = {
    'scope': 'Exploratory raw detector diagnostic on historical images. Image-level labels only, '
             'no box ground truth, independent evaluation, or production threshold change.',
    'model': getattr(ml_loader, '_yolo_model_name', None),
    'confidence': 0.20,
    'sizes': [640, 960],
    'cases': [],
}
for case in manifest['cases']:
    path = Path('/tmp/m02-images') / case['file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != case['sha256']:
        raise SystemExit('Fixture hash mismatch')
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    row = {'id': case['case_id'], 'role': case['case_role'], 'target': case['target_class'], 'runs': {}}
    for size in report['sizes']:
        started = perf_counter()
        with redirect_stdout(io.StringIO()):
            result = model(image, conf=0.20, imgsz=size, device='cpu', verbose=False)[0]
        elapsed = round((perf_counter() - started) * 1000, 2)
        boxes = []
        for cls, conf, xyxy in zip(result.boxes.cls.tolist(), result.boxes.conf.tolist(),
                                  result.boxes.xyxyn.tolist()):
            boxes.append({'name': model.names[int(cls)], 'confidence': round(conf, 4),
                          'xyxyn': [round(x, 4) for x in xyxy]})
        present = {box['name'] for box in boxes}
        row['runs'][str(size)] = {
            'wallMs': elapsed,
            'targetDetected': case['target_class'] in present,
            'knownAbsentPredicted': sorted(name for name in present if case['truth'].get(name) == 'ABSENT'),
            'boxes': boxes,
        }
    report['cases'].append(row)

Path('/tmp/m02-resolution.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
