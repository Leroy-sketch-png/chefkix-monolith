"""Select a bounded existing-data diagnostic. Does not create a fresh evaluation cohort."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import ast
import csv
import hashlib
import json
import re
import shutil
import subprocess

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--dataset', type=Path, required=True)
parser.add_argument('--mapping', type=Path, required=True)
parser.add_argument('--output', type=Path)
parser.add_argument('--web-rice-manifest', type=Path)
parser.add_argument('--selection-only', action='store_true')
args = parser.parse_args()
if not args.selection_only and args.output is None:
    parser.error('--output is required for inference')
if (args.output and args.output.exists()) or (args.web_rice_manifest and args.web_rice_manifest.exists()):
    raise SystemExit('Output already exists')

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def group(path):
    return re.sub(r'(?:_jpg|_jpeg|_png)?\.rf\.[0-9a-f]+$', '', path.stem, flags=re.I).casefold()

yaml = (args.dataset / 'data.yaml').read_text(encoding='utf8')
names = ast.literal_eval(next(line.split(':', 1)[1].strip() for line in yaml.splitlines()
                              if line.startswith('names:')))
with args.mapping.open(encoding='utf-8-sig', newline='') as f:
    mapping = list(csv.DictReader(f))
classes = {}
for row in mapping:
    target, status = row['checkpoint_class'], row['mapping_status']
    if status in ('candidate_exact', 'candidate_synonym') or target == 'rice':
        labels = [s.strip() for s in row['roboflow_source_classes'].split(';') if s.strip()]
        if labels and all(s in names for s in labels):
            classes[target] = {names.index(s) for s in labels}

seen_hashes, seen_groups = set(), set()
for split in ('train', 'valid'):
    for file in (args.dataset / split / 'images').iterdir():
        if file.is_file():
            seen_hashes.add(digest(file))
            seen_groups.add(group(file))
eligible = {name: [] for name in classes}
for file in (args.dataset / 'test' / 'images').iterdir():
    label = args.dataset / 'test' / 'labels' / (file.stem + '.txt')
    if not file.is_file() or not label.is_file() or group(file) in seen_groups:
        continue
    annotations = []
    for line in label.read_text(encoding='utf8').splitlines():
        parts = line.split()
        if len(parts) != 5:
            continue
        try:
            cls, x, y, w, h = int(parts[0]), *map(float, parts[1:])
        except ValueError:
            continue
        if w > 0 and h > 0 and 0 <= x-w/2 < x+w/2 <= 1 and 0 <= y-h/2 < y+h/2 <= 1:
            annotations.append((cls, [x-w/2, y-h/2, x+w/2, y+h/2]))
    image_hash = digest(file)
    if image_hash in seen_hashes:
        continue
    for target, ids in classes.items():
        boxes = [box for cls, box in annotations if cls in ids]
        if boxes:
            eligible[target].append((image_hash, file, boxes))

def docker(*args):
    return subprocess.run(['docker', *map(str, args)], check=True, capture_output=True,
                          text=True, encoding='utf8', timeout=1800).stdout.strip()

image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'
with TemporaryDirectory(prefix='m02-roboflow-sample-') as temp:
    stage = Path(temp) / 'm02-roboflow'
    stage.mkdir()
    rows, sources, used_groups, used_hashes = [], [], set(), set()
    for target in sorted(eligible):
        count = 0
        for hash_, file, boxes in sorted(eligible[target], key=lambda x: x[0]):
            if group(file) in used_groups or hash_ in used_hashes:
                continue
            ident = f'CASE-{len(rows)+1:04d}'
            dest = ident + file.suffix.lower()
            shutil.copy2(file, stage / dest)
            rows.append({'id': ident, 'file': dest, 'sha256': hash_, 'target': target, 'boxes': boxes})
            sources.append((target, file, hash_))
            used_groups.add(group(file))
            used_hashes.add(hash_)
            count += 1
            if count == 5:
                break
    if not rows:
        raise SystemExit('No eligible diagnostic samples')
    if args.web_rice_manifest:
        source_page = 'https://universe.roboflow.com/food-recipe-ingredient-images-0gnku/food-ingredients-dataset/dataset/4'
        rice = [{'id': f'RF-RICE-{i:02d}', 'target': 'rice', 'file': str(file.resolve()), 'sha256': hash_,
                 'page': source_page, 'attribution': 'FOOD-INGREDIENTS dataset v4, Roboflow user',
                 'license': 'CC BY 4.0', 'modification': 'Roboflow dataset export; original form unverified'}
                for i, (_, file, hash_) in enumerate((s for s in sources if s[0] == 'rice'), 1)]
        args.web_rice_manifest.write_text(json.dumps(rice, indent=2) + '\n', encoding='utf8')
    if args.selection_only:
        print(json.dumps({'selected': len(rows), 'rice': sum(t == 'rice' for t, _, _ in sources)}))
        raise SystemExit(0)
    manifest_bytes = json.dumps(rows).encode('utf8')
    (stage / 'manifest.json').write_bytes(manifest_bytes)
    container = docker('create', '--pull=never', '--network', 'none', '--cap-drop', 'ALL',
                       '--security-opt', 'no-new-privileges', '-e', 'OMP_NUM_THREADS=2',
                       '-e', 'MKL_NUM_THREADS=2', '-e', 'PYTHONPATH=/app', '--entrypoint', 'python',
                       image, '/tmp/m02-roboflow-runner.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-roboflow')
        docker('cp', here / 'roboflow-yolo-sample-runner.py', container + ':/tmp/m02-roboflow-runner.py')
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Isolated inference failed')
        result_path = Path(temp) / 'result.json'
        docker('cp', container + ':/tmp/m02-roboflow-result.json', result_path)
        result = json.loads(result_path.read_text(encoding='utf8'))
    finally:
        docker('rm', '-f', '-v', container)
summary = {}
for target in sorted(classes):
    cases = [c for c in result['cases'] if c['target'] == target]
    summary[target] = {'selected': len(cases),
                       'withTargetBox': sum(bool(c['matchingBoxes']) for c in cases),
                       'withTargetIoU50': sum(any(b['meetsIoU50'] is True for b in c['matchingBoxes'])
                                                 for c in cases)}
report = {k: v for k, v in result.items() if k != 'cases'}
report.update({'selection': 'Up to 5 test images per mapped class, sorted by SHA-256. Exact and filename-group duplicates with train/valid excluded. Labels and source forms are not independently reviewed.',
               'imageId': image, 'mappingSha256': digest(args.mapping),
               'datasetConfigSha256': digest(args.dataset / 'data.yaml'),
               'selectedManifestSha256': hashlib.sha256(manifest_bytes).hexdigest(),
               'nonStandardOrientationCases': sum(c['orientation'] != 1 for c in result['cases']),
               'summary': summary, 'cases': result['cases']})
args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
print(json.dumps({'selected': len(rows), 'mappedClasses': len(classes),
                  'withTargetBox': sum(r['withTargetBox'] for r in summary.values()),
                  'withTargetIoU50': sum(r['withTargetIoU50'] for r in summary.values())}))
