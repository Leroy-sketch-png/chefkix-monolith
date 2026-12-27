"""Summarize the unmocked browser receipts without imputing failed timings."""
from pathlib import Path
import argparse
import json
import statistics

parser = argparse.ArgumentParser()
parser.add_argument('--selection', type=Path, required=True)
parser.add_argument('--receipt', type=Path, required=True)
parser.add_argument('--output', type=Path)
args = parser.parse_args()
selected = json.loads(args.selection.read_text(encoding='utf8'))['cases']
receipt = json.loads(args.receipt.read_text(encoding='utf8'))
cases = receipt['cases']
assert len(cases) == len(selected)
assert len({c['id'] for c in cases}) == len(cases)
assert {(c['id'], c['imageSha256']) for c in cases} == {(c['id'], c['sha256']) for c in selected}
timed = [c['timingMs'] for c in cases if 'timingMs' in c]
source_visible = [c for c in cases if c.get('sourceInViewport') and c.get('firstCandidate') and c.get('source')]
complete = [c for c in source_visible if c.get('matchingYoloBox') and c.get('unconfirmClearedGraph')]
summary = {
    'cases': len(cases),
    'classes': len({c['label'] for c in cases}),
    'realDetectionResponses': sum(c.get('detectionHttp') == 200 and c.get('detectorSource') == 'real' for c in cases),
    'matchingYoloBox': sum(c.get('matchingYoloBox') is True for c in cases),
    'noGraphBeforeConfirmation': sum(c.get('graphRequestsBeforeConfirmation') == 0 for c in cases),
    'sourceAndTitleInViewport': len(source_visible),
    'unconfirmClearedGraph': sum(c.get('unconfirmClearedGraph') is True for c in cases),
    'matchingBoxSourceAndUnconfirm': len(complete),
    'timedVisibleResults': len(timed),
    'machineTotalMsMedian': statistics.median(t['machineTotal'] for t in timed) if timed else None,
    'confirmationWaitMsMedian': statistics.median(t['confirmationWait'] for t in timed) if timed else None,
    'under3000Ms': sum(t['machineTotal'] < 3000 for t in timed),
    'allAssertionsPassed': sum(c.get('passed') is True for c in cases),
    'failureReasons': {reason: sum(reason in c['failures'] for c in cases)
                       for reason in sorted({f for c in cases for f in c['failures']})},
    'scope': 'Existing, annotation-selected photos. Timings include only rendered results; failures are not assigned a latency. No deployment revision attestation.'
}
rendered = json.dumps(summary, indent=2) + '\n'
if args.output:
    args.output.write_text(rendered, encoding='utf8')
print(rendered, end='')
