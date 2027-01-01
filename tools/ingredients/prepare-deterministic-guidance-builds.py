from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[3]
STACK=ROOT/'.local-demo-20261231'
TAG='deterministic-guidance-v2'

files={
 'chefkix-ai-service':['src/ingredient_policy.py','src/substitution_guidance.py','src/routers/ingredient_policy.py',
                      'tests/test_ingredient_policy.py','tests/test_deterministic_guidance.py'],
 'chefkix-monolith':['culinary/src/main/java/com/chefkix/culinary/features/knowledge/service/IngredientPolicyContextResolver.java',
    'culinary/src/main/java/com/chefkix/culinary/features/knowledge/controller/IngredientPolicyController.java',
    'culinary/src/main/java/com/chefkix/culinary/features/knowledge/service/KnowledgeIngredientAliasPolicy.java',
    'culinary/src/test/java/com/chefkix/culinary/features/knowledge/service/IngredientPolicyContextResolverTest.java',
    'culinary/src/test/java/com/chefkix/culinary/features/knowledge/controller/IngredientPolicyControllerTest.java'],
 'chefkix-fe':['src/components/recipe/BackendIngredientPolicy.tsx','src/components/cooking/CookSwapSummary.tsx',
             'src/components/cooking/__tests__/backend-guidance-display.test.tsx'],
}
for repo,names in files.items():
    for name in names: shutil.copy2(ROOT/repo/name,STACK/repo/name)
backend=(STACK/'chefkix-monolith/Dockerfile.allergen-shared-ui').read_text(encoding='utf-8')
backend=backend.replace('-Dtest=AIRestClientIngredientPolicyTest,',
    '-Dtest=IngredientPolicyContextResolverTest,KnowledgeIngredientIdentityIndexTest,PhotoSubstitutionAllergenBoundaryTest,PhotoSubstitutionContextSourcesTest,MemberPhotoGraphCatalogTest,AIRestClientIngredientPolicyTest,')
(STACK/'chefkix-monolith/Dockerfile.deterministic-guidance').write_text(backend,encoding='utf-8')
frontend=(STACK/'Build-Allergen-Shared-UI-Frontend.ps1').read_text(encoding='utf-8')
frontend=frontend.replace('allergen-shared-ui-v2',TAG).replace('private/allergen-shared-ui-20270101/','private/deterministic-guidance-audit-20270101/')
frontend=frontend.replace('Dockerfile.mapping-reviewed','Dockerfile.deterministic-guidance')
(STACK/'chefkix-fe/Dockerfile.deterministic-guidance').write_text(
    (STACK/'chefkix-fe/Dockerfile.mapping-reviewed').read_text(encoding='utf-8'),encoding='utf-8')
(STACK/'Build-Deterministic-Guidance-Frontend.ps1').write_text(frontend,encoding='utf-8')
rollout=Path(__file__).with_name('rollout-shared-allergen-ui.py').read_text(encoding='utf-8')
rollout=rollout.replace('allergen-shared-ui-20270101','deterministic-guidance-audit-20270101').replace('allergen-shared-ui-v2',TAG)
Path(__file__).with_name('rollout-deterministic-guidance.py').write_text(rollout,encoding='utf-8')
print('Prepared isolated builds and service-only rollout with current-image guards.')
