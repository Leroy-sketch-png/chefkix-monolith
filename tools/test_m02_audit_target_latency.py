import unittest
from unittest.mock import patch

import m02_audit_target_latency as audit


class TargetLatencyTests(unittest.TestCase):
    def test_mixed_detection_cannot_credit_different_graph_target(self):
        labels = {'MIX': ('a' * 64, {'lemon': 'PRESENT', 'apple': 'ABSENT'}, False)}
        base = {'caseId': 'MIX', 'profile': 'empty', 'outcome': 'suggestion_visible',
                'label': 'apple', 'predictedClasses': ['apple', 'lemon'],
                'graphSourceIngredient': 'apple', 'viewportTiming': {'estimatedMachineVisibleMs': 500}}
        with patch.object(audit, 'convert'), patch.object(audit, 'load_labels', return_value=labels):
            result = audit.audit({'browser': {'cases': [base]}})
        self.assertEqual(result['cases'][0]['disposition'], 'selected_target_unverified')
        self.assertEqual(result['profiles']['empty']['strict_matches_under_3000_ms'], 0)

    def test_missing_mismatched_and_matching_source_are_distinct(self):
        labels = {'ONE': ('a' * 64, {'lemon': 'PRESENT'}, False)}
        base = {'caseId': 'ONE', 'profile': 'empty', 'outcome': 'suggestion_visible',
                'label': 'Lemon', 'predictedClasses': ['lemon'],
                'viewportTiming': {'estimatedMachineVisibleMs': 3000, 'automatedScroll': True}}
        cases = [base, dict(base, graphSourceIngredient='apple'), dict(base, graphSourceIngredient=' lemon ')]
        with patch.object(audit, 'convert'), patch.object(audit, 'load_labels', return_value=labels):
            result = audit.audit({'browser': {'cases': cases}})
        self.assertEqual([r['disposition'] for r in result['cases']],
                         ['graph_source_unrecorded', 'graph_source_mismatch', 'target_and_graph_source_match'])
        group = result['profiles']['empty']
        self.assertEqual(group['strict_matches_at_or_above_3000_ms'], 1)
        self.assertEqual(group['strict_matches_with_automated_scroll'], 1)

    def test_recovery_does_not_count_as_detection_and_percentile_is_explicit(self):
        labels = {'ONE': ('a' * 64, {'lemon': 'PRESENT'}, False)}
        case = {'caseId': 'ONE', 'profile': 'empty', 'outcome': 'suggestion_visible', 'label': 'lemon',
                'predictedClasses': ['lemon'], 'graphSourceIngredient': 'lemon', 'recoveryMethod': 'manual',
                'viewportTiming': {'estimatedMachineVisibleMs': 200}}
        with patch.object(audit, 'convert'), patch.object(audit, 'load_labels', return_value=labels):
            result = audit.audit({'browser': {'cases': [case]}})
        self.assertEqual(result['cases'][0]['disposition'], 'selected_target_unverified')
        self.assertEqual(audit.distribution([1, 2, 3, 4])['p95_ms'], 4)
        self.assertIsNone(audit.distribution([])['median_ms'])


if __name__ == '__main__':
    unittest.main()
