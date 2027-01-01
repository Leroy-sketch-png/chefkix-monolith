"""Live scan and substitution checks using an existing unrestricted demo profile."""
import os
import collections
import concurrent.futures
import hashlib
import json
import pathlib
import re
import time
import threading
import unicodedata
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/mapping-live-rollout-20270101'
BASE = 'http://localhost:3300'


def main():
    token_path=ROOT / '.local-demo-20261231/private/mapping-audit/chef_minh-token.txt'
    token = token_path.read_text(encoding='utf-8')
    auth_lock=threading.Lock()
    def authenticate():
        nonlocal token
        req=urllib.request.Request(BASE+'/api/v1/auth/login',json.dumps({'emailOrUsername':'chef_minh','password':os.environ['CHEFKIX_DEMO_PASSWORD']}).encode(),{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as response:
            data=json.load(response)['data'];token=data.get('accessToken') or data.get('token')
        token_path.write_text(token,encoding='utf-8')
    authenticate()
    def request(path, payload=None, raw=None, content_type='application/json', retry=True):
        data = raw if raw is not None else json.dumps(payload).encode() if payload is not None else None
        headers = {'Authorization':'Bearer ' + token, 'Accept':'application/json'}
        if data is not None:
            headers['Content-Type'] = content_type
        start = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + path,data,headers),timeout=120) as response:
                return response.status,json.load(response),round(time.monotonic()-start,3)
        except urllib.error.HTTPError as error:
            if error.code==401 and retry:
                with auth_lock:
                    authenticate()
                return request(path,payload,raw,content_type,False)
            try:result=json.load(error)
            except ValueError:result={'message':'HTTP error without JSON body'}
            return error.code,result,round(time.monotonic()-start,3)
    resource = ROOT / 'chefkix-monolith/culinary/src/main/resources/knowledge'
    seed = json.loads((resource/'chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))['identities']
    bindings = json.loads((resource/'ingredient-foodb-references-v2.json').read_text(encoding='utf-8'))['mappings']
    def normalize(value):
        return re.sub(r'\s+',' ',re.sub(r'[_‐‑–—-]',' ',unicodedata.normalize('NFC',value).lower())).strip()
    aliases = {}
    for row in bindings:
        names = row['aliases'] + ([row['canonicalName']] if row['acceptCanonical'] else [])
        if row['acceptCanonical'] or normalize(row['officialName']) != normalize(row['canonicalName']):
            names.append(row['officialName'])
        for name in names:
            aliases[normalize(name)] = row['foodId']
    code,me,_=request('/api/v1/auth/me')
    assert code==200 and not me['data'].get('allergenFlags'), 'Use a real demo profile without allergen restrictions'
    failures=[]
    def graph(row):
        name=row['canonicalName']
        code,body,seconds=request('/api/photo-intelligence/photo-substitutions',{'ingredientToReplace':name,'dishIngredients':[name],'allergenConstraints':[]})
        result=body.get('data') or {}
        errors=[]
        if code!=200:errors.append('http_error')
        if result.get('status') in {'allergen_profile_unavailable','constraint_evidence_incomplete'}:
            errors.append('unrestricted_demo_profile_not_ready')
        for candidate in result.get('candidates',[]):
            actual=candidate.get('productGraphIdentity') or {}
            if actual.get('originalFoodId')!=aliases.get(normalize(name)) or actual.get('candidateFoodId')!=aliases.get(normalize(candidate['alternative'])):
                errors.append('candidate_source_mapping_mismatch')
            if normalize(candidate['alternative'])==normalize(name):errors.append('self_substitution')
        return {'ingredient':name,'http':code,'seconds':seconds,'status':result.get('status'),
                'candidates':result.get('candidates',[]),'allergenConstraints':result.get('allergenConstraints'), 'errors':errors}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(graph,seed))
    failures += [{'ingredient':r['ingredient'],'errors':r['errors']} for r in rows if r['errors']]
    (OUT/'live-substitutions-unrestricted-79.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Unrestricted graph requests checked',len(rows),flush=True)

    photos=[]
    image_root=pathlib.Path('C:/Users/Windows/Downloads/chefkix-monolith/evidence')
    cases=[('tomato','m02-supplement-20261215/images/tomato-01.jpg',True),
           ('lemon','m02-baseline-20261214/images/lemon_white_studio.jpg',True),
           ('rice','m02-baseline-20261214/images/rice_bowl_raw.jpg',True),
           ('tomato','m02-supplement-20261215/images/tomato-01.jpg',False)]
    for expected,file,single in cases:
        image=image_root/file;boundary='ChefKixMapping'+uuid.uuid4().hex;data=image.read_bytes()
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{image.name}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()+data+f'\r\n--{boundary}--\r\n'.encode())
        code,body,seconds=request('/api/ingredient-detection'+('?single_ingredient=true' if single else ''),raw=raw,content_type='multipart/form-data; boundary='+boundary)
        detections=(body.get('data') or {}).get('detections',[])
        names=[x.get('name','') for x in detections]
        entry={'image':image.name,'imageSha256':hashlib.sha256(data).hexdigest(),'singleIngredient':single,
               'expectedIngredient':expected,'http':code,'seconds':seconds,'meta':body.get('meta'),'detections':detections,
               'expectedNameReturned':any(normalize(n)==expected for n in names)}
        if entry['expectedNameReturned']:
            gc,gb,gs=request('/api/photo-intelligence/photo-substitutions',{'ingredientToReplace':expected,'dishIngredients':names,'allergenConstraints':[]})
            entry['substitutionHttp']=gc;entry['substitutions']=gb.get('data');entry['substitutionSeconds']=gs
        photos.append(entry)
        (OUT/'live-real-photos.json').write_text(json.dumps(photos,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('Photo',image.name,'single',single,'http',code,'names',names,flush=True)

    code,recipes,_=request('/api/v1/recipes?page=0&size=100&query=lime')
    recipe_checks=[]
    for recipe in (recipes.get('data') or []) if code==200 else []:
        for ingredient in recipe.get('fullIngredientList',[]):
            if normalize(ingredient.get('name',''))=='lime':
                identity=ingredient.get('identity') or {}
                recipe_checks.append({'recipeId':recipe.get('id'),'ingredient':ingredient.get('name'),'identity':identity})
                if identity.get('foodbFoodId') is not None:failures.append({'error':'stored_recipe_lime_bypassed_source_policy'})
    (OUT/'live-recipe-lime-read.json').write_text(json.dumps({'http':code,'rows':recipe_checks},indent=2)+'\n',encoding='utf-8')
    summary={'profile':'Existing chef_minh demo account; empty allergy list explicitly saved through normal settings API for this test',
             'ingredientsChecked':len(rows),'statuses':dict(collections.Counter(r['status'] for r in rows)),
             'proposedCandidatesChecked':sum(len(r['candidates']) for r in rows), 'photoCases':len(photos),
             'photosContainingExpectedName':sum(r['expectedNameReturned'] for r in photos),
             'photoInterpretation':'Expected label presence does not establish perfect detection. Raw extra labels are retained for review.',
             'recipeLimeIngredientsChecked':len(recipe_checks),'failures':failures}
    (OUT/'unrestricted-scan-summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary),flush=True)
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
