"""Stage only selected existing images into a network-isolated disposable container."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import shutil
import subprocess

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--wikimedia', type=Path, required=True)
parser.add_argument('--historical-manifest', type=Path, required=True)
parser.add_argument('--historical-images', type=Path, required=True)
parser.add_argument('--rice-manifest', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--diagnostic', choices=('tiles', 'embeddings', 'parallel', 'production'), default='tiles')
parser.add_argument('--limit', type=int)
parser.add_argument('--targets')
parser.add_argument('--vision-source', type=Path)
parser.add_argument('--ai-repo', type=Path)
args = parser.parse_args()
if args.diagnostic in ('embeddings', 'parallel') and not args.vision_source:
    parser.error('--vision-source is required for embeddings')
if args.diagnostic == 'production' and not args.ai_repo:
    parser.error('--ai-repo is required for production verification')
if args.output.exists():
    raise SystemExit('Output exists')

def docker(*args):
    result = subprocess.run(['docker', *map(str, args)], capture_output=True,
                            text=True, encoding='utf8', errors='replace', timeout=1800)
    if result.returncode:
        if args[0] == 'start':
            print((result.stdout + result.stderr)[-4000:].encode('ascii', 'backslashreplace').decode('ascii'))
        raise RuntimeError(f'Docker {args[0]} failed with exit code {result.returncode}')
    return result.stdout.strip()

wiki = json.loads((args.wikimedia / 'candidates.json').read_text(encoding='utf8'))
historical = json.loads(args.historical_manifest.read_text(encoding='utf8'))['cases']
rice = json.loads(args.rice_manifest.read_text(encoding='utf8'))
inputs = [(r['id'], r['target'], args.wikimedia / r['file'], r['sha256']) for r in wiki]
inputs += [(r['case_id'], r['target_class'], args.historical_images / r['file'], r['sha256'])
           for r in historical if r['case_id'] in ('CHICKEN-01', 'RICE-01', 'LEMON-01', 'OOS-BUTTER-01')]
inputs += [(r['id'], r['target'], Path(r['file']), r['sha256']) for r in rice]
if args.targets:
    targets = {t.strip().casefold() for t in args.targets.split(',')}
    inputs = [i for i in inputs if i[1].casefold() in targets]
if args.limit is not None:
    if args.limit < 1:
        parser.error('--limit must be positive')
    inputs = inputs[:args.limit]
if not inputs or len({i[3] for i in inputs}) != len(inputs):
    raise SystemExit('Empty or duplicate inputs')
image = 'sha256:0c7e4370d290f119967c37b9432172d3cea0692a3b92463ef1cc39f9b307b79f'
with TemporaryDirectory(prefix='m02-tiled-') as tmp:
    stage = Path(tmp) / 'm02-tiled'
    stage.mkdir()
    rows = []
    for n, (ident, target, source, expected) in enumerate(inputs):
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise SystemExit('Input hash mismatch')
        name = f'image-{n:03d}{source.suffix.lower()}'
        shutil.copy2(source, stage / name)
        rows.append({'id': ident, 'target': target, 'file': name, 'sha256': expected})
    (stage / 'manifest.json').write_text(json.dumps(rows), encoding='utf8')
    container = docker('create', '--pull=never', '--network', 'none', '--cap-drop', 'ALL',
                       '--security-opt', 'no-new-privileges', '-e', 'OMP_NUM_THREADS=2',
                       '-e', 'MKL_NUM_THREADS=2', '-e', 'PYTHONPATH=/app', '--entrypoint',
                       'python', image, '/tmp/m02-tiled-runner.py')
    try:
        docker('cp', stage, container + ':/tmp/m02-tiled')
        runner = {'tiles': 'diagnose-tiled-yolo-runner.py', 'embeddings': 'diagnose-batched-embeddings-runner.py',
                  'parallel': 'diagnose-parallel-embeddings-runner.py',
                  'production': 'verify-parallel-production-runner.py'}[args.diagnostic]
        docker('cp', here / runner, container + ':/tmp/m02-tiled-runner.py')
        if args.diagnostic in ('embeddings', 'parallel'):
            docker('cp', args.vision_source, container + ':/tmp/m02-vision-candidate.py')
        if args.diagnostic == 'production':
            baseline = Path(tmp) / 'baseline-vision.py'
            baseline.write_bytes(subprocess.run(
                ['git', '-C', str(args.ai_repo), 'show', 'HEAD:src/services/ingredient_vision.py'],
                capture_output=True, check=True).stdout)
            docker('cp', baseline, container + ':/tmp/m02-vision-baseline.py')
            for name in ('rice_semantics.py', 'ingredient_vision.py'):
                docker('cp', args.ai_repo / 'src' / 'services' / name, container + ':/app/src/services/' + name)
        docker('start', '-a', container)
        if docker('inspect', '--format', '{{.State.ExitCode}}', container) != '0':
            raise SystemExit('Isolated inference failed')
        result = 'm02-tiled-result.json' if args.diagnostic == 'tiles' else 'm02-embedding-result.json'
        docker('cp', container + ':/tmp/' + result, args.output)
    finally:
        docker('rm', '-f', '-v', container)
print(f'Wrote {args.diagnostic} diagnostic for {len(inputs)} images')
