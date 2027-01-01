"""Independent row checks, the complete runtime allergen matrix and 145-pair ledger."""
import collections
import csv
import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
from src.ingredient_policy import assess_allergens,catalog,guidance
from src.substitution_guidance import rules

def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def export(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)

def audit_composition():
    file=ROOT/'output/source-coverage-audit-20261231/FoodData_Central_sr_legacy_food_csv_2018-04.zip'
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    profiles=[p for refs in rules()['compositionProfiles'].values() for p in refs]
    ids={str(p['fdcId']) for p in profiles}
    with zipfile.ZipFile(file) as archive:
        def rows(name):
            path=next(p for p in archive.namelist() if p.endswith('/'+name))
            return csv.DictReader(io.TextIOWrapper(archive.open(path),encoding='utf-8-sig'))
        descriptions={r['fdc_id']:r['description'] for r in rows('food.csv') if r['fdc_id'] in ids}
        native={}
        for r in rows('food_nutrient.csv'):
            key=(r['fdc_id'],r['nutrient_id'])
            if r['fdc_id'] in ids and r['nutrient_id'] in {'1004','1051','1093','2000'}:
                assert key not in native,'Duplicate native nutrient cannot silently overwrite evidence'
                native[key]=r
        portions={r['id']:r for r in rows('food_portion.csv') if r['fdc_id'] in ids}
        units={r['id']:r['unit_name'].lower() for r in rows('nutrient.csv')}
    checked=0
    for profile in profiles:
        id=str(profile['fdcId'])
        assert profile['description']==descriptions[id] and profile['archiveSha256']==digest
        for nutrient,value in profile['nutrients'].items():
            raw=native[id,nutrient]
            assert str(value['foodNutrientId'])==raw['id']
            assert value['amount']==float(raw['amount'])
            assert units[nutrient]==('mg' if nutrient=='1093' else 'g')
            checked+=1
        for portion in profile['portions']:
            raw=portions[portion['portionId']]
            assert raw['fdc_id']==id and float(raw['amount'])==portion['amount']
            assert raw['modifier']==portion['modifier'] and float(raw['gram_weight'])==portion['grams']
    return dict(names=len(rules()['compositionProfiles']),sourceRecords=len(profiles),nutrientRows=checked,
        portionRows=sum(len(p['portions']) for p in profiles),archiveSha256=digest,mismatches=[])

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    composition=audit_composition();write('composition-native-check.json',composition)
    names=json.loads((ROOT/'chefkix-ai-service/tests/fixtures/ingredient-policy-runtime-names-v1.json').read_text())
    spec=importlib.util.spec_from_file_location('before_ingredient_policy',PRIVATE/'before/chefkix-ai-service/src/ingredient_policy.py')
    before=importlib.util.module_from_spec(spec);spec.loader.exec_module(before)
    matrix=[];changes=[]
    for name in names:
        for group in catalog()['groups']:
            new=assess_allergens('butter',name,allergen_flags=[group])
            old=before.assess_allergens('butter',name,allergen_flags=[group])
            assert len(new['groupEvidence'])==15 and all(g['sources'] for g in new['groupEvidence'])
            assert new['crossContactStatus']=='unknown'
            # Fixing a false conflict label cannot open a previously withheld
            # candidate. Every positive/uncertain boundary remains enforced.
            assert not (old['decision']!='allow_bounded' and new['decision']=='allow_bounded'),(name,group)
            if old['decision']!=new['decision']:
                changes.append(dict(ingredient=name,group=group,before=old['decision'],after=new['decision'],reasonCode=new['reasonCode']))
            matrix.append(dict(ingredient=name,profileGroup=group,decision=new['decision'],
                present='; '.join(new['presentGroups']),matched='; '.join(new['matchedAllergens']),
                reasonCode=new['reasonCode'],sources='; '.join(s['url'] for s in new['sources'])))
    export('3540-doi-chieu-di-ung.csv',matrix);write('allergen-decision-changes.json',changes)
    pair_rows=[];all_results=[]
    for pair in rules()['pairs']:
        values=[]
        for label,step,q,unit in [('missing_input','',None,''),('100g_soup','Mix into soup',100,'g'),
                                ('100g_baking','Mix into cake batter',100,'g'),('2tbsp_dressing','Mix salad dressing',2,'tbsp')]:
            result=guidance(pair['original'],pair['candidate'],step=step,quantity=q,unit=unit)
            assert result['usesLlm'] is False and result['canAutoApply'] is False and 'fallbackRatio' not in result
            values.append((label,result));all_results.append(dict(original=pair['original'],candidate=pair['candidate'],probe=label,guidance=result))
        ref=values[1][1]
        pair_rows.append(dict(original=pair['original'],candidate=pair['candidate'],
            reviewedMode=pair['mode'],methodFamily=pair['family'],
            conditionalGuides='; '.join(pair['guideIds']),legacyRatioUsed=False,
            probe='100g, Mix into soup; diagnostic only, not an actual recipe',
            amountStatus=ref['amountStatus'],ratioStatus=ref['ratioStatus'],amount=ref['amount'],
            methodStatus=ref['methodStatus'],method=ref['method'],
            quantitySourceUrls='; '.join(s['url'] for s in ref['sources']),
            missingInputs='; '.join(ref['missingInputs']),
            hasCalculationInAnyProbe=any(v['calculation'] is not None for _,v in values)))
    export('145-cap-thay-the-va-cach-tinh.csv',pair_rows);write('580-guidance-probes.json',all_results)
    for group,candidate in [('milk','ghee'),('eggs','egg whites'),('soybeans','tofu'),('tree_nuts','almond flour'),('sesame','tahini')]:
        assert assess_allergens('butter',candidate,allergen_flags=[group])['decision']=='blocked'
    old_rows=[]
    for name in names:
        value=assess_allergens('butter',name,allergen_flags=['milk','eggs','sesame','soybeans'])
        old_rows.append(dict(name=name,decision=value['decision'],presentGroups=value['presentGroups'],
            uncertainGroups=value['uncertainGroups'],sourceUrls=[s['url'] for s in value['sources']]))
    write('236-runtime-allergens.json',old_rows)
    native=json.loads((OUT/'mapping-integrity/native-integrity.json').read_text(encoding='utf-8'))['summary']
    assert not native['mismatches']
    summary=dict(checkedAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        guidanceVersion=rules()['version'],runtimeNames=len(names),allergenGroupChecks=len(matrix),
        allergenDecisions=dict(collections.Counter(r['decision'] for r in matrix)),
        legacyFalseConflictLabelsCorrected=len(changes),previouslyWithheldNowAllowed=0,
        reviewedPairs=len(pair_rows),diagnosticProbes=len(all_results),
        diagnostic100gSoup=dict(collections.Counter(r['amountStatus'] for r in pair_rows)),
        pairModes=dict(collections.Counter(r['reviewedMode'] for r in pair_rows)),
        conditionalGuideCount=len(rules()['guides']),
        quantityCoverageNote='Probe counts describe stated synthetic conditions; they are not proof that all recipe contexts are supported.',
        nativeComposition=composition,sourceArchiveAudit={k:v for k,v in native.items() if k not in {'supportCitationCounts'}},
        historical624Replay='pending_original_raw_file')
    write('audit-summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in {'nativeComposition','sourceArchiveAudit'}},ensure_ascii=True,indent=2))

if __name__=='__main__':main()
