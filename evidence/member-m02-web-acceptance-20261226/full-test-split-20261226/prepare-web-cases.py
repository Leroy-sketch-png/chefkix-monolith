"""Prepare a private web manifest using annotation-only, deterministic selection.

Select the lowest image hash per mapped single-annotated class, plus all rice
images. Never use prediction scores for selection. No images are copied.
"""
from pathlib import Path
import argparse
import hashlib
import json

parser = argparse.ArgumentParser()
parser.add_argument('--raw', type=Path, required=True)
parser.add_argument('--dataset', type=Path, required=True)
parser.add_argument('--private-output', type=Path, required=True)
parser.add_argument('--public-output', type=Path, required=True)
args = parser.parse_args()
if args.private_output.exists() or args.public_output.exists():
    raise SystemExit('Output exists')
cases = json.loads(args.raw.read_text(encoding='utf8'))['cases']
selected, represented = [], set()
for case in sorted(cases, key=lambda c: c['sha256']):
    labels = {a['label'] for a in case['annotations']}
    if len(labels) != 1 or case['otherAnnotationCount']:
        continue
    label = next(iter(labels))
    if label in represented and label != 'rice':
        continue
    selected.append((case, label))
    represented.add(label)
paths = {}
for file in (args.dataset / 'test' / 'images').iterdir():
    if file.is_file():
        sha = hashlib.sha256(file.read_bytes()).hexdigest()
        paths.setdefault(sha, file)
private, public = [], []
for case, label in selected:
    sha = case['sha256']
    if sha not in paths:
        raise SystemExit('Selected image no longer available')
    common = {'id': case['id'], 'label': label, 'sha256': sha, 'expect': 'suggestion',
              'maxMachineMs': 3000, 'requireSourceInViewport': True}
    private.append({**common, 'file': str(paths[sha].resolve())})
    public.append(common)
args.private_output.write_text(json.dumps({'cases': private}, indent=2) + '\n', encoding='utf8')
args.public_output.write_text(json.dumps({'selection': 'Lowest SHA-256 per single-annotated mapped class, all rice; no prediction-based selection.',
                                         'cases': public}, indent=2) + '\n', encoding='utf8')
print('Prepared', len(private), 'cases across', len(represented), 'classes')
