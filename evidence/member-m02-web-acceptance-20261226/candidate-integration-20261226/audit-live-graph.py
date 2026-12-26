"""Compare selected public graph records with a read-only live API response."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument('--sources', type=Path, required=True)
parser.add_argument('--targets', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')

url = 'https://desktop-buiavs5.tail3c6ec8.ts.net/api/v1/knowledge/ingredients'
with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=60) as response:
    live = json.load(response)['data']
fields = ('canonicalName', 'name', 'category', 'aliases', 'commonUnits', 'allergenFlags',
          'isCommon', 'substitutions')
by_name = {}
for node in live:
    by_name.setdefault(node.get('canonicalName'), []).append(node)

def compare(records):
    result = []
    for expected in sorted(records.values(), key=lambda n: n['canonicalName']):
        name = expected['canonicalName']
        matches = by_name.get(name, [])
        differences = ([key for key in fields if expected.get(key) != matches[0].get(key)]
                       if len(matches) == 1 else [])
        result.append({'canonicalName': name, 'liveMatches': len(matches), 'differingFields': differences})
    return {'records': len(result),
            'equal': sum(r['liveMatches'] == 1 and not r['differingFields'] for r in result),
            'details': result}

sources = {}
for file in sorted(args.sources.glob('observed-ingredients*.json')):
    for node in json.loads(file.read_text(encoding='utf8'))['ingredients']:
        sources[node['canonicalName']] = node
targets = {n['canonicalName']: n for n in json.loads(args.targets.read_text(encoding='utf8'))['ingredients']}
if not sources or not targets:
    raise SystemExit('No comparison records')
receipt = {
    'recordedUtc': datetime.now(timezone.utc).isoformat(), 'source': url,
    'graphNodes': len(live),
    'graphEdges': sum(len(n.get('substitutions') or []) for n in live),
    'sources': compare(sources), 'targets': compare(targets),
    'scope': 'Selected public metadata only. No deployed revision or full graph integrity attestation.'
}
args.output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('Graph nodes', receipt['graphNodes'], 'edges', receipt['graphEdges'],
      'source matches', receipt['sources']['equal'], '/', receipt['sources']['records'],
      'target matches', receipt['targets']['equal'], '/', receipt['targets']['records'])
