"""Exercise built candidates on a disposable internal network and loopback UI."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from urllib.request import urlopen
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--observed-snapshot', action='store_true')
parser.add_argument('--observed-targets', action='store_true')
args = parser.parse_args()
if args.observed_targets:
    args.observed_snapshot = True
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('M02_WORKSPACE_ROOT', HERE.parents[1])).resolve()
OUT = ROOT / 'artifacts/m02-candidate-integration-20261226'
FIXTURES = ROOT / 'evidence/member-m02-real-local-20261226'
FE_REPO = ROOT / 'artifacts/m02-visible-source-20261226/fe'
BUILD = json.loads((OUT / 'build-receipt.json').read_text(encoding='utf8'))
CASE_FILE = OUT / 'cases-private.json'
RECEIPT = ('browser-results-snapshot-targets.json' if args.observed_targets else
           'browser-results-snapshot.json' if args.observed_snapshot else 'browser-results-seed.json')
if (HERE / RECEIPT).exists():
    raise SystemExit('Browser receipt already exists')
if not CASE_FILE.exists():
    subprocess.run([sys.executable, str(HERE / 'prepare-cases.py'), '--workspace', str(ROOT),
                    '--output', str(CASE_FILE)], check=True)

def docker(*args, env=None, timeout=120):
    return subprocess.run(['docker', *map(str, args)], check=True, env=env, capture_output=True,
                          text=True, encoding='utf8', timeout=timeout).stdout.strip()

ai = BUILD['aiImage']
fe = BUILD['frontendImage']
backend = docker('image', 'inspect', '--format', '{{.Id}}', 'chefkix-infrastructure-chefkix')
for image in (ai, fe, backend, 'mongo:7.0', 'redis:7-alpine', 'maven:3.9.9-eclipse-temurin-21'):
    docker('image', 'inspect', '--format', '{{.Id}}', image)
key_line = next(line for line in (FIXTURES / 'detector-test.env').read_text(encoding='utf-8-sig').splitlines()
                if line.startswith('AI_SERVICE_API_KEY='))
env = dict(os.environ, AI_SERVICE_API_KEY=key_line.partition('=')[2])
prefix = 'm02-web-' + uuid.uuid4().hex
network = prefix + '-net'
created = []
network_created = False

def create(name, *args):
    container = prefix + '-' + name
    docker('create', '--name', container, '--network', network, *args, env=env)
    created.append(container)
    return container

try:
    docker('network', 'create', '--internal', network)
    network_created = True
    mongo = create('mongo', '--network-alias', 'm02-mongo', 'mongo:7.0')
    redis = create('redis', '--network-alias', 'm02-redis', 'redis:7-alpine')
    issuer = create('issuer', '--network-alias', 'm02-issuer', '--entrypoint', 'java',
                    'maven:3.9.9-eclipse-temurin-21', '/tmp/TestIssuer.java')
    docker('cp', FIXTURES / 'TestIssuer.java', issuer + ':/tmp/TestIssuer.java')
    api = create('backend', '--network-alias', 'chefkix', '--env-file', FIXTURES / 'backend-test.env',
                 '--entrypoint', 'java', backend, '-jar', '/tmp/app.jar')
    docker('cp', OUT / 'app.jar', api + ':/tmp/app.jar')
    detector = create('ai', '--network-alias', 'ai-service', '--env-file', FIXTURES / 'detector-test.env',
                      '-e', 'INGREDIENT_VISION_ENABLED=false', ai)
    frontend = create('frontend', '--network-alias', 'frontend', '-p', '127.0.0.1::3000',
                      '-e', 'BACKEND_URL=http://chefkix:8080', '-e', 'AI_SERVICE_URL=http://ai-service:8000',
                      '-e', 'INGREDIENT_DETECTION_BACKEND_URL=http://ai-service:8000/api/v1/ingredient-detection',
                      '-e', 'AI_SERVICE_API_KEY', fe)
    for container in (mongo, redis, issuer, api, detector):
        docker('start', container)
    wait = """import time, urllib.request
for url in ['http://m02-issuer:18080/token', 'http://chefkix:8080/api/v1/knowledge/ingredients', 'http://ai-service:8000/health/live']:
 for _ in range(120):
  try:
   with urllib.request.urlopen(url, timeout=5) as r:
    if r.status == 200: break
  except Exception: pass
  time.sleep(1)
 else: raise SystemExit('Service readiness failed')
"""
    docker('exec', detector, 'python', '-c', wait, timeout=420)
    seed = """const c=db.getSiblingDB('chefkix_m02_e2e').user_profiles;
