"""Guarded service-only rollout; never replace an unrelated local stack."""
import argparse
import datetime
import json
import pathlib
import subprocess
import time

ROOT=pathlib.Path(__file__).resolve().parents[3]
STACK=ROOT/'.local-demo-20261231'
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
PRIVATE=STACK/'private/deterministic-guidance-audit-20270101'
TAGS={'ai-service':'chefkix-local-demo-ai:deterministic-guidance-v2',
      'chefkix':'chefkix-local-demo-backend:deterministic-guidance-v2',
      'frontend':'chefkix-local-demo-frontend:deterministic-guidance-v2'}


def inspect(names):return json.loads(subprocess.check_output(['docker','inspect',*names]))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--frontend',action='store_true');args=parser.parse_args()
    selected=['frontend'] if args.frontend else ['ai-service','chefkix']
    stage='frontend' if args.frontend else 'backends'
    names=['chefkix-local-latest-'+key for key in selected]
    before=inspect(names)
    expected=json.loads((OUT/'deployment-before.json').read_text(encoding='utf-8'))
    assert {c['Name']:c['Image'] for c in before}=={c['name']:c['imageId'] for c in expected if c['name'] in {x['Name'] for x in before}},'Selected services changed since the source snapshot; inspect before replacing.'
    config_path=STACK/'compose.local.json'
    config=json.loads(config_path.read_text(encoding='utf-8-sig'))
    previous_tags={key:config['services'][key]['image'] for key in selected}
    for key in selected:config['services'][key]['image']=TAGS[key]
    (PRIVATE/('compose-before-'+stage+'.json')).write_text(json.dumps({**config,'services':{key:{**config['services'][key],'image':previous_tags[key]} for key in selected}},indent=2),encoding='utf-8')
    config_path.write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    command=['docker','compose','--project-name','chefkix-local-latest','--env-file','.private.env','-f','compose.local.json','up','-d','--no-deps','--pull','never',*selected]
    try:
        with (PRIVATE/('rollout-'+stage+'.log')).open('w',encoding='utf-8') as log:
            subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=160)
        deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            after=inspect(names)
            if all(c['State']['Status']=='running' and c['State'].get('Health',{}).get('Status')=='healthy' for c in after):break
            time.sleep(2)
        else:raise RuntimeError('Selected application service health deadline exceeded')
        receipt={'deployedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':selected,
            'services':[{'name':c['Name'],'imageId':c['Image'],'tag':c['Config']['Image'],'health':c['State']['Health']['Status']} for c in after],
            'infrastructureChanged':False,'databaseBackfill':False}
        (OUT/('deployment-'+stage+'.json')).write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(receipt))
    except Exception:
        current=json.loads(config_path.read_text(encoding='utf-8-sig'))
        for key,tag in previous_tags.items():current['services'][key]['image']=tag
        config_path.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        with (PRIVATE/('rollback-'+stage+'.log')).open('w',encoding='utf-8') as log:
            subprocess.run(command,cwd=STACK,stdout=log,stderr=subprocess.STDOUT,timeout=160)
        raise


if __name__=='__main__':main()
