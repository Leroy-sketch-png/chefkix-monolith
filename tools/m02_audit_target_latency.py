"""Audit M-02 latency for the selected ingredient and returned graph source.

Historical receipts without a graph source remain unverified. This audit does
not establish culinary suitability or allergen safety.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from statistics import median

from m02_record_browser_run import convert, load_labels
from m02_outcome_recorder import SUPPORTED_CLASSES


def canonical(value):
    return value.strip().lower() if isinstance(value, str) else None


def distribution(values):
    if not values:
        return {'n': 0, 'median_ms': None, 'p95_ms': None, 'min_ms': None, 'max_ms': None}
    ordered = sorted(values)
    return {'n': len(values), 'median_ms': median(ordered),
            'p95_ms': ordered[math.ceil(0.95 * len(ordered)) - 1],
            'min_ms': ordered[0], 'max_ms': ordered[-1]}


def audit(run):
    # Reuse the pinned cohort, image and outcome validation before scoring.
    convert(run)
    labels = load_labels()
    rows = []
    for case in run['browser']['cases']:
        truth = labels[case['caseId']][1]
        selected = canonical(case.get('label'))
        graph_source = canonical(case.get('graphSourceIngredient'))
        predicted = set(case.get('predictedClasses', []))
        visible = case['outcome'] == 'suggestion_visible'
        selected_supported = (selected in SUPPORTED_CLASSES and truth.get(selected) == 'PRESENT'
                              and selected in predicted and not case.get('recoveryMethod'))
        if not visible:
            disposition = 'no_visible_substitute'
        elif not selected_supported:
            disposition = 'selected_target_unverified'
        elif not graph_source:
            disposition = 'graph_source_unrecorded'
        elif graph_source != selected:
            disposition = 'graph_source_mismatch'
        else:
            disposition = 'target_and_graph_source_match'
        timing = case.get('viewportTiming') or {}
        wall = timing.get('firstViewportVisibleMs') if visible else None
        machine = timing.get('estimatedMachineVisibleMs') if visible else None
        if wall is not None and (isinstance(wall, bool) or not isinstance(wall, (int, float))
                                 or not math.isfinite(wall) or wall < 0 or wall < machine):
            raise ValueError('invalid viewport duration')
        rows.append({'case_id': case['caseId'], 'profile': case['profile'], 'outcome': case['outcome'],
                     'disposition': disposition, 'selected_target_supported': selected_supported if visible else False,
                     'estimated_machine_visible_ms': machine, 'viewport_visible_ms': wall,
                     'automated_scroll': timing.get('automatedScroll') if visible else None})
    groups = {}
    for profile in ('empty', 'peanuts'):
        group = [r for r in rows if r['profile'] == profile]
        matches = [r for r in group if r['disposition'] == 'target_and_graph_source_match']
        times = [r['estimated_machine_visible_ms'] for r in matches]
        groups[profile] = {'attempts': len(group), 'outcomes': dict(Counter(r['outcome'] for r in group)),
                           'dispositions': dict(Counter(r['disposition'] for r in group)),
                           'strict_matches_under_3000_ms': sum(t < 3000 for t in times),
                           'strict_matches_at_or_above_3000_ms': sum(t >= 3000 for t in times),
                           'strict_match_machine_time': distribution(times),
                           'strict_match_viewport_time_including_automation': distribution([
                               r['viewport_visible_ms'] for r in matches if r['viewport_visible_ms'] is not None]),
                           'strict_matches_with_automated_scroll': sum(r['automated_scroll'] is True for r in matches)}
    return {'scope': 'Local diagnostic only. Strict matches require selected label, frozen truth, detection and returned graph source to agree. No suitability or safety claim. P95 uses nearest rank.',
            'profiles': groups, 'cases': rows}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = args.input.read_bytes()
    result = audit(json.loads(raw))
    result['input_sha256'] = hashlib.sha256(raw).hexdigest()
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
