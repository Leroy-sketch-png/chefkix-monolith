"""Verify the pinned AI candidate with its vision guard enabled but no references."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--workspace', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
root = args.workspace.resolve()
build = json.loads((root / 'artifacts/m02-candidate-integration-20261226/build-receipt.json').read_text(encoding='utf8'))
image = root / 'artifacts/m02-current-20261226/monolith/evidence/m02-baseline-20261214/images/chicken_raw_broiler.jpg'
env_file = root / 'evidence/member-m02-real-local-20261226/detector-test.env'
name = 'm02-guard-' + uuid.uuid4().hex

def docker(*arguments, timeout=120):
    result = subprocess.run(['docker', *map(str, arguments)], capture_output=True,
                            text=True, encoding='utf8', timeout=timeout)
    if result.returncode:
        if arguments[0] == 'exec':
            raise RuntimeError('Isolated probe failed: ' + result.stderr[-1500:])
        raise RuntimeError('Docker operation failed: ' + str(arguments[0]))
    return result.stdout.strip()

probe = r"""
import json, os, time, urllib.request
from pathlib import Path
for _ in range(120):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3) as r:
            if r.status == 200:
                break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit('Readiness failed')
if Path('/opt/chefkix/ingredient-references').exists():
    raise SystemExit('Reference mount is present; this is not the missing-reference test')
image = Path('/tmp/probe.jpg').read_bytes()
results = {}
for mode in ('false', 'true'):
    req = urllib.request.Request(
        'http://127.0.0.1:8000/api/v1/ingredient-detection?single_ingredient=' + mode,
        data=image, headers={'Content-Type': 'image/jpeg',
                             'X-AI-Service-Key': os.environ['AI_SERVICE_API_KEY']}, method='POST')
    with urllib.request.urlopen(req, timeout=90) as response:
        data = json.load(response)
        results[mode] = {'http': response.status, 'success': data.get('success'),
                         'source': data.get('meta', {}).get('source'),
                         'guardModel': 'local-vision-guard' in data.get('meta', {}).get('model', ''),
                         'methods': [d.get('method') for d in data.get('data', {}).get('detections', [])]}
print(json.dumps(results))
"""
created = False
try:
    docker('create', '--name', name, '--network', 'none', '--env-file', env_file,
           '-e', 'INGREDIENT_VISION_ENABLED=true', '-e', 'OMP_NUM_THREADS=1',
           '-e', 'MKL_NUM_THREADS=1', '-e', 'OPENBLAS_NUM_THREADS=1', build['aiImage'])
    created = True
    docker('cp', image, name + ':/tmp/probe.jpg')
    docker('start', name)
    try:
        results = json.loads(docker('exec', name, 'python', '-c', probe, timeout=300))
    except RuntimeError:
        print('Isolated container state:', docker('inspect', '--format',
              '{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}', name))
        raise
finally:
    if created:
        docker('rm', '-f', '-v', name)
baseline, guarded = results['false'], results['true']
passed = (baseline['http'] == 200 and baseline['success'] is True and baseline['source'] == 'real'
          and 'yolo' in baseline['methods'] and guarded['http'] == 200 and guarded['success'] is True
          and guarded['source'] == 'real' and guarded['guardModel'] and not guarded['methods'])
receipt = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'aiImage': build['aiImage'],
           'revision': build['revisions']['ai'], 'imageSha256': hashlib.sha256(image.read_bytes()).hexdigest(),
           'network': 'none', 'cpuThreadLimit': 1, 'referenceMountPresent': False, 'results': results, 'passed': passed,
           'scope': 'Missing reference fail-closed probe only. No private vision inference was exercised.'}
args.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('Missing reference fail-closed probe:', passed)
if not passed:
    raise SystemExit(1)
