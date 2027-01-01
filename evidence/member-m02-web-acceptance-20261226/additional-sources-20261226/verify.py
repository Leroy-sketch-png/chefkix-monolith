"""Run targeted tests against the committed source in an isolated Maven container."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import uuid

HERE = Path(__file__).resolve().parent
REPO = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], cwd=HERE, encoding='utf-8').strip())
NAME = 'm02-source-coverage-' + uuid.uuid4().hex


def run(*args):
    return subprocess.check_output(list(map(str, args)), stderr=subprocess.STDOUT, timeout=1800)


with TemporaryDirectory(prefix='m02-source-coverage-') as temp:
    archive = Path(temp) / 'source.tar.gz'
    run('git', '-C', REPO, 'archive', '--format=tar.gz', '-o', archive, 'HEAD')
    created = False
    try:
        command = ('mkdir -p /tmp/build && tar -xzf /tmp/source.tar.gz -C /tmp/build && cd /tmp/build && '
                   'mvn -o -pl culinary -am '
                   '-Dtest=AdditionalPhotoSourceCoverageTest,ObservedPhotoSourceCoverageTest,PhotoSubstitutionContextSourcesTest,'
                   'PhotoSubstitutionContractTest,PhotoSubstitutionAllergenBoundaryTest '
                   '-Dsurefire.failIfNoSpecifiedTests=false test')
        run('docker', 'create', '--name', NAME, '--network', 'none', '--mount',
            'type=volume,source=chefkix-m02-maven-cache,target=/root/.m2', '--entrypoint', 'sh',
            'maven:3.9.9-eclipse-temurin-21', '-c', command)
        created = True
        run('docker', 'cp', archive, NAME + ':/tmp/source.tar.gz')
        result = subprocess.run(['docker', 'start', '-a', NAME], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=1800)
        code = int(run('docker', 'inspect', '--format', '{{.State.ExitCode}}', NAME).decode().strip())
        log = result.stdout
        if code:
            print(log[-4000:].decode('utf-8', errors='replace'))
            raise SystemExit(f'Maven exited {code}')
        # Sum only per-class summaries, excluding the Maven aggregate line.
        classes = re.findall(rb'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+).*?-- in ([^\r\n]+)', log)
        if not classes:
            raise SystemExit('No per-class test results found')
        receipt = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'testedCommit':
                   run('git', '-C', REPO, 'rev-parse', 'HEAD').decode().strip(), 'exitCode': code,
                   'scope': 'Targeted Maven tests in a network-isolated container with cached dependencies.',
                   'classes': [{'name': row[4].decode(), 'tests': int(row[0]), 'failures': int(row[1]),
                                'errors': int(row[2]), 'skipped': int(row[3])} for row in classes],
                   'logSha256': sha256(log).hexdigest()}
        (HERE / 'maven-test-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(receipt, ensure_ascii=False))
    finally:
        if created:
            subprocess.run(['docker', 'rm', '-f', '-v', NAME], capture_output=True)
