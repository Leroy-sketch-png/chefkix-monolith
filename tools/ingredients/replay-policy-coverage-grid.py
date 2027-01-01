"""Same-input implementation diagnostic on the current app vocabulary, not C3/624."""
import collections
import hashlib
import importlib.util
import json
import pathlib
import sys

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/ingredient-policy-acceptance-20270101'


def main():
    sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
    from src.ingredient_policy import assess_allergens, catalog
    old_path=ROOT/'.local-demo-20261231/private/ingredient-policy-20270101/before/chefkix-ai-service/src/allergen_safety.py'
    spec=importlib.util.spec_from_file_location('old_policy_coverage_grid',old_path)
    old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
    nodes=json.loads((OUT/'graph-before.json').read_text(encoding='utf-8'))
    registry=json.loads((ROOT/'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    names=sorted({n['canonicalName'] for n in nodes}|{n['canonicalName'] for n in registry['identities']}|{r['candidate'].strip().lower() for r in catalog()['pairs']})
    profiles={'milk':'butter','eggs':'eggs','wheat':'wheat flour','cereals_gluten':'barley',
        'soybeans':'tofu','peanuts':'peanut butter','tree_nuts':'almond','fish':'salmon',
        'crustaceans':'shrimp','molluscs':'scallops','sesame':'tahini','mustard':'mustard',
        'celery':'celery','lupin':'lupin flour','sulphites':'sulphites'}
    before=collections.Counter();after=collections.Counter();rows=[]
    for flag,original in profiles.items():
        for candidate in names:
            a=old.assess_substitution(original,candidate,'allergy',allergen_flags=[flag]).decision.value
            b=assess_allergens(original,candidate,reason='allergy',allergen_flags=[flag])
            before[a]+=1;after[b['decision']]+=1
            rows.append({'original':original,'candidate':candidate,'flag':flag,'before':a,
                'after':b['decision'],'afterReason':b['reasonCode']})
    regressions=[r for r in rows if r['before']=='blocked' and r['after']!='blocked']
    # The old token matcher treated the word "egg" in two exact reviewed
    # flaxseed-water recipes as animal egg. Retain and disclose this correction.
    corrections=[r for r in regressions if r['flag']=='eggs' and r['candidate'] in
        {'flax eggs','flax egg (1 tbsp ground flax + 3 tbsp water)'} and r['after']=='allow_bounded']
    unreviewed_regressions=[r for r in regressions if r not in corrections]
    assert not unreviewed_regressions
    receipt={'kind':'exposed current-vocabulary implementation diagnostic; not independent clinical labels and not the historical 624 candidates',
        'catalogVersion':catalog()['version'],'ingredientNames':len(names),'profiles':len(profiles),'cells':len(rows),
        'baselinePolicySha256':hashlib.sha256(old_path.read_bytes()).hexdigest(),
        'before':dict(before),'after':dict(after),
        'legacyBlockedRowsNoLongerBlocked':len(regressions),
        'reviewedLegacyFalsePositiveCorrections':corrections,
        'unreviewedBlockRegressions':len(unreviewed_regressions),
        'unknownReduction':before['unknown']-after['unknown'],'rows':rows}
    (OUT/'coverage-grid-before-after.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k!='rows'},ensure_ascii=True))


if __name__=='__main__':main()
