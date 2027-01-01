"""Snapshot the current authorized demo app before shared allergen UI changes."""
import json
import pathlib
import shutil
import subprocess

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/allergen-shared-ui-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/allergen-shared-ui-20270101'
OUT.mkdir(parents=True,exist_ok=True);PRIVATE.mkdir(parents=True,exist_ok=True)
files={
 'chefkix-ai-service':['src/ingredient_policy.py','src/allergen_safety.py'],
 'chefkix-fe':['src/components/recipe/BackendIngredientPolicy.tsx','src/components/cooking/CookSwapSummary.tsx','src/components/cooking/CookingSubstitutionButton.tsx'],
}
for prefix in ['', '.local-demo-20261231/']:
    for repo,names in files.items():
        for name in names:
            target=ROOT/(prefix+repo)/name
            if target.exists():
                backup=PRIVATE/'before'/target.relative_to(ROOT)
                backup.parent.mkdir(parents=True,exist_ok=True)
                if not backup.exists():shutil.copy2(target,backup)
services=json.loads(subprocess.check_output(['docker','inspect',*[f'chefkix-local-latest-{n}' for n in ['ai-service','chefkix','frontend']]]))
snapshot=[{'name':c['Name'],'imageId':c['Image'],'tag':c['Config']['Image']} for c in services]
path=OUT/'deployment-before.json'
if not path.exists():path.write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf-8')
print('Saved current source and image snapshots; no application state changed.')
