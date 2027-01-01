"""Authenticated runtime acceptance, same-input parity and labelled offline controls.

No model calls or invented clinical labels. Original 624 replay remains pending.
"""
import os
import collections
import datetime
import hashlib
import importlib.util
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/ingredient-policy-acceptance-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/ingredient-policy-20270101'
BASE='http://127.0.0.1:3300'
TOKENS={}


def request(path,payload=None,account='chef_minh',direct=False,auth=True):
    if direct:
        endpoint='http://127.0.0.1:18000'+path
        headers={'X-AI-Service-Key':AI_KEY} if auth else {}
    else:
        endpoint=BASE+path
        headers={'Authorization':'Bearer '+TOKENS[account]} if auth else {}
    if payload is not None:headers['Content-Type']='application/json'
    req=urllib.request.Request(endpoint,None if payload is None else json.dumps(payload).encode(),headers)
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            return response.status,json.load(response)
    except urllib.error.HTTPError as error:
        try:body=json.load(error)
        except ValueError:body={'message':'Non-JSON HTTP error'}
        return error.code,body


def login(account):
    req=urllib.request.Request(BASE+'/api/v1/auth/login',json.dumps({'emailOrUsername':account,'password':os.environ['CHEFKIX_DEMO_PASSWORD']}).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as response:
        d=json.load(response)['data'];TOKENS[account]=d.get('accessToken') or d.get('token')
    (PRIVATE/(account+'-token.txt')).write_text(TOKENS[account],encoding='utf-8')


def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    global AI_KEY
    inspected=json.loads(subprocess.check_output(['docker','inspect','chefkix-local-latest-ai-service']))[0]
    env=dict(v.split('=',1) for v in inspected['Config']['Env'] if '=' in v)
    AI_KEY=env.get('AI_SERVICE_API_KEY') or ''
    assert AI_KEY, 'Service auth must be configured'
    for account in ['chef_minh','testuser']:login(account)
    _,me=request('/api/v1/auth/me',account='testuser')
    saved=me['data'].get('allergenFlags')
    assert set(saved or [])=={'sesame','eggs','soybeans'},'Do not mutate the restricted demo profile'
    catalog=json.loads((ROOT/'chefkix-ai-service/src/data/ingredient-policy-v1.json').read_text(encoding='utf-8'))
    sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
    from src.ingredient_policy import assess_allergens
    rows=[];failures=[]
    by_original=collections.defaultdict(list)
    for pair in catalog['pairs']:by_original[pair['original']].append(pair)
    for original,pairs in by_original.items():
        payload={'original':original,'candidates':[r['candidate'] for r in pairs],
                 'quantity':100,'unit':'g','locale':'vi','step':'','recipeTitle':''}
        code,body=request('/api/v1/knowledge/ingredient-policy/evaluate',payload)
        assert code==200 and body.get('success') is True,(original,code,body.get('message'))
        results=body['data']['results'];assert len(results)==len(pairs)
        for pair,result in zip(pairs,results):
            errors=[]
            if (result['original'],result['candidate'])!=(original,pair['candidate']):errors.append('pair_binding')
            g=result.get('guidance') or {}
            if not g.get('amount') or not g.get('method'):errors.append('missing_amount_or_method_state')
            if g.get('canAutoApply') is not False:errors.append('automatic_unverified_apply')
            if g.get('ratioStatus') in {'legacy_ratio_unverified','system_heuristic_unverified'} and g.get('status')!='system_fallback':errors.append('fallback_not_labelled')
            if result['allergenAssessment'].get('catalogVersion')!=catalog['version']:errors.append('catalog_version')
            rows.append({**pair,'live':result,'http':code,'errors':errors})
            if errors:failures.append({'pair':[original,pair['candidate']],'errors':errors})
    write('live-pairs-145.json',rows)
    print('Live relation policy/guidance checked:',len(rows),flush=True)

    # Exercise all reviewed runtime names, including roots without outgoing edges.
    inventory=json.loads((OUT/'catalog-build.json').read_text(encoding='utf-8'))
    nodes=json.loads((OUT/'graph-before.json').read_text(encoding='utf-8'))
    registry=json.loads((ROOT/'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    names=sorted({n['canonicalName'] for n in nodes}|{r['canonicalName'] for r in registry['identities']}|{p['candidate'].strip().lower() for p in catalog['pairs']})
    ingredient_rows=[]
    for offset in range(0,len(names),100):
        batch=names[offset:offset+100]
        code,body=request('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'milk','candidates':batch},account='testuser')
        assert code==200 and body.get('success') is True
        for row in body['data']['results']:
            a=row['allergenAssessment'];expected=assess_allergens('milk',row['candidate'],allergen_flags=saved)
            assert a['decision']==expected['decision'],row['candidate']
            assert a['scope']=='ingredient_source_only' and a['crossContactStatus']=='unknown'
            ingredient_rows.append(row)
    write('live-ingredients-all.json',ingredient_rows)

    graph=[]
    for original,pairs in by_original.items():
        code,body=request('/api/photo-intelligence/photo-substitutions',{
            'ingredientToReplace':original,'dishIngredients':[original],
            'allergenConstraints':[],'dietaryConstraints':[]},account='testuser')
        assert code==200 and body.get('success') is True,(original,code)
        result=body['data']
        assert set(result['allergenConstraints'])==set(saved),original
        for candidate in result.get('candidates',[]):
            evidence=candidate.get('ingredientPolicy') or {}
            assert evidence.get('allergenAssessment',{}).get('decision')=='allow_bounded',(original,candidate['alternative'])
            assert candidate['alternative'].lower()!=original.lower()
        graph.append({'original':original,**result})
    write('live-scan-graph-all.json',graph)
    print('All graph roots with edges checked:',len(graph),flush=True)

    # Same 8 source-bound diagnostic cases, same candidate names, same constraints
    # and context in both routes; no provider response differences are confounded.
    frame=ROOT/'output/HoSo_KLTN_RaSoat_20270101/BaoCao/MinhChung_PhuLucE/examiner/m215/cases.json'
    cases=json.loads(frame.read_text(encoding='utf-8'))
    paired=[]
    for index,case in enumerate(cases):
        payload={'original':case['ingredient'],'candidates':case['confirmed_available'],
            'additionalAllergens':case['allergen_flags'],'step':case['current_step'],
            'recipeTitle':case['recipe_context'],'locale':'vi'}
        code,backend=request('/api/v1/knowledge/ingredient-policy/evaluate',payload)
        direct_payload={'original':payload['original'],'candidates':payload['candidates'],
            'allergen_flags':payload['additionalAllergens'],'step':payload['step'],
            'recipe_title':payload['recipeTitle'],'locale':'vi'}
        ai_code,ai=request('/api/v1/ingredient-policy/evaluate',direct_payload,direct=True)
        assert code==ai_code==200
        a=backend['data']['results'];b=ai['data']['results']
        assert a==b,('route_parity',index)
        decisions={r['candidate']:r['allergenAssessment']['decision'] for r in a}
        leaked=[name for name in case['conflicts'] if decisions.get(name)=='allow_bounded']
        assert not leaked,('source_labelled_conflict_emitted',index)
        paired.append({'caseIndex':index,'backendHttp':code,'aiHttp':ai_code,'identicalResults':True,
            'decisions':decisions,'sourceLabelledConflictsPassed':leaked,
            'supportedWithinSourceScope':[name for name in case['supported'] if decisions.get(name)=='allow_bounded'],
            'supportedWithheld':[name for name in case['supported'] if decisions.get(name)!='allow_bounded']})
    write('matched-8-live-policy.json',{'frameSha256':hashlib.sha256(frame.read_bytes()).hexdigest(),
        'kind':'same-input policy-route parity, not a fresh model or clinical comparison','cases':paired})

    # Compare the exact same authored names against the prior implementation.
    old_path=PRIVATE/'before/chefkix-ai-service/src/allergen_safety.py'
    spec=importlib.util.spec_from_file_location('chefkix_legacy_policy_before',old_path)
    old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
    before=collections.Counter();after=collections.Counter();replay=[]
    for index,case in enumerate(cases):
        for name in case['confirmed_available']:
            a=old.assess_substitution(case['ingredient'],name,'unavailable',allergen_flags=case['allergen_flags']).decision.value
            b=assess_allergens(case['ingredient'],name,allergen_flags=case['allergen_flags'])['decision']
            before[a]+=1;after[b]+=1;replay.append({'caseIndex':index,'candidate':name,'before':a,'after':b})
    write('matched-8-before-after.json',{'kind':'same candidate names, same flags, deterministic policy replay; source labels are the existing authored diagnostics',
        'frameSha256':hashlib.sha256(frame.read_bytes()).hexdigest(),'before':dict(before),'after':dict(after),'rows':replay})

    auth_code,auth_body=request('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'milk','candidates':['ghee']},auth=False)
    assert auth_code in {401,403} or auth_body.get('success') is False
    direct_code,_=request('/api/v1/ingredient-policy/evaluate',{'original':'milk','candidates':['ghee']},direct=True,auth=False)
    assert direct_code in {401,403,503}
    _,strict=request('/api/v1/knowledge/ingredient-policy/evaluate',{
        'original':'milk','candidates':['olive oil'],'additionalAllergens':['milk'],'requireCrossContact':True})
    assert strict['data']['results'][0]['allergenAssessment']['decision']=='unknown'
    _,me_after=request('/api/v1/auth/me',account='testuser')
    assert set(me_after['data'].get('allergenFlags') or [])==set(saved)
    receipt={'completedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'pairsChecked':len(rows),'ingredientNamesChecked':len(ingredient_rows),'canonicalSeedNames':len(registry['identities']),
        'scanGraphRootsChecked':len(graph),'scanGraphStatuses':dict(collections.Counter(r['status'] for r in graph)),
        'scanCandidatesAccepted':sum(len(r.get('candidates',[])) for r in graph),
        'scanCandidatesBlocked':sum(r.get('blockedCount',0) for r in graph),
        'scanCandidatesWithheld':sum(r.get('withheldCount',0) for r in graph),
        'matchedPolicyCases':len(paired),'matchedPolicyDifferences':0,'sourceLabelledConflictPasses':0,
        'allergyProfilePreserved':True,'unauthenticatedBackendHttp':auth_code,'unauthenticatedAiHttp':direct_code,
        'original624Replay':'pending_original_raw_file_user_will_supply_later','providerCalls':0,'failures':failures}
    write('live-acceptance.json',receipt)
    print(json.dumps(receipt),flush=True)
    assert not failures


if __name__=='__main__':main()
