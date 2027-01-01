"""Restart only the local AI app with the source-bound flax identity correction."""
import datetime
import json
import pathlib
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
STACK = ROOT / '.local-demo-20261231'
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
PRIVATE = STACK / 'private/ingredient-policy-20270101'


def main():
    name = 'chefkix-local-latest-ai-service'
    previous = json.loads(subprocess.check_output(['docker', 'inspect', name]))[0]
    config_path = STACK / 'compose.local.json'
    before = config_path.read_bytes()
    (PRIVATE / 'compose-before-flax-ai.json').write_bytes(before)
    config = json.loads(before.decode('utf-8-sig'))
    # The frontend may have a simultaneous build; preserve its current selection.
    config['services']['ai-service']['image'] = 'chefkix-local-demo-ai:ingredient-policy-20270101'
    current = json.loads(subprocess.check_output(['docker', 'inspect', name]))[0]
    assert current['Image'] == previous['Image']
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    command = ['docker','compose','--project-name','chefkix-local-latest','--env-file','.private.env',
               '-f','compose.local.json','up','-d','--no-deps','--pull','never','ai-service']
    with (PRIVATE / 'rollout-flax-ai.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=STACK, stdout=log, stderr=subprocess.STDOUT, timeout=120, check=True)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        current = json.loads(subprocess.check_output(['docker', 'inspect', name]))[0]
        if current['State'].get('Health',{}).get('Status') == 'healthy':
            break
        time.sleep(2)
    else:
        raise RuntimeError('AI health deadline exceeded; inspect private rollout log')
    receipt = {'deployedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'beforeImageId':previous['Image'], 'afterImageId':current['Image'],
               'health':current['State']['Health']['Status'],
               'scope':'Only AI service restarted; exact reviewed flaxseed-water recipe identity corrected.'}
    (OUT / 'deployment-ai-flax-correction.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
