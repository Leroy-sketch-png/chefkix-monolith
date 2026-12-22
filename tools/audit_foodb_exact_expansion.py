"""Emit an aggregate receipt and record-level decisions from source catalogs."""
import csv
import json
from pathlib import Path
from build_foodb_exact_expansion import ROOT, RESOURCE, normalize, build

ARCHIVE = ROOT / 'evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip'

def audit():
    import zipfile
    with zipfile.ZipFile(ARCHIVE) as archive:
        foods = [json.loads(line) for line in archive.read('foodb_2020_04_07_json/Food.json').splitlines() if line.strip()]
    source = {normalize(row['name']): row for row in foods}
    expansion = build(ARCHIVE)
    added = {row['name'] for row in expansion['entries']}
    seed = json.loads((RESOURCE / 'chefkix-ingredient-identities-v1.json').read_text('utf-8'))
    previous = {normalize(row['canonicalName']) for row in seed['identities'] if row['foodb']}
    native = {normalize(json.loads(line)['display_name']) for line in (RESOURCE / 'native-ingredient-catalog-v4.jsonl').read_text('utf-8').splitlines()}
    names = (ROOT / 'culinary/src/test/resources/maintained-recipe-ingredient-names-v1.txt').read_text('utf-8').splitlines()
    recipes = {normalize(line) for line in names if line and not line.startswith('#')}
    local = {normalize(row['displayName']) for row in json.loads((RESOURCE / 'local-culinary-vocabulary-v1.json').read_text('utf-8'))}
    all_names = native | recipes | local | {normalize(row['canonicalName']) for row in seed['identities']}
    candidates = all_names & source.keys()
    excluded = candidates - added - previous
    receipt = {'foodb_records': len(foods), 'distinct_examined_names': len(all_names),
               'exact_name_candidates': len(candidates), 'previous_mappings': len(previous),
               'added_source_references': len(added), 'total_source_references': len(previous | added),
               'excluded_seed_alias_or_form_collisions': sorted(excluded),
               'recipe_unique_names': len(recipes), 'recipe_mapped_before': len(recipes & previous),
               'recipe_mapped_after': len(recipes & (previous | added)),
               'recipe_added': sorted(recipes & added),
               'meaning': 'Exact source-record references. No synonym equivalence, recommendation, compound-overlap or safety claim.'}
    directory = ROOT / 'evidence/member-foodb-exact-expansion-20261223'
    directory.mkdir(exist_ok=True)
    (directory / 'coverage.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (directory / 'record-decisions.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['name', 'food_id', 'public_id', 'source_name', 'decision', 'in_maintained_recipes'])
        for name in sorted(candidates):
            row = source[name]
            decision = 'existing_seed_mapping' if name in previous else 'added_exact_source_reference' if name in added else 'withheld_seed_alias_or_form_collision'
            writer.writerow([name, row['id'], row['public_id'], row['name'], decision, name in recipes])
    with (directory / 'recipe-unresolved.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['name', 'decision', 'next_evidence_needed'])
        for name in sorted(recipes - previous - added):
            writer.writerow([name, 'unresolved', 'Verify exact ingredient form and source record; no inferred synonym or preparation mapping'])
    print(json.dumps(receipt, indent=2))

if __name__ == '__main__':
    audit()
