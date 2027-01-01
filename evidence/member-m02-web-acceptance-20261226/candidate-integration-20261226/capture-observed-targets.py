"""Capture only public graph identities needed by the observed source records."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('--source-fixtures', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
url = 'https://desktop-buiavs5.tail3c6ec8.ts.net/api/v1/knowledge/ingredients'
request = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
with urllib.request.urlopen(request, timeout=60) as response:
    live = json.load(response)['data']
fields = ('canonicalName', 'name', 'category', 'aliases', 'commonUnits', 'allergenFlags', 'isCommon', 'substitutions')
def norm(value):
    return ' '.join((value or '').casefold().split())
sources = {}
for file in sorted(args.source_fixtures.glob('observed-ingredients*.json')):
    for node in json.loads(file.read_text(encoding='utf8'))['ingredients']:
        sources[node['canonicalName']] = node
index = {}
for node in live:
    for key in {norm(node.get('canonicalName')), norm(node.get('name')), *(norm(a) for a in node.get('aliases') or [])}:
        if key:
            index.setdefault(key, {})[node['canonicalName']] = node
targets, unresolved = {}, []
for node in sources.values():
    for edge in node.get('substitutions') or []:
        name = edge.get('alternative')
        matches = index.get(norm(name), {})
        if not matches:
            unresolved.append(name)
        for key, target in matches.items():
            if key not in sources:
                targets[key] = {field: target.get(field) for field in fields}
receipt = {'capturedUtc': datetime.now(timezone.utc).isoformat(), 'source': url,
           'scope': 'Public target metadata only. Exact name or alias matches for the observed source fixtures.',
           'ingredients': [targets[k] for k in sorted(targets)], 'unresolvedNames': sorted(set(unresolved))}
args.output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('Captured', len(targets), 'target records; unresolved names', len(set(unresolved)))
