"""Snapshot the running demo's ingredient relations without changing its database."""
import os
import collections
import datetime
import hashlib
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
PRIVATE = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request('http://localhost:3300/api/v1/auth/login',
        json.dumps({'emailOrUsername': 'chef_minh', 'password': os.environ['CHEFKIX_DEMO_PASSWORD']}).encode(),
        {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)['data']
        token = data.get('accessToken') or data.get('token')
    (PRIVATE / 'token.txt').write_text(token, encoding='utf-8')
    request = urllib.request.Request('http://localhost:3300/api/v1/knowledge/ingredients',
        headers={'Authorization': 'Bearer ' + token})
    with urllib.request.urlopen(request, timeout=120) as response:
        nodes = json.load(response)['data']
    (OUT / 'graph-before.json').write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding='utf-8')
    # Read the public runtime projection too; it preserves reviewed overlays and removes self-edges.
    pairs = []
    for node in nodes:
        name = node['canonicalName']
        if not node.get('substitutions'):
            continue
        from urllib.parse import quote
        request = urllib.request.Request('http://localhost:3300/api/v1/knowledge/ingredients/' + quote(name, safe='') + '/substitutions', headers={'Authorization': 'Bearer ' + token})
        with urllib.request.urlopen(request, timeout=30) as response:
            relations = json.load(response)['data']
        for edge in relations:
            pairs.append({'original': name, 'candidate': edge['alternative'],
                          'legacyRatio': edge.get('ratio'), 'legacyContext': edge.get('context'),
                          'culinaryUses': edge.get('culinaryUses'), 'techniqueEvidence': edge.get('techniqueEvidence')})
    registry = json.loads((ROOT / 'chefkix-monolith/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json').read_text(encoding='utf-8'))
    names = sorted({r['canonicalName'] for r in registry['identities']} | {r['original'] for r in pairs} | {r['candidate'].strip().lower() for r in pairs})
    result = {'capturedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'nodes': len(nodes), 'canonicalSeedCount': len(registry['identities']),
              'pairs': pairs, 'ingredientNames': names,
              'graphSnapshotSha256': hashlib.sha256((OUT/'graph-before.json').read_bytes()).hexdigest()}
    (OUT / 'inventory.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'nodes': len(nodes), 'pairs': len(pairs), 'namesToReview': len(names),
                      'relations': [r['original'] + ' -> ' + r['candidate'] for r in pairs]}, ensure_ascii=True))


if __name__ == '__main__':
    main()
