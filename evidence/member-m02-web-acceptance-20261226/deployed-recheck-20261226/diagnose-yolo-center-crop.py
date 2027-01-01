"""Offline diagnostic of a second YOLO view on frozen historical fixtures.

The crop is a model input transform only. It is never added to the fresh cohort.
"""
import hashlib
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from time import perf_counter

from PIL import Image, ImageOps
from src.ml_loader import ml_loader

manifest = json.loads(Path('/tmp/m02-cases.json').read_text(encoding='utf8'))
with redirect_stdout(io.StringIO()):
    model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Pinned local detector unavailable')

report = {'scope': 'Exploratory historical images only. Center crop is a model input transform, '
                   'not a fresh capture. Image-level labels only, no box ground truth.',
          'model': getattr(ml_loader, '_yolo_model_name', None), 'confidence': 0.20,
          'cropFractionPerAxis': 0.60, 'cases': []}

for index, case in enumerate(manifest['cases']):
    path = Path('/tmp/m02-images') / case['file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != case['sha256']:
        raise SystemExit('Fixture hash mismatch')
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert('RGB')
    width, height = image.size
    cw, ch = round(width * .6), round(height * .6)
    left, top = (width - cw) // 2, (height - ch) // 2
    crop = image.crop((left, top, left + cw, top + ch))
    row = {'id': case['case_id'], 'role': case['case_role'], 'target': case['target_class'], 'views': {}}
    for name in (('full', 'center') if index % 2 == 0 else ('center', 'full')):
        started = perf_counter()
        with redirect_stdout(io.StringIO()):
            result = model(image if name == 'full' else crop, conf=.20, imgsz=640,
                           device='cpu', verbose=False)[0]
        elapsed = round((perf_counter() - started) * 1000, 2)
        boxes = []
        for cls, conf, box in zip(result.boxes.cls.tolist(), result.boxes.conf.tolist(),
                                  result.boxes.xyxyn.tolist()):
            if name == 'center':
                box = [(left + box[0] * cw) / width, (top + box[1] * ch) / height,
                       (left + box[2] * cw) / width, (top + box[3] * ch) / height]
            boxes.append({'name': model.names[int(cls)], 'confidence': round(conf, 4),
                          'originalXyxyn': [round(value, 4) for value in box]})
        present = {box['name'] for box in boxes}
        row['views'][name] = {'wallMs': elapsed, 'targetDetected': case['target_class'] in present,
                              'knownAbsentPredicted': sorted(n for n in present if case['truth'].get(n) == 'ABSENT'),
                              'boxes': boxes}
    report['cases'].append(row)

Path('/tmp/m02-crop.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
