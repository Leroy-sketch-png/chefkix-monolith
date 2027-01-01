"""Correct an exact reviewed recipe name, never a general 'egg-free' string rule."""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
BACKUP = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101/flax-identity-before'
for repo in ['chefkix-ai-service', '.local-demo-20261231/chefkix-ai-service']:
    target = ROOT / repo / 'src/allergen_safety.py'
    text = target.read_text(encoding='utf-8')
    marker = '    groups = _INGREDIENT_TO_GROUPS.get(normalized, set()).copy()\n'
    inserted = '''    # Exact reviewed flaxseed + water recipes, not animal eggs. Do not
    # remove an egg token from arbitrary mixtures or commercial product names.
    # https://www.bobsredmill.com/recipes/how-to-make/flaxseed-meal-egg-replacer
    if normalized in {"flax eggs", "flax egg (1 tbsp ground flax + 3 tbsp water)"}:
        return set()
'''
    if inserted not in text:
        assert text.count(marker) == 1
        backup = BACKUP / target.relative_to(ROOT)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(target, backup)
        target.write_text(text.replace(marker, inserted + marker), encoding='utf-8')
print('Corrected only the two exact reviewed flaxseed-water recipe names.')
