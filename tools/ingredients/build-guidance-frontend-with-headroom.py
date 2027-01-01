"""Temporarily pause only this demo's AI while compiling, then restore it."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
NAME='chefkix-local-latest-ai-service'

def main():
    info=json.loads(subprocess.check_output(['docker','inspect',NAME],timeout=30))[0]
    deployed=json.loads((OUT/'deployment-backends.json').read_text(encoding='utf-8'))
    final=OUT/'deployment-ai-final.json'
    expected=json.loads(final.read_text(encoding='utf-8'))['imageId'] if final.exists() else next(r['imageId'] for r in deployed['services'] if r['name']=='/'+NAME)
    assert info['Image']==expected and info['State']['Running'],'Demo AI changed or was already stopped; inspect before pausing.'
    old_log=PRIVATE/'frontend-build.log'
    if old_log.exists() and not (PRIVATE/'frontend-build-aborted.log').exists(): shutil.copy2(old_log,PRIVATE/'frontend-build-aborted.log')
    subprocess.run(['docker','stop','-t','20',NAME],check=True,timeout=60,stdout=subprocess.DEVNULL)
    try:
        print('Paused only the current ChefKix AI service for compilation headroom.',flush=True)
        if '--frontend-only' not in sys.argv:
            prepare_ai()
        if '--profile-qa' in sys.argv:
            subprocess.run([sys.executable,str(Path(__file__).with_name('verify-profile-allergen-qa.py'))],check=True)
        if '--ai-only' not in sys.argv:
            subprocess.run([shutil.which('pwsh') or 'powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'.local-demo-20261231/Build-Deterministic-Guidance-Frontend.ps1')],check=True)
    finally:
        subprocess.run(['docker','start',NAME],check=True,timeout=60,stdout=subprocess.DEVNULL)
        print('Restored the same ChefKix AI service after the build checks.',flush=True)

def prepare_ai():
        with (PRIVATE/'ai-build.log').open('w',encoding='utf-8') as log:
            subprocess.run(['docker','build','--progress=plain','-f','Dockerfile.ingredient-policy',
                '-t','chefkix-local-demo-ai:deterministic-guidance-v2','--label','com.chefkix.guidance=v2','.'],
                cwd=ROOT/'.local-demo-20261231/chefkix-ai-service',stdout=log,stderr=subprocess.STDOUT,check=True)
        tests=['test_allergen_safety_unit.py','test_ingredient_policy.py','test_allergen_assessment_contract.py',
               'test_deterministic_guidance.py','test_allergen_jurisdiction_matrix.py',
               'test_allergen_benchmark_runner_v2.py','test_pantry_graph_preflight_route.py']
        command='python -m pip install --target /tmp/guidance-qa pytest==8.3.5 >/tmp/pytest-install.log 2>&1 && python -m pytest '
        command+=' '.join('/qa/'+name for name in tests)+' -q --disable-warnings'
        with (PRIVATE/'ai-tests.log').open('w',encoding='utf-8') as log:
            subprocess.run(['docker','run','--rm','--memory','1024m','--cpus','1','--entrypoint','/bin/sh',
                '-e','PYTHONPATH=/tmp/guidance-qa:/app','-v',(ROOT/'chefkix-ai-service/tests').as_posix()+':/qa:ro',
                'chefkix-local-demo-ai:deterministic-guidance-v2','-c',command],stdout=log,stderr=subprocess.STDOUT,check=True)
        print('Final AI image and allergy/guidance regression suite passed before frontend compilation.',flush=True)

if __name__=='__main__':main()
