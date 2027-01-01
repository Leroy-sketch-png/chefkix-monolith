import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from build_foodb_exact_expansion import build, normalize, ROOT, RESOURCE

ARCHIVE = ROOT / 'evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip'

class ExpansionSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = build(ARCHIVE)
        with zipfile.ZipFile(ARCHIVE) as archive:
            cls.foods = [json.loads(line) for line in archive.read('foodb_2020_04_07_json/Food.json').splitlines() if line.strip()]

    def test_every_record_against_independent_source_id_index(self):
        source = {str(row['id']): row for row in self.foods}
        self.assertEqual(len(source), 992)
        self.assertEqual(len(self.result['entries']), 335)
        ids, names, public_ids = set(), set(), set()
        for entry in self.result['entries']:
            with self.subTest(name=entry['name']):
                record = source[entry['foodId']]
                self.assertEqual(entry['officialName'], record['name'])
                self.assertEqual(entry['publicId'], record['public_id'])
                self.assertEqual(entry['name'], normalize(record['name']))
                self.assertNotIn(entry['foodId'], ids)
                self.assertNotIn(entry['name'], names)
                self.assertNotIn(entry['publicId'], public_ids)
                ids.add(entry['foodId']); names.add(entry['name']); public_ids.add(entry['publicId'])
                for origin in entry['origins']:
                    self.assertEqual(normalize(origin['label']), entry['name'])

    def test_source_id_is_not_public_id_suffix(self):
        entry = next(row for row in self.result['entries'] if row['name'] == 'jicama')
        self.assertEqual((entry['foodId'], entry['publicId']), ('520', 'FOOD00509'))

    def test_existing_unresolved_names_aliases_and_forms_are_not_promoted(self):
        entries = {row['name'] for row in self.result['entries']}
        seed = json.loads((RESOURCE / 'chefkix-ingredient-identities-v1.json').read_text('utf-8'))
        for row in seed['identities']:
            self.assertNotIn(normalize(row['canonicalName']), entries)
            for alias in row['graphAliases']:
                self.assertNotIn(normalize(alias), entries)
        for row in seed['forms']:
            self.assertNotIn(normalize(row['name']), entries)
        self.assertNotIn('applesauce', entries)

    def test_generated_bytes_are_reproducible(self):
        payload = (json.dumps(self.result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        self.assertEqual(payload, (RESOURCE / 'foodb-exact-name-expansion-v1.json').read_bytes())
        self.assertEqual(hashlib.sha256(payload).hexdigest(), '262d686738432591624de1465afacbd053715e39ed8cbe6fd84ee49ce4f48135')

    def test_wrong_source_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'changed.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('foodb_2020_04_07_json/Food.json', '{}\n')
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                build(path)

if __name__ == '__main__':
    unittest.main()
