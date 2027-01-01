"""Source extraction and validation for the ingredient reference catalog."""
import csv
import hashlib
import io
import json
import math
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
FE = ROOT / 'chefkix-fe'
NUTRIENT_IDS = {1003,1004,1005,1008,1089,1093,2047,2048}
EXPECTED_UNITS = {1003:'g',1004:'g',1005:'g',1008:'kcal',1089:'mg',1093:'mg',2047:'kcal',2048:'kcal'}
FOUNDATION = ROOT / 'chefkix-monolith/vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.json'
FOUNDATION_ARCHIVE = FOUNDATION.with_suffix('.zip')
SR = ROOT / 'output/source-coverage-audit-20261231/FoodData_Central_sr_legacy_food_csv_2018-04.zip'
SURVEY = ROOT / 'output/source-review-79-20261231/FoodData_Central_survey_food_json_2024-10-31.zip'
PRODUCTS = ROOT / 'output/source-reliability-20261231/reviewed-branded-source-records.json'
PINS = {
    FOUNDATION: '990e7731dcec30cecbbb212896a0fe4333f38c65ce7f525e2b679f0dc27658a1',
    FOUNDATION_ARCHIVE: 'dd414cc9f1a132626bad354ef6655972c78b44aff14f16114dc899708663c579',
    SR: 'b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0',
    SURVEY: 'dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb',
    PRODUCTS: '8134ee7cbeebdbb281cddda3c48ab20493e10551750f234b1f864ee3054b417c',
}
BRANDED_SHA = '149e0bce3477e90953d90b65b1af69b16407bfadc86926a9f4e16ba7dc227f4e'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require_pin(path):
    digest = sha(path)
    if digest != PINS[path]:
        raise ValueError('Source changed ' + str(path))
    return digest


