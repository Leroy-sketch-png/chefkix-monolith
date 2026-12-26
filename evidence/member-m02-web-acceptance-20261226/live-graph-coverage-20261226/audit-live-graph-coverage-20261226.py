"""Read-only comparison of public graph edges and ingredient substitution identities.

The graph and photo resolver have different identity rules. The graph prefers
canonical names and then unique aliases. The photo resolver requires a unique
match across canonical names, names and aliases. No fuzzy matching is used.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import unicodedata
import urllib.request

HERE = Path(__file__).resolve().parent
BASE = 'https://desktop-buiavs5.tail3c6ec8.ts.net/api/v1/knowledge'

def fetch(path):
    req = urllib.request.Request(BASE + path, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=45) as response:
        payload = json.load(response)
    if not payload.get('success'):
        raise RuntimeError('Unsuccessful API response for ' + path)
    return payload['data']

def key(value):
    return unicodedata.normalize('NFC', re.sub(r'\s+', ' ', value or '').strip().lower())

def unique(index, value):
    matches = index.get(key(value), set())
    return ('missing', None) if not matches else ('ambiguous', None) if len(matches) > 1 else ('resolved', next(iter(matches)))

def main():
    ingredients = fetch('/ingredients')
    graph = fetch('/graph?limit=500')
    if graph.get('hasMore') or graph['totalNodeCount'] != len(ingredients) or len(graph['nodes']) != len(ingredients):
        raise RuntimeError('Incomplete or changing snapshot; retry the read')
    canonical, aliases, photo = defaultdict(set), defaultdict(set), defaultdict(set)
    for i, node in enumerate(ingredients):
        if key(node.get('canonicalName')):
            canonical[key(node['canonicalName'])].add(i)
        for alias in node.get('aliases') or []:
            if key(alias):
                aliases[key(alias)].add(i)
        for identity in [node.get('canonicalName'), node.get('name'), *(node.get('aliases') or [])]:
            if key(identity):
                photo[key(identity)].add(i)
    rows, predicted = [], Counter()
    for node in ingredients:
        source = node.get('canonicalName')
        source_keys = {key(v) for v in [source, node.get('name'), *(node.get('aliases') or [])] if key(v)}
        for edge in node.get('substitutions') or []:
            target = edge.get('alternative')
            target_key = key(target)
            if not target_key:
                graph_state, gi = 'empty', None
            elif target_key in source_keys:
                graph_state, gi = 'self', None
            else:
                graph_state, gi = unique(canonical if target_key in canonical else aliases, target)
            photo_state, pi = unique(photo, target)
            row = {'source': source, 'target': target, 'context': edge.get('context'),
                   'ratio': edge.get('ratio'), 'graphResolution': graph_state,
                   'photoIdentityResolution': photo_state,
                   'graphTarget': ingredients[gi].get('canonicalName') if gi is not None else None,
                   'photoTarget': ingredients[pi].get('canonicalName') if pi is not None else None}
            rows.append(row)
            if gi is not None:
                predicted[(source, row['graphTarget'], row['context'], row['ratio'])] += 1
    observed = Counter((e.get('source'), e.get('target'), e.get('context'), e.get('substitutionRatio'))
                       for e in graph['edges'])
    outgoing = Counter(r['source'] for r in rows)
    resolved_outgoing = Counter(r['source'] for r in rows if r['graphResolution'] == 'resolved')
    node_coverage = [{'canonicalName': n.get('canonicalName'), 'name': n.get('name'),
                      'category': n.get('category'), 'rawOutgoing': outgoing[n.get('canonicalName')],
                      'resolvedOutgoing': resolved_outgoing[n.get('canonicalName')]} for n in ingredients]
    summary = {'nodeCount': len(ingredients), 'rawSubstitutionCount': len(rows),
               'nodesWithRawOutgoing': sum(n['rawOutgoing'] > 0 for n in node_coverage),
               'nodesWithoutResolvedOutgoing': sum(n['resolvedOutgoing'] == 0 for n in node_coverage),
               'apiGraphEdgeCount': len(graph['edges']), 'graphResolutionCounts': dict(Counter(r['graphResolution'] for r in rows)),
               'photoIdentityResolutionCounts': dict(Counter(r['photoIdentityResolution'] for r in rows)),
               'derivedGraphMatchesApi': predicted == observed,
               'derivedOnlyCount': sum((predicted - observed).values()), 'apiOnlyCount': sum((observed - predicted).values())}
    report = {'recordedUtc': datetime.now(timezone.utc).isoformat(),
              'scope': 'Read-only public API snapshot. Separate GETs, no deployed revision attestation. Identity resolution only, not culinary or allergen validation.',
              'summary': summary, 'nodes': node_coverage, 'substitutions': rows}
    encoded = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode('utf8')
    (HERE / 'live-graph-coverage-20261226.json').write_bytes(encoded)
    print(json.dumps(summary, ensure_ascii=False))
    print('Report SHA256', hashlib.sha256(encoded).hexdigest())

if __name__ == '__main__':
    main()
