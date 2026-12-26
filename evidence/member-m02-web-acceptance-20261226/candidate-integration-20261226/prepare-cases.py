"""Prepare private paths for the local integration test; never publish this output."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--workspace', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
root = args.workspace
historical = root / 'artifacts/m02-current-20261226/monolith/evidence/m02-baseline-20261214/images'
existing = json.loads((root / 'evidence/member-m02-full-test-20261226/run-01/web-private.json').read_text(encoding='utf8'))['cases']
by_label = {}
for case in existing:
    by_label.setdefault(case['label'], case)
cases = []
def add(ident, label, file, scenario='suggestion'):
    file = Path(file)
    cases.append({'id': ident, 'label': label, 'file': str(file.resolve()), 'scenario': scenario,
                  'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
for label, name in [('chicken', 'chicken_raw_broiler.jpg'), ('rice', 'rice_uncooked.jpg'),
                    ('lemon', 'lemon_white_studio.jpg')]:
    add('historical-' + label, label, historical / name)
for label in ('bell pepper', 'egg', 'garlic', 'potato'):
    item = by_label[label]
    add('existing-' + label.replace(' ', '-'), label, item['file'])
    if cases[-1]['sha256'] != item['sha256']:
        raise SystemExit('Existing image hash changed')
add('soy-restriction', 'chicken', historical / 'chicken_raw_broiler.jpg', 'soy')
add('unsupported-correction', 'chicken', historical / 'chicken_raw_broiler.jpg', 'correct-unsupported')
args.output.write_text(json.dumps(cases, indent=2) + '\n', encoding='utf8')
