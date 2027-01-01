"""Prepare resource-bounded local builds and record the exact prior runtime."""
import json
import pathlib
import subprocess
from importlib.machinery import SourceFileLoader

ROOT=pathlib.Path(__file__).resolve().parents[3]
STACK=ROOT/'.local-demo-20261231'
PRIVATE=STACK/'private/ingredient-policy-20270101'
OUT=ROOT/'output/ingredient-policy-acceptance-20270101'
helper=SourceFileLoader('policy_install_helper',str(pathlib.Path(__file__).with_name('install-ingredient-policy-ai.py'))).load_module()


def main():
    names=['chefkix-local-latest-chefkix','chefkix-local-latest-frontend','chefkix-local-latest-ai-service']
    snapshots=json.loads(subprocess.check_output(['docker','inspect',*names]))
    target=OUT/'deployment-before.json'
    if not target.exists():
        target.write_text(json.dumps([{'name':r['Name'],'imageId':r['Image'],'tag':r['Config']['Image'],'health':r['State'].get('Health',{}).get('Status')} for r in snapshots],indent=2)+'\n',encoding='utf-8')
    # An older source-detail test imports this formatter, but the reviewed
    # library exposed only the numeric delta. Preserve the numeric semantics.
    for repo in ['chefkix-fe','.local-demo-20261231/chefkix-fe']:
        p=ROOT/repo/'src/lib/usda-foundation.ts';s=p.read_text(encoding='utf-8')
        if 'export function formatFoundationDelta(' not in s:
            s+='''
/** Compatibility formatter for the existing finite, compatible nutrient delta. */
export function formatFoundationDelta(first: UsdaFoundationNutrient, second: UsdaFoundationNutrient) {
    const value = usdaNutrientDelta(first, second)
    if (value === null) return null
    const rounded = Number(value.toFixed(4))
    return rounded === 0 ? '0' : `${rounded > 0 ? '+' : ''}${rounded}`
}
'''
        s=s.replace('export function formatFoundationAmount(nutrient: UsdaFoundationNutrient) {', "export function formatFoundationAmount(nutrient: UsdaFoundationNutrient, unknownLabel = 'unknown') {")
        s=s.replace("if (state === 'unknown') return 'unknown'", "if (state === 'unknown') return unknownLabel")
        helper.save(p,s)
    ai=STACK/'chefkix-ai-service'
    (ai/'Dockerfile.ingredient-policy').write_text('FROM chefkix-local-demo-ai:1d0d39f\nCOPY --chown=chefkix:chefkix src/ /app/src/\nLABEL com.chefkix.ingredient-policy="20270101"\n',encoding='utf-8')
    (ai/'Dockerfile.ingredient-policy.dockerignore').write_text('**\n!src/\n!src/**\n**/__pycache__\n**/*.pyc\n',encoding='utf-8')
    # Reuse the existing preview's public endpoints and private TURN configuration.
    build=(STACK/'Build-Mapping-Frontend.ps1').read_text(encoding='utf-8')
    build=build.replace('chefkix-local-demo-frontend:mapping-reviewed-20270101-ui2','chefkix-local-demo-frontend:ingredient-policy-20270101')
    build=build.replace('com.chefkix.mapping-review=20270101','com.chefkix.ingredient-policy=20270101')
    build=build.replace('../private/mapping-rollout-20270101/frontend-build.log','../private/ingredient-policy-20270101/frontend-build.log')
    build=build.replace('Reviewed mapping frontend image built.','Shared ingredient-policy frontend image built.')
    (STACK/'Build-Ingredient-Policy-Frontend.ps1').write_text(build,encoding='utf-8')
    print('Build contexts prepared. Prior three application images recorded; infrastructure unchanged.')


if __name__=='__main__':main()
