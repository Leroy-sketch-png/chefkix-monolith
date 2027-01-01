"""Source-specific labels, food composition and quantified recipe inputs.

Calculated input totals are never labelled as measured prepared-food profiles.
"""
import argparse
import copy
import decimal
import fractions
import hashlib
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/source-completion-20261231'
FE = ROOT / 'chefkix-fe'
DATA = FE / 'src/features/graph-explorer/data'
RULE_PATH = pathlib.Path(__file__).with_name('completion-profile-rules.json')
EU_SALT_SOURCE = 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011R1169'
HOUSEHOLD_SOURCE = 'https://www.nist.gov/pml/owm/metric-si/metric-kitchen/metric-kitchen-cooking-measurement-equivalencies'
NUTRIENTS = {
    1003: ('protein_total', 'Chất đạm'), 1004: ('fat_total', 'Tổng chất béo'),
    1005: ('carbohydrate_total', 'Carbohydrate tổng'), 1008: ('energy_usda_1008', 'Năng lượng USDA 1008'),
    1089: ('iron', 'Sắt'), 1093: ('sodium', 'Natri'),
}
LABELS = {'energy_kcal':'Năng lượng theo nhãn', 'energy_calculated':'Năng lượng tính theo Thai FCD',
          'fat_total':'Tổng chất béo', 'protein_total':'Chất đạm',
          'carbohydrate_available':'Carbohydrate khả dụng', 'salt':'Muối theo nhãn', 'sodium':'Natri', 'iron':'Sắt'}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def clean(value):
    value = re.sub(r'<(?:script|style)\b.*?</(?:script|style)>', '', value, flags=re.S | re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', value))).strip()


def table_rows(value):
    return [[clean(cell) for cell in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S | re.I)]
            for row in re.findall(r'<tr[^>]*>(.*?)</tr>', value, re.S | re.I)]


def decimal_value(value):
    if isinstance(value, bool):
        raise ValueError('Boolean source amount')
    result = decimal.Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError('Invalid source amount')
    return result


def component_mass(rule, food):
    if 'publishedGrams' in rule:
        return decimal_value(rule['publishedGrams']), {'kind': 'published_recipe_mass', 'grams': rule['publishedGrams']}
    matches = [r for r in food['foodPortions'] if r['id'] == rule['portionId']]
    if len(matches) != 1:
        raise ValueError('Missing or duplicate source portion')
    portion = matches[0]
    weight = decimal_value(portion['gramWeight'])
    amount = decimal_value(portion['amount'])
    if amount <= 0:
        raise ValueError('Invalid source portion amount')
    factor = decimal.Decimal(1)
    convention = None
    if 'milliliters' in rule:
        if portion['modifier'] != 'liter':
            raise ValueError('Water conversion requires its own litre portion, not assumed density')
        factor = decimal_value(rule['milliliters']) / decimal.Decimal(1000)
        convention = 'Source gram weight for one litre; litre = 1000 ml'
    elif 'cupFraction' in rule:
        if portion['modifier'] != 'cup':
            raise ValueError('Cup conversion requires a source cup portion')
        fraction = fractions.Fraction(rule['cupFraction'])
        factor = decimal.Decimal(fraction.numerator) / decimal.Decimal(fraction.denominator)
        convention = 'US household cup = 16 tbsp; source-specific gram weight'
    else:
        factor = decimal_value(rule.get('count', 1))
    if factor <= 0:
        raise ValueError('Source portion multiplier must be positive')
    result = weight * factor / amount
    if 'declaredGrams' in rule and result != decimal_value(rule['declaredGrams']):
        raise ValueError('Published recipe mass and selected USDA portion disagree')
    return result, {'kind': 'usda_food_portion', 'fdcId': food['fdcId'], 'portionId': portion['id'],
                    'sourceAmount': portion['amount'], 'sourceModifier': portion['modifier'],
                    'sourceGramWeight': portion['gramWeight'], 'factor': str(factor),
                    'convention': convention, 'conventionSource': HOUSEHOLD_SOURCE if 'cupFraction' in rule else None,
                    'archiveSha256': food['source']['archiveSha256']}


def input_totals(components, foods):
    result = []
    for id, (key, label) in NUTRIENTS.items():
        contributions = []
        missing = False
        total = decimal.Decimal(0)
        unit = None
        for component in components:
            food = foods[component['fdcId']]
            rows = [row for row in food['foodNutrients'] if row['nutrient']['id'] == id]
            row = rows[0] if len(rows) == 1 else None
            value = None if row is None else row.get('amount')
            current_unit = row['nutrient']['unitName'] if row else None
            loq = row.get('limitOfQuantification') if row else None
            if value is None or value < 0 or (loq is not None and loq > 0 and value < loq):
                missing = True
                contribution = None
            else:
                if unit is not None and current_unit.strip().lower() != unit.strip().lower():
                    raise ValueError('Incompatible source units within recipe')
                unit = current_unit
                contribution = decimal_value(value) * decimal_value(component['grams']) / decimal.Decimal(100)
                total += contribution
            contributions.append({'fdcId': food['fdcId'], 'foodNutrientId': row['id'] if row else None,
                                  'nutrientId': id, 'amountPer100g': value, 'grams': component['grams'],
                                  'contribution': float(contribution) if contribution is not None else None,
                                  'archiveSha256': food['source']['archiveSha256']})
        result.append({'key': key, 'label': label, 'amount': None if missing else float(total),
                       'unit': unit or ('kcal' if id == 1008 else 'mg' if id in {1089,1093} else 'g'),
                       'derivation': 'sum_of_listed_ingredient_inputs', 'contributions': contributions})
    return result


