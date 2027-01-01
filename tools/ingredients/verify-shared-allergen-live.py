"""Real authenticated app checks; saved milk fixture is restored in finally."""
import os
import collections
import datetime
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/allergen-shared-ui-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/allergen-shared-ui-20270101'
BASE='http://127.0.0.1:3300'
TOKEN=''


def request(path,payload=None,method=None,auth=True,ai_key=None):
    base='http://127.0.0.1:18000' if ai_key else BASE
    headers={'X-AI-Service-Key':ai_key} if ai_key else {'Authorization':'Bearer '+TOKEN} if auth else {}
    if payload is not None:headers['Content-Type']='application/json'
    req=urllib.request.Request(base+path,None if payload is None else json.dumps(payload).encode(),headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=90) as response:return response.status,json.load(response)
    except urllib.error.HTTPError as error:
        try:body=json.load(error)
        except ValueError:body={'message':'Non-JSON HTTP error'}
        return error.code,body


def success(path,payload=None,method=None):
    code,body=request(path,payload,method)
    assert code==200 and body.get('success') is True,(path,code,body.get('message'))
    return body.get('data')


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    global TOKEN
    code,body=request('/api/v1/auth/login',{'emailOrUsername':'chef_minh','password':os.environ['CHEFKIX_DEMO_PASSWORD']},auth=False)
    assert code==200 and body.get('success')
    TOKEN=body['data'].get('accessToken') or body['data'].get('token');assert TOKEN
    (PRIVATE/'chef_minh-token.txt').write_text(TOKEN,encoding='utf-8')
    old=success('/api/v1/auth/settings/cooking')
    assert isinstance(old.get('allergies'),list),'Use an explicitly initialized demo profile that can be restored.'
    (PRIVATE/'saved-profile-before.json').write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8')
    checks={};changed=False
    try:
        changed=True
        success('/api/v1/auth/settings/cooking',{'allergies':['milk']},'PUT')
        saved=success('/api/v1/auth/me')['allergenFlags']
        assert set(saved)=={'milk'}
        direct=success('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':['ghee'],'additionalAllergens':[],'locale':'vi'})['results'][0]
        a=direct['allergenAssessment']
        assert a['decision']=='blocked' and a['presentGroups']==['milk']
        assert a['matchedAllergens']==['milk'] and a['requestedGroups']==['milk']
        assert a['profileAllergenFlags']==['milk'] and a['profileMatchStatus']=='conflict'
        assert len(a['groupEvidence'])==15 and any('common-allergens/milk' in s['url'] for s in a['sources'])
        checks['savedMilkGhee']=direct
        graph=success('/api/photo-intelligence/photo-substitutions',{'ingredientToReplace':'butter','dishIngredients':['butter'],
                      'allergenConstraints':[],'dietaryConstraints':[]})
        assert 'milk' in graph['allergenConstraints']
        assert all('ghee' not in row['alternative'].lower() for row in graph.get('candidates',[]))
        assert graph['blockedCount']>=1
        checks['scanSavedMilk']={'status':graph['status'],'allergenConstraints':graph['allergenConstraints'],
            'accepted':[c['alternative'] for c in graph.get('candidates',[])], 'blockedCount':graph['blockedCount']}
        cook=success('/api/v1/suggest_substitutions',{
            'ingredient':'butter','reason':'unavailable','discovery_mode':'recipe_grounded',
            'recipe_context':'Recipe: Tomato sauce. Ingredients: butter, garlic, tomatoes.',
            'recipe_title':'Tomato sauce','current_step':'Melt butter and saute garlic before adding tomatoes.',
            'candidate_slate':[{'candidateId':'ghee-control','name':'ghee'}]})
        assert all('ghee' not in c.get('name','').lower() for c in cook.get('substitutions',[]))
        assert cook.get('discoveryDisposition') in {'abstain','clarify'}
        checks['cookSavedMilk']={'disposition':cook.get('discoveryDisposition'),
            'withheldReason':cook.get('discoveryWithheldReason'),
            'returnedNames':[c['name'] for c in cook.get('substitutions',[])],
            'provider':cook.get('discoveryProvider')}
        environment=json.loads(subprocess.check_output(['docker','inspect','chefkix-local-latest-ai-service']))[0]['Config']['Env']
        ai_key=next(v.split('=',1)[1] for v in environment if v.startswith('AI_SERVICE_API_KEY='))
        ai_code,ai_body=request('/api/v1/ingredient-policy/evaluate',{'original':'butter','candidates':['ghee'],'allergen_flags':['milk'],'locale':'vi'},ai_key=ai_key)
        assert ai_code==200 and ai_body['data']['results'][0]['allergenAssessment']==a
        checks['javaAiAssessmentIdentical']=True
    finally:
        if changed:
            success('/api/v1/auth/settings/cooking',{'allergies':old['allergies']},'PUT')
            restored=success('/api/v1/auth/settings/cooking')
            assert restored==old,'Original demo cooking settings must be restored exactly.'
            (PRIVATE/'saved-profile-restored.json').write_text(json.dumps(restored,ensure_ascii=False,indent=2),encoding='utf-8')
            checks['savedProfileRestored']=True
    write('saved-milk-ghee-live.json',checks)
    print('Saved milk profile: direct policy blocked ghee, scan removed it, Cook Now withheld it; profile restored.',flush=True)

    sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
    from src.ingredient_policy import assess_allergens,catalog
    names=json.loads((ROOT/'chefkix-ai-service/tests/fixtures/ingredient-policy-runtime-names-v1.json').read_text(encoding='utf-8'))
    current_flags=success('/api/v1/auth/me')['allergenFlags']
    flags=list(dict.fromkeys([*current_flags,'milk','eggs','sesame','soybeans']))
    rows=[]
    # The first full 100-candidate response also exercises the enlarged bounded Java buffer.
    for offset in range(0,len(names),100):
        body=success('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':names[offset:offset+100],
                     'additionalAllergens':['milk','eggs','sesame','soybeans'],'locale':'vi'})
        for row in body['results']:
            assessment=row['allergenAssessment']
            expected=assess_allergens('butter',row['candidate'],allergen_flags=flags)
            assert assessment==expected,row['candidate']
            assert len(assessment['groupEvidence'])==15 and all(g['sources'] for g in assessment['groupEvidence'])
            rows.append({'name':row['candidate'],'decision':assessment['decision'],
                'presentGroups':assessment['presentGroups'],'matchedAllergens':assessment['matchedAllergens'],
                'profileMatchStatus':assessment['profileMatchStatus'],'groupStates':{g['id']:g['status'] for g in assessment['groupEvidence']},
                'sourceUrls':[s['url'] for s in assessment['sources']]})
    write('236-live-assessments.json',rows)
    controls=json.loads((OUT/'positive-controls-15.json').read_text(encoding='utf-8'))
    for control in controls:
        value=success('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':[control['candidate']],
            'additionalAllergens':[control['group']]})['results'][0]['allergenAssessment']
        assert value['decision']=='blocked' and control['group'] in value['matchedAllergens']
    auth_http,auth_body=request('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':['ghee']},auth=False)
    assert auth_http in {401,403} or auth_body.get('success') is False
    receipt={'completedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'assessmentVersion':'chefkix-allergen-assessment-v2','runtimeNamesChecked':len(rows),
        'groupStatesChecked':len(rows)*15,'positiveGroupControlsChecked':len(controls),
        'decisions':dict(collections.Counter(r['decision'] for r in rows)),
        'savedMilkGheeBlocked':True,'scanSavedMilkGheeRemoved':True,'cookSavedMilkGheeWithheld':True,
        'savedProfileRestored':checks['savedProfileRestored'],'javaAiAssessmentIdentical':True,
        'full100CandidateResponseChecked':True,'unauthenticatedReadDenied':True,
        'historical624Replay':'pending_original_raw_file','allergenScope':'declared ingredient sources; product and cross-contact evidence remain explicit'}
    write('live-acceptance.json',receipt);print(json.dumps(receipt),flush=True)


if __name__=='__main__':main()
