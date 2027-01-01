import pathlib

ROOT=pathlib.Path(__file__).resolve().parents[3]
STACK=ROOT/'.local-demo-20261231'
backend=(STACK/'chefkix-monolith/Dockerfile.ingredient-policy').read_text(encoding='utf-8')
backend=backend.replace('-Dtest=KnowledgeIngredientAliasPolicyTest,','-Dtest=AIRestClientIngredientPolicyTest,KnowledgeIngredientAliasPolicyTest,')
(STACK/'chefkix-monolith/Dockerfile.allergen-shared-ui').write_text(backend,encoding='utf-8')
frontend=(STACK/'Build-Ingredient-Policy-Frontend.ps1').read_text(encoding='utf-8')
frontend=frontend.replace('chefkix-local-demo-frontend:ingredient-policy-20270101','chefkix-local-demo-frontend:allergen-shared-ui-v2')
frontend=frontend.replace("'com.chefkix.ingredient-policy=20270101'","'com.chefkix.allergen-assessment=v2'")
frontend=frontend.replace('private/ingredient-policy-20270101/frontend-build.log','private/allergen-shared-ui-20270101/frontend-build.log')
(STACK/'Build-Allergen-Shared-UI-Frontend.ps1').write_text(frontend,encoding='utf-8')
print('Prepared isolated image tags and build logs for the allergen-only change.')
