"""Convert a pinned local browser run to the allowlisted M-02 outcome recorder."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from m02_outcome_recorder import SUPPORTED_CLASSES, record_attempt, summarize

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = {
    'm02-baseline-20261214': '03e03577b32d6006f69bc7ae3e9f78020ba1df2052f37b5c88572eb0451d9e6a',
    'm02-supplement-20261215': '1da2201386e0143a6a724540662db31f8c31c35f5074fdefcd016d45a99bf18a',
}
WITHHELD = {'constraint_evidence_incomplete', 'allergen_profile_unavailable', 'no_candidates_after_filter'}
NO_SUGGESTION = {'no_candidate', 'wrong_or_out_of_scope', 'source_not_in_graph', 'no_graph_edges',
                 'ambiguous_source', 'ingredient_not_in_dish'}


def load_labels():
    labels = {}
    for directory, expected_hash in MANIFESTS.items():
        path = ROOT / 'evidence' / directory / 'frozen-manifest.csv'
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
            raise ValueError('manifest hash mismatch')
        with path.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                if row['case_id'] in labels:
                    raise ValueError('duplicate case ID')
                if row.get('all_30_supported_class_truth_json'):
                    truth = json.loads(row['all_30_supported_class_truth_json'])
                    if set(truth) != SUPPORTED_CLASSES or set(truth.values()) - {'PRESENT', 'ABSENT', 'UNKNOWN'}:
                        raise ValueError('invalid full label manifest')
                else:
                    present = set(filter(None, row['expected_present_supported_classes'].split(';')))
                    if present - SUPPORTED_CLASSES:
                        raise ValueError('invalid present-only manifest')
                    truth = {name: 'PRESENT' if name in present else 'UNKNOWN' for name in SUPPORTED_CLASSES}
                labels[row['case_id']] = (row['sha256'], truth, row.get('case_role') == 'oos_control')
    return labels


def convert(run):
    browser = run['browser']
    if browser.get('fullCohort') is not True or browser.get('retryIds'):
        raise ValueError('a full cohort run is required')
    labels = load_labels()
    cases = browser['cases']
    if len(cases) != len(labels) + 1 or {c['caseId'] for c in cases if c['profile'] == 'empty'} != set(labels):
        raise ValueError('incomplete or duplicate cohort')
    records, seen = [], set()
    for case in cases:
        key = (case['caseId'], case['profile'])
        if key in seen or key[1] not in {'empty', 'peanuts'} or case.get('recoveryMethod'):
            raise ValueError('duplicate, unsupported profile, or recovery attempt')
        seen.add(key)
        image_hash, truth, oos = labels[key[0]]
        if case['imageSha256'] != image_hash:
            raise ValueError('image pin or detector observations missing')
        outcome = case['outcome']
        if 'predictedClasses' not in case and outcome not in {'error', 'timeout'}:
            raise ValueError('detector observations missing')
        kind, count, error = None, 0, None
        if outcome == 'suggestion_visible':
            timing = (case.get('viewportTiming') or {}).get('estimatedMachineVisibleMs')
            if not isinstance(timing, (int, float)) or not case.get('candidates'):
                raise ValueError('visible substitute lacks measured timing or candidates')
            kind, count = 'substitute', len(case['candidates'])
        elif outcome in WITHHELD:
            outcome, timing = 'withheld', case.get('terminalVisibleMs')
        elif outcome in NO_SUGGESTION:
            outcome, timing = 'no_suggestion', case.get('terminalVisibleMs')
        elif outcome in {'error', 'timeout'}:
            timing = case.get('terminalVisibleMs')
            status = case.get('graphHttp', case.get('detectionHttp'))
            error = ('client_timeout' if outcome == 'timeout' else 'authorization_error' if status in (401, 403)
                     else 'http_error' if isinstance(status, int) and status >= 400 else 'unknown')
            outcome = 'timeout' if outcome == 'timeout' else 'request_error'
        else:
            raise ValueError('unknown browser outcome')
        if not isinstance(timing, (int, float)):
            raise ValueError('attempt duration missing')
        opaque = hashlib.sha256(json.dumps([run['startedAtUtc'], *key]).encode()).hexdigest()[:16]
        event = {'attempt_id': 'm02-' + opaque, 'image_sha256': image_hash, 'submitted_ms': 0,
                 'finished_ms': timing, 'outcome': outcome, 'http_status': case.get('graphHttp', case.get('detectionHttp')),
                 'error_category': error, 'suggestion_count': count, 'visible_suggestion_kind': kind,
                 'predicted_classes': case.get('predictedClasses', []), 'labels_frozen': True, 'oos_only': oos,
                 'truth_classes': [n for n, v in truth.items() if v == 'PRESENT'],
                 'absent_classes': [n for n, v in truth.items() if v == 'ABSENT'],
                 'unknown_classes': [n for n, v in truth.items() if v == 'UNKNOWN']}
        records.append(record_attempt(event))
    return {'scope': 'local diagnostic; success timing is estimated machine time, other durations are wall time; labels lack independent adjudication',
            'summary': summarize(records), 'records': records}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = convert(json.loads(args.input.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
