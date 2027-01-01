"""Edge cases that can silently turn missing/rounded source data into false precision."""
import importlib.util
import math
import pathlib
import unittest

import usda_source_catalog as usda

spec = importlib.util.spec_from_file_location('foodb_forms', pathlib.Path(__file__).with_name('build-foodb-form-catalog.py'))
forms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forms)


class SourceValueTest(unittest.TestCase):
    def test_gtin_validation_retains_but_does_not_accept_truncated_source_barcodes(self):
        self.assertTrue(usda.gtin_valid('074305000102'))
        for value in ['07789050321', '074305000103', None, '', '０７４３０５０００１０２']:
            with self.subTest(value=value):
                self.assertFalse(usda.gtin_valid(value))

    def test_zero_negative_missing_and_censored_chemistry_are_not_positive(self):
        for amount, state in [(0, 'zeroAmountRows'), (-1, 'negativeAmountRows'),
                              (None, 'missingAmountRows'), ('NaN', 'missingAmountRows'),
                              ('Infinity', 'missingAmountRows'), (0.01, 'positiveRows')]:
            with self.subTest(amount=amount):
                self.assertEqual(forms.classify_amount({'standard_content': amount}), state)
        for text in ['<0.1', 'not detected', 'trace', 'traces', 'ND', 'N.D.', 'below LOQ']:
            with self.subTest(text=text):
                self.assertEqual(forms.classify_amount({'standard_content': 1, 'orig_content': text}), 'censoredRows')

    def test_nutrient_numbers_reject_nonfinite_and_boolean_values(self):
        for value in [True, False, 'NaN', 'Infinity', math.inf]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    usda.number(value)
        self.assertIsNone(usda.number(None))
        self.assertEqual(usda.number(0), 0)
        self.assertEqual(usda.number(-1), -1)  # retained as source data; comparison rejects it

    def test_units_and_source_row_ids_must_be_valid(self):
        row = {'id': 123, 'nutrient': {'id': 1003, 'name': 'Protein', 'unitName': 'G'}, 'amount': 2}
        self.assertEqual(usda.nutrient(row)['amount'], 2)
        with self.assertRaises(ValueError):
            usda.nutrient({**row, 'nutrient': {**row['nutrient'], 'unitName': 'mg'}})
        with self.assertRaises(ValueError):
            usda.nutrient({**row, 'id': None})

    def test_product_basis_uses_submitted_unit_and_never_assumes_density(self):
        base = {'fdcId': 1, 'description': 'Example', 'foodNutrients': []}
        for unit, basis in [('g','100 g'),('GRM','100 g'),('ml','100 ml'),('MLT','100 ml'),('cup','unknown')]:
            with self.subTest(unit=unit):
                row = usda.json_food({**base, 'servingSizeUnit': unit, 'servingSize': 5}, 'Branded', 'Example source', 'a' * 64)
                self.assertEqual(row['basis'], basis)

    def test_wrong_product_normalization_is_rejected_without_rewriting_values(self):
        raw = {'fdcId': 1, 'description': 'Example', 'servingSizeUnit': 'ml', 'servingSize': 5,
               'labelNutrients': {'protein': {'value': 1}},
               'foodNutrients': [{'id': 12, 'nutrient': {'id': 1003, 'name': 'Protein', 'unitName': 'g'}, 'amount': 20}]}
        self.assertEqual(usda.json_food(raw, 'Branded', 'Example', 'a' * 64)['basis'], '100 ml')
        raw['labelNutrients']['protein']['value'] = 20
        with self.assertRaises(ValueError):
            usda.json_food(raw, 'Branded', 'Example', 'a' * 64)

    def test_duplicate_nutrient_ids_stop_extraction(self):
        nutrient = {'id': 123, 'nutrient': {'id': 2047, 'name': 'Energy', 'unitName': 'kcal'}, 'amount': 2}
        with self.assertRaises(ValueError):
            usda.json_food({'fdcId': 1, 'description': 'Example', 'foodNutrients': [nutrient, nutrient]},
                           'Foundation', 'Example source', 'a' * 64)


if __name__ == '__main__':
    unittest.main()
