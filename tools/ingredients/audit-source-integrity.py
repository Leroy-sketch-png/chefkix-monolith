"""Independently compare shipped references with pinned native source archives.

Does not import catalog builders or their conversion helpers. Writes audit evidence,
never modifies authored rules or application catalogs.
"""
import collections
import csv
import decimal
import hashlib
import io
import json
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
MONO = ROOT / 'chefkix-monolith'
DATA = ROOT / 'chefkix-fe/src/features/graph-explorer/data'
OUT = ROOT / 'output/source-integrity-audit-20261231'
PINS = {
    'chefkix-monolith/evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip': '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c',
    'chefkix-monolith/vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.json': '990e7731dcec30cecbbb212896a0fe4333f38c65ce7f525e2b679f0dc27658a1',
    'output/source-coverage-audit-20261231/FoodData_Central_sr_legacy_food_csv_2018-04.zip': 'b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0',
    'output/source-review-79-20261231/FoodData_Central_survey_food_json_2024-10-31.zip': 'dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb',
    'output/source-review-79-20261231/FoodData_Central_branded_food_json_2026-10-29.zip': '149e0bce3477e90953d90b65b1af69b16407bfadc86926a9f4e16ba7dc227f4e',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def csv_rows(archive, name):
    member = next(n for n in archive.namelist() if n.endswith('/' + name))
    with archive.open(member) as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'))


def number(value):
    return None if value in (None, '') else decimal.Decimal(str(value))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mismatches = []
    def check(condition, message):
        if not condition:
            mismatches.append(message)
    for file, digest in PINS.items():
        check(sha(ROOT / file) == digest, 'Archive hash: ' + file)
    print('Verified archive byte hashes', flush=True)
    shipped = read(ROOT / 'chefkix-fe/public/data/usda-source-details-v1.json')['foods']
    full = {r['fdcId']: r for r in shipped}
    check(len(full) == len(shipped), 'Duplicate detailed FDC ID')
    indices = [read(DATA / file)['foods'] for file in ['usdaFoundationIndex.json', 'usdaSrLegacySeedIndex.json', 'usdaReviewedReferenceIndex.json']]
    slim = {r['fdcId']: r for foods in indices for r in foods}
    check(len(slim) == sum(map(len, indices)), 'Duplicate slim FDC ID')
    wanted = set(full)
    raw_json = {}
    foundation = read(ROOT / list(PINS)[1])['FoundationFoods']
    raw_json.update({r['fdcId']: r for r in foundation})
    with zipfile.ZipFile(ROOT / list(PINS)[3]) as archive:
        raw_json.update({r['fdcId']: r for r in json.loads(archive.read('surveyDownload.json'))['SurveyFoods'] if r['fdcId'] in wanted})
    branded_count = 0
    with zipfile.ZipFile(ROOT / list(PINS)[4]) as archive:
        with archive.open(archive.namelist()[0]) as stream:
            for line in stream:
                stripped = line.strip().rstrip(b',')
                if not stripped.startswith(b'{"') or stripped.startswith(b'{"BrandedFoods"'):
                    continue
                row, end = json.JSONDecoder().raw_decode(stripped.decode('utf-8'))
                if stripped.decode('utf-8')[end:].strip() not in {'', ']}'}:
                    raise ValueError('Unexpected Branded JSON remainder')
                if 'fdcId' not in row:
                    continue
                branded_count += 1
                if row['fdcId'] in wanted:
                    raw_json[row['fdcId']] = row
    cache = read(ROOT / 'output/source-reliability-20261231/reviewed-branded-source-records.json')['records']
    for row in cache:
        check(raw_json.get(row['fdcId']) == row, 'Branded cache differs from full archive: ' + str(row['fdcId']))
    print('Scanned USDA Branded archive:', branded_count, flush=True)
    verified = []
    for id, row in raw_json.items():
        index = slim.get(id)
        if index is None:
            continue
        check(index['description'] == row['description'], 'Slim description: ' + str(id))
        native = {n['nutrient']['id']: n for n in row.get('foodNutrients', [])}
        for code, n in index['nutrients'].items():
            original = native.get(int(code), {})
            check(n['foodNutrientId'] == original.get('id') and number(n['amount']) == number(original.get('amount')) and n['unitName'] == original.get('nutrient', {}).get('unitName'), 'Slim nutrient: ' + str((id, code)))
        if id not in full:
            continue
        detail = full[id]
        check(detail['description'] == row['description'], 'Detail description: ' + str(id))
        check(detail['foodNutrients'] == row.get('foodNutrients', []), 'Native JSON nutrients: ' + str(id))
        check(detail['foodPortions'] == row.get('foodPortions', []), 'Native JSON portions: ' + str(id))
        if row.get('dataType') == 'Branded':
            unit = (row.get('servingSizeUnit') or '').lower()
            expected_basis = '100 ml' if unit in {'ml', 'mlt'} else '100 g' if unit in {'g', 'grm'} else 'unknown'
            check(detail['basis'] == index['basis'] == expected_basis, 'Branded denominator: ' + str(id))
            for key in ['ingredients', 'brandName', 'brandOwner', 'gtinUpc', 'servingSize', 'servingSizeUnit', 'labelNutrients']:
                check(detail['product'][key] == row.get(key), 'Branded metadata: ' + str((id, key)))
        verified.append({'fdcId': id, 'description': row['description'], 'nutrientRows': len(native), 'portionRows': len(row.get('foodPortions', [])), 'verdict': 'native_json_equal'})
    sr_ids = {id for id in wanted if id not in raw_json}
    with zipfile.ZipFile(ROOT / list(PINS)[2]) as archive:
        foods = {int(r['fdc_id']): r for r in csv_rows(archive, 'food.csv') if int(r['fdc_id']) in sr_ids}
        definitions = {int(r['id']): r for r in csv_rows(archive, 'nutrient.csv')}
        native_rows = collections.defaultdict(list)
        for row in csv_rows(archive, 'food_nutrient.csv'):
            id = int(row['fdc_id'])
            if id in sr_ids:
                native_rows[id].append(row)
        portions = collections.defaultdict(list)
        for row in csv_rows(archive, 'food_portion.csv'):
            id = int(row['fdc_id'])
            if id in sr_ids:
                portions[id].append(row)
        for id in sorted(sr_ids):
            detail, index = full[id], slim[id]
            check(foods[id]['description'] == detail['description'] == index['description'], 'SR description: ' + str(id))
            check(detail['sourceFoodRow'] == foods[id], 'SR food row: ' + str(id))
            nutrients = {n['id']: n for n in detail['foodNutrients']}
            check(set(nutrients) == {int(r['id']) for r in native_rows[id]}, 'SR complete nutrient IDs: ' + str(id))
            for raw in native_rows[id]:
                code = int(raw['nutrient_id'])
                n = nutrients[int(raw['id'])]
                definition = definitions[code]
                check(n['nutrient'] == {'id': code, 'name': definition['name'], 'unitName': definition['unit_name']}, 'SR nutrient definition: ' + str((id, code)))
                for a, b in [('amount','amount'), ('min','min'), ('max','max'), ('median','median'), ('dataPoints','data_points')]:
                    check(number(n.get(a)) == number(raw.get(b)), 'SR native value: ' + str((id, code, a)))
                s = index['nutrients'].get(str(code))
                if s:
                    check(s['foodNutrientId'] == int(raw['id']) and number(s['amount']) == number(raw['amount']) and s['unitName'] == definition['unit_name'], 'SR slim value: ' + str((id, code)))
            check([p['sourceRow'] for p in detail['foodPortions']] == portions[id], 'SR complete portions: ' + str(id))
            verified.append({'fdcId': id, 'description': detail['description'], 'nutrientRows': len(nutrients), 'portionRows': len(portions[id]), 'verdict': 'native_csv_equal'})
    print('Verified native USDA detail rows', len(verified), flush=True)
    forms = read(MONO / 'culinary/src/main/resources/knowledge/foodb-form-evidence-v1.json')['forms']
    target = {(int(f['parentFoodId']), f['originalName'], f['part'], f['preparation']): f for f in forms}
    expected = {k: collections.defaultdict(list) for k in target}
    quality = {k: collections.Counter() for k in target}
    selected_rows = []
    support_citations = collections.Counter()
    content_count = 0
    with zipfile.ZipFile(ROOT / list(PINS)[0]) as archive:
        foods = {r['id']: r for line in archive.read(next(n for n in archive.namelist() if n.endswith('/Food.json'))).splitlines() if line.strip() for r in [json.loads(line)]}
        compounds = {r['id']: r for line in archive.read(next(n for n in archive.namelist() if n.endswith('/Compound.json'))).splitlines() if line.strip() for r in [json.loads(line)]}
        mappings = read(MONO / 'culinary/src/main/resources/knowledge/ingredient-foodb-references-v2.json')['mappings']
        for m in mappings:
            native = foods[int(m['foodId'])]
            check((native['name'], native['public_id']) == (m['officialName'], m['publicId']), 'FooDB identity: ' + m['canonicalName'])
        digest = hashlib.sha256()
        with archive.open(next(n for n in archive.namelist() if n.endswith('/Content.json'))) as stream:
            for line in stream:
                digest.update(line)
                if not line.strip():
                    continue
                row = json.loads(line)
                content_count += 1
                if content_count % 1000000 == 0:
                    print('Audit FooDB Content', content_count, flush=True)
                k = (row.get('food_id'), row.get('orig_food_common_name'), row.get('orig_food_part'), row.get('preparation_type'))
                if k not in target or row.get('source_type') != 'Compound':
                    continue
                selected_rows.append(row)
                quality[k]['compoundRows'] += 1
                try:
                    amount = decimal.Decimal(str(row.get('standard_content')))
                except decimal.InvalidOperation:
                    amount = None
                text = str(row.get('orig_content') or '') + ' ' + str(row.get('orig_unit_expression') or '')
                censored = re.search(r'<|not\s+detected|\btraces?\b|\bn\.?\s?d\.?\b|\bbelow\b', text, re.I)
                valid = amount is not None and amount.is_finite() and amount > 0 and not censored
                valid = valid and row.get('export') in (1, True, '1', 'true') and foods[k[0]]['export_to_foodb']
                if valid and row.get('source_id') in compounds:
                    expected[k][row['source_id']].append(row['id'])
                    support_citations[row.get('citation') or 'NOT_REPORTED'] += 1
        check(digest.hexdigest() == 'd0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed', 'FooDB native Content byte hash')
        for k, form in target.items():
            check(form['parentFoodName'] == foods[k[0]]['name'], 'Form parent: ' + form['formId'])
            check(form['quality']['compoundRows'] == quality[k]['compoundRows'], 'Form row scope: ' + form['formId'])
            actual = {int(c['id'].split(':')[-1]): c for c in form['compounds']}
            check(set(actual) == set(expected[k]), 'Positive compound IDs: ' + form['formId'])
            for id, ids in expected[k].items():
                c = actual.get(id, {})
                check(c.get('name') == compounds[id]['name'] and c.get('positiveRowSupport') == len(ids) and c.get('sourceRowSamples') == ids[:3], 'Positive evidence rows: ' + str((form['formId'], id)))
    (OUT / 'selected-foodb-native-rows.json').write_text(json.dumps(selected_rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    summary = {'sourceArchiveCount': len(PINS), 'brandedFoodsScanned': branded_count, 'usdaDetailFoodsVerified': len(verified),
               'nativeNutrientRowsVerified': sum(r['nutrientRows'] for r in verified), 'nativePortionRowsVerified': sum(r['portionRows'] for r in verified),
               'foodbIdentityRecordsVerified': len(mappings), 'foodbFormGroupsVerified': len(forms), 'foodbContentRowsScanned': content_count,
               'selectedFoodbNativeRows': len(selected_rows), 'mismatches': mismatches,
               'positiveSupportRows': sum(support_citations.values()), 'supportCitationCounts': dict(support_citations),
               'scope': 'Source transcription and exact row selection. Semantic suitability requires the separate authored ingredient review.'}
    (OUT / 'native-integrity.json').write_text(json.dumps({'summary': summary, 'usdaRecords': verified}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=True), flush=True)
    if mismatches:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
