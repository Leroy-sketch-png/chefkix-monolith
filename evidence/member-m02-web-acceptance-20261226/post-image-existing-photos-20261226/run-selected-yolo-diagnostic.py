"""Stage selected licensed local files into a disposable, network-isolated container."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import shutil
import subprocess

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--existing-dir', type=Path, required=True)
parser.add_argument('--historical-dir', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'

def docker(*args):
    return subprocess.run(['docker', *map(str, args)], check=True, capture_output=True,
                          text=True, encoding='utf8', timeout=1800).stdout.strip()

existing = json.loads((args.existing_dir / 'candidates.json').read_text(encoding='utf8'))
historical = json.loads((here / 'historical-cases.json').read_text(encoding='utf8'))['cases']
with TemporaryDirectory(prefix='m02-yolo-selected-') as tmp:
    stage = Path(tmp) / 'm02-selected'
    stage.mkdir()
    rows = []
    for ident in ('tomato-02', 'banana-02', 'banana-03', 'garlic-01'):
        item = next(r for r in existing if r['id'] == ident)
        source = args.existing_dir / item['file']
        rows.append({'id': ident, 'target': item['target'], 'file': source.name, 'sha256': item['sha256']})
        shutil.copy2(source, stage / source.name)
    for ident in ('CHICKEN-01', 'RICE-01'):
        item = next(r for r in historical if r['case_id'] == ident)
        source = args.historical_dir / item['file']
        rows.append({'id': ident, 'target': item['target_class'], 'file': source.name, 'sha256': item['sha256']})
        shutil.copy2(source, stage / source.name)
    for row in rows:
        if hashlib.sha256((stage / row['file']).read_bytes()).hexdigest() != row['sha256']:
            raise SystemExit('Input hash mismatch')
    (stage / 'manifest.json').write_text(json.dumps(rows), encoding='utf8')
    container = docker('create', '--pull=never', '--network', 'none', '--cap-drop', 'ALL',
                       '--security-opt', 'no-new-privileges', '-e', 'OMP_NUM_THREADS=2',
                       '-e', 'MKL_NUM_THREADS=2', '-e', 'PYTHONPATH=/app', '--entrypoint',
                       'python', image, '/tmp/m02-selected-yolo.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-selected')
        docker('cp', here / 'selected-yolo-diagnostic.py', container + ':/tmp/m02-selected-yolo.py')
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Isolated diagnostic failed')
        docker('cp', container + ':/tmp/m02-selected-result.json', args.output)
    finally:
        docker('rm', '-f', '-v', container)
print(f'Wrote diagnostic for {len(rows)} selected images')
