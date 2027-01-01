"""Recreate only the demo AI after the final quantity/allergy regression build."""
import datetime
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
STACK=ROOT/'.local-demo-20261231'
NAME='chefkix-local-latest-ai-service'

def inspect():return json.loads(subprocess.check_output(['docker','inspect',NAME],timeout=30))[0]
def main():
    old=inspect()
    receipt=json.loads((OUT/'deployment-backends.json').read_text(encoding='utf-8'))
    last=OUT/'deployment-ai-final.json'
    expected=json.loads(last.read_text(encoding='utf-8')) if last.exists() else next(r for r in receipt['services'] if r['name']=='/'+NAME)
    assert old['Image']==expected['imageId'],'The demo AI changed outside this rollout.'
    command=['docker','compose','--project-name','chefkix-local-latest','--env-file','.private.env',
             '-f','compose.local.json','up','-d','--no-deps','--force-recreate','--pull','never','ai-service']
    with (PRIVATE/'rollout-final-ai.log').open('w',encoding='utf-8') as log:
        subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        current=inspect()
        if current['State'].get('Health',{}).get('Status')=='healthy':break
        time.sleep(2)
    else:raise RuntimeError('The final AI did not become healthy')
    value=dict(deployedAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        name=current['Name'],tag=current['Config']['Image'],imageId=current['Image'],health='healthy',
        scope='Only the ChefKix demo AI service; source rule and amount calculation update')
    (OUT/'deployment-ai-final.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(value))

if __name__=='__main__':main()
