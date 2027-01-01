"""Guarded rollout of the three app services, keeping infrastructure untouched."""
import datetime
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[3]
STACK=ROOT/'.local-demo-20261231'
OUT=ROOT/'output/ingredient-policy-acceptance-20270101'
PRIVATE=STACK/'private/ingredient-policy-20270101'
TAGS={'ai-service':'chefkix-local-demo-ai:ingredient-policy-20270101',
      'chefkix':'chefkix-local-demo-backend:ingredient-policy-20270101',
      'frontend':'chefkix-local-demo-frontend:ingredient-policy-20270101'}
NAMES=['chefkix-local-latest-'+n for n in ['ai-service','chefkix','frontend']]


def inspect(names):return json.loads(subprocess.check_output(['docker','inspect',*names]))


def main():
    backend_only='--backend-only' in sys.argv
    tags={k:v for k,v in TAGS.items() if k!='frontend'} if backend_only else TAGS
    current=inspect(NAMES)
    expected=json.loads((OUT/'deployment-intermediate.json' if (OUT/'deployment-intermediate.json').exists() else OUT/'deployment-before.json').read_text(encoding='utf-8'))
    selected={'/chefkix-local-latest-'+name for name in tags}
    assert {r['Name']:r['Image'] for r in current if r['Name'] in selected}=={r['name']:r['imageId'] for r in expected if r['name'] in selected},'Runtime changed; inspect before replacing selected services'
    for image in inspect(list(tags.values())):
        assert image['Config']['Labels'].get('com.chefkix.ingredient-policy')=='20270101'
    path=STACK/'compose.local.json';before=path.read_bytes()
    config=json.loads(before.decode('utf-8-sig'))
    (PRIVATE/('compose-before-backends.json' if backend_only else 'compose-before-final.json')).write_bytes(before)
    for name,tag in tags.items():config['services'][name]['image']=tag
    path.write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    command=['docker','compose','--project-name','chefkix-local-latest','--env-file','.private.env','-f','compose.local.json','up','-d','--no-deps','--pull','never',*tags]
    try:
        with (PRIVATE/('rollout-backends.log' if backend_only else 'rollout-final.log')).open('w',encoding='utf-8') as log:
            subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
        deadline=time.monotonic()+300
        while time.monotonic()<deadline:
            after=inspect(NAMES)
            if all(r['State']['Status']=='running' and r['State'].get('Health',{}).get('Status')=='healthy' for r in after):break
            if any(r['State']['Status'] in {'dead','exited'} for r in after):raise RuntimeError('Application service exited')
            time.sleep(3)
        else:raise RuntimeError('Application health deadline exceeded')
        with urllib.request.urlopen('http://127.0.0.1:3300/scan',timeout=30) as response:assert response.status==200
        rows=[{'name':r['Name'],'imageId':r['Image'],'tag':r['Config']['Image'],'health':r['State']['Health']['Status']} for r in after]
        receipt={'deployedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'services':rows,
                 'infrastructureChanged':False,'databaseBackfill':False,'appUrl':'http://localhost:3300'}
        (OUT/('deployment-intermediate.json' if backend_only else 'deployment-final.json')).write_text(json.dumps(rows if backend_only else receipt,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(receipt),flush=True)
    except Exception:
        path.write_bytes(before)
        with (PRIVATE/'rollback.log').open('w',encoding='utf-8') as log:
            subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,timeout=180)
        raise


if __name__=='__main__':main()
