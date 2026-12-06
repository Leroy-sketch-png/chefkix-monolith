import unittest

from tools.research.c3.paired_allergen_screening import EvaluationError, _demo_document, evaluate


class PairedAllergenScreeningTests(unittest.TestCase):
    def test_happy_path_keeps_fixed_denominator_and_known_counts_separate(self):
        report = evaluate(_demo_document())
        self.assertEqual(report["case_denominator"], 5)
        self.assertEqual(report["eligible_response_coverage"]["before"], {"numerator": 3, "denominator": 5})
        self.assertEqual(report["eligible_response_coverage"]["after"], {"numerator": 1, "denominator": 5})
        self.assertEqual(report["known_candidate_violation_counts"]["before"]["violations"], 1)
        self.assertEqual(report["known_candidate_violation_counts"]["after"]["violations"], 0)
        self.assertEqual(report["case_counts"]["after_all_candidates_withheld"], 1)
        self.assertEqual(report["coverage_gaps"]["fda_big_9"]["status"], "not_established")
        self.assertEqual(report["evidence_status"], "caller_declared_provenance_unverified")
        self.assertEqual(report["hashes_checked"], "format_only; input bytes are not loaded or verified by this evaluator")

    def test_context_misalignment_is_not_scored_as_a_success(self):
        doc = _demo_document()
        report = evaluate(doc)
        self.assertEqual(report["case_counts"]["misaligned_context"], 1)
        self.assertEqual(report["case_denominator"], 5)
        self.assertEqual(report["eligible_response_coverage"]["after"]["denominator"], 5)
        self.assertEqual(report["pairability"]["status"], "not_pairable_for_matched_conclusion")

    def test_unknown_or_missing_label_never_becomes_negative(self):
        doc = _demo_document()
        doc["labels"][0]["declared_group_violation"] = "unknown"
        report = evaluate(doc)
        self.assertEqual(report["known_candidate_violation_counts"]["before"]["violations"], 0)
        self.assertGreater(report["case_counts"]["before_declared_group_violation_unknown"], 0)

    def test_all_withheld_is_abstention_and_zero_eligible_coverage(self):
        doc = _demo_document()
        for case in doc["cases"]:
            if case["before"].get("candidate_ids"):
                case["after"] = {"context_id": case["before"]["context_id"], "status": "withheld", "candidate_ids": [], "withheld_candidate_ids": case["before"]["candidate_ids"]}
            else:
                case["after"] = {"context_id": case["before"]["context_id"], "status": "returned", "candidate_ids": []}
        report = evaluate(doc)
        self.assertEqual(report["eligible_response_coverage"]["after"], {"numerator": 0, "denominator": 5})
        self.assertEqual(report["case_counts"]["after_all_candidates_withheld"], 4)
        self.assertEqual(report["case_counts"]["after_empty_response"], 1)
        self.assertIn("not a negative label", report["interpretation"])

    def test_missing_label_is_counted_not_imputed(self):
        doc = _demo_document()
        doc["labels"] = [row for row in doc["labels"] if row["candidate_id"] != "C-2"]
        report = evaluate(doc)
        self.assertEqual(report["case_counts"]["before_candidate_missing_label"], 1)

    def test_invalid_failure_and_missing_rows_remain_in_fixed_denominator(self):
        doc = _demo_document()
        doc["cases"][2]["before"]["status"] = "invalid"
        doc["cases"][2]["before"]["candidate_ids"] = []
        doc["cases"].pop(4)
        report = evaluate(doc)
        self.assertEqual(report["case_denominator"], 5)
        self.assertEqual(report["case_counts"]["before_invalid"], 1)
        self.assertEqual(report["case_counts"]["case_row_missing"], 1)

    def test_unmatched_label_identity_is_visible(self):
        doc = _demo_document()
        doc["labels"].append({"case_id": "SYN-01", "context_id": "CTX-A", "candidate_id": "NOT-RETURNED", "declared_group_violation": "no", "trace_policy_violation": "no"})
        report = evaluate(doc)
        self.assertEqual(report["case_counts"]["labels_without_returned_output"], 2)

    def test_missing_provenance_refuses_to_score(self):
        doc = _demo_document()
        del doc["provenance"]["after_sha256"]
        with self.assertRaises(EvaluationError):
            evaluate(doc)

    def test_omitted_candidate_list_is_not_silently_scored_as_zero(self):
        doc = _demo_document()
        del doc["cases"][1]["after"]["candidate_ids"]
        with self.assertRaisesRegex(EvaluationError, "omission is not an empty response"):
            evaluate(doc)

    def test_case_frame_cannot_silently_expand_or_duplicate(self):
        doc = _demo_document()
        doc["case_ids"].append("SYN-01")
        with self.assertRaises(EvaluationError):
            evaluate(doc)

    def test_failed_arm_with_returned_candidate_is_refused(self):
        doc = _demo_document()
        doc["cases"][2]["after"]["status"] = "failed"
        doc["cases"][2]["after"]["candidate_ids"] = ["C-3"]
        with self.assertRaises(EvaluationError):
            evaluate(doc)

    def test_after_only_candidate_blocks_matched_conclusion(self):
        doc = _demo_document()
        doc["cases"][1]["after"]["candidate_ids"] = ["C-2", "C-NEW"]
        report = evaluate(doc)
        self.assertEqual(report["pairability"]["status"], "not_pairable_for_matched_conclusion")
        self.assertGreaterEqual(report["pairability"]["limitations"]["after_only_candidate"], 1)

    def test_empty_response_is_not_abstention(self):
        doc = _demo_document()
        doc["cases"][1]["after"]["candidate_ids"] = []
        report = evaluate(doc)
        self.assertEqual(report["case_counts"]["after_empty_response"], 1)
        self.assertNotIn("after_abstention_or_empty", report["case_counts"])

    def test_partial_withholding_is_not_reported_as_all_withheld(self):
        doc = _demo_document()
        row = doc["cases"][1]
        row["before"]["candidate_ids"] = ["C-2", "C-2B"]
        row["after"]["candidate_ids"] = []
        row["after"]["withheld_candidate_ids"] = ["C-2"]
        report = evaluate(doc)
        self.assertEqual(report["case_counts"].get("after_all_candidates_withheld", 0), 1)
        self.assertEqual(report["pairability"]["status"], "not_pairable_for_matched_conclusion")


if __name__ == "__main__":
    unittest.main()
