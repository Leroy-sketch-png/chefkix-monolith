"""Reproduce the source-record crosswalk. No synonyms or preparation stripping."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = ROOT / 'culinary/src/main/resources/knowledge'
SOURCE_SHA = 'c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e'

def normalize(value):
    return ' '.join(value.replace('_', ' ').split()).lower()

def build(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        data = archive.read('foodb_2020_04_07_json/Food.json')
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError('FooDB source digest mismatch')
    foods = [json.loads(line) for line in data.splitlines() if line.strip()]
    index = collections.defaultdict(list)
    for food in foods:
        index[normalize(food['name'])].append(food)
    seed = json.loads((RESOURCE / 'chefkix-ingredient-identities-v1.json').read_text('utf-8'))
    blocked = {normalize(row['canonicalName']) for row in seed['identities']}
    blocked.update(normalize(alias) for row in seed['identities'] for alias in row['graphAliases'])
    blocked.update(normalize(row['name']) for row in seed['forms'])
    origins = collections.defaultdict(list)
    native = [json.loads(line) for line in (RESOURCE / 'native-ingredient-catalog-v4.jsonl').read_text('utf-8').splitlines()]
    for row in native:
        origins[normalize(row['display_name'])].append({'scope': 'native_v4', 'label': row['display_name']})
    for row in json.loads((RESOURCE / 'local-culinary-vocabulary-v1.json').read_text('utf-8')):
        origins[normalize(row['displayName'])].append({'scope': 'local_v1', 'label': row['displayName']})
    names = (ROOT / 'culinary/src/test/resources/maintained-recipe-ingredient-names-v1.txt').read_text('utf-8')
    for name in sorted({line for line in names.splitlines() if line and not line.startswith('#')}):
        origins[normalize(name)].append({'scope': 'maintained_recipes_v1', 'label': name})
    entries = []
    for name in sorted(origins):
        if name in blocked or len(index.get(name, [])) != 1:
            continue
        food = index[name][0]
        entries.append({'name': name, 'foodId': str(food['id']), 'officialName': food['name'],
                        'publicId': food['public_id'], 'origins': origins[name]})
    return {'version': '1.0.0', 'sourceRelease': 'FooDB 1.0 JSON 2020-04-07',
            'sourceFoodSha256': SOURCE_SHA, 'matchPolicy': 'exact_normalized_source_name',
            'meaning': 'Source-record reference only. No synonym, form equivalence, suitability or safety inference.',
            'entries': entries}

if __name__ == '__main__':
    result = build(sys.argv[1])
    output = RESOURCE / 'foodb-exact-name-expansion-v1.json'
    payload = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if '--check' in sys.argv:
        if output.read_bytes() != payload:
            raise SystemExit('Generated crosswalk differs')
    else:
        output.write_bytes(payload)
    print(json.dumps({'entries': len(result['entries']), 'sha256': hashlib.sha256(payload).hexdigest()}))
