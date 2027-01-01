"""Read-only acceptance against the live local app using the two existing demo profiles."""
from collections import Counter
import os
import re
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import sys
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output'/os.environ.get('CHEFKIX_AUDIT_RUN', 'evidence-rules-v3')
spec=importlib.util.spec_from_file_location('demo',Path(__file__).with_name('verify-shared-allergen-live.py'))
demo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
from src.ingredient_policy import evaluate_pair
from src.substitution_guidance import rules


def login(name):
    status,body=demo.request('/api/v1/auth/login',{'emailOrUsername':name,'password':os.environ['CHEFKIX_DEMO_PASSWORD']},auth=False)
    assert status==200 and body.get('success')
    demo.TOKEN=body['data'].get('accessToken') or body['data']['token']
    return demo.success('/api/v1/auth/me')['allergenFlags']


def policy(original,candidates,**fields):
    return demo.success('/api/v1/knowledge/ingredient-policy/evaluate',
                        dict(original=original,candidates=candidates,locale='vi',**fields))


def graph(original,flags):
    return demo.success('/api/photo-intelligence/photo-substitutions',
                        dict(ingredientToReplace=original,dishIngredients=[original],allergenConstraints=flags,dietaryConstraints=[]))


def sub(a):
    return {key:a[key] for key in ['decision','reasonCode','presentGroups','matchedAllergens','crossContactStatus','explanation']}


