"""Rebuild reviewed ingredient catalogs. --check verifies reproducible outputs.

Source hashes, form rules and all reference IDs are checked before any output
is replaced. A listed reference is a choice, not a claim of exact identity.
"""
import argparse
import hashlib
import json
import pathlib
import zipfile

import usda_source_catalog as usda

ROOT = pathlib.Path(__file__).resolve().parents[3]
MONO = ROOT / 'chefkix-monolith'
FE = ROOT / 'chefkix-fe'
DATA = FE / 'src/features/graph-explorer/data'
RESOURCE = MONO / 'culinary/src/main/resources/knowledge'
FOODB = MONO / 'evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip'
RULES = pathlib.Path(__file__).with_name('source-rules.json')


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rules = json.loads(RULES.read_text(encoding='utf-8'))
    if rules['version'] != 3:
        raise ValueError('Unsupported rule schema')
    if usda.sha(FOODB) != '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c':
        raise ValueError('Unexpected FooDB archive')
    with zipfile.ZipFile(FOODB) as archive:
        member = next(n for n in archive.namelist() if n.endswith('/Food.json'))
        food_bytes = archive.read(member)
        foodb = {str(r['id']): r for line in food_bytes.splitlines() if line.strip() for r in [json.loads(line)]}
    food_hash = hashlib.sha256(food_bytes).hexdigest()
    if food_hash != 'c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e':
        raise ValueError('Unexpected FooDB Food member')
    seed = json.loads((RESOURCE / 'chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    by_name = {r['canonicalName']: r for r in seed['identities']}
    if len(by_name) != 79 or {r['name'] for r in rules['coverage']} != set(by_name):
        raise ValueError('Coverage scope must contain every canonical seed exactly once')
    if len(rules['coverage']) != len(by_name):
        raise ValueError('Duplicate coverage row')
    review = json.loads(RULES.with_name('source-semantic-review.json').read_text(encoding='utf-8'))
    if review.get('schema') != 'chefkix.source-semantic-review.v1' or set(review['conditions']) != set(by_name):
        raise ValueError('Semantic review must cover all 79 seed identities exactly')
    for name, condition in review['conditions'].items():
        if not isinstance(condition, str) or not condition.strip():
            raise ValueError('Missing semantic source condition ' + name)
        rules['usda'][name]['coverageNote'] = condition
    mappings = []
    for name, identity in by_name.items():
        existing = identity.get('foodb')
        added = rules['foodb'].get(name)
        source_id = str(added['id']) if added else existing['foodId'] if existing else None
        if not source_id:
            continue
        row = foodb[source_id]
        mappings.append({
            'canonicalName': name, 'chefkixId': identity['id'],
            'acceptCanonical': added.get('acceptCanonical', True) if added else True,
            'aliases': added.get('aliases', []) if added else rules['aliases'].get(name, []),
            'foodId': source_id, 'officialName': row['name'], 'publicId': row['public_id'],
            'scientificName': row.get('name_scientific'),
            'basis': added['basis'] if added else 'Existing exact source name mapping',
        })
    foundation, legacy, extended, _ = usda.build(rules)
    for name, rule in rules['usda'].items():
        if name in by_name and rule['chefkixId'] != by_name[name]['id']:
            raise ValueError('Ingredient identity changed ' + name)
    source = {
        'url': 'https://fdc.nal.usda.gov/download-datasets/',
        'release': 'USDA Foundation October 2026',
        'archiveSha256': usda.PINS[usda.FOUNDATION_ARCHIVE],
        'jsonSha256': usda.PINS[usda.FOUNDATION], 'foodCount': len(foundation),
        'nutrientIds': sorted(usda.NUTRIENT_IDS), 'basis': '100 g',
        'loqPolicy': 'A reported amount below a positive LOQ is censored; it is not an exact zero. Energy methods retain distinct nutrient IDs.',
    }
    outputs = {
        RESOURCE / 'ingredient-foodb-references-v2.json': {
            'version': 2, 'sourceRelease': 'FooDB 1.0 JSON 2020-04-07',
            'sourceFoodJsonSha256': food_hash, 'mappings': mappings},
        DATA / 'usdaFoundationIndex.json': {'source': source, 'foods': foundation},
        DATA / 'usdaSrLegacySeedIndex.json': {'source': {
            'url': source['url'], 'release': 'USDA SR Legacy April 2018',
            'archiveSha256': usda.PINS[usda.SR], 'basis': '100 g',
            'nutrientIds': sorted(usda.NUTRIENT_IDS)}, 'foods': legacy},
        DATA / 'usdaReviewedReferenceIndex.json': {'schema': 'chefkix.usda-reviewed-references.v1',
            'foods': extended},
        DATA / 'ingredientSourceRules.json': {
            key: rules[key] for key in ['version','aliases','usda','mixtures','recipes','coverage']},
    }
    packets = {path: encode(value) for path, value in outputs.items()}
    if args.check:
        changed = [str(path.relative_to(ROOT)) for path, payload in packets.items()
                   if not path.exists() or path.read_bytes() != payload]
        if changed:
            raise ValueError('Generated catalogs differ: ' + ', '.join(changed))
    else:
        for path, payload in packets.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + '.tmp')
            temporary.write_bytes(payload)
            temporary.replace(path)
    print(json.dumps({'checked': args.check, 'seedIngredients': len(by_name),
                      'foodbEntries': len(mappings), 'foundationRecords': len(foundation),
                      'legacyRecords': len(legacy), 'reviewedRecords': len(extended)}))


if __name__ == '__main__':
    main()
