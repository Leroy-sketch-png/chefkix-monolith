"""Run a fixed four-crop experiment on exactly the frozen full-test images."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import shutil
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument('--reference-run', type=Path, required=True)
parser.add_argument('--dataset', type=Path, required=True)
parser.add_argument('--output-dir', type=Path, required=True)
args = parser.parse_args()
if args.output_dir.exists():
    raise SystemExit('Output exists')
raw = json.loads((args.reference_run / 'raw.json').read_text(encoding='utf8'))
needed = {c['sha256'] for c in raw['cases']}
paths = {}
for file in (args.dataset / 'test' / 'images').iterdir():
    if file.is_file():
        sha = hashlib.sha256(file.read_bytes()).hexdigest()
        if sha in needed:
            paths[sha] = file
if set(paths) != needed:
    raise SystemExit('Frozen image missing')

def docker(*cmd):
    result = subprocess.run(['docker', *map(str, cmd)], capture_output=True, text=True,
                            encoding='utf8', timeout=1800)
    if result.returncode:
        raise RuntimeError('Docker ' + cmd[0] + ' failed')
    return result.stdout.strip()

args.output_dir.mkdir(parents=True)
with TemporaryDirectory(prefix='m02-tiles-') as temp:
    stage = Path(temp) / 'm02-tiles'
    stage.mkdir()
    manifest = []
    for c in raw['cases']:
        source = paths[c['sha256']]
        filename = c['id'] + source.suffix.lower()
        shutil.copy2(source, stage / filename)
        manifest.append({k: c[k] for k in ('id', 'sha256', 'annotations', 'otherAnnotationCount')} | {'file': filename})
    (stage / 'manifest.json').write_text(json.dumps(manifest), encoding='utf8')
    image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'
    container = docker('create', '--pull=never', '--network', 'none', '--cap-drop', 'ALL', '--security-opt',
                       'no-new-privileges', '-e', 'OMP_NUM_THREADS=2', '-e', 'MKL_NUM_THREADS=2',
                       '-e', 'PYTHONPATH=/app', '--entrypoint', 'python', image, '/tmp/m02-tiles-runner.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-tiles')
        docker('cp', Path(__file__).with_name('m02-tile-test-runner.py'), container + ':/tmp/m02-tiles-runner.py')
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Inference failed')
        for name in ('full', 'combined'):
            docker('cp', container + ':/tmp/m02-tiles-' + name + '.json', args.output_dir / (name + '.json'))
    finally:
        docker('rm', '-f', '-v', container)
print('Completed fixed tile comparison for', len(raw['cases']), 'images')
