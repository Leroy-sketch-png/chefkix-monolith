"""Connect one backend result to both display and Cook Now action eligibility."""
import pathlib
import re
import shutil

ROOT=pathlib.Path(__file__).resolve().parents[3]
FE=ROOT/'chefkix-fe'
PRIVATE=ROOT/'.local-demo-20261231/private/allergen-shared-ui-20270101'


def save(path,text):
    backup=PRIVATE/'before'/path.relative_to(ROOT)
    if path.exists() and not backup.exists():
        backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,backup)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text,encoding='utf-8')


def main():
    component=FE/'src/components/recipe/BackendIngredientPolicy.tsx'
    old=component.read_text(encoding='utf-8')
    if 'useIngredientPolicies' not in old:
        if '\t\t\t{guide && (' not in old:
            old=(ROOT/'.local-demo-20261231/chefkix-fe/src/components/recipe/BackendIngredientPolicy.tsx').read_text(encoding='utf-8')
        guide=old[old.index('\t\t\t{guide && ('):old.index('\n\t\t</div>\n\t)\n}',old.index('\t\t\t{guide && ('))]
        tail=old[old.index('export function BackendIngredientPolicy('):]
        header='''\
'use client'

import { useEffect, useState } from 'react'
import { useLocale } from 'next-intl'
import { api } from '@/lib/axios'
import { useAuthStore } from '@/store/authStore'
import { isBackendAllergenAssessment, type BackendAllergenAssessment, type PolicySource } from '@/lib/backend-allergen-assessment'
import { BackendAllergenAssessmentView } from './BackendAllergenAssessment'

export interface IngredientPolicyInput {
 original: string; candidate: string; step?: string; recipeTitle?: string
 quantity?: string | number | null; unit?: string | null; profileRevision?: number
}
export interface IngredientPolicyResult {
 original: string; candidate: string; allergenAssessment: BackendAllergenAssessment
 guidance?: { status: string; ratioStatus: string; methodStatus: string; amountStatus: string
 amount: string | null; method: string | null; canAutoApply: boolean; notes: string[]; sources: PolicySource[] }
}
export interface IngredientPolicyState {
 result?: IngredientPolicyResult; loading: boolean; unavailable: boolean
}
type BatchInput = Omit<IngredientPolicyInput, 'candidate'> & { candidates: string[] }

export function useIngredientPolicies(input?: BatchInput) {
 const locale = useLocale()
 const owner = useAuthStore(state => state.user?.userId)
 const flags = useAuthStore(state => (state.user?.allergenFlags ?? []).join('|'))
 const key = input ? JSON.stringify({...input,candidates:[...new Set(input.candidates)].sort()}) : ''
 const requestKey = `${owner ?? ''}|${flags}|${locale}|${key}`
 const [state,setState] = useState<{requestKey?:string;results?:Record<string,IngredientPolicyResult>;loading:boolean;unavailable:boolean}>({loading:false,unavailable:false})
 useEffect(() => {
  if (!key || !owner) { setState({loading:false,unavailable:false}); return }
  const value: BatchInput = JSON.parse(key)
  if (!value.candidates.length) { setState({requestKey,results:{},loading:false,unavailable:false}); return }
  const abort = new AbortController(); let current = true
  setState({loading:true,unavailable:false})
  void (async () => {
   const results:Record<string,IngredientPolicyResult> = {}
   for (let offset=0;offset<value.candidates.length;offset+=100) {
    const candidates=value.candidates.slice(offset,offset+100)
    const response = await api.post('/api/v1/knowledge/ingredient-policy/evaluate', {
     original:value.original,candidates,step:value.step ?? '',recipeTitle:value.recipeTitle ?? '',
     quantity:value.quantity ?? null,unit:value.unit ?? '',locale,
    },{signal:abort.signal})
    const rows = response.data?.data?.results as IngredientPolicyResult[] | undefined
    if (response.data?.success !== true || !Array.isArray(rows) || rows.length !== candidates.length) throw new Error('Incomplete backend policy response')
    for (const row of rows) {
     if (row.original !== value.original || !candidates.includes(row.candidate) || results[row.candidate] || !isBackendAllergenAssessment(row.allergenAssessment)) throw new Error('Unbound or incomplete backend allergen result')
     results[row.candidate]=row
    }
   }
   if (current) setState({requestKey,results,loading:false,unavailable:false})
  })().catch(() => {if (current) setState({requestKey,loading:false,unavailable:true})})
  return () => {current=false;abort.abort()}
 },[key,owner,flags,locale,requestKey])
 const fresh = state.requestKey === requestKey
 return {results:fresh ? state.results : undefined,loading:state.loading || Boolean(key && owner && !fresh),unavailable:fresh && state.unavailable}
}

export function useIngredientPolicy(input?: IngredientPolicyInput): IngredientPolicyState {
 const batch=useIngredientPolicies(input ? {...input,candidates:[input.candidate]} : undefined)
 return {result:input ? batch.results?.[input.candidate] : undefined,loading:batch.loading,unavailable:batch.unavailable}
}

export function PolicyAttribution({result,loading,unavailable}: IngredientPolicyState) {
 const vi=useLocale().startsWith('vi')
 const guide=result?.guidance
 return <div className='mt-3 space-y-2 text-xs text-text-secondary'
  data-testid='backend-ingredient-policy' data-allergen-decision={result?.allergenAssessment.decision ?? 'unknown'}
  data-guidance-status={guide?.status ?? 'unavailable'}>
  <BackendAllergenAssessmentView assessment={result?.allergenAssessment} loading={loading} unavailable={unavailable} />
'''
        text=header+guide+'\n </div>\n}\n\n'+tail
        text=text.replace('<PolicyAttribution result={result} unavailable={unavailable} />','<PolicyAttribution result={result} loading={loading} unavailable={unavailable} />')
        save(component,text)
    for repo in ['chefkix-fe','.local-demo-20261231/chefkix-fe']:
        base=ROOT/repo
        for relative in ['src/components/recipe/BackendIngredientPolicy.tsx','src/components/recipe/BackendAllergenAssessment.tsx','src/lib/backend-allergen-assessment.ts']:
            target=base/relative
            if target!=FE/relative:save(target,(FE/relative).read_text(encoding='utf-8'))
        summary=base/'src/components/cooking/CookSwapSummary.tsx'
        text=summary.read_text(encoding='utf-8')
        if 'policyState' not in text:
            text=text.replace('interface CookSwapSummaryProps {',"import type { IngredientPolicyState } from '@/components/recipe/BackendIngredientPolicy'\n\ninterface CookSwapSummaryProps {")
            text=text.replace('interface CookSwapSummaryProps {','interface CookSwapSummaryProps {\n\tpolicyState?: IngredientPolicyState')
            text=text.replace('export function CookSwapSummary({','export function CookSwapSummary({\n\tpolicyState,')
            text=text.replace('const backendPolicy = useIngredientPolicy(policyInput)', 'const ownPolicy = useIngredientPolicy(policyState ? undefined : policyInput)\n\tconst backendPolicy = policyState ?? ownPolicy')
            text=text.replace('result={backendPolicy.result}', 'result={backendPolicy.result}\n\t\t\t\tloading={backendPolicy.loading}')
            save(summary,text)
        button=base/'src/components/cooking/CookingSubstitutionButton.tsx'
        text=button.read_text(encoding='utf-8')
        if 'const candidateAllergenPolicy =' in text:continue
        text=text.replace("import { AllergenSafetyIndicator }", "import { useIngredientPolicies } from '@/components/recipe/BackendIngredientPolicy'\nimport { AllergenSafetyIndicator }",1)
        names='[...substitutions,...proactiveSubstitutions]' if 'const [proactiveSubstitutions' in text else 'substitutions'
        revision='restrictionView' if 'const [restrictionView' in text else '0'
        marker='\tconst cookStepContext = stepContext || activeStepContext'
        hook='''
 const candidateAllergenPolicy = useIngredientPolicies({
  original:ingredientName,candidates:NAMES.map(item => item.name),
  step:cookStepContext,recipeTitle,quantity:stepQuantity,unit:stepUnit,profileRevision:REVISION,
 })
 const policyFor = (name:string) => ({result:candidateAllergenPolicy.results?.[name],loading:candidateAllergenPolicy.loading,unavailable:candidateAllergenPolicy.unavailable})
 const backendAllowed = (name:string) => candidateAllergenPolicy.results?.[name]?.allergenAssessment.decision === 'allow_bounded'
 const backendSafety = (name:string) => {
  const assessment=candidateAllergenPolicy.results?.[name]?.allergenAssessment
  return {status:assessment?.decision === 'blocked' ? 'blocked' as const : 'check' as const,
   flaggedAllergens:assessment?.matchedAllergens ?? [],reason:assessment?.reason ?? 'Backend allergen evidence is pending.',source:'backend' as const}
 }
'''.replace('NAMES',names).replace('REVISION',revision)
        assert text.count(marker)==1
        text=text.replace(marker,marker+'\n'+hook)
        if 'renderProactiveCandidate' in text:
            text=text.replace("resolveAllergenSafety(item, authoredFlags).status === 'blocked'",'!backendAllowed(item.name)')
            text=text.replace("resolveAllergenSafety(item, authoredFlags).status !== 'blocked'",'backendAllowed(item.name)')
            text=text.replace('const safety = resolveAllergenSafety(substitution, authoredFlags)', 'const safety = confirmCookInputs ? backendSafety(substitution.name) : resolveAllergenSafety(substitution, authoredFlags)')
            text=text.replace("const blocked = safety.status === 'blocked'", "const blocked = safety.status === 'blocked' || (confirmCookInputs && !backendAllowed(substitution.name))")
            text=text.replace("allergenFlags: authoredPreferences ? authoredFlags : undefined,", "allergenFlags: confirmCookInputs ? undefined : authoredPreferences ? authoredFlags : undefined,")
            old="""\t\t\t\t<AllergenSafetyIndicator
\t\t\t\t\tsafety={resolveAllergenSafety(item, authoredFlags)}
\t\t\t\t\tlabelPrefix={t('cookResultAllergens')}
\t\t\t\t/>"""
            assert old in text;text=text.replace(old,'')
            marker="\t\t\t\t\t\tsubmitting ||\n\t\t\t\t\t\tconfirmed ||"
            assert marker in text;text=text.replace(marker,"\t\t\t\t\t\t!backendAllowed(item.name) ||\n"+marker,1)
            text=text.replace('if (confirmed) return','if (confirmed || !backendAllowed(item.name)) return',1)
            def summary_state(match):
                tag=match.group(0)
                candidate='item.name' if 'displayIngredient(item.name)' in tag else 'substitution.name'
                return tag.replace('<CookSwapSummary','<CookSwapSummary\n policyState={policyFor('+candidate+')}',1)
            text=re.sub(r'<CookSwapSummary\b[\s\S]*?/>',summary_state,text)
            start=text.index('{!substitution.screenedPantry || blocked ? (')
            end=text.index('{substitution.screenedPantry &&',start)
            block=text[start:end];last=block.rfind('}')
            text=text[:start]+'{!confirmCookInputs && ('+block[1:last]+')}'+block[last+1:]+text[end:]
        else:
            # Preserve this older checkout's layout; gate its recommendation actions.
            text=re.sub(r'const safety = resolveAllergenSafety\(\s*substitution,\s*user\?\.allergenFlags,?\s*\)',
                'const safety = confirmCookInputs ? backendSafety(substitution.name) : resolveAllergenSafety(substitution,user?.allergenFlags)',text)
            text=text.replace("const blocked = safety.status === 'blocked'", "const blocked = safety.status === 'blocked' || (confirmCookInputs && !backendAllowed(substitution.name))")
            text=re.sub(r'<AllergenSafetyIndicator\b[\s\S]*?/>',lambda m:'<>{!confirmCookInputs && ('+m.group(0)+')}</>',text)
        save(button,text)
    for relative in ['src/ingredient_policy.py','src/allergen_safety.py','src/allergen_assessment.py','src/data/allergen-groups-v1.json']:
        save(ROOT/'.local-demo-20261231/chefkix-ai-service'/relative,(ROOT/'chefkix-ai-service'/relative).read_text(encoding='utf-8'))
    print('Installed one source-backed assessment contract, shared cards and backend-only recommendation gates.')


if __name__=='__main__':main()
