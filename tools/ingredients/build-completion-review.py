"""Readable 79-ingredient matrix with exact source records and every native nutrient."""
import csv
import hashlib
import io
import json
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
MONO = ROOT / 'chefkix-monolith'
FE = ROOT / 'chefkix-fe'
DATA = FE / 'src/features/graph-explorer/data'
OUT = ROOT / 'output/source-completion-20261231'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_csv(path, columns, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: 'NOT_REPORTED' if value is None or value == '' else value
                          for key, value in row.items()} for row in rows)


def main():
    identities = read(MONO / 'culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json')['identities']
    rules = read(DATA / 'ingredientSourceRules.json')
    full = read(FE / 'public/data/usda-source-details-v1.json')
    foods = {row['fdcId']: row for row in full['foods']}
    completion = read(DATA / 'ingredientCompletionProfiles.json')
    form_catalog = read(DATA / 'foodbFormReferences.json')
    mappings = read(MONO / 'culinary/src/main/resources/knowledge/ingredient-foodb-references-v2.json')['mappings']
    prior = {r['ingredient']: r for r in read(ROOT / 'output/source-review-79-20261231/review-79.json')['rows']}
    rows = []
    for identity in identities:
        name = identity['canonicalName']
        refs = rules['usda'][name]['references']
        for ref in refs:
            food = foods[ref['id']]
            if food['description'] != ref['description'] or food['source']['archiveSha256'] != ref['archiveSha256']:
                raise ValueError('Source record mismatch in matrix')
        profiles = [p for p in completion['profiles'] if p['ingredient'] == name]
        capability = 'source_reported_food' if refs or any(p['stage'] == 'source_reported_profile' for p in profiles) else (
            'quantified_ingredient_inputs' if any(p['stage'] == 'ingredient_input_total' for p in profiles) else 'source_bound_process')
        foodb = next((r for r in mappings if r['acceptCanonical'] and r['canonicalName'] == name), None)
        forms = [r for r in form_catalog['forms'] if name in r['ingredients']]
        form_count = sum(form['status'] == 'available' for form in forms)
        current_coverage = next(r for r in rules['coverage'] if r['name'] == name)
        foodb_note = current_coverage.get('foodbNote', prior[name]['foodb_note'])
        foodb_status = current_coverage.get('foodbStatus', prior[name]['foodb_status'])
        if forms:
            foodb_status = 'REVIEWED_ORIGINAL_FORM_REFERENCES'
            foodb_note = f'Có {len(forms)} nhóm dạng gốc đã đối chiếu; {form_count} nhóm có bằng chứng lượng dương đủ điều kiện export. Phải chọn đúng dạng và Food cha, không gộp mọi bản ghi dưới một Food ID.'
            if name == 'crushed crackers':
                foodb_note += ' Hồ sơ saltine crackers là trước khi nghiền cơ học; không đại diện cho mọi loại cracker hoặc hỗn hợp bột áo.'
            if name == 'lime':
                foodb_status = 'SPECIES_CONFIRMATION_REQUIRED'
                foodb_note += ' Food 53 là Key lime/Citrus aurantiifolia; không tự đồng nhất lime chung hoặc Persian lime.'
        rows.append({
            'id': identity['id'], 'name': name, 'capability': capability,
            'usdaAutomaticId': rules['usda'][name].get('automaticId'),
            'usdaIds': [ref['id'] for ref in refs], 'completionIds': [p['id'] for p in profiles],
            'foodbIdentity': foodb, 'foodbForms': forms,
            'foodbParentOrComponentReferences': prior[name]['foodb_parent_or_component_records'],
            'foodbStatus': foodb_status, 'foodbNote': foodb_note,
            'sourceConditions': rules['usda'][name]['coverageNote'],
        })
    if len(rows) != 79 or len({r['id'] for r in rows}) != 79 or any(not (r['usdaIds'] or r['completionIds']) for r in rows):
        raise ValueError('The 79-source binding matrix is incomplete')
    summary = {
        'ingredients': 79, 'withSpecificSourceBindings': 79,
        'sourceReportedFoodOrProduct': sum(r['capability'] == 'source_reported_food' for r in rows),
        'quantifiedIngredientInputRecipes': sum(r['capability'] == 'quantified_ingredient_inputs' for r in rows),
        'processRequiringMeasuredYield': sum(r['capability'] == 'source_bound_process' for r in rows),
        'usdaSpecificRecordChoices': sum(bool(r['usdaIds']) for r in rows),
        'usdaNutrientRows': sum(len(f['foodNutrients']) for f in full['foods']),
        'usdaPortionRows': sum(len(f['foodPortions']) for f in full['foods']),
        'foodbNamedIdentities': sum(r['foodbIdentity'] is not None for r in rows),
        'foodbExactFormReferences': sum(bool(r['foodbForms']) for r in rows),
        'foodbWithPositiveFormChoice': sum(any(f['status'] == 'available' for f in r['foodbForms']) for r in rows),
        'wholePreparedFoodNumericProfilesForAll79': False,
    }
    packet = {'summary': summary, 'rows': rows, 'profiles': completion['profiles'], 'foods': full['foods']}
    (OUT / 'source-map-79.json').write_bytes((json.dumps(packet, ensure_ascii=False, indent=2) + '\n').encode())
    csv_rows = []
    for row in rows:
        selected = [p for p in completion['profiles'] if p['id'] in row['completionIds']]
        csv_rows.append({
            'ChefKix ID': row['id'], 'Ingredient': row['name'], 'Data capability': row['capability'],
            'USDA exact source records': ' | '.join(str(id) + ': ' + foods[id]['description'] + ' [' + foods[id]['basis'] + ']' for id in row['usdaIds']) or 'No standalone reviewed USDA profile',
            'Other source-specific profiles or recipes': ' | '.join(p['id'] + ': ' + p['title'] + ' [' + p['basis'] + ']' for p in selected) or 'USDA choices listed separately',
            'FooDB named food': (row['foodbIdentity']['foodId'] + ': ' + row['foodbIdentity']['officialName']) if row['foodbIdentity'] else 'No verified whole-food identity',
            'FooDB exact original forms': ' | '.join(f['formId'] + ': ' + f['originalName'] + ' / ' + str(f['part']) + ' / ' + str(f['preparation']) for f in row['foodbForms']) or 'No verified exact form',
            'FooDB component or related references': ' | '.join(str(r['foodId']) + ': ' + r['name'] for r in row['foodbParentOrComponentReferences']) or 'None verified; no substitute ID invented',
            'Conditions': row['sourceConditions'] + (' | ' + ' | '.join(p['note'] for p in selected) if selected else ''),
        })
    write_csv(OUT / 'source-map-79.csv', list(csv_rows[0]), csv_rows)
    nutrient_rows = []
    portion_rows = []
    for food in full['foods']:
        for nutrient in food['foodNutrients']:
            nutrient_rows.append({'FDC ID': food['fdcId'], 'Food': food['description'], 'Basis': food['basis'],
                                  'Source type': food['source']['dataType'], 'Nutrient ID': nutrient['nutrient']['id'],
                                  'Nutrient': nutrient['nutrient']['name'], 'Amount': nutrient.get('amount'),
                                  'Unit': nutrient['nutrient']['unitName'], 'Source row ID': nutrient['id'],
                                  'LOQ': nutrient.get('limitOfQuantification'), 'URL': food['source']['url']})
        for portion in food['foodPortions']:
            portion_rows.append({'FDC ID': food['fdcId'], 'Food': food['description'], 'Portion row ID': portion['id'],
                                 'Amount': portion.get('amount'), 'Modifier': portion.get('modifier'),
                                 'Portion description': portion.get('portionDescription'),
                                 'Measure unit': (portion.get('measureUnit') or {}).get('name'),
                                 'Gram weight': portion.get('gramWeight'), 'URL': food['source']['url']})
    write_csv(OUT / 'all-source-nutrients.csv', list(nutrient_rows[0]), nutrient_rows)
    write_csv(OUT / 'all-source-portions.csv', list(portion_rows[0]), portion_rows)
    extra_rows = [{'Profile ID': p['id'], 'Ingredient': p['ingredient'], 'Profile': p['title'],
                   'Basis': p['basis'], 'Native field': row['label'], 'Native value': row['value'],
                   'Unit': row['unit'] or 'IN_VALUE', 'URL': p['source']['url']}
                  for p in completion['profiles'] for row in p.get('sourceNutrients', [])]
    write_csv(OUT / 'supplemental-source-nutrients.csv', list(extra_rows[0]), extra_rows)
    # Only the fields needed for interactive inspection; originals remain in JSON/CSV.
    inspection = {'summary': summary, 'rows': rows, 'profiles': completion['profiles'],
                  'foods': [{k: f[k] for k in ['fdcId','description','basis','source','foodNutrients','foodPortions','product'] if k in f} for f in full['foods']]}
    embedded = json.dumps(inspection, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template = pathlib.Path(__file__).with_name('source-map-template.html').read_text(encoding='utf-8')
    (OUT / 'source-map-79.html').write_bytes(template.replace('<!-- SOURCE_MAP_DATA -->', embedded).encode('utf-8'))
    (OUT / 'completion-summary.json').write_bytes((json.dumps(summary, indent=2) + '\n').encode())
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
