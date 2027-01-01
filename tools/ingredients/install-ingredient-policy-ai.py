"""Apply narrow shared-policy integration while preserving local provider fixes."""
import hashlib
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
BACKUP = ROOT/'.local-demo-20261231/private/ingredient-policy-20270101/before'


def save(path, data):
    backup = BACKUP/path.relative_to(ROOT)
    if path.exists() and not backup.exists():
        backup.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,backup)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(data,encoding='utf-8')


def main():
    for repo in ['chefkix-ai-service','.local-demo-20261231/chefkix-ai-service']:
        base=ROOT/repo
        for filename in ['src/ingredient_policy.py','src/routers/ingredient_policy.py']:
            target=base/filename
            if repo!='chefkix-ai-service':
                save(target,(ROOT/'chefkix-ai-service'/filename).read_text(encoding='utf-8'))
        app=base/'src/app.py';text=app.read_text(encoding='utf-8')
        if 'ingredient_policy_router' not in text:
            text=text.replace('from src.routers.food_vision import router as food_vision_router',
                'from src.routers.ingredient_policy import router as ingredient_policy_router\nfrom src.routers.food_vision import router as food_vision_router')
            assert 'app.include_router(food_vision_router)' in text
            text=text.replace('app.include_router(food_vision_router)', 'app.include_router(food_vision_router)\napp.include_router(ingredient_policy_router)')
            save(app,text)
        policy=base/'src/allergen_safety.py';text=policy.read_text(encoding='utf-8')
        if 'def _legacy_assess_substitution(' not in text:
            text=text.replace('def assess_substitution(', 'def _legacy_assess_substitution(',1)
            marker='def is_substitution_safe('
            assert marker in text
            wrapper='''def assess_substitution(
    original_ingredient: str,
    substitute: str,
    reason: str,
    dietary_tags: Optional[list[str]] = None,
    allergen_flags: Optional[list[str]] = None,
) -> PolicyAssessment:
    """Shared source catalog, retaining positive legacy conflict rejections."""
    from src.ingredient_policy import assess_allergens
    legacy = _legacy_assess_substitution(
        original_ingredient, substitute, reason, dietary_tags, allergen_flags
    )
    if legacy.decision == PolicyDecision.BLOCKED:
        return legacy
    shared = assess_allergens(
        original_ingredient, substitute, reason=reason,
        dietary_tags=dietary_tags, allergen_flags=allergen_flags,
    )
    return PolicyAssessment(PolicyDecision(shared["decision"]),
        shared["reasonCode"] + ": " + shared["reason"])


'''
            text=text.replace(marker,wrapper+marker,1)
            save(policy,text)
        text=policy.read_text(encoding='utf-8')
        if 'and not ingredient_evidence(name)["recognized"]' not in text:
            text=text.replace('        if withhold_unrecognized_mixtures and allergen_flags:\n', '        if withhold_unrecognized_mixtures and allergen_flags:\n            from src.ingredient_policy import ingredient_evidence\n',1)
            marker='                and name not in KNOWN_NON_MAJOR_INGREDIENTS\n'
            assert marker in text
            text=text.replace(marker,marker+'                and not ingredient_evidence(name)["recognized"]\n',1)
            save(policy,text)
    print('Shared policy integrated in both AI checkouts; existing provider routes preserved.')


if __name__=='__main__':main()
