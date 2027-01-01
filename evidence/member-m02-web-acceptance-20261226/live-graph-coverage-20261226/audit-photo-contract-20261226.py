"""Read-only deployed graph-contract diagnostic for the 30 detector class names.

No image inference or UI is exercised. Credentials are supplied only in the environment.
The prospective source gate follows FE PR #104, not necessarily the deployed frontend.
"""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
import json
import os
import time
import urllib.request

BASE = 'https://desktop-buiavs5.tail3c6ec8.ts.net'
CLASSES = ('apple', 'banana', 'beef', 'bell pepper', 'cabbage', 'carrot', 'chicken',
           'chili', 'crab', 'egg', 'eggplant', 'garlic', 'ginger', 'jalapeno', 'kiwi',
           'lemon', 'lettuce', 'mango', 'mushroom', 'onion', 'oyster', 'pea', 'pork',
           'potato', 'rice', 'salmon', 'shrimp', 'spinach', 'tofu', 'tomato')
OUT = Path(__file__).with_name('photo-contract-20261226.json')


def post(path, body, token=None):
    headers = {'Content-Type': 'application/json', 'Cache-Control': 'no-cache'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(BASE + path, json.dumps(body).encode(), headers, method='POST')
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def valid_source(source):
    try:
        url = urlsplit(source.get('url') or '')
        return (url.scheme == 'https' and bool(url.hostname) and bool((source.get('title') or '').strip())
                and source.get('kind') in ('SUBSTITUTION_GUIDE', 'RECIPE_EXAMPLE'))
    except (ValueError, AttributeError):
        return False


def main():
    user, password = os.environ.get('M02_TEST_USER'), os.environ.get('M02_TEST_PASSWORD')
    if not user or not password:
        raise SystemExit('Set M02_TEST_USER and M02_TEST_PASSWORD in the environment')
    login = post('/api/v1/auth/login', {'emailOrUsername': user, 'password': password})
    token = (login.get('data') or {}).get('accessToken')
    if not login.get('success') or not token:
        raise SystemExit('Authentication failed')
    rows = []
    for name in CLASSES:
        request = {'ingredientToReplace': name, 'dishName': '', 'dishIngredients': [name],
                   'allergenConstraints': [], 'dietaryConstraints': []}
        try:
            response = post('/api/photo-intelligence/photo-substitutions', request, token)
            data = response.get('data') or {}
            candidates = []
            for candidate in data.get('candidates') or []:
                sources = [s for s in candidate.get('contextSources') or [] if valid_source(s)]
                resolved = candidate.get('targetResolved') is True
                candidates.append({'alternative': candidate.get('alternative'), 'targetResolved': resolved,
                                   'sourceGateEligible': resolved and bool(sources),
                                   'sources': [{'kind': s['kind'], 'title': s['title'], 'url': s['url']}
                                               for s in sources]})
            rows.append({'class': name, 'success': bool(response.get('success')), 'status': data.get('status'),
                         'withheldCount': data.get('withheldCount'), 'blockedCount': data.get('blockedCount'),
                         'candidates': candidates})
        except HTTPError as exc:
            rows.append({'class': name, 'httpError': exc.code})
            if exc.code in (401, 403, 429):
                break
        except (URLError, TimeoutError, ValueError) as exc:
            rows.append({'class': name, 'errorType': type(exc).__name__})
        time.sleep(0.35)
    summary = {
        'plannedClasses': len(CLASSES), 'queriedClasses': len(rows),
        'statusCounts': dict(Counter(row.get('status', 'request_error') for row in rows)),
        'classesWithResolvedCandidate': sum(any(c['targetResolved'] for c in row.get('candidates', [])) for row in rows),
        'classesWithSourceGateCandidate': sum(any(c['sourceGateEligible'] for c in row.get('candidates', [])) for row in rows),
        'resolvedCandidates': sum(c['targetResolved'] for row in rows for c in row.get('candidates', [])),
        'sourceGateCandidates': sum(c['sourceGateEligible'] for row in rows for c in row.get('candidates', [])),
    }
    report = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'base': BASE,
              'scope': 'Authenticated read-only graph API diagnostic. One class per request, no photo or UI; '
                       'empty requested constraints, saved profile may still apply. Source gate models FE PR #104. '
                       'No deployment revision attestation or proof of recipe fit, safety, or latency.',
              'summary': summary, 'classes': rows}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
