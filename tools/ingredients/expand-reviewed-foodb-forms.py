"""Add exact USDA-reference-title/FooDB-original-name bindings after parent review.

This is a form-reference crosswalk, not a claim that two databases sampled the
same food. No fuzzy retrieval candidate is automatically promoted.
"""
import hashlib
import json
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
MONO = ROOT / 'chefkix-monolith'
FE = ROOT / 'chefkix-fe'
OUT = ROOT / 'output/source-completion-20261231'
RULES = pathlib.Path(__file__).with_name('source-rules.json')
ADDITIONAL_REVIEWED_PARENTS = {
    'butter': {971},          # Salted butter
    'coconut milk': {341},    # Coconut; original form explicitly specifies coconut milk
    'coconut oil': {341},     # Coconut; original form explicitly specifies coconut oil
    'flour': {575},           # Wheat; original form specifies all-purpose wheat flour
    'garlic': {880},          # Soft-necked garlic, explicitly offered as a source form
    'olive oil': {121},       # Olive; original form explicitly specifies extracted oil
    'onion': {226},           # Garden onion variety, not all Allium foods
    'parmesan': {631},        # Cheese; original form explicitly names Parmesan
    'crushed crackers': {812}, # Specific saltine cracker references before mechanical crushing
}
SOURCE_NATIVE_FORMS = {
    'almond milk': (969, ['Beverages, almond milk, unsweetened, shelf stable']),
    'chicken': (334, ['Chicken, breast, flesh and skin, raw', 'Chicken, flesh only, raw', 'Chicken, breast, boiled, sliced']),
    'turkey': (505, ['Turkey, minced, raw', 'Turkey, flesh only, raw', 'Turkey, whole, meat only, raw']),
    'pasta': (274, ['Spaghetti, dry, enriched', 'Spaghetti, cooked, enriched, without added salt',
                    'Macaroni, whole-wheat, dry', 'Macaroni, whole-wheat, cooked',
                    'Pasta, fresh-refrigerated, plain, as purchased', 'Pasta, fresh-refrigerated, plain, cooked']),
}


def normalize(value):
    return ' '.join(value.lower().split())


def main():
    authored = json.loads(RULES.read_text(encoding='utf-8'))
    runtime = json.loads((FE / 'src/features/graph-explorer/data/ingredientSourceRules.json').read_text(encoding='utf-8'))
    catalog = json.loads((MONO / 'culinary/src/main/resources/knowledge/ingredient-foodb-references-v2.json').read_text(encoding='utf-8'))
    parents = {r['canonicalName']: {int(r['foodId'])} for r in catalog['mappings'] if r['acceptCanonical']}
    for rule in authored['foodbForms']:
        parents.setdefault(rule['ingredient'], set()).add(rule['foodId'])
    for name, allowed in ADDITIONAL_REVIEWED_PARENTS.items():
        parents.setdefault(name, set()).update(allowed)
    index = json.loads((ROOT / 'output/source-review-79-20261231/foodb-original-forms.json').read_text(encoding='utf-8'))
    if index['content_sha256'] != 'd0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed':
        raise ValueError('Unexpected original-form source index')
    by_title = {}
    for form in index['forms']:
        by_title.setdefault(normalize(form['original_name'] or ''), []).append(form)
    archive = MONO / 'evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip'
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c':
            raise ValueError('FooDB archive changed')
    with zipfile.ZipFile(archive) as z:
        raw = z.read(next(n for n in z.namelist() if n.endswith('/Food.json')))
    foods = {r['id']: r for line in raw.splitlines() if line.strip() for r in [json.loads(line)]}
    def key(row):
        return (row['ingredient'], row['foodId'], row['originalName'], row['part'], row['preparation'])
    baseline_file = OUT / 'foodb-form-baseline-before-expansion.json'
    if not baseline_file.exists():
        baseline_file.write_bytes((FE / 'src/features/graph-explorer/data/foodbFormReferences.json').read_bytes())
    baseline = json.loads(baseline_file.read_bytes())
    baseline_keys = {(name, int(f['parentFoodId']), f['originalName'], f['part'], f['preparation'])
                     for f in baseline['forms'] for name in f['ingredients']}
    source_groups = {(g['food_id'], g['original_name'], g['part'], g['preparation']): g for g in index['forms']}
    authored['foodbForms'] = [r for r in authored['foodbForms']
                            if source_groups[(r['foodId'],r['originalName'],r['part'],r['preparation'])]['compound_rows'] > 0]
    known = {key(row) for row in authored['foodbForms']}
    added, excluded = [], []
    canonical = {r['name'] for r in authored['coverage']}
    for name, rule in runtime['usda'].items():
        if name not in canonical:
            continue
        for reference in rule['references']:
            for form in by_title.get(normalize(reference['description']), []):
                row = {'ingredient': name, 'foodId': form['food_id'], 'originalName': form['original_name'],
                       'part': form['part'], 'preparation': form['preparation']}
                if key(row) in known:
                    continue
                reason = None
                if form['compound_rows'] == 0:
                    reason = 'Nutrient-only source group; no Compound rows for the chemical evidence catalog'
                elif form['food_id'] not in parents.get(name, set()):
                    reason = 'Parent outside reviewed source-food scope'
                elif 'raw' in reference['description'].lower() and form['preparation'] == 'cooked':
                    reason = 'Original name says raw while preparation says cooked'
                elif 'freeze-dried' in reference['description'].lower() and 'frozen' in (form['preparation'] or ''):
                    reason = 'Freeze-dried and frozen preparations must not be merged'
                evidence = {**row, 'parentFoodName': foods[form['food_id']]['name'],
                            'matchedUsdaFdcId': reference['id'], 'matchedUsdaDescription': reference['description']}
                if reason:
                    excluded.append({**evidence, 'reason': reason})
                    continue
                authored['foodbForms'].append(row)
                known.add(key(row))
                added.append(evidence)
    for name, (food_id, titles) in SOURCE_NATIVE_FORMS.items():
        for title in titles:
            matches = [form for form in by_title[normalize(title)] if form['food_id'] == food_id and form['compound_rows'] > 0]
            if not matches:
                raise ValueError('Reviewed source-native form missing ' + name + ' ' + title)
            for form in matches:
                row = {'ingredient': name, 'foodId': food_id, 'originalName': form['original_name'],
                       'part': form['part'], 'preparation': form['preparation']}
                if key(row) not in known:
                    authored['foodbForms'].append(row)
                    known.add(key(row))
    accepted = [{**row, 'parentFoodName': foods[row['foodId']]['name']} for row in authored['foodbForms'] if key(row) not in baseline_keys]
    RULES.write_bytes((json.dumps(authored, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    audit = {'method': 'Exact source description plus reviewed parent-food scope; no fuzzy matches',
             'added': accepted, 'excluded': excluded,
             'sourceFormIngredientCount': len({r['ingredient'] for r in authored['foodbForms']}),
             'authoredFormBindings': len(authored['foodbForms'])}
    (OUT / 'foodb-exact-form-expansion.json').write_bytes((json.dumps(audit, ensure_ascii=False, indent=2) + '\n').encode())
    print(json.dumps({'added': len(accepted), 'excludedCandidates': len(excluded),
                      'sourceFormIngredientCount': audit['sourceFormIngredientCount'],
                      'authoredFormBindings': audit['authoredFormBindings']}))


if __name__ == '__main__':
    main()
