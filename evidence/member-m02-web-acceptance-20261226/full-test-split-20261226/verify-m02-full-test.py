"""Independently recompute the annotation-relative counts in a full-test receipt."""
from pathlib import Path
import argparse
import json

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
args = parser.parse_args()
raw = json.loads((args.directory / 'raw.json').read_text(encoding='utf8'))
summary = json.loads((args.directory / 'summary.json').read_text(encoding='utf8'))
cases = raw['cases']
assert len(cases) == summary['eligibleImages']
assert len({case['sha256'] for case in cases}) == len(cases)
assert raw['checkpointSha256'] == summary['checkpointSha256']

def overlap(a, b):
    x = min(a[2], b[2]) - max(a[0], b[0])
    y = min(a[3], b[3]) - max(a[1], b[1])
    intersection = max(0, x) * max(0, y)
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return intersection / (area(a) + area(b) - intersection)

for label, expected in summary['scores'].items():
    counts = dict.fromkeys(('imageTP', 'imageFP', 'imageFN', 'imageTN', 'boxTP', 'boxFP', 'boxFN'), 0)
    for case in cases:
        truths = [a['box'] for a in case['annotations'] if a['label'] == label]
        predictions = sorted((p for p in case['predictions'] if p['label'] == label), key=lambda p: -p['confidence'])
        key = 'imageTP' if truths and predictions else 'imageFN' if truths else 'imageFP' if predictions else 'imageTN'
        counts[key] += 1
        if case['orientation'] != 1:
            continue
        used = set()
        for pred in predictions:
            available = [(overlap(pred['box'], truth), i) for i, truth in enumerate(truths) if i not in used]
            if available and max(available)[0] >= .5:
                used.add(max(available)[1])
                counts['boxTP'] += 1
            else:
                counts['boxFP'] += 1
        counts['boxFN'] += len(truths) - len(used)
    assert all(expected[key] == value for key, value in counts.items()), (label, counts)
print('Verified counts for', len(summary['scores']), 'classes and', len(cases), 'images')
