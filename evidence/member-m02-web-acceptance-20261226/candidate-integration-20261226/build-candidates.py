"""Build the exact open M-02 candidates locally. Never publish or deploy."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import hashlib
import json
import os
import subprocess
import time
import uuid

ROOT = Path(os.environ.get('M02_WORKSPACE_ROOT', Path(__file__).resolve().parents[2])).resolve()
OUT = ROOT / 'artifacts/m02-candidate-integration-20261226'
REPOS = {
    'ai': (ROOT / 'artifacts/m02-detector-overlap-20261226/ai', '6208d148f732419b2f6bde0d24bbe1c94b2f5498'),
    'backend': (ROOT / 'artifacts/m02-additional-sources-20261226/monolith', '9d536ab1e9f5c1414e175f7c883a0dd26b57a5f4'),
    'frontend': (ROOT / 'artifacts/m02-visible-source-20261226/fe', '6fcc70f8458586495807949bbae6f6ef9bcbf878'),
}
BASE = 'chefkix-m02-ai-provenance:20261226'
BASE_ID = 'sha256:bb25262f978618298abd44754a1f985ab7342115efd5216c22ac6949e75fa711'
AI_TAG = 'chefkix-m02-candidate-ai:6208d148'
FE_TAG = 'chefkix-m02-candidate-fe:6fcc70f8'

def run(*args, timeout=120):
    return subprocess.run(list(map(str, args)), capture_output=True, check=True, timeout=timeout).stdout

def docker(*args, timeout=120):
    return run('docker', *args, timeout=timeout).decode('utf8').strip()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def logged(path, *args, timeout=1800):
    with path.open('wb') as log:
        subprocess.run(list(map(str, args)), stdout=log, stderr=subprocess.STDOUT, check=True, timeout=timeout)

if OUT.exists():
    raise SystemExit('Output directory already exists')
for name, (repo, revision) in REPOS.items():
    actual = run('git', '-C', repo, 'rev-parse', 'HEAD').decode().strip()
    if actual != revision or run('git', '-C', repo, 'status', '--porcelain').strip():
        raise SystemExit(name + ' checkout does not match the pinned clean revision')
if docker('image', 'inspect', '--format', '{{.Id}}', BASE) != BASE_ID:
    raise SystemExit('AI base image does not match')
for tag in (AI_TAG, FE_TAG):
    if subprocess.run(['docker', 'image', 'inspect', tag], capture_output=True).returncode == 0:
        raise SystemExit('Candidate tag already exists: ' + tag)
OUT.mkdir(parents=True)
prefix = 'm02-build-' + uuid.uuid4().hex
created = []
with TemporaryDirectory(prefix='m02-candidates-') as temp:
    work = Path(temp)
    try:
        archive = work / 'backend.tar.gz'
        run('git', '-C', REPOS['backend'][0], 'archive', '--format=tar.gz', '-o', archive, 'HEAD')
        mongo = prefix + '-mongo'
        docker('create', '--name', mongo, '--network', 'none', 'mongo:7.0', '--port', '27189', '--bind_ip', '127.0.0.1')
        created.append(mongo)
        docker('start', mongo)
        for _ in range(90):
            ping = subprocess.run(['docker', 'exec', mongo, 'mongosh', '--quiet', '--port', '27189',
                                   '--eval', 'db.adminCommand({ping:1}).ok'], capture_output=True)
            if ping.returncode == 0 and ping.stdout.strip() == b'1':
                break
            time.sleep(1)
        else:
            raise RuntimeError('Disposable Mongo did not become ready')
        build = prefix + '-maven'
        docker('create', '--name', build, '--network', 'container:' + mongo, '--mount',
               'type=volume,source=chefkix-m02-maven-cache,target=/root/.m2', '--entrypoint', 'sh',
               'maven:3.9.9-eclipse-temurin-21', '-c', 'mkdir -p /tmp/build && tar -xzf /tmp/source.tar.gz -C /tmp/build && '
               'cd /tmp/build && mvn -o -pl application -am -DmemberPhotoTestMongoPort=27189 package')
        created.append(build)
        docker('cp', archive, build + ':/tmp/source.tar.gz')
        logged(OUT / 'backend-build.log', 'docker', 'start', '-a', build)
        if docker('inspect', '--format', '{{.State.ExitCode}}', build) != '0':
            raise RuntimeError('Backend build failed; inspect the local log')
        jar = OUT / 'app.jar'
        docker('cp', build + ':/tmp/build/application/target/application-1.0.0-SNAPSHOT.jar', jar)
    finally:
        for name in reversed(created):
            subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)

    ai = work / 'ai'
    ai.mkdir()
    ai_zip = work / 'ai.zip'
    run('git', '-C', REPOS['ai'][0], 'archive', '--format=zip', '-o', ai_zip, 'HEAD', 'src')
    with ZipFile(ai_zip) as z:
        z.extractall(ai)
    (ai / 'Dockerfile').write_text('FROM ' + BASE + '\nCOPY src/ /app/src/\n', encoding='utf8')
    logged(OUT / 'ai-build.log', 'docker', 'build', '--network', 'none', '-t', AI_TAG, ai)
    expected = {p.relative_to(ai).as_posix(): digest(p.read_bytes()) for p in (ai / 'src').rglob('*') if p.is_file()}
    check = "from pathlib import Path;import json,hashlib;print(json.dumps({str(p.relative_to('/app')):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/app/src').rglob('*') if p.is_file() and '__pycache__' not in str(p)}))"
    actual = json.loads(docker('run', '--rm', '--network', 'none', '--entrypoint', 'python', AI_TAG, '-c', check))
    if actual != expected:
        raise RuntimeError('AI source inventory differs from the pinned checkout')

    fe = work / 'fe'
    fe_zip = work / 'fe.zip'
    run('git', '-C', REPOS['frontend'][0], 'archive', '--format=zip', '-o', fe_zip, 'HEAD')
    with ZipFile(fe_zip) as z:
        z.extractall(fe)
    logged(OUT / 'frontend-build.log', 'docker', 'build', '-t', FE_TAG,
           '--build-arg', 'NEXT_PUBLIC_APP_URL=http://127.0.0.1:3000', '--build-arg', 'NEXT_PUBLIC_BASE_URL=/',
           '--build-arg', 'NEXT_PUBLIC_KEYCLOAK_URL=http://localhost:8180',
           '--build-arg', 'NEXT_PUBLIC_GRAPH_EXPLORER_ENABLED=true',
           '--build-arg', 'NEXT_PUBLIC_GRAPH_EVIDENCE_ENABLED=true',
           '--build-arg', 'NEXT_PUBLIC_M02_TIMING_ENABLED=true', fe)

receipt = {'revisions': {name: rev for name, (_, rev) in REPOS.items()}, 'aiBaseImage': BASE_ID,
           'aiImage': docker('image', 'inspect', '--format', '{{.Id}}', AI_TAG),
           'frontendImage': docker('image', 'inspect', '--format', '{{.Id}}', FE_TAG),
           'backendJarSha256': digest(jar.read_bytes()), 'verifiedAiSourceFiles': len(expected),
           'scope': 'Local candidate builds only. Backend Maven tests use disposable Mongo; no deployment.'}
(OUT / 'build-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('Built and verified local M-02 candidates')