def record_sha(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def number(value):
    if value is None or value == '':
        return None
    if isinstance(value, bool):
        raise ValueError('Boolean used as a nutrient value')
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('Nonfinite nutrient value')
    return value


def gtin_valid(value):
    if not isinstance(value, str) or not value.isascii() or not value.isdigit() or len(value) not in {8, 12, 13, 14}:
        return False
    weighted = sum(int(digit) * (3 if index % 2 == 0 else 1)
                   for index, digit in enumerate(reversed(value[:-1])))
    return (weighted + int(value[-1])) % 10 == 0


def nutrient(row):
    original = row.get('nutrient') or {}
    id = int(row.get('nutrientId') or original.get('id') or 0)
    if id not in NUTRIENT_IDS:
        return None
    unit = str(row.get('unitName') or original.get('unitName') or '')
    if unit.strip().lower() != EXPECTED_UNITS[id]:
        raise ValueError('Unexpected nutrient unit ' + str(id) + ' ' + unit)
    source_row = int(row.get('foodNutrientId') or row.get('id') or 0)
    if source_row <= 0:
        raise ValueError('Missing nutrient source row')
    return {
        'foodNutrientId': source_row, 'nutrientId': id,
        'name': row.get('nutrientName') or original.get('name') or '',
        'unitName': unit, 'amount': number(row.get('amount')),
        'dataPoints': number(row.get('dataPoints')), 'min': number(row.get('min')),
        'max': number(row.get('max')), 'median': number(row.get('median')),
        'derivation': (row.get('foodNutrientDerivation') or {}).get('description'),
        'limitOfQuantification': number(row.get('limitOfQuantification')),
    }


def source_meta(kind, release, digest, record):
    return {
        'dataType': kind, 'release': release, 'archiveSha256': digest,
        'recordSha256': record_sha(record),
        'url': 'https://fdc.nal.usda.gov/food-details/' + str(record['fdcId']) + '/nutrients',
        'publicationDate': record.get('publicationDate') or record.get('publication_date'),
    }


def json_food(record, kind, release, digest):
    values = {}
    for raw in record.get('foodNutrients', []):
        value = nutrient(raw)
        if value is None:
            continue
        key = str(value['nutrientId'])
        if key in values:
            raise ValueError('Duplicate nutrient in FDC ' + str(record['fdcId']))
        values[key] = value
    basis = '100 g'
    product = None
    if kind == 'Branded':
        serving_unit = str(record.get('servingSizeUnit') or '').strip().lower()
        if serving_unit in {'g','grm'}:
            basis = '100 g'
        elif serving_unit in {'ml','mlt'}:
            basis = '100 ml'
        else:
            basis = 'unknown'
        product = {key: record.get(key) for key in [
            'brandOwner','brandName','gtinUpc','ingredients','servingSize','servingSizeUnit','brandedFoodCategory']}
        product['labelNutrients'] = record.get('labelNutrients')
        product['gtinValidation'] = {'valid': gtin_valid(record.get('gtinUpc')),
                                     'method': 'GTIN length, ASCII digits and check digit; not product authentication'}
        # Check the submitted serving-unit interpretation against label arithmetic.
        # This establishes the denominator, not analytical accuracy of rounded labels.
        checked = 0
        serving = number(record.get('servingSize'))
        labels = record.get('labelNutrients') or {}
        label_keys = {1003:'protein',1004:'fat',1005:'carbohydrates',1008:'calories',1089:'iron',1093:'sodium'}
        if basis != 'unknown' and (serving is None or serving <= 0):
            raise ValueError('Invalid product serving size ' + str(record['fdcId']))
        for code, label_key in label_keys.items():
            amount = values.get(str(code), {}).get('amount')
            labelled = number(labels.get(label_key, {}).get('value'))
            if amount is None or labelled is None or basis == 'unknown':
                continue
            per_serving = amount * serving / 100
            tolerance = max(0.02, 0.005 * max(abs(labelled), abs(per_serving)))
            if abs(per_serving - labelled) > tolerance:
                raise ValueError('Product label normalization mismatch ' + str(record['fdcId']) + ' ' + str(code))
            checked += 1
        product['basisVerification'] = {'method': 'submitted serving unit and label arithmetic', 'checkedNutrients': checked}
    return {
        'fdcId': int(record['fdcId']), 'description': record['description'], 'basis': basis,
        'nutrients': values, 'source': source_meta(kind, release, digest, record),
        **({'product': product} if product is not None else {}),
    }


def all_references(rules):
    for rule in rules['usda'].values():
        yield from rule.get('references', [])
        yield from rule.get('baseReferences', [])
    for recipe in rules.get('recipes', {}).values():
        for component in recipe['components']:
            yield from component['references']


def build(rules):
    require_pin(FOUNDATION)
    require_pin(FOUNDATION_ARCHIVE)
    require_pin(SR)
    require_pin(SURVEY)
    require_pin(PRODUCTS)
    requested = {}
    for reference in all_references(rules):
        requested.setdefault(reference['source'], set()).add(reference['id'])
    original = json.loads(FOUNDATION.read_text(encoding='utf-8'))['FoundationFoods']
    foundation = [json_food(r, 'Foundation', 'USDA Foundation October 2026', PINS[FOUNDATION_ARCHIVE]) for r in original]
    for food in foundation:
        food['source']['jsonSha256'] = PINS[FOUNDATION]
    legacy = []
    with zipfile.ZipFile(SR) as archive:
        def rows(filename):
            name = next(n for n in archive.namelist() if n.endswith('/' + filename))
            with archive.open(name) as stream:
                yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'))
        foods = {int(r['fdc_id']): r for r in rows('food.csv')}
        names = {int(r['id']): r for r in rows('nutrient.csv')}
        values = {id: {} for id in requested.get('srLegacy', set())}
        for raw in rows('food_nutrient.csv'):
            id, code = int(raw['fdc_id']), int(raw['nutrient_id'])
            if id not in values or code not in NUTRIENT_IDS:
                continue
            if str(code) in values[id]:
                raise ValueError('Duplicate SR nutrient')
            converted = {
                'id': raw['id'], 'amount': raw['amount'],
                'nutrient': {'id': code, 'name': names[code]['name'], 'unitName': names[code]['unit_name']},
                'dataPoints': raw['data_points'], 'min': raw['min'], 'max': raw['max'], 'median': raw['median'],
            }
            value = nutrient(converted)
            value['derivation'] = raw.get('derivation_id') or None
            values[id][str(code)] = value
        for id, nutrients in sorted(values.items()):
            if id not in foods:
                raise ValueError('Missing SR food ID ' + str(id))
            raw = foods[id]
            legacy.append({
                'fdcId': id, 'description': raw['description'], 'basis': '100 g', 'nutrients': nutrients,
                'source': source_meta('SR Legacy', 'USDA SR Legacy April 2018', PINS[SR], {'fdcId': id, **raw, 'nutrients': nutrients}),
            })
    with zipfile.ZipFile(SURVEY) as archive:
        raw_survey = json.loads(archive.read('surveyDownload.json'))['SurveyFoods']
    survey = [json_food(r, 'Survey (FNDDS)', 'USDA FNDDS 2021-2023', PINS[SURVEY])
              for r in raw_survey if r['fdcId'] in requested.get('fndds', set())]
    reviewed = json.loads(PRODUCTS.read_text(encoding='utf-8'))
    if reviewed['sourceArchiveSha256'] != BRANDED_SHA:
        raise ValueError('Wrong Branded source')
    branded = [json_food(r, 'Branded', 'USDA Branded October 2026', BRANDED_SHA)
               for r in reviewed['records'] if r['fdcId'] in requested.get('branded', set())]
    by_source = {'foundation': foundation, 'srLegacy': legacy, 'fndds': survey, 'branded': branded}
    index = {}
    unique_ids = set()
    for kind, foods in by_source.items():
        for food in foods:
            key = (kind, food['fdcId'])
            if key in index or food['fdcId'] in unique_ids:
                raise ValueError('Duplicate source food ID')
            unique_ids.add(food['fdcId'])
            index[key] = food
    for reference in all_references(rules):
        food = index.get((reference['source'], reference['id']))
        if food is None:
            raise ValueError('Unknown reference ID ' + str(reference))
        if reference.get('description') and reference['description'] != food['description']:
            raise ValueError('Source description changed ' + str(reference))
        reference['description'] = food['description']
        reference['archiveSha256'] = food['source']['archiveSha256']
        reference['recordSha256'] = food['source']['recordSha256']
        reference['dataType'] = food['source']['dataType']
        reference['basis'] = food['basis']
        reference['requiresConfirmation'] = food['source']['dataType'] == 'Branded' or reference.get('requiresConfirmation', False)
    # Every automatic rule must be a non-product source and a member of the declared choices.
    for name, rule in rules['usda'].items():
        automatic = rule.get('automaticId')
        if automatic is not None:
            choices = [r for r in rule['references'] if r['id'] == automatic]
            if len(choices) != 1 or choices[0]['requiresConfirmation']:
                raise ValueError('Unverified automatic source rule ' + name)
        for qualified in rule.get('qualifiedReferences', []):
            choices = [r for r in rule['references'] if r['id'] == qualified['id']]
            if len(choices) != 1 or choices[0]['requiresConfirmation']:
                raise ValueError('Unverified form rule ' + name)
    return foundation, legacy, survey + branded, index
