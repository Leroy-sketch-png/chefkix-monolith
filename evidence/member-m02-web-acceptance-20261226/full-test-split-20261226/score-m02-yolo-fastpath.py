"""Explore fixed YOLO-only selection thresholds on the frozen annotated images.

This does not compare with the private guard or establish real-world accuracy.
"""
from pathlib import Path
import argparse
import json

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
parser.add_argument('--output', type=Path)
args = parser.parse_args()
raw = json.loads((args.directory / 'raw.json').read_text(encoding='utf8'))
summary = json.loads((args.directory / 'summary.json').read_text(encoding='utf8'))
mapped = set(summary['scores'])

def overlap(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0

results = []
for threshold in (.55, .70, .80, .90):
    selected = label_matches = box_matches = unmapped_top = 0
    for case in raw['cases']:
        best = {}
        for pred in sorted(case['predictions'], key=lambda p: -p['confidence']):
            best.setdefault(pred['label'], pred)
        ranked = sorted(best.values(), key=lambda p: -p['confidence'])
        if not ranked or ranked[0]['confidence'] < threshold:
            continue
        if len(ranked) > 1 and ranked[0]['confidence'] - ranked[1]['confidence'] < .12:
            continue
        pred = ranked[0]
        if pred['label'] not in mapped:
            unmapped_top += 1
            continue
        selected += 1
        truths = [a for a in case['annotations'] if a['label'] == pred['label']]
        label_matches += bool(truths)
        box_matches += any(overlap(a['box'], pred['box']) >= .5 for a in truths)
    results.append({'threshold': threshold, 'selectedMapped': selected, 'labelMatches': label_matches,
                    'boxMatchesAtIoU50': box_matches, 'unmappedTop': unmapped_top})

report = {'images': len(raw['cases']), 'minimumClassMargin': .12, 'results': results,
          'scope': 'Exploratory annotation-relative top-class selection. Unmapped top classes are excluded from scoring. '
                   'Missing annotations are not verified absence. No private-guard or UI comparison was made.'}
rendered = json.dumps(report, indent=2) + '\n'
if args.output:
    args.output.write_text(rendered, encoding='utf8')
print(rendered, end='')