def build():
    rules_bytes = RULE_PATH.read_bytes()
    rules = json.loads(rules_bytes)
    manifest_bytes = (OUT / 'primary-source-manifest.json').read_bytes()
    snapshots = json.loads(manifest_bytes)
    sources = {}
    text = {}
    for row in snapshots:
        path = OUT / row['file']
        if path.resolve().parent != OUT.resolve() or digest(path.read_bytes()) != row['sha256']:
            raise ValueError('Primary source snapshot changed')
        sources[row['key']] = row
        text[row['key']] = path.read_text(encoding='utf-8-sig')
    # Verify the specific source facts used for recipe masses and variants.
    egg = clean(text['jessica-egg-substitutes']).lower()
    for token in ['7g', '13g', '45ml']:
        if token not in egg.replace(' ', ''):
            raise ValueError('Recipe source no longer supports selected mass ' + token)
    soy = clean(text['soy-lime-published-variant']).lower()
    if not re.search(r'mix soy sauce and lime juice in a 1:1 ratio', soy):
        raise ValueError('Soy-lime source ratio not found')
    milk = clean(text['king-arthur-buttermilk']).lower()
    if not re.search(r'1 tablespoon vinegar or lemon juice mixed into 1 cup of milk', milk):
        raise ValueError('Milk source quantities not found')
    cashew = clean(text['bbc-cashew-preparation']).lower()
    for token in ['100g raw cashews', '200ml cold water', '300ml', 'draining']:
        if token not in cashew:
            raise ValueError('Homemade cashew source step missing ' + token)
    details_manifest = json.loads((DATA / 'usdaSourceDetailsManifest.json').read_text(encoding='utf-8'))
    details_bytes = (FE / 'public/data/usda-source-details-v1.json').read_bytes()
    if digest(details_bytes) != details_manifest['sha256']:
        raise ValueError('Source detail catalog changed')
    foods = {r['fdcId']: r for r in json.loads(details_bytes)['foods']}
    profiles = []
    for authored in rules['externalProfiles']:
        profile = copy.deepcopy(authored)
        source_key = profile['sourceKey']
        rows = table_rows(text[source_key])
        if source_key == 'thaifcd-252':
            raw = clean(text[source_key])
            if 'N37' not in raw or profile['sourceThaiName'] not in raw or profile['sourceEnglishName'] not in raw:
                raise ValueError('Thai food identity mismatch')
            # Compare with the independently named Italian record rather than merging it.
            if 'N157' not in clean(text['thaifcd-2066']) or 'Italian basil' not in clean(text['thaifcd-2066']):
                raise ValueError('Thai/Italian food contrast not verified')
        elif profile['basis'] == '100 g' and 'Analysis per 100 g' not in clean(text[source_key]):
            raise ValueError('Product mass denominator not verified')
        elif profile['basis'] == '100 ml' and not re.search(r'per 100\s*ml', clean(text[source_key]), re.I):
            raise ValueError('Product volume denominator not verified')
        values = []
        for key, amount in profile.pop('sourceValues').items():
            label = profile['sourceLabels'][key]
            unit = 'kcal' if key.startswith('energy') else 'mg' if key in {'sodium','iron'} else 'g'
            matches = [row for row in rows if row and row[0] == label]
            found = False
            for row in matches:
                if source_key.startswith('thaifcd'):
                    found |= len(row) >= 3 and row[1] == unit and decimal_value(row[2].replace(',', '')) == decimal_value(amount)
                else:
                    native = ' '.join(row[1:])
                    found |= bool(re.search(r'(?<![\d.])' + re.escape(str(amount)) + r'(?:0*)\s*' + unit, native))
            if not found:
                raise ValueError('Source nutrient not verified ' + source_key + ' ' + key)
            values.append({'key': key, 'label': LABELS[key], 'amount': amount, 'unit': unit,
                           'sourceLabel': label, 'derivation': 'reported_source_value'})
        known = {r['key'] for r in values}
        # Preserve declared salt and label a sodium conversion as derived, never measured.
        if 'salt' in known and 'sodium' not in known:
            definition = json.loads(text['eu-salt-definition'])
            if definition['saltToSodiumMassFactor'] != 2.5:
                raise ValueError('Unverified label salt conversion')
            salt = next(r for r in values if r['key'] == 'salt')
            values.append({'key': 'sodium', 'label': 'Natri quy đổi từ muối trên nhãn',
                           'amount': float(decimal_value(salt['amount']) * decimal.Decimal(1000) / decimal.Decimal('2.5')),
                           'unit': 'mg', 'sourceLabel': 'Derived from declared salt',
                           'derivation': 'declared_salt_g / 2.5 * 1000; not a separate sodium measurement',
                           'definitionSource': sources['eu-salt-definition']})
            known.add('sodium')
        for key in ['iron','sodium']:
            if key not in known:
                values.append({'key': key, 'label': LABELS[key], 'amount': None, 'unit': 'mg',
                               'sourceLabel': None, 'derivation': 'not_reported_by_source'})
        profile.update({'status': 'needs_product' if profile['kind'] == 'manufacturer_label' else 'needs_form',
                        'source': sources[source_key], 'nutrients': values, 'stage': 'source_reported_profile',
                        'requiresConfirmation': True, 'fdcId': None})
        native_rows = []
        seen_native = set()
        for row in rows:
            native = None
            if source_key.startswith('thaifcd') and len(row) >= 3 and row[1] in {'g/mL','%','kcal','kJ','g','mg','mcg'}:
                native = {'label': row[0], 'value': row[2], 'unit': row[1]}
            elif not source_key.startswith('thaifcd') and len(row) == 2 and re.match(r'Energy$|Fat$|of which |Carbohydrate|Protein$|Salt$|Fibre$', row[0]):
                native = {'label': row[0], 'value': row[1], 'unit': ''}
            if native is not None:
                token = (native['label'], native['value'], native['unit'])
                if token not in seen_native:
                    native_rows.append(native)
                    seen_native.add(token)
        profile['sourceNutrients'] = native_rows
        profiles.append(profile)
    for recipe in rules['recipes']:
        components = []
        for rule in recipe['components']:
            food = foods[rule['fdcId']]
            grams, evidence = component_mass(rule, food)
            components.append({'name': rule['name'], 'fdcId': food['fdcId'], 'sourceDescription': food['description'],
                               'source': food['source'], 'grams': float(grams), 'massEvidence': evidence})
        profiles.append({**recipe, 'kind': 'quantified_recipe_inputs', 'status': 'needs_recipe_confirmation',
                         'source': sources[recipe['sourceKey']], 'components': components,
                         'basis': '1 batch of listed ingredient inputs', 'stage': 'ingredient_input_total',
                         'inputMassGrams': sum(r['grams'] for r in components), 'finalMassGrams': None,
                         'nutrients': input_totals(components, foods), 'requiresConfirmation': True, 'fdcId': None})
    for process in rules['processes']:
        source = json.loads(text[process['sourceKey']])
        if source['input']['amount'] != 0.5 or source['publishedOutput']['amount'] != process['outputCups']:
            raise ValueError('Source process yield mismatch')
        food = foods[process['fdcId']]
        mass, evidence = component_mass({'portionId': process['portionId'], 'cupFraction': process['inputCupFraction']}, food)
        profiles.append({**process, 'kind': 'source_bound_process', 'status': 'requires_measured_yield',
                         'inputFdcId': process['fdcId'], 'fdcId': None,
                         'source': sources[process['sourceKey']], 'basis': 'published process; prepared-food nutrients unverified',
                         'stage': 'process_reference', 'inputMassGrams': float(mass),
                         'inputSourceDescription': food['description'], 'massEvidence': evidence,
                         'nutrients': [], 'requiresConfirmation': True})
    if {r['ingredient'] for r in profiles} != set(rules['scope']) or len({r['id'] for r in profiles}) != len(profiles):
        raise ValueError('Incomplete or duplicated completion scope')
    document = {'schema': 'chefkix.ingredient-completion-profiles.v1', 'rulesSha256': digest(rules_bytes),
                'profilesSha256': digest(encode(profiles)),
                'primaryManifestSha256': digest(manifest_bytes), 'usdaDetailsSha256': details_manifest['sha256'],
                'profiles': profiles}
    return document


if __name__ == '__main__':
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    document = build()
    payload = encode(document)
    destinations = [DATA / 'ingredientCompletionProfiles.json', OUT / 'completion-profiles.json']
    for path in destinations:
        if args.check:
            if path.read_bytes() != payload:
                raise ValueError('Completion output differs ' + str(path))
        else:
            path.write_bytes(payload)
    print(json.dumps({'checked': args.check, 'ingredients': len({r['ingredient'] for r in document['profiles']}),
                      'profiles': len(document['profiles']), 'sourceReportedIngredients': 3,
                      'quantifiedInputIngredients': len({p['ingredient'] for p in document['profiles'] if p['stage'] == 'ingredient_input_total'}),
                      'processRequiresMeasuredYield': 1}))
