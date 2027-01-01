import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import m02_record_browser_run as adapter


class BrowserRecorderTests(unittest.TestCase):
    def setUp(self):
        truth = {name: 'PRESENT' if name == 'lemon' else 'UNKNOWN' for name in adapter.SUPPORTED_CLASSES}
        self.labels = {'LEMON-01': ('a' * 64, truth, False)}
        self.run = {'startedAtUtc': 'test-run', 'browser': {'fullCohort': True, 'retryIds': [], 'cases': [
            {'caseId': 'LEMON-01', 'profile': 'empty', 'imageSha256': 'a' * 64,
             'outcome': 'suggestion_visible', 'predictedClasses': ['lemon'], 'candidates': ['Lime'],
             'viewportTiming': {'estimatedMachineVisibleMs': 2999}},
            {'caseId': 'LEMON-01', 'profile': 'peanuts', 'imageSha256': 'a' * 64,
             'outcome': 'timeout', 'terminalVisibleMs': 3000},
        ]}}

    def test_measured_success_and_unscored_timeout(self):
        with patch.object(adapter, 'load_labels', return_value=self.labels):
            result = adapter.convert(self.run)
        self.assertEqual(result['summary']['actual_substitutes_under_3000_ms'], 1)
        self.assertEqual(result['summary']['failed_or_timed_out_attempts'], 1)
        self.assertFalse(result['records'][1]['scorable'])
        self.assertEqual(result['records'][1]['fn_classes'], [])

    def test_rejects_missing_timing_and_wrong_image(self):
        for field, value in [('viewportTiming', {}), ('imageSha256', 'b' * 64)]:
            run = deepcopy(self.run)
            run['browser']['cases'][0][field] = value
            with patch.object(adapter, 'load_labels', return_value=self.labels), self.assertRaises(ValueError):
                adapter.convert(run)

    def test_shared_vocabulary(self):
        path = Path(__file__).with_name('m02_supported_classes.json')
        self.assertEqual(set(json.loads(path.read_text(encoding='utf8'))), adapter.SUPPORTED_CLASSES)


if __name__ == '__main__':
    unittest.main()
