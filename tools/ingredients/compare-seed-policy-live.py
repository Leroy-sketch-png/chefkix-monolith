"""Compare the same 79 graph queries and saved demo constraints with prior receipts."""
import collections
import datetime
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
PRIVATE = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101'
BASE = 'http://127.0.0.1:3300'


def main():
    token = (PRIVATE / 'testuser-token.txt').read_text(encoding='utf-8').strip()

    def get(path, payload=None, account_token=token):
        headers = {'Authorization': 'Bearer ' + account_token}
        if payload is not None:
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(BASE + path, None if payload is None else json.dumps(payload).encode(), headers)
        with urllib.request.urlopen(req, timeout=60) as response:
            body = json.load(response)
            assert response.status == 200 and body.get('success') is True, path
            return body.get('data')

    flags = get('/api/v1/auth/me').get('allergenFlags')
    assert set(flags) == {'sesame', 'eggs', 'soybeans'}
    previous = json.loads((ROOT / 'output/mapping-live-rollout-20270101/live-substitutions-79.json').read_text(encoding='utf-8'))
    already = {r['original']: r for r in json.loads((OUT / 'live-scan-graph-all.json').read_text(encoding='utf-8'))}
    rows = []
    for old in previous:
        name = old['name']
        current = already.get(name) or get('/api/photo-intelligence/photo-substitutions', {
            'ingredientToReplace': name, 'dishIngredients': [name],
            'allergenConstraints': [], 'dietaryConstraints': []})
        assert set(current['allergenConstraints']) == set(flags), name
        rows.append({'name': name, 'before': old, 'after': current})
    receipt = {
        'completedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'kind': 'Same 79 ingredient graph queries, same stored sesame/eggs/soybeans profile; graph-reader and policy changed together. Not the 624-candidate model benchmark.',
        'seedCount': len(rows), 'savedAllergenFlags': flags,
        'beforeStatuses': dict(collections.Counter(r['before']['status'] for r in rows)),
        'afterStatuses': dict(collections.Counter(r['after']['status'] for r in rows)),
        'beforeAccepted': sum(len(r['before'].get('candidates', [])) for r in rows),
        'afterAccepted': sum(len(r['after'].get('candidates', [])) for r in rows),
        'beforeWithheld': sum(r['before'].get('withheldCount', 0) for r in rows),
        'afterWithheld': sum(r['after'].get('withheldCount', 0) for r in rows),
        'beforeBlocked': sum(r['before'].get('blockedCount', 0) for r in rows),
        'afterBlocked': sum(r['after'].get('blockedCount', 0) for r in rows),
        'rows': rows,
    }
    (OUT / 'seed-79-before-after.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # Read-only snapshots around the following browser acceptance.
    chef_token = (PRIVATE / 'chef_minh-token.txt').read_text(encoding='utf-8').strip()
    session = get('/api/v1/cooking-sessions/current', account_token=chef_token)
    (PRIVATE / 'cooking-session-before-ui.json').write_text(json.dumps(session, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'rows'}, ensure_ascii=True))
    if session:
        print(json.dumps({'sessionPresent': True, 'recipeTitle': session.get('recipeTitle'),
                          'currentStep': session.get('currentStep'), 'status': session.get('status'),
                          'keys': list(session)}, ensure_ascii=True))
    else:
        print('No existing cooking session; browser will not create or replace one automatically.')


if __name__ == '__main__':
    main()
