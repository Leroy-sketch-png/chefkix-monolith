"""Score the locked M-02 bounded diagnostic at image/class presence level."""
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / 'frozen-manifest.csv'
RUN = ROOT / 'detector-run.json'
SUMMARY = ROOT / 'scored-summary.json'
METRICS = ROOT / 'class-metrics.csv'
CASES = ROOT / 'per-case-results.csv'
TARGET_CLASSES = ('lemon', 'chicken', 'rice')


def nearest_rank(values, percentile):
    ordered = sorted(values)
    if not ordered:
        return None
    index = max(0, math.ceil(percentile * len(ordered)) - 1)
    return ordered[index]


def stat_block(values):
    return {
        'n': len(values),
        'min_ms': min(values) if values else None,
        'median_ms': statistics.median(values) if values else None,
        'p95_nearest_rank_ms': nearest_rank(values, .95),
        'max_ms': max(values) if values else None,
    }


def main():
    with MANIFEST.open(encoding='utf-8-sig', newline='') as f:
        cases = sorted(csv.DictReader(f), key=lambda row: int(row['run_order']))
    run = json.loads(RUN.read_text(encoding='utf-8-sig'))
    predictions = {r['case_id']: r for r in run['records']}
    if set(predictions) != {c['case_id'] for c in cases}:
        raise SystemExit('case_ids_do_not_match_locked_manifest')
    rows = []
    metrics = []
    per_case_by_id = {}
    for case in cases:
        result = predictions[case['case_id']]
        if result['image_sha256'] != case['sha256']:
            raise SystemExit(f"input_sha_mismatch:{case['case_id']}")
        truth_map = json.loads(case['all_30_supported_class_truth_json'])
        names = [d['name'] for d in result.get('detections', [])]
        target_detected = (case['target_class'] in names) if case['target_class'] in TARGET_CLASSES else None
        non_target = sorted({name for name in names if name != case['target_class']}) if case['target_class'] in TARGET_CLASSES else sorted(set(names))
        row = {
            'run_order': case['run_order'], 'case_id': case['case_id'], 'file': case['file'],
            'case_role': case['case_role'], 'target_class': case['target_class'],
            'target_truth': case['target_truth'], 'target_detected': target_detected,
            'http_status': result['status'], 'detector_outcome': result['detector_outcome'],
            'request_elapsed_ms': result['request_elapsed_ms'],
            'detector_internal_total_ms': (result.get('meta') or {}).get('speed', {}).get('total_ms'),
            'raw_box_count': len(result.get('detections', [])),
            'detections_json': json.dumps(result.get('detections', []), ensure_ascii=False, separators=(',', ':')),
            'non_target_predicted_classes': ';'.join(non_target),
            'all_30_supported_truth_json': json.dumps(truth_map, ensure_ascii=False, separators=(',', ':')),
        }
        rows.append(row)
        per_case_by_id[case['case_id']] = row
    for class_name in TARGET_CLASSES:
        tp = fp = fn = tn = 0
        for case in cases:
            truth = json.loads(case['all_30_supported_class_truth_json'])[class_name] == 'PRESENT'
            result = predictions[case['case_id']]
            predicted = any(d['name'] == class_name and d['confidence'] >= run['threshold'] for d in result.get('detections', []))
            if truth and predicted: tp += 1
            elif truth and not predicted: fn += 1
            elif not truth and predicted: fp += 1
            else: tn += 1
        metrics.append({
            'class_name': class_name, 'images': len(cases), 'positive_images': tp + fn,
            'negative_images': fp + tn, 'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'precision': (tp / (tp + fp)) if tp + fp else None,
            'recall': (tp / (tp + fn)) if tp + fn else None,
            'status': 'DESCRIPTIVE_ONLY',
        })
    request_times = [float(r['request_elapsed_ms']) for r in run['records'] if r.get('request_elapsed_ms') is not None]
    internal_times = [float((r.get('meta') or {}).get('speed', {}).get('total_ms')) for r in run['records'] if (r.get('meta') or {}).get('speed', {}).get('total_ms') is not None]
    raw_box_counts = Counter(d['name'] for r in run['records'] for d in r.get('detections', []))
    image_class_counts = Counter((r['case_id'],d['name']) for r in run['records'] for d in r.get('detections', []))
    controls = [r for r in run['records'] if r['case_id'].startswith(('NEG-', 'OOS-'))]
    controls_with_any = sum(bool(r.get('detections')) for r in controls)
    positive_cases_with_non_target = []
    for case in cases:
        if case['case_role'] != 'positive':
            continue
        row = per_case_by_id[case['case_id']]
        if row['non_target_predicted_classes']:
            positive_cases_with_non_target.append(case['case_id'])
    summary = {
        'protocol': 'M-02 bounded integrated-pipeline diagnostic; descriptive, not a full 30-class evaluation',
        'run_started_at_utc': run['run_started_at_utc'],
        'run_finished_at_utc': run['run_finished_at_utc'],
        'manifest_sha256': run['manifest_sha256'],
        'checkpoint_sha256': '06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f',
        'confidence_threshold': run['threshold'],
        'attempts': len(run['records']),
        'http_status_counts': dict(sorted(Counter(str(r['status']) for r in run['records']).items())),
        'outcome_counts': run['outcome_counts'],
        'request_elapsed': stat_block(request_times),
        'detector_internal_elapsed': stat_block(internal_times),
        'target_class_metrics': metrics,
        'raw_box_count': sum(raw_box_counts.values()),
        'unique_image_class_predictions': len(image_class_counts),
        'raw_box_counts_by_class': dict(sorted(raw_box_counts.items())),
        'positive_cases_with_any_non_target_class_prediction': positive_cases_with_non_target,
        'control_cases': len(controls),
        'control_cases_with_any_prediction': controls_with_any,
        'control_any_prediction_fraction': controls_with_any / len(controls) if controls else None,
        'limitations': [
            'Only three positive images per scoped class; not a population accuracy estimate.',
            'Images were selected from permissively licensed Wikimedia Commons pages; not original camera captures or the prospective 30-class cohort.',
            'Labels were frozen by assistant visual review and source-page cross-check; no independent human adjudication.',
            'Detector API timing excludes FE rendering, confirmation taps, graph call, allergen profile and user-visible waiting.',
            'Non-target class predictions are scored as false for these single-target images; raw boxes are retained and duplicate boxes count once per image/class for the presence metrics.',
        ],
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with METRICS.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(metrics[0]))
        writer.writeheader(); writer.writerows(metrics)
    with CASES.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps({
        'scored_summary': str(SUMMARY),
        'metrics': metrics,
        'request_elapsed': summary['request_elapsed'],
        'detector_internal_elapsed': summary['detector_internal_elapsed'],
        'control_cases_with_any_prediction': f"{controls_with_any}/{len(controls)}",
        'positive_cases_with_non_target_class_predictions': positive_cases_with_non_target,
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
