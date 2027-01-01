"""Read-only graph boundary checks against the authorized deployed test site."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import urllib.error
import urllib.request

base = os.environ['M02_LIVE_URL'].rstrip('/')
if not base.startswith('https://'):
    raise SystemExit('HTTPS deployment required')

def post(route, payload, token=None):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(base + route, data=json.dumps(payload).encode(), headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.status, json.load(response)

status, login = post('/api/v1/auth/login', {'emailOrUsername': os.environ['M02_TEST_USER'],
                                           'password': os.environ['M02_TEST_PASSWORD']})
token = (login.get('data') or {}).get('accessToken')
if status != 200 or not token:
    raise SystemExit('Test login failed')

rows = []
for ingredient in ('chicken', 'rice', 'tofu', 'garlic', 'banana', 'tomato', 'lemon', 'butter'):
    for constraint in (None, 'soy', 'peanut', 'milk'):
        try:
            http, body = post('/api/photo-intelligence/photo-substitutions', {
                'ingredientToReplace': ingredient, 'dishName': '', 'dishIngredients': [ingredient],
                'allergenConstraints': [constraint] if constraint else [], 'dietaryConstraints': [],
            }, token)
            data = body.get('data') or {}
            candidates = data.get('candidates') or []
            rows.append({'ingredient': ingredient, 'constraint': constraint, 'http': http,
                         'status': data.get('status'), 'withheldCount': data.get('withheldCount'),
                         'blockedCount': data.get('blockedCount'), 'candidateCount': len(candidates),
                         'constraintWithheld': not candidates if constraint else None})
        except (urllib.error.URLError, TimeoutError) as exc:
            rows.append({'ingredient': ingredient, 'constraint': constraint, 'error': type(exc).__name__})
report = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'origin': base,
          'scope': 'Read-only explicit graph requests. No profile was changed. Does not establish allergy safety.',
          'cases': rows}
out = Path(__file__).with_name('live-allergen-boundaries-20261226.json')
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
constrained = [r for r in rows if r.get('constraint')]
print(json.dumps({'requests': len(rows), 'constrained': len(constrained),
                  'withheld': sum(r.get('constraintWithheld') is True for r in constrained),
                  'errors': sum('error' in r for r in rows)}))
