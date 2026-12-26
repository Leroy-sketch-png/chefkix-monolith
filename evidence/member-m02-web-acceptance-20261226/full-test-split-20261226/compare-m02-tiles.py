"""Score fixed crop experiments against the same frozen annotations."""
from pathlib import Path
import argparse
import json
import statistics

parser = argparse.ArgumentParser()
parser.add_argument('--reference-run', type=Path, required=True)
parser.add_argument('--tiles-run', type=Path, required=True)
args = parser.parse_args()
reference = json.loads((args.reference_run / 'raw.json').read_text(encoding='utf8'))
summary = json.loads((args.reference_run / 'summary.json').read_text(encoding='utf8'))
labels = sorted(summary['scores'])

def overlap(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union > 0 else 0

def add_rates(counts):
    for level in ('image', 'box'):
        tp, fp, fn = (counts[level + key] for key in ('TP', 'FP', 'FN'))
        counts[level + 'Precision'] = round(tp/(tp+fp), 4) if tp+fp else None
        counts[level + 'Recall'] = round(tp/(tp+fn), 4) if tp+fn else None
    return counts

def score(cases):
    scores = {label: dict.fromkeys(('imageTP', 'imageFP', 'imageFN', 'imageTN',
                                     'boxTP', 'boxFP', 'boxFN'), 0) for label in labels}
    for case in cases:
        for label, counts in scores.items():
            truths = [a['box'] for a in case['annotations'] if a['label'] == label]
            preds = sorted((p for p in case['predictions'] if p['label'] == label), key=lambda p: -p['confidence'])
            counts['image' + ('TP' if truths and preds else 'FN' if truths else 'FP' if preds else 'TN')] += 1
            if case['orientation'] != 1:
                continue
            remaining = list(truths)
            for pred in preds:
                overlaps = [overlap(pred['box'], truth) for truth in remaining]
                best = max(range(len(overlaps)), key=overlaps.__getitem__) if overlaps else None
                if best is not None and overlaps[best] >= .5:
                    counts['boxTP'] += 1
                    remaining.pop(best)
                else:
                    counts['boxFP'] += 1
            counts['boxFN'] += len(remaining)
    keys = ('imageTP', 'imageFP', 'imageFN', 'imageTN', 'boxTP', 'boxFP', 'boxFN')
    micro = {key: sum(c[key] for c in scores.values()) for key in keys}
    return {'micro': add_rates(micro), 'byClass': {k: add_rates(v) for k, v in scores.items()},
            'inferenceMsMedian': round(statistics.median(c['inferenceMs'] for c in cases), 2)}

frozen = {c['id']: (c['sha256'], c['annotations'], c['orientation']) for c in reference['cases']}
results = {}
for name in ('full', 'combined'):
    raw = json.loads((args.tiles_run / (name + '.json')).read_text(encoding='utf8'))
    assert raw['checkpointSha256'] == reference['checkpointSha256']
    assert len(raw['cases']) == len(frozen)
    assert {c['id']: (c['sha256'], c['annotations'], c['orientation']) for c in raw['cases']} == frozen
    results[name] = score(raw['cases'])
results['scope'] = ('Exploratory full-frame plus four 60%-size overlapping crops, class-aware NMS IoU > 0.5. '
                    'Confidence 0.20, box IoU 0.50. Annotation-relative only; not an independent cohort. '
                    'Combined time includes the full frame, crops and NMS. No UI latency measured.')
(args.tiles_run / 'comparison.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf8')
print(json.dumps({name: {'micro': results[name]['micro'], 'inferenceMsMedian': results[name]['inferenceMsMedian']}
                  for name in ('full', 'combined')}))
