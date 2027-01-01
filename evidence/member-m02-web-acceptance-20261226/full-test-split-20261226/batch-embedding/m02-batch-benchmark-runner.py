"""Network-isolated embedding and guard parity benchmark on frozen images."""
import hashlib
import importlib.util
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
from PIL import Image, ImageOps
from src.services import rice_semantics as rs

spec = importlib.util.spec_from_file_location('vision_under_test', '/tmp/m02-vision.py')
iv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iv)
root = Path('/tmp/m02-batch')
rows = json.loads((root / 'manifest.json').read_text(encoding='utf8'))
session, _ = rs._load()

def batch_embed(views):
    frames = [np.asarray(v.resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32)
              .transpose(2, 0, 1) / 127.5 - 1 for v in views]
    with rs._LOCK:
        outputs = session.run(['pooler_output'], {'pixel_values': np.stack(frames)})[0]
    normalized = []
    for vector in outputs:
        norm = np.linalg.norm(vector)
        normalized.append(vector / norm if np.isfinite(norm) and norm > 0 else None)
    return normalized

def views_and_scores(image, predictions):
    w, h = image.size
    y = np.zeros(len(rs.LABELS))
    boxes = []
    for pred in predictions:
        if pred['label'] not in rs.LABELS:
            continue
        index = rs.LABELS.index(pred['label'])
        y[index] = max(y[index], pred['confidence'])
        x0, y0, x1, y1 = pred['box']
        boxes.append((pred['confidence'], (x0*w, y0*h, x1*w, y1*h)))
    views = list(iv._views(image))
    if boxes:
        conf, (x0, y0, x1, y1) = max(boxes, key=lambda b: b[0])
        bw, bh = x1-x0, y1-y0
        if conf >= .30 and .15 <= bw*bh/(w*h) <= .85:
            views.append(image.crop((max(0, int(x0-.12*bw)), max(0, int(y0-.12*bh)),
                                     min(w, int(x1+.12*bw)), min(h, int(y1+.12*bh)))))
    return views, y

# The reference bank is synthetic and cannot establish private-guard parity.
rng = np.random.default_rng(42)
vectors = rng.standard_normal((21, 768)).astype(np.float32)
mu = vectors.mean(0)
bank = vectors - mu
bank /= np.linalg.norm(bank, axis=1, keepdims=True)
references = (list(range(21)), mu, bank)
timings = {'sequential': [], 'batch': []}
max_abs, min_cosine, checks, mismatches = 0.0, 1.0, 0, []
invalid = 0
for index, row in enumerate(rows):
    file = root / row['file']
    if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Image hash mismatch')
    with Image.open(file) as source:
        image = ImageOps.exif_transpose(source).convert('RGB')
    views, y = views_and_scores(image, row['predictions'])
    if index == 0:
        [rs.embed(view) for view in views]
        batch_embed(views)
    values = {}
    for mode in (('sequential', 'batch') if index % 2 == 0 else ('batch', 'sequential')):
        started = perf_counter()
        values[mode] = [rs.embed(view) for view in views] if mode == 'sequential' else batch_embed(views)
        timings[mode].append(round((perf_counter()-started)*1000, 2))
    if any(z is None or not np.isfinite(z).all() for z in values['sequential'] + values['batch']):
        invalid += 1
        continue
    for a, b in zip(values['sequential'], values['batch']):
        max_abs = max(max_abs, float(np.max(np.abs(a-b))))
        min_cosine = min(min_cosine, float(np.dot(a, b)))
    names = {'rice', 'chicken', 'lemon'}
    if np.max(y) > 0:
        names.add(rs.LABELS[int(np.argmax(y))])
    names.update(a['label'] for a in row['annotations'])
    for name in sorted(names):
        decisions = [iv.decide(iv._measure(image, name, [], references=references,
                                          prepared=(y, values[mode])), name)
                     for mode in ('sequential', 'batch')]
        checks += 1
        if decisions[0] != decisions[1]:
            mismatches.append({'id': row['id'], 'label': name, 'sequential': decisions[0], 'batch': decisions[1]})

out = {'images': len(rows), 'invalidImages': invalid, 'decisionComparisons': checks,
       'decisionMismatches': mismatches, 'maxEmbeddingAbsoluteDifference': max_abs,
       'minEmbeddingCosine': min_cosine,
       'medianEmbeddingMs': {k: median(v) for k, v in timings.items()},
       'scope': 'Real pinned ONNX embeddings, fixed image views, synthetic reference bank; no private proposal, UI, or production latency. Alternating order after warmup.'}
Path('/tmp/m02-batch-result.json').write_text(json.dumps(out, indent=2)+'\n', encoding='utf8')
