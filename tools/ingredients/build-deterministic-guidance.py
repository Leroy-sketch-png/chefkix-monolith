"""Build reviewed calculation inputs. No model, guessed density, yield, or potency.

USDA values are extracted from the pinned original release, not copied from a
search snippet. Rules cover the current 145 directed pairs; coverage means a
reviewed decision path, not 145 experimentally verified culinary conversions.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/deterministic-guidance-audit-20270101'
SR = ROOT / 'output/source-coverage-audit-20261231/FoodData_Central_sr_legacy_food_csv_2018-04.zip'
SR_SHA = 'b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0'

def source(title, url, role):
    return dict(title=title, url=url, role=role)

SOURCES = {
    'nist-kitchen': source('NIST — Metric Kitchen: Cooking Measurement Equivalencies',
        'https://www.nist.gov/pml/owm/metric-si/metric-kitchen/metric-kitchen-cooking-measurement-equivalencies',
        'Approximate household convention: cup=240 ml, tbsp=15 ml, tsp=5 ml. Not ingredient density.'),
    'fdc-docs': source('USDA — Foundation Foods documentation',
        'https://fdc.nal.usda.gov/Foundation_Foods_Documentation/',
        'Composition per 100 g and source-specific portion weights; not culinary equivalence.'),
    'kab-weight': source('King Arthur Baking — Ingredient Weight Chart',
        'https://www.kingarthurbaking.com/learn/ingredient-weight-chart',
        'Measured ingredient/form household portions; not a substitution ratio.'),
    'mccormick-conversions': source('McCormick — FAQ: Ingredient conversions',
        'https://www.mccormick.com/pages/faq', 'Medium garlic clove to garlic powder, seasoning role.'),
    'maple-canada': source('Maple from Canada — Grilling with Maple cookbook',
        'https://www.maplefromcanada.com/app/uploads/2025/06/Grilling-Maple-Cookbook.pdf',
        'Equal-volume maple syrup for liquid sweeteners; not preservation or candy chemistry.'),
    'kab-brown-sugar': source('King Arthur Baking — What can I substitute for brown sugar?',
        'https://www.kingarthurbaking.com/blog/2020/03/04/substitute-for-brown-sugar',
        'Separate light/dark brown sugar recipes, not a universal molasses proportion.'),
    'kab-almond': source('King Arthur Baking — Baking with almond flour',
        'https://www.kingarthurbaking.com/blog/2017/03/20/baking-with-almond-flour',
        'Partial replacement for non-yeast baking; not total wheat-flour equivalence.'),
    'nielsen-vanilla': source('Nielsen-Massey — Pure Vanilla Bean Paste',
        'https://nielsenmassey.com/products/pure-vanilla-bean-paste/',
        'Manufacturer-specific extract/paste equal-volume substitution.'),
    'bob-starches': source("Bob's Red Mill — All About Starches",
        'https://www.bobsredmill.com/articles/all-about-starches',
        'Slurry and heat handling. Does not establish an arbitrary starch ratio.'),
    'bob-potato': source("Bob's Red Mill — Cornstarch vs. Potato Starch",
        'https://www.bobsredmill.com/articles/cornstarch-vs-potato-starch-which-ones-better',
        'Different heat and prolonged cooking behaviour; no numeric ratio adopted.'),
    'fsis-meat': source('USDA FSIS — Safe internal temperatures for meat and poultry',
        'https://ask.fsis.usda.gov/article/What-is-a-safe-internal-temperature-for-cooking-meat-and-poultry',
        'Thermometer endpoint, not replacement time or yield.'),
    'fda-seafood': source('FDA — Selecting and Serving Fresh and Frozen Seafood Safely',
        'https://www.fda.gov/food/buy-store-serve-safe-food/selecting-and-serving-fresh-and-frozen-seafood-safely',
        'Seafood handling and 145 F internal endpoint; not allergen clearance.'),
}

# Exact names map to explicit sets of reference forms. Multiple butter or olive
# oil rows produce a bounded reference interval, never a silent form choice.
COMPOSITION = {
    'butter': {173410: 'Butter, salted', 173430: 'Butter, without salt'},
    'ghee': {171314: 'Butter, Clarified butter (ghee)'},
    'coconut oil': {171412: 'Oil, coconut'},
    'olive oil': {171413: 'Oil, olive, salad or cooking'},
    'avocado oil': {173573: 'Oil, avocado'},
    'salt': {173468: 'Salt, table'},
    'soy sauce': {174277: 'Soy sauce made from soy and wheat (shoyu)'},
    'tamari': {174278: 'Soy sauce made from soy (tamari)'},
    'honey': {169640: 'Honey'},
    'agave nectar': {170277: 'Sweetener, syrup, agave'},
    'maple syrup': {169661: 'Syrups, maple'},
}

def sr_profiles():
    assert hashlib.sha256(SR.read_bytes()).hexdigest() == SR_SHA, 'USDA archive changed'
    ids = {str(n) for names in COMPOSITION.values() for n in names}
    with zipfile.ZipFile(SR) as z:
        def rows(suffix):
            name = next(n for n in z.namelist() if n.endswith('/' + suffix))
            return list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding='utf-8-sig')))
        foods = {r['fdc_id']: r for r in rows('food.csv') if r['fdc_id'] in ids}
        values = {}
        for r in rows('food_nutrient.csv'):
            if r['fdc_id'] in ids and r['nutrient_id'] in {'1004', '1051', '1093', '2000'} and r['amount']:
                values.setdefault(r['fdc_id'], {})[r['nutrient_id']] = {
                    'amount': float(r['amount']), 'foodNutrientId': r['id']}
        portions = {}
        for r in rows('food_portion.csv'):
            if r['fdc_id'] in ids and r['gram_weight'] and r['amount']:
                portions.setdefault(r['fdc_id'], []).append({
                    'portionId': r['id'], 'amount': float(r['amount']),
                    'modifier': r['modifier'], 'grams': float(r['gram_weight'])})
    result = {}
    for name, expected in COMPOSITION.items():
        refs = []
        for id, desc in expected.items():
            record = foods[str(id)]
            assert record['description'] == desc, (id, record['description'], desc)
            key = f'fdc-{id}'
            SOURCES[key] = source(f'USDA SR Legacy — {desc} (FDC {id})',
                f'https://fdc.nal.usda.gov/food-details/{id}/nutrients', 'Reference composition and portion weights, not a product or recipe guarantee.')
            refs.append({'fdcId': id, 'description': desc, 'basis': '100 g', 'sourceRef': key,
                'archiveSha256': SR_SHA, 'nutrients': values[str(id)], 'portions': portions.get(str(id), [])})
        result[name] = refs
    return result

def guide(id, originals, candidates, source_ref, contexts, input_unit, output_unit,
          output_amount=1, method='', method_vi='', **extra):
    return dict(id=id, originals=originals, candidates=candidates, sourceRef=source_ref,
        ratioStatus='verified_reference', methodStatus='verified_reference' if method else 'not_established',
        inputAmount=1, inputUnit=input_unit, outputAmount=output_amount, outputUnit=output_unit,
        contexts=contexts, method=method, methodVi=method_vi, **extra)

def main():
    old = json.loads((ROOT/'chefkix-ai-service/src/data/ingredient-policy-v1.json').read_text(encoding='utf-8'))
    profiles = sr_profiles()
    sources = {**old['sources'], **SOURCES}
    guides = old['guides'][:]
    # Require exact ingredient form qualifiers, not an unrelated word elsewhere
    # in a title/step. Preserve the source's exclusions and binding roles.
    for g in guides:
        if g['id'] == 'egg-banana-baking': g['excludeContexts'] = ['whipping', 'egg_main']
        if g['id'] == 'egg-aquafaba': g['excludeContexts'] = ['egg_main']
        if g['id'] == 'butter-coconut-baking': g['inputBasis'] = 'volume'
    # Bind the chosen candidate to its actual acid. A recipe must not offer
    # an unassessed "lemon juice OR vinegar" after only one was screened.
    bound=[]
    for g in guides:
        if g['id']=='buttermilk-acidified-milk':
            for acid in ['lemon juice','vinegar']:
                variant=json.loads(json.dumps(g))
                variant['id']=g['id']+'-'+acid.replace(' ','-')
                variant['candidates']=['milk + '+acid]
                variant['recipe'][1]['ingredient']=acid
                bound.append(variant)
        else: bound.append(g)
    guides=bound
    guides += [
        guide('garlic-medium-clove-powder', ['garlic'], ['garlic powder'], 'mccormick-conversions',
            ['seasoning'], 'medium clove', 'tsp', .25,
            'Use the powder in the seasoning role; this reference is for one medium clove.',
            'Dùng bột tỏi ở phần gia vị; phép đổi này chỉ cho tép tỏi cỡ vừa.'),
        guide('honey-maple-volume', ['honey'], ['maple syrup'], 'maple-canada',
            ['baking', 'cold_sauce', 'cooked_sauce', 'seasoning'], 'tbsp', 'tbsp',
            method='Use pure maple syrup for the liquid sweetener; expect a different flavour.',
            method_vi='Dùng maple syrup nguyên chất ở phần tạo ngọt dạng lỏng; vị sẽ khác.'),
        guide('egg-applesauce-osu-binder', ['eggs','egg'], ['applesauce'], 'osu-eggs',
            ['baking'], 'egg', 'cup', .25, excludeContexts=['whipping','egg_main'],
            method='Use applesauce in the fruit-binder role in baked goods; this does not establish every egg leavening or whipping function.',
            method_vi='Dùng applesauce ở vai trò phần trái cây kết dính trong bột bánh; hướng dẫn này không thay cho mọi vai trò tạo nở hay đánh bông của trứng.',
            note='OSU Growing March–April 2023, page 4: fruit alternatives in baked goods. Separate from the FARE applesauce-plus-leavener recipe.',
            noteVi='OSU Growing tháng 3–4/2023, trang 4: lựa chọn trái cây cho bánh. Đây là tham chiếu riêng, khác công thức applesauce kèm chất nở của FARE.'),
        guide('brown-dark-sugar-molasses', ['brown sugar'], ['white sugar + molasses (1 cup + 1 tbsp)'],
            'kab-brown-sugar', ['baking'], 'cup', 'batch', requiredOriginalTerms=['dark'], recipe=[
                {'ingredient': 'white sugar', 'amount': 1, 'unit': 'cup'},
                {'ingredient': 'molasses', 'amount': 1, 'unit': 'tbsp'}],
            method='Add the measured sugar and molasses with the recipe ingredients; this is the dark-brown-sugar reference.',
            method_vi='Cho đường trắng và mật mía đã đong vào cùng nguyên liệu của món; đây là công thức cho đường nâu đậm.'),
        guide('vanilla-nielsen-paste', ['vanilla extract'], ['vanilla bean paste'], 'nielsen-vanilla',
            ['baking', 'cold_sauce', 'cooked_sauce'], 'tsp', 'tsp', requiredCandidateTerms=['nielsen-massey'],
            method='Use the confirmed manufacturer paste in place of its vanilla extract; paste adds visible seeds.',
            method_vi='Dùng vanilla paste đúng dòng đã đối chiếu thay vanilla extract; paste có thêm hạt vani.'),
    ]
    # NDSU table contains 1/3 tsp soda + 1/2 tsp cream of tartar, which does not
    # match the graph's explicitly named 1:2 mixture. Do not fabricate a recipe.
    # Measured portions belong only to their exact forms. No automatic portion
    # for a generic whole fruit, garlic clove, cooked grain or branded blend.
    portions = [
        dict(names=['butter'], amount=.5, unit='cup', grams=113, sourceRef='kab-weight'),
        dict(names=['coconut oil'], amount=.5, unit='cup', grams=113, sourceRef='kab-weight'),
        dict(names=['honey'], amount=1, unit='tbsp', grams=21, sourceRef='kab-weight'),
        dict(names=['maple syrup'], amount=.5, unit='cup', grams=156, sourceRef='kab-weight'),
        dict(names=['agave nectar'], amount=.25, unit='cup', grams=84, sourceRef='kab-weight'),
        dict(names=['brown sugar'], amount=1, unit='cup', grams=213, sourceRef='kab-weight', requiredTerms=['packed']),
        dict(names=['flour'], amount=1, unit='cup', grams=120, sourceRef='kab-weight', requiredTerms=['all-purpose']),
    ]
    fresh_portions = {
        'onion','shallot','cilantro','thai basil','tomato','bell pepper','mushrooms','spinach',
        'sweet potato','napa cabbage','daikon','green onion','banana blossom','korean radish',
        'chicken breast','chicken thigh','ground beef','pork belly','salmon','shrimp',
        'tofu','goat meat','tempeh','paneer','jasmine rice','basmati rice','spaghetti',
        'rice noodles','ramen noodles','quinoa','chicken','rice','pasta','carrot','potato',
        'apple','banana','beef','cabbage','crab','eggplant','kiwi','lettuce','mango','oyster','pea','pork',
    }
    strict_products = {
        'flour','tipo 00 flour','gyoza wrappers','sugar','baking powder','cocoa powder','tomato paste',
        'coconut milk','greek yogurt','cream cheese','mozzarella','heavy cream','parmesan',
        'pecorino romano','panko','breadcrumbs','rock sugar','milk','buttermilk','eggs',
        'tahini','miso paste','doenjang','oyster sauce','fish sauce','hoisin sauce',
        'gochujang','shrimp paste','coconut aminos','annatto oil',
    }
    fat_pairs = {('butter','ghee'),('butter','coconut oil'),('ghee','coconut oil'),
                 ('ghee','butter'),('olive oil','avocado oil')}
    sodium_pairs = {('salt','soy sauce'),('soy sauce','tamari')}
    sugar_pairs = {('honey','agave nectar'),('honey','maple syrup')}
    pairs = []
    for p in old['pairs']:
        a,b = p['original'].lower(),p['candidate'].lower()
        if (a,b) in fat_pairs: mode='fat_balance'
        elif (a,b) in sodium_pairs: mode='sodium_balance'
        elif (a,b) in sugar_pairs: mode='sugar_solids_balance'
        elif a in fresh_portions and '+' not in b and b not in {'impossible meat','shredded cabbage'}: mode='edible_portion'
        elif a in strict_products or '+' in b or 'blend' in b: mode='requires_recipe_or_product'
        else: mode='requires_potency_or_form'
        family = ('protein' if a in {'chicken breast','chicken thigh','ground beef','pork belly','salmon','shrimp','goat meat','chicken','beef','crab','oyster','pork','beef bones'}
            else 'grain' if a in {'jasmine rice','basmati rice','spaghetti','rice noodles','ramen noodles','quinoa','rice','pasta'}
            else 'fat' if mode=='fat_balance'
            else 'starch' if a=='cornstarch'
            else 'sweetener' if a in {'honey','sugar','brown sugar','rock sugar'}
            else 'flour' if a in {'flour','tipo 00 flour','baking powder'}
            else 'condiment' if a in {'soy sauce','fish sauce','oyster sauce','rice vinegar','miso paste','gochujang','doenjang','tahini','hoisin sauce','sriracha','shrimp paste','coconut aminos','salt','lemon','lime'}
            else 'produce' if a in fresh_portions else 'ingredient')
        pairs.append(dict(original=a,candidate=b,mode=mode,family=family,
            legacyRatio=p.get('legacyRatio'), legacyRatioUsed=False,
            reviewStatus='reviewed_bounded_path',
            guideIds=[g['id'] for g in guides if a in g['originals'] and b in g['candidates']]))
    assert len(pairs)==145 and len({(p['original'],p['candidate']) for p in pairs})==145
    value = dict(version='chefkix-deterministic-guidance-20270101-v2', sources=sources,
        scope='Source conversion first. Composition or portion estimates are explicitly separate; no LLM, invented density, cooking yield or universal ratio.',
        guides=guides, portions=portions, compositionProfiles=profiles, pairs=pairs,
        unitConvention={'cupMl':240,'tablespoonMl':15,'teaspoonMl':5,'sourceRef':'nist-kitchen','precision':'approximate household convention'},
        forbiddenContexts=['preservation','fermentation','infant_formula','clinical_dose'])
    encoded=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    for repo in ['chefkix-ai-service','.local-demo-20261231/chefkix-ai-service']:
        (ROOT/repo/'src/data/substitution-guidance-v2.json').write_bytes(encoded)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'guidance-build.json').write_text(json.dumps(dict(version=value['version'],sha256=hashlib.sha256(encoded).hexdigest(),
        pairCount=len(pairs),guideCount=len(guides),compositionNames=len(profiles),sourceCount=len(sources)),indent=2)+'\n',encoding='utf-8')
    print(f'Built {len(pairs)} reviewed paths, {len(guides)} conditional guides and {len(profiles)} source composition profiles.')

if __name__ == '__main__': main()
