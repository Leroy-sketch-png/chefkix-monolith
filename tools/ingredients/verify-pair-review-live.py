"""Check every reviewed graph pair and its card against the shared local API."""
from collections import Counter
from itertools import groupby
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'output/pair-review-74'
module = importlib.util.spec_from_file_location('acceptance', Path(__file__).with_name('verify-evidence-rules-live.py'))
live = importlib.util.module_from_spec(module)
module.loader.exec_module(live)
sys.path.insert(0,str(ROOT/'chefkix-ai-service/tools'))
from audit_reviewed_pairs import exercise
from src.ingredient_policy import evaluate_pair
from src.substitution_guidance import rules


def main():
    assert not live.login('chef_minh')
    catalog = rules()
    entries = json.loads((ROOT/'chefkix-ai-service/ai/evidence/pair-review-74/search-index.json').read_text('utf-8'))
    scan = {}
    receipt = []
    for entry in entries:
        a, b = entry['original'], entry['candidate']
        if a not in scan:
            raw = live.graph(a, [])
            scan[a] = {r['alternative'].strip().casefold():r for r in
                       raw.get('candidates',[]) + raw.get('excludedCandidates',[])}
        key = next(p for p in catalog['pairs'] if (p['original'],p['candidate']) == (a,b))
        guides = [g for g in catalog['guides'] if g['id'] in key['guideIds'] and g['id'].startswith('review-')]
        guide = next((g for g in guides if g.get('inputAmount')),None)
        if guide:
            expected, _, answers = exercise(a,b,guide)
            actual = live.policy(a,[b],clarifications={b:answers})['results'][0]
        else:
            args = dict(step='Season the soup',quantity=2,unit='g')
            actual = live.policy(a,[b],**args)['results'][0]
            expected = evaluate_pair(a,b,**args)['guidance']
        card = actual['guidance']
        assert card['catalogVersion'] == catalog['version'],(a,b,card['catalogVersion'])
        assert card['amount']==expected['amount'] and card['method']==expected['method'],(a,b,card['amount'],expected['amount'])
        assert card['basis']==expected['basis'],(a,b)
        retrieved = scan[a].get(b)
        if retrieved:
            initial = retrieved.get('ingredientPolicy',retrieved)
            assert initial['allergenAssessment']['decision']==actual['allergenAssessment']['decision'],(a,b)
        receipt.append(dict(original=a,candidate=b,scanRetrieved=bool(retrieved),
                            sharedCardBasis=card['basis'],amount=card['amount'],
                            method=card['method'],refs=card['amountSourceRefs']))
    # Exercise two real recipe records with their authored measurements.
    ids = {r['title']:r['id'] for r in live.demo.success('/api/v1/recipes?page=0&size=100')}
    sugar = 'monk fruit sweetener'
    recipe = dict(recipeId=ids['Banana Bread'],stepNumber=2)
    recipe_result = live.policy('sugar',[sugar],**recipe)
    assert recipe_result['quantityContext']['unit']=='g'
    before = recipe_result['results'][0]['guidance']
    assert {q['key'] for q in before['questions']} == {'originalForm','candidateForm'}
    forms = {'originalForm':'granulated','candidateForm':'lakanto classic erythritol'}
    after = live.policy('sugar',[sugar],clarifications={sugar:forms},**recipe)['results'][0]['guidance']
    assert {q['key'] for q in after['questions']} == {'measuredQuantity','measuredUnit'}
    assert not after['calculation']
    measured = live.policy('sugar',[sugar],clarifications={sugar:{**forms,
                         'measuredQuantity':'1/2','measuredUnit':'cup'}},**recipe)['results'][0]['guidance']
    assert measured['amount']=='0.5 cup'
    falafel = live.policy('baking powder',['baking soda + cream of tartar (1:2)'],
                          recipeId=ids['Falafel'],stepNumber=2)
    assert falafel['quantityContext']['unit']=='tsp'
    assert falafel['results'][0]['guidance']['calculation'] is None
    assert 'milk' in live.login('testuser')
    scanned=live.graph('butter',[])
    excluded=next(r for r in scanned['excludedCandidates'] if r['alternative'].casefold()=='ghee')
    blocked=live.policy('butter',['ghee'])['results'][0]
    assert excluded['allergenAssessment']['matchedAllergens']==blocked['allergenAssessment']['matchedAllergens']==['milk']
    assert blocked['allergenAssessment']['decision']=='blocked' and blocked['guidance']['amount'] is None
    result=dict(version=catalog['version'],rows=receipt,scanReturned=sum(x['scanRetrieved'] for x in receipt),
                pairsChecked=len(receipt),savedMilkGhee='blocked',
                bananaBreadSugar={'authored':recipe_result['quantityContext'],'separatelyMeasuredExample':'0.5 cup','output':measured['amount']},
                falafelLeavener={'authored':falafel['quantityContext'],'calculated':False})
    (OUT/'live-74.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(f"Authenticated card checks: {len(receipt)}, retrieved in scan: {result['scanReturned']}, saved milk/ghee: blocked.")
    assert result['scanReturned']==len(receipt)


def replay_card_http():
    """Use the raw candidates as a fixed slate; the graph is not asked to generate them."""
    assert not live.login('chef_minh'), 'Expected the unrestricted demo profile'
    with (OUT/'replay-624.csv').open(encoding='utf-8-sig') as data:
        saved = list(csv.DictReader(data))
    counts = Counter()
    differences = []
    explicit_intent_differences = []
    nonempty = 0
    n_cases = 0
    for query, group in groupby(saved, key=lambda r:r['query']):
        cells = list(group)
        flags = json.loads(cells[0]['flags'])
        request_names = [c['candidate'] for c in cells]
        evaluated = live.policy(cells[0]['original'],request_names,additionalAllergens=flags)['results']
        assert len(cells)==len(evaluated)==3, (query, request_names, [r.get('candidate') for r in evaluated])
        nonempty += any(r['allergenAssessment']['decision']=='allow_bounded' for r in evaluated)
        for wanted,received in zip(cells,evaluated):
            assert received['candidate']==wanted['candidate'], (query, wanted['candidate'], received['candidate'])
            outcome = received['allergenAssessment']['decision']
            counts[outcome] += 1
            if outcome != wanted['availabilityCard']:
                differences.append(dict(query=query,candidate=wanted['candidate'],expected=wanted['availabilityCard'],actual=outcome))
            if outcome != wanted['currentCard']:
                explicit_intent_differences.append(dict(query=query,candidate=wanted['candidate'],expected=wanted['currentCard'],actual=outcome))
        n_cases += 1
    receipt = dict(cases=n_cases,candidates=sum(counts.values()),counts=dict(counts),differences=differences,
                   savedAllergens=[],reason='unavailable', nonempty=nonempty,
                   differencesFromExplicitAllergyReason=explicit_intent_differences,
                   input='original candidates, order and declared allergens')
    (OUT/'replay-http.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n','utf-8')
    print('Authenticated HTTP replay', n_cases, dict(counts), 'different decisions',len(differences))
    assert n_cases==208 and not differences


if __name__=='__main__':
    if '--replay' in sys.argv:
        replay_card_http()
    else:
        main()
