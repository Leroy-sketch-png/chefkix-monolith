"""Capture only the public graph fields needed by the source-binding regression test."""
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import urllib.request

URL = 'https://desktop-buiavs5.tail3c6ec8.ts.net/api/v1/knowledge/ingredients'
NAMES = {'bell pepper', 'eggs', 'ginger', 'lemon', 'mushrooms', 'onion', 'salmon', 'shrimp', 'spinach', 'tofu'}
FIELDS = ('canonicalName', 'name', 'category', 'aliases', 'commonUnits', 'allergenFlags', 'isCommon', 'substitutions')

if len(sys.argv) != 2:
    raise SystemExit('Pass an output path')
with urllib.request.urlopen(urllib.request.Request(URL, headers={'Cache-Control': 'no-cache'}), timeout=60) as response:
    ingredients = json.load(response)['data']
selected = [{field: item.get(field) for field in FIELDS} for item in ingredients if item.get('canonicalName') in NAMES]
if {item['canonicalName'] for item in selected} != NAMES or len(selected) != len(NAMES):
    raise SystemExit('Expected source identities are missing or ambiguous')
out = Path(sys.argv[1])
out.parent.mkdir(parents=True, exist_ok=True)
with out.open('x', encoding='utf-8') as stream:
    json.dump({'capturedUtc': datetime.now(timezone.utc).isoformat(), 'source': URL,
               'scope': 'Public source metadata only; no image, profile, or deployment attestation.',
               'ingredients': selected}, stream, indent=2, ensure_ascii=False)
    stream.write('\n')
