"""Summarize a deployed run that times the matching source in the viewport."""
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
cases = json.loads(args.browser.read_text(encoding='utf8'))['cases']
visible = [c for c in cases if c.get('sourceInViewport') is True
           and (c.get('timingMs') or {}).get('machineToVisibleSource') is not None
           and not c.get('errorCategory')]
strict = [c for c in visible if c.get('matchingYoloBox') is True
          and c.get('unconfirmClearedGraph') is True and c.get('graphRequestsBeforeConfirmation') == 0
          and c.get('graphHttp') == 200 and c.get('source') and c.get('firstCandidate')]
times = [c['timingMs']['machineToVisibleSource'] for c in visible]
receipt = {'cases': len(cases), 'visibleSourcedResults': len(visible),
           'strictYoloSourcedUnconfirmed': len(strict),
           'strictUnder3000ms': sum(c['timingMs']['machineToVisibleSource'] < 3000 for c in strict),
           'visibleSourceMachineMedianMs': median(times) if times else None,
           'strictSourceMachineMedianMs': median(c['timingMs']['machineToVisibleSource'] for c in strict) if strict else None,
           'visibleCases': {c['id']: c['timingMs'] for c in visible},
           'scope': 'One additional deployed UI run on existing photos. Source and card were hit-tested in the same frame.'}
args.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print('Source timing:', len(visible), 'visible,', len(strict), 'with matching YOLO and unconfirmation')
