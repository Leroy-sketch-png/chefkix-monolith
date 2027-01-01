"""Replace only the local latest backend/frontend, preserving configuration and rollback images."""
import datetime
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[3]
STACK = ROOT / '.local-demo-20261231'
OUT = ROOT / 'output/mapping-live-rollout-20270101'
PRIVATE = STACK / 'private/mapping-rollout-20270101'
CONFIG = STACK / 'compose.local.json'
TAGS = {'chefkix': 'chefkix-local-demo-backend:mapping-reviewed-20270101',
        'frontend': 'chefkix-local-demo-frontend:mapping-reviewed-20270101'}


def inspect(names):
    return json.loads(subprocess.check_output(['docker', 'inspect', *names], timeout=45))


def main():
    frontend_only='--frontend-only' in sys.argv
    tags={'frontend':'chefkix-local-demo-frontend:mapping-reviewed-20270101-ui2'} if frontend_only else TAGS
    if frontend_only:
        previous=json.loads((OUT/'deployment-after.json').read_text(encoding='utf-8'))
        before=previous['services']
        (OUT/'deployment-after-v1.json').write_text(json.dumps(previous,indent=2)+'\n',encoding='utf-8')
    else:
        before = json.loads((OUT / 'deployment-before.json').read_text(encoding='utf-8'))
    current = inspect(['chefkix-local-latest-chefkix', 'chefkix-local-latest-frontend'])
    assert {r['Name']:r['Image'] for r in current} == {r['name']:r['imageId'] for r in before}, 'Runtime changed during preparation; inspect before replacing it'
    images = inspect(list(tags.values()))
    for image in images:
        assert image['Config']['Labels'].get('com.chefkix.mapping-review') == '20270101'
    config = json.loads(CONFIG.read_text(encoding='utf-8-sig'))
    original = CONFIG.read_bytes()
    (PRIVATE / 'compose-immediately-before-rollout.json').write_bytes(original)
    for service, tag in tags.items():
        config['services'][service]['image'] = tag
    CONFIG.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    command = ['docker', 'compose', '--project-name', 'chefkix-local-latest', '--env-file', '.private.env',
               '-f', 'compose.local.json', 'up', '-d', '--no-deps', '--pull', 'never', *tags.keys()]
    try:
        with (PRIVATE / 'rollout.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, cwd=STACK, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            services = inspect(['chefkix-local-latest-chefkix', 'chefkix-local-latest-frontend'])
            states = {r['Name']: {'status':r['State']['Status'], 'health':r['State'].get('Health',{}).get('Status')} for r in services}
            if all(v['status'] == 'running' and v['health'] == 'healthy' for v in states.values()):
                break
            if any(v['status'] in {'dead','exited'} for v in states.values()):
                raise RuntimeError('A new application container exited')
            time.sleep(4)
        else:
            raise RuntimeError('New application did not become healthy in time')
        with urllib.request.urlopen('http://localhost:3300/scan', timeout=30) as response:
            assert response.status == 200
        result = {'deployedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'appUrl':'http://localhost:3300', 'services':[{'name':r['Name'], 'imageId':r['Image'],
                      'tag':r['Config']['Image'], 'health':r['State'].get('Health',{}).get('Status')} for r in services],
                  'unchangedServices':'All services other than chefkix and frontend', 'databaseBackfill':False}
        (OUT / 'deployment-after.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(result),flush=True)
    except Exception:
        CONFIG.write_bytes(original)
        with (PRIVATE / 'rollback.log').open('w', encoding='utf-8') as log:
            subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,timeout=180)
        raise


if __name__ == '__main__':
    main()
