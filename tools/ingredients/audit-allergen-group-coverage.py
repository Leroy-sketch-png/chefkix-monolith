"""Export every in-scope ingredient and every supported source category."""
import csv
import datetime
import hashlib
import json
import pathlib
import sys

ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
from src.ingredient_policy import assess_allergens,catalog
from src.allergen_assessment import group_registry
OUT=ROOT/'output/allergen-shared-ui-20270101'


def export(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as output:
        writer=csv.DictWriter(output,list(rows[0]));writer.writeheader();writer.writerows(rows)


def main():
    registry=group_registry();data=catalog()
    positives={'milk':'ghee','eggs':'egg whites','wheat':'wheat flour','cereals_gluten':'barley',
        'soybeans':'tofu','peanuts':'peanut','tree_nuts':'almond','fish':'salmon','crustaceans':'shrimp',
        'molluscs':'scallops','sesame':'sesame seeds','mustard':'mustard seeds','celery':'celery',
        'lupin':'lupin flour','sulphites':'sulphites'}
    rows=[];controls=[]
    for group in registry['groups']:
        example=positives[group['id']];result=assess_allergens('butter',example,allergen_flags=[group['id']])
        assert result['decision']=='blocked' and group['id'] in result['matchedAllergens']
        rows.append({'id':group['id'],'label_vi':group['labelVi'],'label_en':group['labelEn'],
            'positive_control':example,'control_decision':result['decision'],
            'matched_groups':'; '.join(result['matchedAllergens']),
            'source_urls':'; '.join(data['sources'][ref]['url'] for ref in group['sourceRefs']),
            'note':group.get('noteVi','Classification of declared ingredient sources; product and cross-contact not verified.')})
        controls.append({'group':group['id'],'candidate':example,'assessment':result})
    export('15-nhom-di-ung-va-nguon.csv',rows)
    names=json.loads((ROOT/'chefkix-ai-service/tests/fixtures/ingredient-policy-runtime-names-v1.json').read_text(encoding='utf-8'))
    identities=json.loads((ROOT/'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))['identities']
    assert len(identities)==79
    for identity in identities:
        assert identity['canonicalName'] in names
        assert assess_allergens('milk',identity['canonicalName'])['evidence']['chefkixId']==identity['id']
    ingredients=[]
    for name in names:
        value=assess_allergens('butter',name,allergen_flags=['milk','eggs','sesame','soybeans'])
        assert len(value['groupEvidence'])==15 and all(g['sources'] for g in value['groupEvidence'])
        ingredients.append({'name':name,'canonical_name':value['evidence'].get('canonicalName'),
            'chefkix_id':value['evidence'].get('chefkixId'), 'kind':value['evidence']['kind'],
            'present_groups':'; '.join(value['presentGroups']),'uncertain_groups':'; '.join(value['uncertainGroups']),
            'profile_groups':'; '.join(value['requestedGroups']),'matched_groups':'; '.join(value['matchedAllergens']),
            'decision':value['decision'],'profile_match':value['profileMatchStatus'],
            'source_urls':'; '.join(source['url'] for source in value['sources']),
            'group_states':'; '.join(g['id']+':'+g['status'] for g in value['groupEvidence']),
            'cross_contact':value['crossContactStatus']})
    export('236-nguyen-lieu-doi-chieu-di-ung.csv',ingredients)
    (OUT/'positive-controls-15.json').write_text(json.dumps(controls,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    summary={'checkedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'assessmentVersion':'chefkix-allergen-assessment-v2','groupRegistryVersion':registry['version'],
        'internalGroupIds':len(rows),'fsaAnnexIICategories':14,'separateFdaWheatIdentifier':True,
        'positiveControlsPassed':len(controls),'runtimeIngredientNamesChecked':len(ingredients),'canonicalSeedIds':len(identities),
        'groupStatesChecked':len(ingredients)*15,'groupSourceCoverageComplete':True,
        'scope':'Current 236 names and supported regulatory source categories; not every possible allergy or product formula.',
        'groupRegistrySha256':hashlib.sha256((ROOT/'chefkix-ai-service/src/data/allergen-groups-v1.json').read_bytes()).hexdigest(),
        'ingredientCatalogSha256':hashlib.sha256((ROOT/'chefkix-ai-service/src/data/ingredient-policy-v1.json').read_bytes()).hexdigest()}
    (OUT/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary))


if __name__=='__main__':main()
