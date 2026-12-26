"""Read-only authenticated graph controls. Never records account or token data."""
from datetime import datetime, timezone
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
base = 'https://desktop-buiavs5.tail3c6ec8.ts.net'

def post(route, payload, token=None):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = Request(base + route, data=json.dumps(payload).encode(), headers=headers, method='POST')
    with urlopen(request, timeout=90) as response:
        return response.status, json.load(response)

status, login = post('/api/v1/auth/login', {
    'emailOrUsername': os.environ['M02_TEST_USER'], 'password': os.environ['M02_TEST_PASSWORD'],
})
token = (login.get('data') or {}).get('accessToken')
if status != 200 or not token:
    raise SystemExit('Test login failed')
cases = []
for name, source, dish, allergens in [
    ('chicken-soy', 'chicken', ['chicken'], ['soy']),
    ('rice-soy', 'rice', ['rice'], ['soy']),
    ('unknown-source', 'unsupported m02 ingredient', ['unsupported m02 ingredient'], []),
    ('source-not-in-dish', 'chicken', ['rice'], []),
]:
    status, body = post('/api/photo-intelligence/photo-substitutions', {
        'ingredientToReplace': source, 'dishName': '', 'dishIngredients': dish,
        'allergenConstraints': allergens, 'dietaryConstraints': [],
    }, token)
    result = body.get('data') or {}
    candidates = result.get('candidates') or []
    constraint_returned = all(a in (result.get('allergenConstraints') or []) for a in allergens)
    expected = (not candidates and constraint_returned and
                (result.get('status') in ('constraint_evidence_incomplete', 'no_candidates_after_filter',
                                          'allergen_profile_unavailable') if allergens else
                 result.get('status') == ('source_not_in_graph' if name == 'unknown-source'
                                          else 'ingredient_not_in_dish')))
    cases.append({'id': name, 'http': status, 'status': result.get('status'),
                  'requestedConstraintReturned': constraint_returned, 'candidateCount': len(candidates),
                  'withheldCount': result.get('withheldCount'), 'blockedCount': result.get('blockedCount'),
                  'passed': status == 200 and expected})
receipt = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'origin': base,
           'scope': 'Authenticated read-only API controls with explicit constraints. No saved profile mutation or clinical safety claim.',
           'cases': cases, 'passed': all(c['passed'] for c in cases)}
args.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('Graph controls', sum(c['passed'] for c in cases), '/', len(cases))
if not receipt['passed']:
    raise SystemExit(1)
