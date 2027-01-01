"""Deploy only the selected-step fix, preserving simultaneous app/infra work."""
import datetime
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
STACK = ROOT / '.local-demo-20261231'
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
PRIVATE = STACK / 'private/ingredient-policy-20270101'
NAME = 'chefkix-local-latest-frontend'


def inspect():
    return json.loads(subprocess.check_output(['docker', 'inspect', NAME]))[0]


def main():
    snapshot = OUT / 'deployment-before-context-frontend.json'
    current = inspect()
    if '--snapshot' in sys.argv:
        snapshot.write_text(json.dumps({'name': current['Name'], 'imageId': current['Image'],
                                        'tag': current['Config']['Image']}, indent=2), encoding='utf-8')
        log = PRIVATE / 'frontend-build.log'
        prior = PRIVATE / 'frontend-build-before-context.log'
        if log.exists() and not prior.exists():
            prior.write_bytes(log.read_bytes())
        print('Recorded current frontend image for guarded replacement.')
        return
    expected = json.loads(snapshot.read_text(encoding='utf-8'))
    assert current['Image'] == expected['imageId'], 'Frontend changed during build; inspect before replacing it.'
    config_path = STACK / 'compose.local.json'
    before = config_path.read_bytes()
    (PRIVATE / 'compose-before-context-frontend.json').write_bytes(before)
    config = json.loads(before.decode('utf-8-sig'))
    config['services']['frontend']['image'] = 'chefkix-local-demo-frontend:ingredient-policy-20270101'
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    command = ['docker', 'compose', '--project-name', 'chefkix-local-latest', '--env-file', '.private.env',
               '-f', 'compose.local.json', 'up', '-d', '--no-deps', '--pull', 'never', 'frontend']
    try:
        with (PRIVATE / 'rollout-context-frontend.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, cwd=STACK, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=150)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            current = inspect()
            if current['State'].get('Health', {}).get('Status') == 'healthy':
                break
            time.sleep(2)
        else:
            raise RuntimeError('Frontend health deadline exceeded')
        receipt = {'deployedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'beforeImage': expected, 'afterImage': {'name': current['Name'], 'imageId': current['Image'],
                     'tag': current['Config']['Image'], 'health': current['State'].get('Health', {}).get('Status')},
                   'scope': 'Frontend only; selected-step context fix; existing reference-editor, compact USDA, hidden Cook FooDB and scroll changes retained.'}
        (OUT / 'deployment-context-frontend.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(receipt))
    except Exception:
        config_path.write_bytes(before)
        with (PRIVATE / 'rollback-context-frontend.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, cwd=STACK, stdout=log, stderr=subprocess.STDOUT, timeout=150)
        raise


if __name__ == '__main__':
    main()
