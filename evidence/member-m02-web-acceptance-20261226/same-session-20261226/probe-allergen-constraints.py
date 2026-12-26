"""Read-only deployed graph checks. Supply authorized test credentials in the environment."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import json
import os
import urllib.error
import urllib.request

base = os.environ['M02_LIVE_URL'].rstrip('/')
if urlparse(base).scheme != 'https' and urlparse(base).hostname not in ('localhost', '127.0.0.1'):
    raise SystemExit('Use HTTPS or a local development server')


def post(route, data, token=None):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(base + route, data=json.dumps(data).encode(), headers=headers, method='POST')
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.status, json.load(response)


_, login = post('/api/v1/auth/login', {
    'emailOrUsername': os.environ['M02_TEST_USER'], 'password': os.environ['M02_TEST_PASSWORD'],
})
token = login.get('data', {}).get('accessToken')
if not token:
    raise SystemExit('Test login did not return a token')

cases = []
for ingredient in ('chicken', 'rice'):
    for constraint in (None, 'soy', 'peanut', 'milk'):
        status, body = post('/api/photo-intelligence/photo-substitutions', {
            'ingredientToReplace': ingredient, 'dishName': '', 'dishIngredients': [ingredient],
            'allergenConstraints': [constraint] if constraint else [], 'dietaryConstraints': [],
        }, token)
        result = body.get('data') or {}
        candidates = [c.get('alternative') for c in result.get('candidates') or []]
        applied = result.get('allergenConstraints') or []
        passed = status == 200 and body.get('success') is True
        if constraint:
            passed = passed and constraint in applied and not candidates and result.get('status') in (
                'constraint_evidence_incomplete', 'no_candidates_after_filter',
            )
        cases.append({'ingredient': ingredient, 'requestedConstraint': constraint, 'http': status,
                      'status': result.get('status'), 'appliedConstraints': applied, 'candidates': candidates,
                      'withheldCount': result.get('withheldCount'), 'blockedCount': result.get('blockedCount'),
                      'passed': bool(passed)})

report = {'recordedUtc': datetime.now(timezone.utc).isoformat(),
          'scope': 'Read-only API requests with explicit constraints. No profile changes or food-safety validation.',
          'cases': cases, 'passed': all(c['passed'] for c in cases)}
Path(__file__).with_name('allergen-constraints-20261226.json').write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print(json.dumps({'passed': report['passed'], 'cases': [
    {k: c[k] for k in ('ingredient', 'requestedConstraint', 'status', 'passed')} for c in cases
]}))
if not report['passed']:
    raise SystemExit(1)