c.insertMany([{userId:'m02-e2e-test',username:'m02-e2e-test',email:'test@example.invalid',allergenFlags:[]},
{userId:'m02-e2e-soy',username:'m02-e2e-soy',email:'soy@example.invalid',allergenFlags:['soy']}]);"""
    docker('exec', mongo, 'mongosh', '--quiet', '--eval', seed)
    if args.observed_snapshot:
        # This only writes to the disposable MongoDB created above. The fixture
        # contains observed public graph records, not a complete production dump.
        fixtures = ROOT / 'artifacts/m02-additional-sources-20261226/monolith/culinary/src/test/resources/m02'
        for name in ('observed-ingredients-20261226.json', 'observed-ingredients-extended-20261226.json'):
            docker('cp', fixtures / name, mongo + ':/tmp/' + name)
        if args.observed_targets:
            docker('cp', HERE / 'observed-targets-20261226.json', mongo + ':/tmp/observed-targets-20261226.json')
        compare = """const fs=require('fs'); const c=db.getSiblingDB('chefkix_m02_e2e').kg_ingredients;
const fields=['canonicalName','name','category','aliases','commonUnits','allergenFlags','isCommon','substitutions'];
const names=['observed-ingredients-20261226.json','observed-ingredients-extended-20261226.json'];
if (INCLUDE_TARGETS) names.push('observed-targets-20261226.json');
const records=new Map(); for(const f of names) for(const n of JSON.parse(fs.readFileSync('/tmp/'+f,'utf8')).ingredients) records.set(n.canonicalName,n);
const differences=[]; for(const n of records.values()) {const old=c.findOne({canonicalName:n.canonicalName});
 if(['eggs','lemon','bell pepper'].includes(n.canonicalName)) differences.push({canonicalName:n.canonicalName,
  missing:!old, differingFields:old?fields.filter(k=>JSON.stringify(old[k]??null)!==JSON.stringify(n[k]??null)):fields});
 const values={}; for(const k of fields) if(k in n) values[k]=n[k];
 c.updateOne({canonicalName:n.canonicalName},{$set:values},{upsert:true}); }
print(JSON.stringify({records:records.size,differences}));""".replace('INCLUDE_TARGETS', 'true' if args.observed_targets else 'false')
        comparison = json.loads(docker('exec', mongo, 'mongosh', '--quiet', '--eval', compare))
        comparison_file = 'snapshot-comparison-targets.json' if args.observed_targets else 'snapshot-comparison.json'
        (HERE / comparison_file).write_text(json.dumps(comparison, indent=2) + '\n', encoding='utf8')
    docker('start', frontend)
    docker('network', 'connect', 'bridge', frontend)
    port = docker('port', frontend, '3000/tcp').rsplit(':', 1)[-1]
    base = 'http://127.0.0.1:' + port
    for _ in range(90):
        try:
            with urlopen(base + '/scan', timeout=5) as response:
                if response.status == 200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError('Frontend readiness failed')
    revisions = BUILD['revisions']
    images = {'frontend': fe, 'ai': ai, 'backendBase': backend,
              'backendJarSha256': hashlib.sha256((OUT / 'app.jar').read_bytes()).hexdigest()}
    test_env = dict(os.environ, M02_WEB_BASE=base, M02_ISSUER_CONTAINER=issuer,
                    M02_CASES=str(CASE_FILE), M02_REVISIONS=json.dumps(revisions), M02_IMAGES=json.dumps(images),
                    M02_PLAYWRIGHT_PACKAGE=os.environ.get('M02_PLAYWRIGHT_PACKAGE',
                        str(ROOT / 'artifacts/m02-current-20261226/fe-build/package.json')),
                    M02_EVIDENCE_MODULE=str(FE_REPO / 'scripts/lib/m02-live-evidence.mjs'),
                    M02_BROWSER_RECEIPT=RECEIPT)
    result = subprocess.run(['node', str(HERE / 'browser-candidates.mjs')], env=test_env, timeout=900)
    if not (HERE / RECEIPT).is_file():
        raise RuntimeError('Browser did not produce a receipt')
    print('Browser assertions exit', result.returncode)
finally:
    for name in reversed(created):
        try:
            docker('rm', '-f', '-v', name)
        except subprocess.SubprocessError:
            print('Cleanup failed for an isolated container')
    if network_created:
        try:
            docker('network', 'rm', network)
        except subprocess.SubprocessError:
            print('Cleanup failed for the isolated network')

# Preserve the browser's failed assertions for callers after cleanup.
sys.exit(result.returncode)
