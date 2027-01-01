"""Audit the seed joins, rule coverage and the frozen runtime decision grid."""
import csv
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/evidence-rules-v3'
BASELINE = ROOT / 'output/deterministic-guidance-audit-20270101'
sys.path.insert(0, str(ROOT / 'chefkix-ai-service'))
from src.ingredient_policy import catalog, evaluate_pair, guidance
from src.ingredient_explanation import registry
from src.substitution_guidance import rules, _name
from src.substitution_questions import OPERATIONS, guide_forms


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def load_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def save_csv(name, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_json(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def supported_examples(pair, specs):
    """Find reproducible examples for a reviewed pair under explicit, synthetic inputs."""
    original,candidate=pair['original'],pair['candidate']
    a,b=_name(original),_name(candidate)
    examples={}
    def probe(step,q,unit,answers):
        row=evaluate_pair(original,candidate,step=step,quantity=q,unit=unit,answers=answers)
        g=row['guidance']
        if row['allergenAssessment']['decision']!='allow_bounded':
            return
        method=g['methodStatus']
        if method in {'verified_reference','source_limit','sourced_safety_endpoint','system_procedure'} and method not in examples:
            examples[method]=dict(step=step,quantity=q,unit=unit,confirmed=answers,method=g['method'],
                                  evidence=[e for e in g['evidence'] if e['field']=='method'])
        if not g.get('calculation'):
            return
        basis=g['basis']
        if basis not in examples:
            examples[basis]=dict(step=step,quantity=q,unit=unit,confirmed=answers,amount=g['amount'],
                                 method=g['method'],basis=basis,evidence=g['evidence'],calculation=g['calculation'])
    for g in specs['guides']:
        if a not in g['originals'] or b not in g['candidates']:
            continue
        q,u=g.get('inputAmount',100),g.get('inputUnit','g')
        forms={side+'Form':' + '.join(guide_forms(g,side)) for side in ('original','candidate') if guide_forms(g,side)}
        for operation in g.get('contexts',[]):
            if operation in OPERATIONS:
                probe(OPERATIONS[operation][0],q,u,forms)
    for step in ('Simmer the soup','Mix salad dressing','Steam a side dish','Season the dish'):
        probe(step,100,'g',{'edibleMass':'yes'})
        if 'estimate' in examples: break
    return examples


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    policy = catalog()
    specs = rules()
    old = load_csv(BASELINE/'3540-doi-chieu-di-ung.csv')
    names = load_json(ROOT/'chefkix-ai-service/tests/fixtures/ingredient-policy-runtime-names-v1.json')
    assert {(n, g) for n in names for g in policy['groups']} == {(r['ingredient'],r['profileGroup']) for r in old}
    matrix = []
    for row in old:
        name, group = row['ingredient'], row['profileGroup']
        result = evaluate_pair('butter', name, allergen_flags=[group])
        a = result['allergenAssessment']
        e = a['explanation']
        assert a['crossContactStatus'] == 'unknown' and len(a['groupEvidence']) == 15
        assert all(c['source']['url'].startswith('https://') and c['source']['locator'] for c in e['claims'])
        assert e['claims'] and e['summary']
        if a['decision'] != 'allow_bounded':
            assert result['guidance']['amount'] is None and result['guidance']['calculation'] is None
        assert row['decision'] == 'allow_bounded' or a['decision'] != 'allow_bounded', (name,group)
        matrix.append(dict(ingredient=name,profileGroup=group,decision=a['decision'],previous=row['decision'],
                           matched=' | '.join(a['matchedAllergens']),reason=a['reasonCode'],explanation=e['summary'],
                           claimIDs=' | '.join(c['id'] for c in e['claims']),
                           sources=' | '.join(dict.fromkeys(c['source']['url'] for c in e['claims']))))
    save_csv('3540-doi-chieu-di-ung.csv', matrix)

    probes = [('no_recipe','',None,''), ('100g_soup','Mix into soup',100,'g'),
              ('100g_baking','Mix cake batter',100,'g'),('2tbsp_salad','Mix salad dressing',2,'tbsp')]
    pairs, diagnostics, examples = [], [], []
    for pair in specs['pairs']:
        cases = []
        for label,step,q,u in probes:
            g = guidance(pair['original'],pair['candidate'],step=step,quantity=q,unit=u)
            assert not g['usesLlm'] and not g['canAutoApply']
            assert g['calculation'] or g['evidenceGaps'] or g['questions']
            if g['calculation']:
                assert g['evidence'] and all(s['url'].startswith('https://') and s['locator'] for s in g['evidence'])
            cases.append(g)
            diagnostics.append(dict(original=pair['original'],candidate=pair['candidate'],scenario=label,
                                    basis=g['basis'],amount=g['amount'],method=g['method'],methodStatus=g['methodStatus'],questions=g['questions'],
                                    gaps=g['evidenceGaps'],evidence=g['evidence'],calculation=g['calculation']))
        supported=supported_examples(pair,specs)
        examples.append(dict(original=pair['original'],candidate=pair['candidate'],examples=supported))
        best=('source_guidance' if 'source_guidance' in supported else 'estimate' if 'estimate' in supported else 'no_calculated_example')
        method=next((m for m in ('verified_reference','source_limit','sourced_safety_endpoint','system_procedure') if m in supported),'no_applicable_method_demonstrated')
        pairs.append(dict(bestDemonstratedInExplicitCases=best,methodDemonstrated=method,original=pair['original'],candidate=pair['candidate'],mode=pair['mode'],
                          linkedGuides=' | '.join(x['id'] for x in specs['guides']
                          if pair['original'] in x['originals'] and pair['candidate'] in x['candidates']),
                          **{label:g['basis'] for (label,*_),g in zip(probes,cases)}))
    save_csv('145-cap-thay-the.csv',pairs)
    save_json('145-vi-du-co-dieu-kien.json',examples)
    save_json('580-phep-thu-luong-va-cach-dung.json',diagnostics)
    seeds=load_csv(BASELINE/'79-nguyen-lieu-mapping-va-di-ung.csv')
    for seed in seeds:
        a=evaluate_pair('butter',seed['name'])['allergenAssessment']
        assert seed['name'] in names
        seed['intrinsicAllergens']=' | '.join(a['presentGroups'])
        seed['uncertainAllergens']=' | '.join(a['uncertainGroups'])
        seed['reviewedEntry']=a['explanation']['catalogEntry']
        seed['allergenClaimIDs']=' | '.join(c['id'] for c in a['explanation']['claims'])
    save_csv('79-nguyen-lieu.csv',seeds)

    registry_rows=[]
    evidence=registry()
    def cite(kind,key,title,url,locator,scope):
        assert locator and url.startswith('https://')
        registry_rows.append(dict(kind=kind,claim=key,source=title,url=url,locator=locator,scope=scope,
                                  reviewedAt=evidence['reviewedAt'],version=specs['version'] if kind in {'cooking','composition','reference'} else evidence['version']))
    for kind, entries in [('group',evidence['groups'].items()),('named ingredient',[(e['id'],e) for e in evidence['direct']]),
                          ('mechanism',[(e['id'],e) for e in evidence['mechanisms'].values()])]:
        for key,e in entries:
            source=policy['sources'][e['ref']]
            cite(kind,key,source['title'],source['url'],e['locator'],' | '.join(e.get('names',[])) or key)
    for g in specs['guides']:
        source=specs['sources'][g['sourceRef']]
        cite('cooking',g['id'],source['title'],source['url'],g.get('locator') or source['locator'],
             ' | '.join(g.get('contexts',[]))+' · '+g.get('noteVi',''))
    for name,profiles in specs['compositionProfiles'].items():
        for profile in profiles:
            source=specs['sources'][profile['sourceRef']]
            cite('composition',str(profile['fdcId']),source['title'],source['url'],source['locator'],name+' · '+profile['description'])
    for ref in set(p['sourceRef'] for p in specs['portions']) | {'nist-kitchen','fda-seafood','fsis-meat','mccormick-conversions','mccormick-garlic-article'}:
        source=specs['sources'][ref]
        cite('reference',ref,source['title'],source['url'],source['locator'],source['role'])
    save_csv('nguon-theo-quy-tac.csv',registry_rows)
    module=importlib.util.spec_from_file_location('native',Path(__file__).with_name('audit-deterministic-guidance.py'))
    native=importlib.util.module_from_spec(module)
    module.loader.exec_module(native)
    composition=native.audit_composition()
    joins=load_json(OUT/'mapping-integrity/native-integrity.json')['summary']
    assert not joins['mismatches'] and not composition['mismatches']
    summary=dict(checkedAtUtc=datetime.now(timezone.utc).isoformat(),runtimeNames=len(names),seedCount=len(seeds),
                 groupCount=len(policy['groups']),allergenChecks=len(matrix),decisions=dict(Counter(r['decision'] for r in matrix)),
                 reopened=sum(r['previous']!='allow_bounded' and r['decision']=='allow_bounded' for r in matrix),
                 pairs=len(pairs),guides=len(specs['guides']),diagnosticCount=len(diagnostics),
                 bestDemonstrated=dict(Counter(p['bestDemonstratedInExplicitCases'] for p in pairs)),
                 methodExamples=dict(Counter(p['methodDemonstrated'] for p in pairs)),
                 diagnostic100gSoup=dict(Counter(p['100g_soup'] for p in pairs)),composition=composition,
                 seedMappings=load_json(BASELINE/'mapping-coverage/coverage-after.json')['summary'],
                 archiveChecks={k:v for k,v in joins.items() if k!='supportCitationCounts'},
                 historical624='pending_original_raw_file')
    save_json('audit.json', summary)
    print(f"{len(names)} ingredients, {len(matrix)} profiles, {len(seeds)} seed rows, {len(pairs)} pairs, {len(diagnostics)} probes.")

if __name__ == '__main__':
    main()

