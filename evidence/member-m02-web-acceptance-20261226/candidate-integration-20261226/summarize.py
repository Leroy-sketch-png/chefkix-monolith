"""Summarize functional and timing results without counting failed photo flows as passes."""
import argparse
import json
from pathlib import Path
from statistics import median

parser = argparse.ArgumentParser()
parser.add_argument('--receipts', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')

summary = {}
for name in ('seed', 'snapshot', 'snapshot-targets'):
    report = json.loads((args.receipts / ('browser-results-' + name + '.json')).read_text(encoding='utf8'))
    cases = report['cases']
    photos = [c for c in cases if c['scenario'] == 'suggestion']
    valid = [c for c in photos if c['passed'] and c.get('sourceInViewport') is True
             and c.get('unconfirmCleared') is True and c.get('timingMs') is not None
             and any(d.get('name', '').casefold() == c['label'].casefold() and d.get('matchingYoloBox')
                     for d in c.get('methods', []))]
    times = [c['timingMs']['machineTotal'] for c in valid]
    waits = [c['timingMs']['confirmationWait'] for c in valid]
    summary[name] = {
        'cases': len(cases), 'functionalPass': sum(c['passed'] for c in cases),
        'photoCases': len(photos), 'acceptedPhotoCasesWithTiming': len(valid),
        'acceptedPhotoUnder3000ms': sum(t < 3000 for t in times),
        'acceptedPhotoMachineMedianMs': median(times) if times else None,
        'confirmationWaitMedianMs': median(waits) if waits else None,
        'acceptedPhotoTimesMs': {c['id']: c['timingMs']['machineTotal'] for c in valid},
        'failedCases': {c['id']: c['failures'] for c in cases if not c['passed']},
    }
args.output.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf8')
print(json.dumps(summary, indent=2))
