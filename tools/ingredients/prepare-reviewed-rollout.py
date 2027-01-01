"""Overlay reviewed source mapping files on the existing local application checkout.

Preserves local Cook Now, language, detector and graph changes. Every replaced
file is backed up before mutation. Does not start or stop services.
"""
import hashlib
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
STACK = ROOT / '.local-demo-20261231'
BACKUP = STACK / 'private/mapping-rollout-20270101'
OUT = ROOT / 'output/mapping-live-rollout-20270101'

FE = [
    'src/features/graph-explorer/data/' + name for name in [
        'ingredientSourceRules.json', 'usdaFoundationIndex.json', 'usdaSrLegacySeedIndex.json',
        'usdaReviewedReferenceIndex.json', 'ingredientCompletionProfiles.json',
        'usdaSourceDetailsManifest.json', 'foodbFormReferences.json']
] + [
    'src/lib/' + name for name in ['ingredient-reference.ts', 'usda-reference.ts',
        'usda-foundation.ts', 'foodb-form-reference.ts', 'ingredient-completion.ts', 'usda-source-details.ts']
] + [
    'src/components/recipe/' + name for name in ['USDAFoundationInlineDifference.tsx',
        'FoodbFormEvidence.tsx', 'IngredientCompletionProfiles.tsx', 'UsdaSourceDetailRows.tsx']
] + [
    'public/data/usda-source-details-v1.json',
    'src/features/graph-explorer/services/foodbFormService.ts',
    'src/app/api/v1/knowledge/product/[...path]/route.ts',
    'src/app/api/v1/knowledge/product/__tests__/route.test.ts',
] + [
    'src/lib/__tests__/' + name for name in ['usda-reference.test.ts', 'foodb-form-reference.test.ts',
        'ingredient-completion.test.ts', 'usda-source-details.test.ts']
] + [
    'src/components/recipe/__tests__/' + name for name in ['foodb-form-evidence.test.tsx',
        'ingredient-completion-profiles.test.tsx', 'usda-foundation-inline-difference.test.tsx']
]
JAVA = 'culinary/src/main/java/com/chefkix/culinary/features/'
TEST = 'culinary/src/test/java/com/chefkix/culinary/features/'
MONO = [JAVA + 'knowledge/product/' + name for name in [
    'IngredientFoodbReferences.java', 'FoodbIngredientIdentityCatalog.java',
    'FoodbFormEvidenceController.java', 'FoodbFormEvidenceService.java']
] + [JAVA + 'recipe/service/RecipeIngredientIdentityResolver.java', JAVA + 'recipe/mapper/IngredientMapper.java'] + [
    'culinary/src/main/resources/knowledge/' + name for name in [
        'ingredient-foodb-references-v2.json', 'foodb-form-evidence-v1.json', 'foodb-form-evidence-v1.sha256']
] + [TEST + 'knowledge/product/' + name for name in ['FoodbIngredientIdentityCatalogTest.java', 'FoodbFormEvidenceServiceTest.java']
] + [TEST + 'recipe/service/RecipeIngredientSourceReferenceTest.java', TEST + 'recipe/mapper/IngredientSourcePolicyResponseTest.java']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    manifest = []
    def replace(repo, file, data):
        target = STACK / repo / file
        backup = BACKUP / repo / file
        before = target.read_bytes() if target.exists() else None
        if before == data:
            return
        if before is not None and not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(before)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        manifest.append({'repository': repo, 'file': file, 'beforeSha256': sha(before) if before is not None else None,
                         'afterSha256': sha(data)})

    registry = 'culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json'
    old = json.loads((STACK / 'chefkix-monolith' / registry).read_text(encoding='utf-8'))
    reviewed = json.loads((ROOT / 'chefkix-monolith' / registry).read_text(encoding='utf-8'))
    assert {(r['id'], r['canonicalName']) for r in old['identities']} == {(r['id'], r['canonicalName']) for r in reviewed['identities']}
    for repo, files in [('chefkix-fe', FE), ('chefkix-monolith', MONO)]:
        for file in files:
            replace(repo, file, (ROOT / repo / file).read_bytes())
    for locale in ['en', 'vi']:
        file = f'messages/{locale}.json'
        existing = json.loads((STACK / 'chefkix-fe' / file).read_text(encoding='utf-8'))
        source = json.loads((ROOT / 'chefkix-fe' / file).read_text(encoding='utf-8'))
        existing['usdaFoundation'] = source['usdaFoundation']
        replace('chefkix-fe', file, (json.dumps(existing, ensure_ascii=False, indent='\t') + '\n').encode())
    file = 'src/components/scan/PhotoGraphSubstitutionCard.tsx'
    text = (STACK / 'chefkix-fe' / file).read_text(encoding='utf-8')
    if "import { USDAFoundationInlineDifference }" not in text:
        text = text.replace("import { PhotoGraphPairEvidence }", "import { USDAFoundationInlineDifference } from '@/components/recipe/USDAFoundationInlineDifference'\nimport { PhotoGraphPairEvidence }")
        closing = '\t\t\t</details>\n\t\t</li>'
        assert closing in text
        text = text.replace(closing, '\t\t\t\t<USDAFoundationInlineDifference\n\t\t\t\t\toriginalIngredient={sourceIngredient}\n\t\t\t\t\tcandidateIngredient={candidate.alternative}\n\t\t\t\t\tcontext={candidate.context ?? undefined}\n\t\t\t\t/>\n' + closing)
    replace('chefkix-fe', file, text.encode())
    docker = (STACK / 'chefkix-monolith/Dockerfile.local-pantry').read_text(encoding='utf-8')
    docker = docker.replace('-Dtest=PantrySubstitutionControllerTest ', '-Dtest=PantrySubstitutionControllerTest,FoodbIngredientIdentityCatalogTest,FoodbFormEvidenceServiceTest,RecipeIngredientSourceReferenceTest,IngredientSourcePolicyResponseTest ')
    replace('chefkix-monolith', 'Dockerfile.mapping-reviewed', docker.encode())
    (OUT / 'overlay-manifest.json').write_text(json.dumps({'files': manifest,
        'preserved': ['local Cook Now flow', 'localized scan cards', 'local graph self-edge filtering', 'current registry graph aliases', 'detector service and model']}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'overlaidFiles': len(manifest), 'backup': str(BACKUP), 'manifest': str(OUT / 'overlay-manifest.json')}))


if __name__ == '__main__':
    main()
