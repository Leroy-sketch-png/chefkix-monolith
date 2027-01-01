import copy
import importlib.util
import json
import pathlib
import unittest

spec = importlib.util.spec_from_file_location('completion', pathlib.Path(__file__).with_name('build-completion-profiles.py'))
completion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(completion)


class CompletionProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = completion.build()
        cls.profiles = cls.catalog['profiles']
        cls.foods = {f['fdcId']: f for f in json.loads((completion.FE / 'public/data/usda-source-details-v1.json').read_bytes())['foods']}

    def profile(self, suffix):
        return next(p for p in self.profiles if p['id'].endswith(suffix))

    def test_all_nine_have_specific_source_bindings_without_fabricated_fdc_ids(self):
        self.assertEqual(len({p['ingredient'] for p in self.profiles}), 9)
        self.assertEqual(len(self.profiles), 13)
        self.assertTrue(all(p['fdcId'] is None for p in self.profiles))
        self.assertEqual(sum(p['stage'] == 'source_reported_profile' for p in self.profiles), 3)

    def test_source_portions_resolve_ground_flax_and_water_without_generic_density(self):
        flax = self.profile('7g-45ml')
        self.assertEqual([c['grams'] for c in flax['components']], [7,45])
        self.assertEqual(flax['components'][0]['massEvidence']['portionId'], 84818)
        self.assertEqual(flax['components'][1]['massEvidence']['sourceModifier'], 'liter')
        with self.assertRaises(ValueError):
            completion.component_mass({'portionId': 84816, 'count': 1, 'declaredGrams': 7}, self.foods[169414])

    def test_source_recipe_chia_mass_is_not_inherited_from_flax(self):
        chia = self.profile('13g-45ml')
        self.assertEqual([c['grams'] for c in chia['components']], [13,45])
        self.assertEqual(chia['components'][0]['massEvidence']['kind'], 'published_recipe_mass')

    def test_seed_milk_ratios_preserve_additive_volume_and_source_specific_weights(self):
        lemon = self.profile('milk-lemon:whole-with-vitamin-d')
        vinegar = self.profile('milk-vinegar:whole-with-vitamin-d')
        self.assertEqual([c['grams'] for c in lemon['components']], [244,15.25])
        self.assertAlmostEqual(vinegar['inputMassGrams'], 258.9)
        self.assertTrue(lemon['matchesSeedQuantities'])
        self.assertIsNone(lemon['finalMassGrams'])

    def test_recipe_missing_and_censored_values_propagate_as_unknown(self):
        profile = self.profile('7g-45ml')
        foods = copy.deepcopy(self.foods)
        protein = next(r for r in foods[169414]['foodNutrients'] if r['nutrient']['id'] == 1003)
        for amount, loq in [(None,None), (0,0.1), (-1,None)]:
            protein['amount'], protein['limitOfQuantification'] = amount, loq
            rows = completion.input_totals(profile['components'], foods)
            self.assertIsNone(next(r for r in rows if r['key'] == 'protein_total')['amount'])

    def test_native_profiles_preserve_volume_available_carbohydrate_and_missing_iron(self):
        oat = self.profile('creamy-oat-250ml-gb')
        cashew = self.profile('cashew-cuisine-bio-200ml')
        self.assertEqual(oat['basis'], '100 ml')
        self.assertEqual(cashew['basis'], '100 g')
        self.assertIsNone(next(r for r in oat['nutrients'] if r['key'] == 'iron')['amount'])
        self.assertEqual(next(r for r in oat['nutrients'] if r['key'] == 'sodium')['amount'], 48)
        self.assertIn('not a separate sodium measurement', next(r for r in oat['nutrients'] if r['key'] == 'sodium')['derivation'])
        thai = self.profile('N37')
        self.assertEqual(thai['sourceThaiName'], 'โหระพา, ใบ')
        self.assertIn('carbohydrate_available', [n['key'] for n in thai['nutrients']])
        self.assertNotIn('carbohydrate_total', [n['key'] for n in thai['nutrients']])

    def test_supplemental_sources_keep_all_native_rows_and_unknown_density(self):
        oat = self.profile('creamy-oat-250ml-gb')
        cashew = self.profile('cashew-cuisine-bio-200ml')
        thai = self.profile('N37')
        self.assertEqual([len(p['sourceNutrients']) for p in [cashew,oat,thai]], [8,8,35])
        self.assertEqual(next(r for r in thai['sourceNutrients'] if r['label'] == 'Density')['value'], '-')
        self.assertEqual(next(r for r in thai['sourceNutrients'] if r['label'] == 'Carbohydrate, total')['value'], '-')
        self.assertEqual(next(r for r in oat['sourceNutrients'] if r['label'] == 'Fibre')['value'], '0.8g')

    def test_volume_reduction_does_not_become_mass_yield_or_final_nutrients(self):
        sauce = self.profile('half-volume')
        self.assertEqual(sauce['inputMassGrams'], 122.5)
        self.assertEqual(sauce['outputCups'], 0.25)
        self.assertIsNone(sauce['outputGrams'])
        self.assertEqual(sauce['nutrients'], [])
        self.assertEqual(sauce['inputFdcId'], 170054)

    def test_homemade_cashew_reference_preserves_soaking_and_does_not_claim_final_nutrients(self):
        cream = self.profile('100g-200ml')
        self.assertTrue(cream['matchesSeedPreparation'])
        self.assertTrue(cream['soakingWaterDiscarded'])
        self.assertEqual(cream['publishedYieldMilliliters'], 300)
        self.assertIsNone(cream['finalMassGrams'])
        self.assertEqual(cream['stage'], 'ingredient_input_total')
        self.assertTrue(cream['requiresProcessingRetention'])

    def test_published_soy_lime_variant_is_not_claimed_as_seed_ratio(self):
        sauce = self.profile('shoyu-1-1')
        self.assertFalse(sauce['matchesSeedQuantities'])
        self.assertEqual([c['grams'] for c in sauce['components']], [16,15.125])
        self.assertEqual(sauce['stage'], 'ingredient_input_total')

    def test_foodb_form_expansion_excludes_wrong_parents_and_nonfood_source_groups(self):
        rules = json.loads((pathlib.Path(__file__).with_name('source-rules.json')).read_bytes())
        forms = rules['foodbForms']
        self.assertEqual(len({r['ingredient'] for r in forms}), 52)
        self.assertFalse(any(r['ingredient'] == 'honey' and r['foodId'] == 64 for r in forms))
        self.assertFalse(any(r['ingredient'] == 'leeks' and r['foodId'] == 401 for r in forms))
        self.assertFalse(any('HMDB' in r['originalName'] or 'Arabidopsis' in r['originalName'] for r in forms))
        self.assertTrue(any(r['ingredient'] == 'chicken' and 'flesh only, raw' in r['originalName'] for r in forms))


if __name__ == '__main__':
    unittest.main()
