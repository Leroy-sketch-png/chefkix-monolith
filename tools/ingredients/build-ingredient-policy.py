"""Build the bounded ingredient policy from reviewed facts and the live relation inventory.

An intrinsic source-group classification is NOT an allergen-free product claim.
Every relation is accounted for, including unsupported legacy ratios.
"""
import ast
import collections
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
RULES = pathlib.Path(__file__).with_name('ingredient-policy-reviewed.json')


def norm(value):
    return re.sub(r'\s+', ' ', str(value).lower().strip()).rstrip('.')


def main():
    reviewed = json.loads(RULES.read_text(encoding='utf-8'))
    nodes = json.loads((OUT/'graph-before.json').read_text(encoding='utf-8'))
    registry = json.loads((ROOT/'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    # Snapshot exact legacy direction/ratio; no reciprocal or invented relations.
    pairs = [{'original': n['canonicalName'], 'candidate': e['alternative'],
              'legacyRatio': e.get('ratio'), 'legacyContext': e.get('context')}
             for n in nodes for e in n.get('substitutions') or []
             if norm(e['alternative']) != norm(n['canonicalName'])]
    names = {norm(n['canonicalName']) for n in nodes}
    names.update(norm(r['canonicalName']) for r in registry['identities'])
    names.update(norm(r['candidate']) for r in pairs)
    groups = reviewed['groupMembers']
    whole = set(reviewed['singleIngredients'])
    variable = reviewed['variableIngredients']
    components = reviewed['mixtures']
    records = {}
    for name in sorted(names | whole | set(variable) | set(components) | {n for v in groups.values() for n in v}):
        present = sorted(g for g, members in groups.items() if name in members)
        if name in components:
            kind = 'listed_components'
        elif name in variable:
            kind = 'product_or_form_required'
        elif name in whole or present:
            kind = 'single_ingredient_source'
        else:
            kind = 'unreviewed'
        # A missing review stays explicit; it must never silently become a safe negative.
        records[name] = {'name': name, 'intrinsicGroups': present, 'kind': kind,
            'components': components.get(name, []), 'uncertainGroups': sorted(set(variable.get(name, [])) | set(reviewed.get('specificEvidenceNeeds', {}).get(name, []))),
            'sourceRefs': ['fda-groups', 'fsa-14'] + sorted({reviewed['groupSources'][g] for g in present} | set(reviewed.get('ingredientSourceRefs', {}).get(name, []))),
            'reviewScope': 'Declared intrinsic ingredient sources only; product formulation and cross-contact are not verified.'}
    alias = {}
    for name in records:
        alias[name] = name
    for n in nodes:
        canonical = norm(n['canonicalName'])
        for name in [n.get('name',''), *(n.get('aliases') or [])]:
            if name:
                alias.setdefault(norm(name), canonical)
    for n in registry['identities']:
        canonical = norm(n['canonicalName'])
        for name in [n['id'], *(n.get('aliases') or [])]:
            alias.setdefault(norm(name), canonical)
        records[canonical]['chefkixId'] = n['id']
    source_rules = json.loads((pathlib.Path(__file__).with_name('source-rules.json')).read_text(encoding='utf-8'))
    for canonical, aliases in source_rules['aliases'].items():
        if canonical in records:
            for name in aliases:
                alias.setdefault(norm(name), canonical)
    for name, canonical in reviewed['aliases'].items():
        assert canonical in records, (name, canonical)
        alias[norm(name)] = canonical
    source_ids = set(reviewed['sources'])
    for row in records.values():
        assert set(row['sourceRefs']) <= source_ids
    guides = reviewed['guides']
    for guide in guides:
        assert guide['sourceRef'] in source_ids
        assert guide.get('ratioStatus') in {'verified_reference', 'not_established'}
        assert guide.get('methodStatus') in {'verified_reference', 'not_established'}
    pair_reviews = []
    for pair in pairs:
        applicable = [g['id'] for g in guides if norm(pair['original']) in g['originals'] and norm(pair['candidate']) in g['candidates']]
        pair_reviews.append({**pair, 'guideIds': applicable,
            'reviewStatus': 'source_available_with_conditions' if applicable else 'no_exact_verified_guide_in_reviewed_sources',
            'fallbackStatus': 'legacy_ratio_unverified' if pair['legacyRatio'] is not None else 'system_heuristic_unverified',
            'sourcesSearched': reviewed['guideSearchSources'],
            'note': 'A source reference or shared food group does not establish recipe suitability. Legacy fallback is never source-verified.'})
    missing = [n for n in sorted(names) if records[n]['kind'] == 'unreviewed']
    catalog = {'version': reviewed['version'], 'scope': reviewed['scope'], 'sources': reviewed['sources'],
               'groups': reviewed['groups'], 'records': records, 'aliases': alias, 'guides': guides,
               'pairs': pair_reviews, 'crossContactDefault': 'unknown',
               'fallbackPolicy': 'Existing graph ratio first; otherwise an explicitly labelled 1:1 same-unit demo heuristic for registered pairs only. Never verified, never auto-applied; count-to-volume conversions are withheld.'}
    encoded = (json.dumps(catalog, ensure_ascii=False, indent=2) + '\n').encode()
    for repo in ['chefkix-ai-service', '.local-demo-20261231/chefkix-ai-service']:
        target = ROOT/repo/'src/data/ingredient-policy-v1.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(encoded)
    (OUT/'ingredient-review.json').write_text(json.dumps(list(records.values()),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'pair-review.json').write_text(json.dumps(pair_reviews,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    summary = {'catalogVersion':catalog['version'],'catalogSha256':hashlib.sha256(encoded).hexdigest(),
               'liveNodes':len(nodes),'canonicalSeedNames':len(registry['identities']), 'ingredientNamesInScope':len(names),
               'reviewedIngredientKinds':dict(collections.Counter(records[n]['kind'] for n in names)),
               'pairsReviewed':len(pair_reviews),'pairsWithConditionalSource':sum(bool(r['guideIds']) for r in pair_reviews),
               'unreviewedNames':missing, 'facts':len(records), 'guideCount':len(guides)}
    (OUT/'catalog-build.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=True))
    if missing:
        raise SystemExit('Some runtime names still need an explicit ingredient review')


if __name__ == '__main__':
    main()
