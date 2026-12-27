"""Compare the actual candidate source with the current PR in an isolated image."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib.util
import json
import statistics
import time

import numpy as np
from PIL import Image, ImageOps
from src.ml_loader import _SERVICE_ROOT, ml_loader
from src.routers.detection import _detections_from_results
from src.services import ingredient_vision as candidate, rice_semantics as rs

spec = importlib.util.spec_from_file_location('m02_vision_baseline', '/tmp/m02-vision-baseline.py')
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)
root = Path('/tmp/m02-tiled')
manifest = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
checkpoint = _SERVICE_ROOT / 'models' / 'yolov8_food_ingredients.pt'
if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f':
    raise SystemExit('Checkpoint mismatch')
model = ml_loader.load_yolo()
if model is None:
    raise SystemExit('Local detector unavailable')
rng = np.random.default_rng(12)
bank = rng.normal(size=(len(rs.LABELS), 768)).astype(np.float32)
bank /= np.linalg.norm(bank, axis=1, keepdims=True)
references = (list(range(len(rs.LABELS))), np.zeros(768, dtype=np.float32), bank)

def load_image(item):
    path = root / item['file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Image mismatch')
    with Image.open(path) as original:
        return ImageOps.exif_transpose(original).convert('RGB')

def schedule(module, image, label):
    timings = {}
    module._references = lambda: references
    def ask(prompt, views, deadline, confirmation=False):
        if confirmation:
            return 'yes'
        time.sleep(2)
        return label
    module._ask = ask
    start = time.perf_counter()
    deadline = time.monotonic() + module.DEADLINE_SECONDS
    with module.prefetch_proposal(image, deadline, timings) as proposal:
        detector_start = time.perf_counter()
        detections = _detections_from_results(list(model(image, conf=.20, verbose=False)), model)
        timings['detector_ms'] = round((time.perf_counter() - detector_start) * 1000, 2)
        name = (module.identify(image, detections, deadline, timings) if proposal is None
                else module.identify(image, detections, deadline, timings, proposal))
    return {'wallMs': round((time.perf_counter()-start)*1000, 2), 'identity': name,
            'boxes': [d.model_dump() for d in detections], 'stagesMs': timings}

rows, scheduling = [], []
for index, item in enumerate(manifest):
    image = load_image(item)
    detections = _detections_from_results(list(model(image, conf=.20, verbose=False)), model)
    baseline._prepare_embeddings(image, detections)
    candidate._prepare_embeddings(image, detections)
    times = {'baseline': [], 'candidate': []}
    results = {}
    for rep in range(2):
        order = ('baseline', 'candidate') if (index + rep) % 2 == 0 else ('candidate', 'baseline')
        for name in order:
            module = baseline if name == 'baseline' else candidate
            start = time.perf_counter()
            results[name] = module._prepare_embeddings(image, detections)
            times[name].append(round((time.perf_counter()-start)*1000, 2))
    a, b = results['baseline'], results['candidate']
    row = {'id': item['id'], 'target': item['target'], 'timingsMs': times,
           'sameStructure': (a is None) == (b is None), 'maxAbsEmbeddingDifference': None,
           'decisionDifferences': []}
    if a is not None and b is not None:
        if len(a[1]) != len(b[1]) or not np.array_equal(a[0], b[0]):
            row['sameStructure'] = False
        else:
            row['maxAbsEmbeddingDifference'] = max(float(np.max(np.abs(x-y))) for x, y in zip(a[1], b[1]))
            for label in rs.LABELS:
                da = baseline.decide(baseline._measure(image, label, detections, references=references, prepared=a), label)
                db = candidate.decide(candidate._measure(image, label, detections, references=references, prepared=b), label)
                if da != db:
                    row['decisionDifferences'].append({'label': label, 'baseline': da, 'candidate': db})
    rows.append(row)
    if item['id'] in ('CHICKEN-01', 'RICE-01', 'LEMON-01'):
        label = item['target']
        pairs = []
        for rep in range(3):
            pair = {}
            order = ('baseline', 'candidate') if rep % 2 == 0 else ('candidate', 'baseline')
            for name in order:
                pair[name] = schedule(baseline if name == 'baseline' else candidate, image, label)
            pairs.append(pair)
        scheduling.append({'id': item['id'], 'pairs': pairs,
                           'parity': all(p['baseline']['identity'] == p['candidate']['identity']
                                         and p['baseline']['boxes'] == p['candidate']['boxes'] for p in pairs),
                           'medianWallMs': {k: statistics.median(p[k]['wallMs'] for p in pairs)
                                            for k in ('baseline', 'candidate')}})
out = {'recordedUtc': datetime.now(timezone.utc).isoformat(),
       'scope': 'Actual candidate source vs PR baseline in an isolated CPU image. '
                'Synthetic reference bank and two-second private proposal; not production or web latency.',
       'checkpointSha256': hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
       'baselineVisionSha256': hashlib.sha256(Path('/tmp/m02-vision-baseline.py').read_bytes()).hexdigest(),
       'candidateVisionSha256': hashlib.sha256((_SERVICE_ROOT / 'src/services/ingredient_vision.py').read_bytes()).hexdigest(),
       'candidateSemanticsSha256': hashlib.sha256((_SERVICE_ROOT / 'src/services/rice_semantics.py').read_bytes()).hexdigest(),
       'cases': rows, 'scheduling': scheduling}
Path('/tmp/m02-embedding-result.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf8')
