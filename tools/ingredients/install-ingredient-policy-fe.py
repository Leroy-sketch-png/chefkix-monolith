"""Add backend evidence to both Cook Now card branches and the scan cards."""
import pathlib
import re
from importlib.machinery import SourceFileLoader

ROOT=pathlib.Path(__file__).resolve().parents[3]
helper=SourceFileLoader('policy_install_helper',str(pathlib.Path(__file__).with_name('install-ingredient-policy-ai.py'))).load_module()


def main():
    for repo in ['chefkix-fe','.local-demo-20261231/chefkix-fe']:
        base=ROOT/repo
        relative='src/components/recipe/BackendIngredientPolicy.tsx'
        if repo!='chefkix-fe':helper.save(base/relative,(ROOT/'chefkix-fe'/relative).read_text(encoding='utf-8'))
        summary=base/'src/components/cooking/CookSwapSummary.tsx'
        if not summary.exists():
            helper.save(summary,(ROOT/'.local-demo-20261231/chefkix-fe/src/components/cooking/CookSwapSummary.tsx').read_text(encoding='utf-8'))
        text=summary.read_text(encoding='utf-8')
        if 'policyInput' not in text:
            text=text.replace("import { useTranslations } from 'next-intl'", "import { useTranslations } from 'next-intl'\nimport { useIngredientPolicy, PolicyAttribution, type IngredientPolicyInput } from '@/components/recipe/BackendIngredientPolicy'")
            text=text.replace('interface CookSwapSummaryProps {','interface CookSwapSummaryProps {\n\tpolicyInput?: IngredientPolicyInput')
            text=text.replace('export function CookSwapSummary({','export function CookSwapSummary({\n\tpolicyInput,')
            text=text.replace("const t = useTranslations('cooking')", "const t = useTranslations('cooking')\n\tconst backendPolicy = useIngredientPolicy(policyInput)\n\tconst backendGuidance = backendPolicy.result?.guidance")
            text=text.replace("amount?.trim() || t('cookResultAmountUnknown')", "backendGuidance?.amount || amount?.trim() || t('cookResultAmountUnknown')")
            text=text.replace("action?.trim() || t('cookResultMethodUnknown')", "backendGuidance?.method || action?.trim() || t('cookResultMethodUnknown')")
            text=text.replace("\t\t\t{change?.trim() && (", "\t\t\t<PolicyAttribution result={backendPolicy.result} unavailable={backendPolicy.unavailable} />\n\t\t\t{change?.trim() && (")
            helper.save(summary,text)
        button=base/'src/components/cooking/CookingSubstitutionButton.tsx';text=button.read_text(encoding='utf-8')
        def add_input(match):
            tag=match.group(0)
            if 'policyInput=' in tag:return tag
            candidate='item.name' if 'displayIngredient(item.name)' in tag else 'substitution.name'
            return tag.replace('<CookSwapSummary','''<CookSwapSummary
                        policyInput={{ original: ingredientName, candidate: '''+candidate+''',
                            step: cookStepContext, recipeTitle, quantity: stepQuantity,
                            unit: stepUnit, profileRevision: restrictionView }}''',1)
        changed=re.sub(r'<CookSwapSummary\b[\s\S]*?/>',add_input,text)
        if '<CookSwapSummary' in text:
            assert changed.count('policyInput={{')>=2
        elif 'BackendIngredientPolicy' not in text:
            changed=changed.replace("import { USDAFoundationInlineDifference }", "import { BackendIngredientPolicy } from '@/components/recipe/BackendIngredientPolicy'\nimport { USDAFoundationInlineDifference }")
            changed=changed.replace('<USDAFoundationInlineDifference', '<BackendIngredientPolicy original={ingredientName} candidate={substitution.name} step={stepContext} recipeTitle={recipeTitle} />\n<USDAFoundationInlineDifference')
        helper.save(button,changed)
        scan=base/'src/components/scan/PhotoGraphSubstitutionCard.tsx';text=scan.read_text(encoding='utf-8')
        if 'BackendIngredientPolicy' not in text:
            text=text.replace("'use client'", "'use client'\n\nimport { BackendIngredientPolicy } from '@/components/recipe/BackendIngredientPolicy'",1)
            marker=text.index('<details')
            text=text[:marker]+"<BackendIngredientPolicy original={sourceIngredient} candidate={candidate.alternative} step={candidate.context ?? ''} />\n"+text[marker:]
            helper.save(scan,text)
    print('Both Cook Now summary branches and scan cards now consume the backend policy endpoint.')


if __name__=='__main__':main()
