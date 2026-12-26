"""Summarize the deployed-browser receipt without counting incomplete flows."""
import argparse
import json
from pathlib import Path
from statistics import median

parser = argparse.ArgumentParser()
parser.add_argument('--browser', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
if args.output.exists():
    raise SystemExit('Output already exists')
report = json.loads(args.browser.read_text(encoding='utf8'))
cases = report['cases']
visible = [c for c in cases if c.get('sourceInViewport') is True and c.get('timingMs')]
strict = [c for c in visible if c.get('matchingYoloBox') is True
          and c.get('unconfirmClearedGraph') is True and c.get('graphRequestsBeforeConfirmation') == 0]
times = [c['timingMs']['machineTotal'] for c in visible]
receipt = {
    'cases': len(cases), 'fullAcceptanceUnder3000ms': sum(c['timingMs']['machineTotal'] < 3000 for c in strict),
    'visibleSourcedResults': len(visible), 'matchingYoloAndVisibleSourceAndUnconfirm': len(strict),
    'visibleSourcedMachineMedianMs': median(times) if times else None,
    'strictMachineMedianMs': median(c['timingMs']['machineTotal'] for c in strict) if strict else None,
    'unconfirmCleared': sum(c.get('unconfirmClearedGraph') is True for c in cases),
    'casesWithNoGraphBeforeConfirmation': sum(c.get('graphRequestsBeforeConfirmation') == 0 for c in cases),
    'visibleCases': {c['id']: c['timingMs'] for c in visible},
    'failures': {c['id']: c['failures'] for c in cases if not c['passed']},
    'scope': 'One deployed UI run on existing images. No deployed revision attestation.',
}
args.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('Deployed cases', len(cases), 'strict visible', len(strict), 'under target', receipt['fullAcceptanceUnder3000ms'])