def check():
    profile=login('chef_minh')
    assert not profile, 'The unrestricted comparison requires an unrestricted fixture.'
    nodes=demo.success('/api/v1/knowledge/ingredients')
    actual=set()
    normalize=lambda name:name.strip().lower()
    for node in nodes:
        if node.get('substitutions'):
            name=node['canonicalName']
            if any(c in name for c in '/?#'):
                matches=demo.success('/api/v1/knowledge/ingredients?q='+quote(name,safe=''))
                exact=[r for r in matches if normalize(r['canonicalName'])==normalize(name)]
                assert len(exact)==1, name
                rows=exact[0]['substitutions']
            else:
                rows=demo.success('/api/v1/knowledge/ingredients/'+quote(name,safe='')+'/substitutions')
            for row in rows:
                actual.add((normalize(name),normalize(row['alternative'])))
    ruleset={(p['original'],p['candidate']) for p in rules()['pairs']}
    assert actual==ruleset,sorted(actual^ruleset)
    names=json.loads((ROOT/'chefkix-ai-service/tests/fixtures/ingredient-policy-runtime-names-v1.json').read_text(encoding='utf-8'))
    seed=json.loads((ROOT/'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    represented={normalize(n['canonicalName']) for n in [*seed['identities'],*nodes]}
    assert represented | {n for p in actual for n in p}==set(names)
    print('Runtime graph pair and seed inventory matched.',flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    live=[]
    revision=os.environ.get('CHEFKIX_EXPECTED_GRAPH_REVISION')
    flags=['eggs','sesame','soybeans','milk']
    for index in range(0,len(names),100):
        batch=policy('butter',names[index:index+100],additionalAllergens=flags)
        for row in batch['results']:
            assessment=dict(row['allergenAssessment'])
            actual_revision=assessment.pop('graphRevision',None)
            if revision is None and not live:
                revision=actual_revision
            assert actual_revision==revision and (revision is None or re.fullmatch('[0-9a-f]{64}',revision))
            assert assessment==evaluate_pair('butter',row['candidate'],allergen_flags=flags)['allergenAssessment'],row['candidate']
            live.append(dict(name=row['candidate'],decision=row['allergenAssessment']['decision']))
    assert len(live)==len(names)
    controls=[dict(group=group,candidate=name) for group,name in [
        ('milk', 'ghee'),
        ('eggs', 'egg whites'),
        ('wheat', 'wheat flour'),
        ('cereals_gluten', 'barley'),
        ('soybeans', 'tofu'),
        ('peanuts', 'peanut'),
        ('tree_nuts', 'almond'),
        ('fish', 'salmon'),
        ('crustaceans', 'shrimp'),
        ('molluscs', 'scallops'),
        ('sesame', 'sesame seeds'),
        ('mustard', 'mustard seeds'),
        ('celery', 'celery'),
        ('lupin', 'lupin flour'),
        ('sulphites', 'sulphites'),
    ]]
    for c in controls:
        a=policy('butter',[c['candidate']],additionalAllergens=[c['group']])['results'][0]['allergenAssessment']
        assert a['decision']=='blocked' and c['group'] in a['matchedAllergens'] and a['explanation']['claims']
    paired=[]
    for orig,substitute,group,decision in [
         ('butter','ghee','milk','blocked'),('butter','coconut oil','milk','allow_bounded'),
         ('salmon','trout','fish','blocked'),('shrimp','scallops','molluscs','blocked'),('tofu','paneer','milk','blocked'),
         ('tofu','tempeh','soybeans','blocked'),('milk','almond milk','tree_nuts','blocked'),('garlic','shallot','eggs','allow_bounded')]:
        scan=graph(orig,[group])
        direct=policy(orig,[substitute],additionalAllergens=[group])['results'][0]
        accepted={normalize(r['alternative']):r for r in scan.get('candidates',[])}
        excluded={normalize(r['alternative']):r for r in scan.get('excludedCandidates',[])}
        r=(accepted if decision=='allow_bounded' else excluded)[substitute]
        ca=direct['allergenAssessment']
        assert ca['decision']==decision
        assert sub(r.get('ingredientPolicy',r)['allergenAssessment'])==sub(ca),(orig,substitute,group)
        paired.append(dict(original=orig,candidate=substitute,group=group,expected=decision,scan=ca['decision'],cookPolicy=ca['decision'],
                           evidence=[x['id'] for x in ca['explanation']['claims']]))
    args=dict(quantity=2,unit='medium cloves',step='Season the soup')
    def garlic(answers):
        r=policy('garlic',['garlic powder','shallot'],clarifications={'garlic powder':answers},**args)['results']
        assert r[1]['guidance']['inputTrace']['confirmed']=={}
        return r[0]['guidance']
    before=garlic({})
    assert [q['key'] for q in before['questions']]==['candidateForm']
    unsure=garlic({'candidateForm':'unknown'})
    assert not unsure['calculation'] and unsure['evidenceGaps']
    correct=garlic({'candidateForm':'mccormick culinary 21 oz'})
    assert correct['amount']=='0.5 tsp' and correct['calculation']['sourceRefs']==['mccormick-culinary-garlic']
    missing=policy('saffron',['turmeric + paprika'],step='Season soup',quantity=1,unit='g')['results'][0]['guidance']
    assert not missing['calculation'] and missing['evidenceGaps'] and not missing['questions']
    assert 'milk' in login('testuser')
    session=demo.success('/api/v1/cooking-sessions/current')
    recipe=session['recipeId']
    step=policy('Butter',['Ghee','Coconut oil'],recipeId=recipe,stepNumber=2,quantity=999,unit='kg',
                step='Boil soup',clarifications={'Coconut oil':{'quantity':'998','unit':'l','operation':'cooked_sauce'}})
    a,g=step['results']
    assert a['allergenAssessment']['decision']=='blocked' and a['guidance']['amount'] is None
    assert a['allergenAssessment']['matchedAllergens']==['milk']
    assert any('64' in c['source']['locator'] for c in a['allergenAssessment']['explanation']['claims'])
    assert any(c['kind']=='mechanism' for c in a['allergenAssessment']['explanation']['claims'])
    assert g['guidance']['amount']=='0.509 cup' and not g['guidance']['questions'],g['guidance']['amount']
    assert str(step['quantityContext']['quantity'])=='115' and step['quantityContext']['unit']=='g'
    assert 'mix wet' in step['quantityContext']['recipeInstruction'].lower()
    assert g['guidance']['inputTrace']['confirmed']=={}
    ranked=demo.success('/api/v1/suggest_substitutions',dict(ingredient='butter',reason='unavailable',
        discovery_mode='recipe_grounded',recipe_title='Tomato sauce',recipe_context='Butter, garlic, tomato.',
        current_step='Melt butter in the sauce.',candidate_slate=[dict(candidateId='milk-control',name='ghee')]))
    assert ranked.get('discoveryDisposition') in {'abstain','clarify'} and not ranked.get('substitutions')
    s=graph('butter',[])
    saved=next(x for x in s['excludedCandidates'] if normalize(x['alternative'])=='ghee')
    assert saved['allergenAssessment']['decision']=='blocked' and saved['allergenAssessment']['matchedAllergens']==['milk']
    unchanged=demo.success('/api/v1/cooking-sessions/current')
    assert all(unchanged.get(k)==session.get(k) for k in ('sessionId','currentStep','completedSteps','status'))
    status,anon=demo.request('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':['ghee']},auth=False)
    assert status in (401,403) or not anon.get('success')
    receipt=dict(completedAtUtc=datetime.now(timezone.utc).isoformat(),graphRevision=revision,runtimePairs=len(actual),runtimeNames=len(live),
                 passedIndependentPositiveControls=len(controls),profileDecisions=dict(Counter(r['decision'] for r in live)),
                 matchedInputPolicyChecks=paired,garlic=dict(questions=before['questions'],unknown=unsure['evidenceGaps'],
                 confirmedAmount=correct['amount'],evidence=correct['evidence']),unsupportedPair=missing['evidenceGaps'],
                 bananaBread=dict(step=2,source=step['quantityContext'],amount=g['guidance']['amount'],method=g['guidance']['method'],
                 evidence=g['guidance']['evidence'],trace=g['guidance']['calculation']),savedMilkGhee=sub(a['allergenAssessment']),
                 rankerGheeOnly=ranked['discoveryDisposition'],sessionProgressPreserved=True,unauthenticatedRequestDenied=True,
                 historical624='see separate pinned allergen-v2 replay')
    (OUT/'live-acceptance.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Live cases passed, including the saved milk profile, selected Banana Bread step, confirmed garlic product and matched input comparisons.',flush=True)


if __name__=='__main__':
    check()
