"""Check every reviewed ingredient and form against the deployed local app."""
import collections
import concurrent.futures
import hashlib
import json
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/mapping-live-rollout-20270101'
PRIVATE = ROOT / '.local-demo-20261231/private/mapping-audit'
BASE = 'http://localhost:3300'
DATA = ROOT / 'chefkix-fe/src/features/graph-explorer/data'
RESOURCE = ROOT / 'chefkix-monolith/culinary/src/main/resources/knowledge'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    token = (PRIVATE / 'access-token.txt').read_text(encoding='utf-8')
    def request(path, payload=None, auth=True, raw=None, content_type='application/json'):
        body = raw if raw is not None else json.dumps(payload).encode() if payload is not None else None
        headers = {'Accept': 'application/json'}
        if auth:
            headers['Authorization'] = 'Bearer ' + token
        if body is not None:
            headers['Content-Type'] = content_type
        req = urllib.request.Request(BASE + path, body, headers)
        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                return response.status, json.load(response), round(time.monotonic() - start, 3)
        except urllib.error.HTTPError as error:
            try:
                result = json.load(error)
            except ValueError:
                result = {}
            return error.code, result, round(time.monotonic() - start, 3)

    seed = read(RESOURCE / 'chefkix-ingredient-identities-v1.json')['identities']
    bindings = read(RESOURCE / 'ingredient-foodb-references-v2.json')['mappings']
    by_name = {r['canonicalName']: r for r in bindings if r['acceptCanonical']}
    form_catalog = read(RESOURCE / 'foodb-form-evidence-v1.json')
    form_pin = (RESOURCE / 'foodb-form-evidence-v1.sha256').read_text().strip()
    rules = read(DATA / 'ingredientSourceRules.json')
    failures = []
    def verify_identity(row):
        name = row['canonicalName']
        code, body, elapsed = request('/api/v1/knowledge/product/pair-identities',
            {'originalIngredient': name, 'candidateIngredients': ['butter']})
        actual = (body.get('data', {}).get('candidates') or [{}])[0].get('productGraphIdentity', {})
        expected = by_name.get(name)
        errors = []
        if code != 200 or actual.get('originalFoodId') != (expected['foodId'] if expected else None):
            errors.append('wrong_source_food_id')
        if actual.get('originalChefKixIdentityId') != row['id']:
            errors.append('wrong_chefkix_identity')
        if actual.get('candidateFoodId') != '667':
            errors.append('wrong_control_identity')
        if expected and (actual.get('originalFoodName') != expected['officialName'] or actual.get('originalFoodPublicId') != expected['publicId']):
            errors.append('wrong_native_source_name_or_public_id')
        if not expected and (actual.get('originalFoodName') is not None or actual.get('originalFoodPublicId') is not None):
            errors.append('stale_source_metadata')
        return {'name': name, 'chefkixId': row['id'], 'http': code, 'seconds': elapsed,
                'expectedFoodbId': expected['foodId'] if expected else None, 'actualIdentity': actual,
                'usdaReferenceIds': [r['id'] for r in rules['usda'][name]['references']],
                'condition': rules['usda'][name]['coverageNote'], 'errors': errors}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(verify_identity, seed))
    failures += [{'ingredient': r['name'], 'errors': r['errors']} for r in rows if r['errors']]
    (OUT / 'live-identities-79.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Verified live identities', len(rows), 'failures', len(failures), flush=True)

    def verify_form(form):
        code, body, elapsed = request('/api/v1/knowledge/product/food-forms/' + form['formId'] + '/compounds')
        packet = body.get('data') or {}
        errors = []
        actual_form = packet.get('form') or {}
        if code != 200 or packet.get('catalogSha256') != form_pin or any(actual_form.get(k) != v for k, v in form.items()):
            errors.append('form_or_provenance_mismatch')
        return {'formId': form['formId'], 'ingredients': form['ingredients'], 'http': code,
                'seconds': elapsed, 'status': (packet.get('form') or {}).get('status'), 'errors': errors}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        forms = list(pool.map(verify_form, form_catalog['forms']))
    failures += [{'formId': r['formId'], 'errors': r['errors']} for r in forms if r['errors']]
    (OUT / 'live-forms-113.json').write_text(json.dumps(forms, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Verified live forms', len(forms), flush=True)

    manifest = read(DATA / 'usdaSourceDetailsManifest.json')
    with urllib.request.urlopen(BASE + manifest['url'], timeout=60) as response:
        asset = response.read()
        asset_http = response.status
    asset_matches = hashlib.sha256(asset).hexdigest() == manifest['sha256']
    if not asset_matches:
        failures.append({'asset': manifest['url'], 'error': 'byte_checksum_mismatch'})
    native = json.loads(asset)['foods']
    by_id = {f['fdcId']: f for f in native}
    for row in rows:
        row['liveUsdaRecords'] = [{'fdcId': id, 'description': by_id[id]['description'], 'basis': by_id[id]['basis'],
                                  'nativeNutrientRows': len(by_id[id]['foodNutrients'])} for id in row['usdaReferenceIds']]
    (OUT / 'live-identities-79.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    aliases = []
    for name, expected in [('lime', None), ('key lime', '53'), ('Persian lime', None), ('cow milk', '632'),
                           ('milk', None), ('all-purpose flour', None), ('lemon juice', None),
                           ('1/2 cup Parmesan cheese', '968'), ('2 tbsp black pepper', '139')]:
        code, body, _ = request('/api/v1/knowledge/product/pair-identities', {'originalIngredient': name, 'candidateIngredients': ['butter']})
        actual = (body.get('data', {}).get('candidates') or [{}])[0].get('productGraphIdentity', {}).get('originalFoodId')
        aliases.append({'label': name, 'http': code, 'expected': expected, 'actual': actual, 'passed': code == 200 and expected == actual})
    failures += [r for r in aliases if not r['passed']]
    (OUT / 'live-alias-boundaries.json').write_text(json.dumps(aliases, indent=2) + '\n', encoding='utf-8')

    def verify_graph(row):
        name = row['canonicalName']
        code, body, elapsed = request('/api/photo-intelligence/photo-substitutions',
            {'ingredientToReplace': name, 'dishIngredients': [name], 'allergenConstraints': []})
        result = body.get('data') or {}
        return {'name': name, 'http': code, 'status': result.get('status'), 'sourceIngredient': result.get('sourceIngredient'),
                'candidates': [{'name': c['alternative'], 'identity': c.get('productGraphIdentity'),
                                'targetResolved': c.get('targetResolved')} for c in result.get('candidates', [])],
                'blockedCount': result.get('blockedCount'), 'withheldCount': result.get('withheldCount'), 'seconds': elapsed}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        graph = list(pool.map(verify_graph, seed))
    failures += [{'ingredient': r['name'], 'error': 'graph_http_error', 'http': r['http']} for r in graph if r['http'] != 200]
    (OUT / 'live-substitutions-79.json').write_text(json.dumps(graph, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    constraints = []
    for ingredient, allergens in [('butter', ['dairy']), ('soy sauce', ['gluten']), ('milk', ['tree_nuts'])]:
        code, body, elapsed = request('/api/photo-intelligence/photo-substitutions',
            {'ingredientToReplace': ingredient, 'dishIngredients': [ingredient], 'allergenConstraints': allergens})
        constraints.append({'ingredient': ingredient, 'requestedAllergens': allergens, 'http': code, 'result': body.get('data'), 'seconds': elapsed})
    (OUT / 'live-allergen-constraints.json').write_text(json.dumps(constraints, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    unauth, _, _ = request('/api/v1/knowledge/product/food-forms/' + forms[0]['formId'] + '/compounds', auth=False)
    if unauth == 200:
        failures.append({'error': 'form_evidence_missing_authentication'})
    summary = {'identitiesChecked': len(rows), 'automaticFoodbIds': sum(bool(r['expectedFoodbId']) for r in rows),
               'formsChecked': len(forms), 'sourceAssetHttp': asset_http, 'sourceAssetChecksumMatched': asset_matches,
               'nativeUsdaFoods': len(native), 'nativeNutrientRows': sum(len(f['foodNutrients']) for f in native),
               'nativePortionRows': sum(len(f['foodPortions']) for f in native), 'graphIngredientsChecked': len(graph),
               'graphStatuses': dict(collections.Counter(r['status'] for r in graph)), 'unauthenticatedFormHttp': unauth,
               'failures': failures}
    (OUT / 'live-api-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=True), flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
