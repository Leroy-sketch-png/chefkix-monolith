"""Read-only discovery of demo sessions; full responses stay in private evidence."""
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[3]
PRIVATE = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101'
for account in ['chef_minh', 'testuser']:
    token = (PRIVATE / (account + '-token.txt')).read_text().strip()
    for kind in ['current', 'pending']:
        req = urllib.request.Request('http://127.0.0.1:3300/api/v1/cooking-sessions/' + kind,
                                     headers={'Authorization': 'Bearer ' + token})
        with urllib.request.urlopen(req, timeout=30) as response:
            body = json.load(response)
        (PRIVATE / f'{account}-sessions-{kind}.json').write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding='utf-8')
        data = body.get('data')
        if isinstance(data, list):
            summary = [{'recipeTitle': r.get('recipeTitle'), 'status': r.get('status'), 'currentStep': r.get('currentStep')} for r in data]
        elif isinstance(data, dict):
            summary = {'keys': list(data), 'recipeTitle': data.get('recipeTitle'), 'status': data.get('status')}
        else:
            summary = None
        print(json.dumps({'account': account, 'kind': kind, 'success': body.get('success'), 'summary': summary}, ensure_ascii=True))
