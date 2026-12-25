import unittest

from m02_ui_acceptance_summary import summarize, summarize_case


def visible(active=2999):
    return {
        "name": "sample", "passed": True, "firstVisibleCandidate": "alternative",
        "graph": {"candidates": [{"resolved": True, "usableSourceCount": 1}]},
        "appTimingMs": {"m02.scan_to_visible": active + 50,
                        "m02.confirmation_wait": 50, "active": active},
    }


class UiAcceptanceSummaryTest(unittest.TestCase):
    def test_visible_timing_excludes_wait_and_is_strict(self):
        a, b = summarize_case(visible()), summarize_case(visible(3000))
        self.assertTrue(a["under_3000_ms"])
        self.assertFalse(b["under_3000_ms"])
        self.assertEqual(a["timing_ms"]["confirmation_wait"], 50)

    def test_all_outcomes_and_failures_are_counted_without_error_text(self):
        cases = [
            visible(),
            {"name": "none", "passed": True, "graph": {"status": "no_match"}},
            {"name": "allergy", "passed": True, "withheld": True},
            {"name": "missing-source", "passed": True, "correctionHandled": True,
             "renderedCardCount": 0, "graph": {"candidates": [{"usableSourceCount": 0}]}},
            {"name": "timeout", "passed": False, "error": "TimeoutError: private path"},
            {"name": "http", "passed": False, "detection": {"http": 503}},
            {"name": "unknown", "passed": False, "error": "private detail"},
        ]
        result = summarize([{"cases": cases}])
        self.assertEqual(result["attempts"], 7)
        self.assertEqual(result["outcome_counts"], {
            "suggestion_visible": 1, "no_suggestion": 1, "withheld": 2,
            "request_error": 1, "timeout": 1, "unclassified": 1,
        })
        self.assertEqual(result["assertion_failures"], 3)
        self.assertNotIn("private", str(result))

    def test_invalid_or_unsubstantiated_timing_is_rejected(self):
        bad = visible()
        bad["graph"]["candidates"] = []
        with self.assertRaises(ValueError):
            summarize_case(bad)
        bad = visible()
        bad["appTimingMs"]["active"] = float("nan")
        with self.assertRaises(ValueError):
            summarize_case(bad)
        bad = visible()
        bad["name"] = "/private/photo.jpg"
        with self.assertRaises(ValueError):
            summarize_case(bad)

    def test_visible_observation_survives_a_later_assertion_failure(self):
        case = visible(3001)
        case["passed"] = False
        result = summarize([{"cases": [case]}])
        self.assertEqual(result["outcome_counts"]["suggestion_visible"], 1)
        self.assertEqual(result["visible_at_or_over_3000_ms"], 1)
        self.assertEqual(result["assertion_failures"], 1)


if __name__ == "__main__":
    unittest.main()
