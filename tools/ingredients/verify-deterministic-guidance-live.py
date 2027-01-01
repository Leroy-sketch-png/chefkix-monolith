"""Real Java/AI boundary, source calculations, recipe allocation and safety controls."""
import os
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
path=Path(__file__).with_name('verify-shared-allergen-live.py')
spec=importlib.util.spec_from_file_location('shared_acceptance',path)
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
shared.OUT=OUT;shared.PRIVATE=PRIVATE

def main():
    shutil.copy2(ROOT/'output/allergen-shared-ui-20270101/positive-controls-15.json',OUT/'positive-controls-15.json')
    shared.main()
    cases=[
        ('butter','ghee','Melt butter into sauce',115,'g','fat_balance',93.2765),
        ('honey','agave nectar','Mix honey into dressing',100,'g','sugar_solids_balance',100*82.12/68.03),
        ('salt','soy sauce','Season the soup',2,'g','sodium_balance',2*38758/5493),
        ('garlic','garlic powder','Season the soup',2,'medium cloves','source_recipe_scale',None),
        ('eggs','flax eggs','Mix cake batter',3,'eggs','source_recipe_scale',None),
        ('apple','pear','Slice into salad',150,'g','edible_portion_mass',150),
    ]
    rows=[]
    for a,b,step,q,unit,kind,expected in cases:
        body=shared.success('/api/v1/knowledge/ingredient-policy/evaluate',
            dict(original=a,candidates=[b],step=step,quantity=q,unit=unit,locale='vi'))
        value=body['results'][0]
        guide=value['guidance']
        assert value['allergenAssessment']['decision']=='allow_bounded'
        assert guide['usesLlm'] is False and guide['canAutoApply'] is False
        assert guide['calculation']['kind']==kind,(a,b,guide)
        if expected is not None:assert abs(guide['calculation']['outputRangeG'][0]-expected)<.0001
        if a=='garlic':assert guide['amount']=='0.5 tsp'
        if a=='eggs':assert guide['amount']=='3 tbsp ground flaxseed + 9 tbsp water'
        rows.append(value)
    shared.write('live-quantity-calculations.json',rows)
    # Read the existing user session, without changing allergies or progress.
    code,body=shared.request('/api/v1/auth/login',{'emailOrUsername':'testuser','password':os.environ['CHEFKIX_DEMO_PASSWORD']},auth=False)
    assert code==200 and body.get('success')
    shared.TOKEN=body['data'].get('accessToken') or body['data'].get('token')
    session=shared.success('/api/v1/cooking-sessions/current')
    recipe=session['recipe'];recipe_id=recipe.get('id') or recipe.get('recipeId') or session.get('recipeId')
    assert recipe_id
    result=shared.success('/api/v1/knowledge/ingredient-policy/evaluate',dict(
        original='Butter',candidates=['Coconut oil'],recipeId=recipe_id,stepNumber=2,locale='vi'))
    assert result['quantityContext']['quantity'] is not None,result['quantityContext']
    assert result['results'][0]['guidance']['calculation'] is not None,result['results'][0]['guidance']
    after=shared.success('/api/v1/cooking-sessions/current')
    fields=['sessionId','currentStep','completedSteps','status']
    assert [session.get(k) for k in fields]==[after.get(k) for k in fields]
    shared.write('live-recipe-step-quantity.json',dict(quantityContext=result['quantityContext'],
        result=result['results'][0],cookingProgressPreserved=True,recipeTitle=recipe.get('title')))
    print('Live amount cases and authored Cook Now step quantity passed; ranking unchanged and cooking progress preserved.')

if __name__=='__main__':main()
