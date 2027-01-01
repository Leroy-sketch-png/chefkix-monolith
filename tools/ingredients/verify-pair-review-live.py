"""Check every reviewed graph pair and its card against the shared local API."""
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
    assert 'milk' in live.login('testuser')
    scanned=live.graph('butter',[])
    excluded=next(r for r in scanned['excludedCandidates'] if r['alternative'].casefold()=='ghee')
    blocked=live.policy('butter',['ghee'])['results'][0]
    assert excluded['allergenAssessment']['matchedAllergens']==blocked['allergenAssessment']['matchedAllergens']==['milk']
    assert blocked['allergenAssessment']['decision']=='blocked' and blocked['guidance']['amount'] is None
    result=dict(version=catalog['version'],rows=receipt,scanReturned=sum(x['scanRetrieved'] for x in receipt),
                pairsChecked=len(receipt),savedMilkGhee='blocked')
    (OUT/'live-74.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(f"Authenticated card checks: {len(receipt)}, retrieved in scan: {result['scanReturned']}, saved milk/ghee: blocked.")
    assert result['scanReturned']==len(receipt)


if __name__=='__main__':
    main()
