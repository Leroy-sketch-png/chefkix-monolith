"""Explore confidence thresholds on frozen historical images in the pinned runtime.

No predictions are used as fresh labels. The same low-threshold inference is
filtered after NMS for comparison, which may differ from separate model calls.
"""
import hashlib
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from statistics import median
from time import perf_counter

from PIL import Image, ImageOps
from src.ml_loader import ml_loader

manifest = json.loads(Path('/tmp/m02-cases.json').read_text(encoding='utf8'))
with redirect_stdout(io.StringIO()):
    model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Pinned local detector unavailable')

thresholds = [.05, .10, .15, .20, .25]
cases = []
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
    row = {'id': case['case_id'], 'role': case['case_role'],
           'target': case['target_class'], 'views': {}}
    for name in (('full', 'center') if index % 2 == 0 else ('center', 'full')):
        started = perf_counter()
        with redirect_stdout(io.StringIO()):
            result = model(image if name == 'full' else crop, conf=.05, imgsz=640,
                           device='cpu', verbose=False)[0]
        elapsed = round((perf_counter() - started) * 1000, 2)
        predictions = [{'name': model.names[int(cls)], 'confidence': round(float(conf), 6)}
                       for cls, conf in zip(result.boxes.cls.tolist(), result.boxes.conf.tolist())]
        row['views'][name] = {'wallMs': elapsed, 'predictions': predictions,
            'thresholds': {str(t): {
                'targetDetected': any(p['name'] == case['target_class'] and p['confidence'] >= t for p in predictions),
                'knownAbsentPredicted': sorted({p['name'] for p in predictions if p['confidence'] >= t
                                                and case['truth'].get(p['name']) == 'ABSENT'})
            } for t in thresholds}}
    cases.append(row)

summary = {}
for t in thresholds:
    summary[str(t)] = {}
    for view in ('full', 'center', 'union'):
        positive = positive_false = control_false = 0
        for case in cases:
            selections = [case['views'][v]['thresholds'][str(t)]
                          for v in (('full', 'center') if view == 'union' else (view,))]
            positive += int(case['role'] == 'positive' and any(s['targetDetected'] for s in selections))
            absent = set().union(*(set(s['knownAbsentPredicted']) for s in selections))
            if case['role'] == 'positive':
                positive_false += len(absent)
            else:
                control_false += len(absent)
        summary[str(t)][view] = {'positiveTargetImages': positive, 'positiveAbsentPairs': positive_false,
                                  'controlAbsentPairs': control_false}
report = {'scope': 'Historical image-level labels only. Thresholds filtered after NMS at 0.05. '
                   'No box ground truth, fresh images, deployment or product latency measurement.',
          'confidence': .05, 'imgsz': 640, 'cropFractionPerAxis': .6,
          'medianWallMs': {v: round(median(c['views'][v]['wallMs'] for c in cases), 2)
                           for v in ('full', 'center')}, 'summary': summary, 'cases': cases}
Path('/tmp/m02-threshold.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
