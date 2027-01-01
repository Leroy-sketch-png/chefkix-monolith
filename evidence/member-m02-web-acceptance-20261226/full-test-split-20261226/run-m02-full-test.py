"""Score every eligible existing test image without exposing local paths in results.

The source annotation vocabulary is the project's reviewed candidate mapping.
Absence of an annotation is not independently verified absence of a food.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
import argparse
import ast
import csv
import hashlib
import json
import re
import shutil
import statistics
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument('--dataset', type=Path, required=True)
parser.add_argument('--mapping', type=Path, required=True)
parser.add_argument('--output-dir', type=Path, required=True)
args = parser.parse_args()
if args.output_dir.exists():
    raise SystemExit('Output directory already exists')
dataset = args.dataset
config = (dataset / 'data.yaml').read_text(encoding='utf8')
names = ast.literal_eval(next(line.split(':', 1)[1].strip() for line in config.splitlines() if line.startswith('names:')))
with args.mapping.open(encoding='utf-8-sig', newline='') as f:
    mapping = list(csv.DictReader(f))
classes = {}
for row in mapping:
    target = row['checkpoint_class'].casefold()
    if row['mapping_status'] not in ('candidate_exact', 'candidate_synonym') and target != 'rice':
        continue
    source = [s.strip() for s in row['roboflow_source_classes'].split(';') if s.strip()]
    if source and all(s in names for s in source):
        classes[target] = {names.index(s) for s in source}
by_source = {}
for target, indices in classes.items():
    for index in indices:
        if index in by_source:
            raise SystemExit('Ambiguous source-class mapping')
        by_source[index] = target

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def group(path):
    return re.sub(r'(?:_jpg|_jpeg|_png)?\.rf\.[0-9a-f]+$', '', path.stem, flags=re.I).casefold()

def docker(*cmd):
    result = subprocess.run(['docker', *map(str, cmd)], capture_output=True, text=True,
                            encoding='utf8', timeout=1800)
    if result.returncode:
        raise RuntimeError('Docker ' + cmd[0] + ' failed')
    return result.stdout.strip()

seen_hash, seen_group = set(), set()
for split in ('train', 'valid'):
    for file in (dataset / split / 'images').iterdir():
        if file.is_file():
            seen_hash.add(digest(file))
            seen_group.add(group(file))

eligible, excluded = [], {'noLabelFile': 0, 'invalidAnnotation': 0, 'noAnnotations': 0,
                           'trainValidGroup': 0, 'trainValidHash': 0, 'testDuplicate': 0}
files = sorted((p for p in (dataset / 'test' / 'images').iterdir() if p.is_file()), key=lambda p: p.name.casefold())
for file in files:
    label = dataset / 'test' / 'labels' / (file.stem + '.txt')
    if not label.is_file():
        excluded['noLabelFile'] += 1
        continue
    if group(file) in seen_group:
        excluded['trainValidGroup'] += 1
        continue
    sha = digest(file)
    if sha in seen_hash:
        excluded['trainValidHash'] += 1
        continue
    annotations, other, malformed = [], 0, False
    for line in label.read_text(encoding='utf8').splitlines():
        if not line.strip():
            continue
        try:
            parts = line.split()
            if len(parts) != 5:
                raise ValueError()
            cls = int(parts[0])
            x, y, w, h = map(float, parts[1:])
            box = [x-w/2, y-h/2, x+w/2, y+h/2]
            if cls < 0 or cls >= len(names) or not (0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1):
                raise ValueError()
        except (ValueError, OverflowError):
            malformed = True
            break
        if cls in by_source:
            annotations.append({'label': by_source[cls], 'box': [round(v, 6) for v in box]})
        else:
            other += 1
    if malformed:
        excluded['invalidAnnotation'] += 1
    elif not annotations and not other:
        excluded['noAnnotations'] += 1
    else:
        eligible.append({'path': file, 'sha256': sha, 'group': group(file), 'annotations': annotations,
                         'otherAnnotationCount': other})

# Retain one deterministic representative per test filename group and byte hash.
unique, groups, hashes = [], set(), set()
for row in sorted(eligible, key=lambda r: r['sha256']):
    if row['group'] in groups or row['sha256'] in hashes:
        excluded['testDuplicate'] += 1
        continue
    groups.add(row['group'])
    hashes.add(row['sha256'])
    unique.append(row)
if not unique:
    raise SystemExit('No eligible test images')

args.output_dir.mkdir(parents=True)
private = []
with TemporaryDirectory(prefix='m02-full-test-') as temp:
    stage = Path(temp) / 'm02-full-test'
    stage.mkdir()
    manifest = []
    for index, row in enumerate(unique, 1):
        ident = f'RFTEST-{index:04d}'
        name = ident + row['path'].suffix.lower()
        shutil.copy2(row['path'], stage / name)
        manifest.append({'id': ident, 'file': name, 'sha256': row['sha256'],
                         'annotations': row['annotations'], 'otherAnnotationCount': row['otherAnnotationCount']})
        labels = {a['label'] for a in row['annotations']}
        if len(labels) == 1 and not row['otherAnnotationCount'] and labels <= {'chicken', 'rice'}:
            private.append({'id': ident, 'label': next(iter(labels)), 'file': str(row['path'].resolve()),
                            'sha256': row['sha256'], 'expect': 'suggestion', 'maxMachineMs': 3000})
    serialized = json.dumps(manifest, separators=(',', ':')).encode('utf8')
    (stage / 'manifest.json').write_bytes(serialized)
    (args.output_dir / 'private-web-manifest.json').write_text(json.dumps({'cases': private}, indent=2) + '\n', encoding='utf8')
    image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'
    container = docker('create', '--pull=never', '--network', 'none', '--cap-drop', 'ALL',
                       '--security-opt', 'no-new-privileges', '-e', 'OMP_NUM_THREADS=2',
                       '-e', 'MKL_NUM_THREADS=2', '-e', 'PYTHONPATH=/app', '--entrypoint',
                       'python', image, '/tmp/m02-full-test-runner.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-full-test')
        docker('cp', Path(__file__).with_name('m02-full-test-runner.py'), container + ':/tmp/m02-full-test-runner.py')
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Inference failed')
        docker('cp', container + ':/tmp/m02-full-test-result.json', args.output_dir / 'raw.json')
    finally:
        docker('rm', '-f', '-v', container)

raw = json.loads((args.output_dir / 'raw.json').read_text(encoding='utf8'))
if len(raw['cases']) != len(manifest):
    raise SystemExit('Incomplete inference receipt')

def iou(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0

scores = {label: {'imageTP': 0, 'imageFP': 0, 'imageFN': 0, 'imageTN': 0,
                  'boxTP': 0, 'boxFP': 0, 'boxFN': 0} for label in sorted(classes)}
for case in raw['cases']:
    for label, score in scores.items():
        truth = [a['box'] for a in case['annotations'] if a['label'] == label]
        preds = sorted((p for p in case['predictions'] if p['label'] == label),
                       key=lambda p: -p['confidence'])
        score['image' + ('TP' if truth and preds else 'FN' if truth else 'FP' if preds else 'TN')] += 1
        if case['orientation'] != 1:
            continue  # Annotation coordinates were not transformed independently.
        remaining = list(truth)
        for pred in preds:
            overlaps = [iou(pred['box'], box) for box in remaining]
            best = max(range(len(overlaps)), key=overlaps.__getitem__) if overlaps else None
            if best is not None and overlaps[best] >= .5:
                score['boxTP'] += 1
                remaining.pop(best)
            else:
                score['boxFP'] += 1
        score['boxFN'] += len(remaining)
for score in scores.values():
    for level in ('image', 'box'):
        tp, fp, fn = (score[level + x] for x in ('TP', 'FP', 'FN'))
        score[level + 'Precision'] = round(tp / (tp + fp), 4) if tp + fp else None
        score[level + 'Recall'] = round(tp / (tp + fn), 4) if tp + fn else None
summary = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'sourceTestFiles': len(files),
           'eligibleImages': len(unique), 'excluded': excluded, 'mappedClasses': len(classes),
           'mappingSha256': digest(args.mapping), 'datasetConfigSha256': digest(dataset / 'data.yaml'),
           'manifestSha256': hashlib.sha256(serialized).hexdigest(), 'containerImage': image,
           'checkpointSha256': raw['checkpointSha256'], 'nonStandardOrientation': sum(c['orientation'] != 1 for c in raw['cases']),
           'scope': 'Annotation-relative diagnostic at confidence 0.20 and box IoU 0.50. Annotation absence is not verified absence. Unknown checkpoint training overlap; not the prospective cohort.',
           'scores': scores, 'inferenceMsMedian': statistics.median(c['inferenceMs'] for c in raw['cases'])}
(args.output_dir / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf8')
print(json.dumps({'eligibleImages': len(unique), 'mappedClasses': len(classes), 'webCandidates': len(private),
                  'excluded': excluded}), flush=True)
