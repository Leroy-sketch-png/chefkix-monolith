"""Preserve every published nutrient and portion for the reviewed USDA IDs."""
import csv
import argparse
import hashlib
import io
import json
import pathlib
import zipfile

import usda_source_catalog as source

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/source-completion-20261231'
FE = ROOT / 'chefkix-fe'


def pack(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def extract(check=False):
    rules = json.loads(pathlib.Path(__file__).with_name('source-rules.json').read_text(encoding='utf-8'))
    wanted = {}
    for ref in source.all_references(rules):
        wanted.setdefault(ref['source'], set()).add(ref['id'])
    for path in [source.FOUNDATION, source.SR, source.SURVEY, source.PRODUCTS]:
        source.require_pin(path)
    result = []
    def json_record(raw, kind, release, digest):
        result.append({'fdcId': raw['fdcId'], 'description': raw['description'],
                       'basis': source.json_food(raw, kind, release, digest)['basis'],
                       'source': source.source_meta(kind, release, digest, raw),
                       'foodNutrients': raw.get('foodNutrients', []),
                       'foodPortions': raw.get('foodPortions', []),
                       'product': {key: raw.get(key) for key in ['ingredients','brandName','brandOwner','gtinUpc','servingSize','servingSizeUnit','labelNutrients']} if kind == 'Branded' else None})
    foundation = json.loads(source.FOUNDATION.read_text(encoding='utf-8'))['FoundationFoods']
    for raw in foundation:
        if raw['fdcId'] in wanted['foundation']:
            json_record(raw, 'Foundation', 'USDA Foundation October 2026', source.PINS[source.FOUNDATION_ARCHIVE])
    with zipfile.ZipFile(source.SURVEY) as archive:
        for raw in json.loads(archive.read('surveyDownload.json'))['SurveyFoods']:
            if raw['fdcId'] in wanted.get('fndds', set()):
                json_record(raw, 'Survey (FNDDS)', 'USDA FNDDS 2021-2023', source.PINS[source.SURVEY])
    for raw in json.loads(source.PRODUCTS.read_text(encoding='utf-8'))['records']:
        if raw['fdcId'] in wanted['branded']:
            json_record(raw, 'Branded', 'USDA Branded October 2026', source.BRANDED_SHA)
    with zipfile.ZipFile(source.SR) as archive:
        def rows(name):
            member = next(n for n in archive.namelist() if n.endswith('/' + name))
            with archive.open(member) as stream:
                yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'))
        foods = {int(r['fdc_id']): r for r in rows('food.csv') if int(r['fdc_id']) in wanted['srLegacy']}
        nutrients = {int(r['id']): r for r in rows('nutrient.csv')}
        records = {id: {'fdcId': id, 'description': raw['description'], 'basis': '100 g', 'foodNutrients': [], 'foodPortions': [],
                        'sourceFoodRow': raw} for id, raw in foods.items()}
        for raw in rows('food_nutrient.csv'):
            id = int(raw['fdc_id'])
            if id not in records:
                continue
            native = nutrients[int(raw['nutrient_id'])]
            records[id]['foodNutrients'].append({
                'id': int(raw['id']), 'nutrient': {'id': int(raw['nutrient_id']), 'name': native['name'], 'unitName': native['unit_name']},
                'amount': source.number(raw['amount']), 'dataPoints': source.number(raw.get('data_points')),
                'min': source.number(raw.get('min')), 'max': source.number(raw.get('max')),
                'median': source.number(raw.get('median')), 'derivationId': raw.get('derivation_id') or None,
            })
        for raw in rows('food_portion.csv'):
            id = int(raw['fdc_id'])
            if id in records:
                records[id]['foodPortions'].append({
                    'id': int(raw['id']), 'amount': source.number(raw['amount']),
                    'modifier': raw['modifier'], 'portionDescription': raw.get('portion_description') or None,
                    'gramWeight': source.number(raw['gram_weight']), 'sourceRow': raw,
                })
        for id, record in records.items():
            record['source'] = source.source_meta('SR Legacy', 'USDA SR Legacy April 2018', source.PINS[source.SR], record)
            result.append(record)
    expected = set().union(*wanted.values())
    if len({r['fdcId'] for r in result}) != len(result) or {r['fdcId'] for r in result} != expected:
        raise ValueError('Incomplete or duplicated reviewed source details')
    nutrient_count = 0
    for record in result:
        seen = set()
        for row in record['foodNutrients']:
            id = row['nutrient']['id']
            if id in seen or not row['nutrient'].get('unitName') or row.get('id', 0) <= 0:
                raise ValueError('Invalid full nutrient source row')
            seen.add(id)
            source.number(row.get('amount'))
        nutrient_count += len(seen)
    document = {'schema': 'chefkix.usda-source-details.v1', 'foods': sorted(result, key=lambda r: r['fdcId'])}
    payload = pack(document)
    digest = hashlib.sha256(payload).hexdigest()
    destination = FE / 'public/data/usda-source-details-v1.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest = {'schema': document['schema'], 'url': '/data/usda-source-details-v1.json',
                'sha256': digest, 'foodCount': len(result), 'nutrientRows': nutrient_count,
                'portionRows': sum(len(r['foodPortions']) for r in result),
                'records': [{'fdcId': r['fdcId'], 'description': r['description'], 'source': r['source']} for r in document['foods']]}
    outputs = {destination: payload,
               FE / 'src/features/graph-explorer/data/usdaSourceDetailsManifest.json': pack(manifest),
               OUT / 'usda-source-details-summary.json': pack({k:v for k,v in manifest.items() if k != 'records'})}
    for path, data in outputs.items():
        if check:
            if path.read_bytes() != data:
                raise ValueError('Full source detail output differs ' + str(path))
        else:
            temporary = path.with_name(path.name + '.tmp')
            temporary.write_bytes(data)
            temporary.replace(path)
    print(json.dumps({'checked': check, **{k:v for k,v in manifest.items() if k != 'records'}}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--check', action='store_true')
    extract(parser.parse_args().check)
