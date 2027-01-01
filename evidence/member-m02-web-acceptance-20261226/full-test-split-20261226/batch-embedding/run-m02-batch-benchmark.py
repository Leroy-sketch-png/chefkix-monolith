"""Stage authorized existing images into a network-isolated benchmark container."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser()
parser.add_argument('--reference-run', type=Path, required=True)
parser.add_argument('--dataset', type=Path, required=True)
parser.add_argument('--ai-repo', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--limit', type=int)
args = parser.parse_args()
if args.output.exists() or (args.limit is not None and args.limit < 1):
    raise SystemExit('Output exists or limit is invalid')
revision = subprocess.run(['git', '-C', str(args.ai_repo), 'rev-parse', 'HEAD'], capture_output=True,
                          text=True, check=True).stdout.strip()
if revision != '6208d148f732419b2f6bde0d24bbe1c94b2f5498':
    raise SystemExit('AI source revision does not match the benchmark')
clean = subprocess.run(['git', '-C', str(args.ai_repo), 'diff', '--quiet', 'HEAD', '--',
                        'src/services/ingredient_vision.py', 'src/services/rice_semantics.py'])
if clean.returncode != 0:
    raise SystemExit('Benchmark source files differ from the pinned revision')
raw = json.loads((args.reference_run / 'raw.json').read_text(encoding='utf8'))
cases = raw['cases'][:args.limit]
needed = {c['sha256'] for c in cases}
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

image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'
with TemporaryDirectory(prefix='m02-batch-') as temp:
    stage = Path(temp) / 'm02-batch'
    stage.mkdir()
    manifest = []
    for case in cases:
        file = paths[case['sha256']]
        name = case['id'] + file.suffix.lower()
        shutil.copy2(file, stage / name)
        manifest.append({k: case[k] for k in ('id', 'sha256', 'annotations', 'predictions')} | {'file': name})
    (stage / 'manifest.json').write_text(json.dumps(manifest), encoding='utf8')
    container = docker('create', '--pull=never', '--network', 'none', '--cpus', '2', '--cap-drop', 'ALL',
                       '--security-opt', 'no-new-privileges', '-e', 'OMP_NUM_THREADS=2',
                       '-e', 'MKL_NUM_THREADS=2', '-e', 'OPENBLAS_NUM_THREADS=1', '-e', 'PYTHONPATH=/app',
                       '--entrypoint', 'python', image, '/tmp/m02-batch-runner.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-batch')
        docker('cp', Path(__file__).with_name('m02-batch-benchmark-runner.py'), container + ':/tmp/m02-batch-runner.py')
        docker('cp', args.ai_repo / 'src/services/ingredient_vision.py', container + ':/tmp/m02-vision.py')
        docker('cp', args.ai_repo / 'src/services/rice_semantics.py', container + ':/app/src/services/rice_semantics.py')
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Benchmark failed')
        docker('cp', container + ':/tmp/m02-batch-result.json', args.output)
    finally:
        docker('rm', '-f', '-v', container)
print('Completed embedding benchmark for', len(cases), 'images')
