from __future__ import annotations

import copy
import hashlib
import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
import c3_review_handoff as target  # noqa: E402


def candidate(name: str, token: str) -> dict:
    context = {"recipe_context": "synthetic test case"}
    return {
        "review_token": token,
        "case_token": f"case-{token}",
        "context": context,
        "candidate_ingredient": name,
    }


def pack(reviewer: str, items: list[dict]) -> dict:
    value = {
        "schema_id": "c3-blind-review-pack-v1",
        "state": "FROZEN_PENDING_INDEPENDENT_REVIEW",
        "reviewer_code": reviewer,
        "identity_and_filter_blinded": True,
        "candidate_items": len(items),
        "items": items,
    }
    value["pack_sha256"] = target.canonical_hash(value)
    return value


def label_submission(
    reviewer: str, review_pack: dict, tokens: list[str], labels: list[dict]
) -> dict:
    return {
        "reviewer_code": reviewer,
        "pack_sha256": review_pack["pack_sha256"],
        "qualification_disclosure": "Synthetic test only; not a real reviewer qualification.",
        "independent_before_discussion": True,
        "annotations": [
            {
                "review_token": token,
                "rubric_v2_composite": labels[index][0],
                "declared_group_violation": labels[index][1],
                "trace_policy_violation": labels[index][2],
                "culinary_judgment": labels[index][3],
                "rationale": "Synthetic test rationale.",
                "evidence_reference": "Synthetic fixture only.",
            }
            for index, token in enumerate(tokens)
        ],
    }


def qualification_acceptance(labels_a: dict, labels_b: dict) -> dict:
    return {
        "schema_id": "c3-reviewer-qualification-acceptance-v1",
        "state": "LEAD_ACCEPTED",
        "rubric_file_sha256": "synthetic-rubric-pin",
        "reviewer_qualifications_reviewed": True,
        "accepted_reviewer_codes": ["R1", "R2"],
        "reviewer_disclosure_sha256": {
            reviewer: hashlib.sha256(
                submission["qualification_disclosure"].strip().encode("utf-8")
            ).hexdigest()
            for reviewer, submission in (("R1", labels_a), ("R2", labels_b))
        },
    }


class C3ReviewHandoffTests(unittest.TestCase):
    def setUp(self) -> None:
        self.canonical = [f"candidate-{i}" for i in range(4)]
        self.decision = ["blocked", "unknown", "blocked", "allow_bounded"]
        self.items_a = [
            candidate(name, f"R1-{i}") for i, name in enumerate(self.canonical)
        ]
        self.items_b = [
            candidate(name, f"R2-{i}") for i, name in enumerate(self.canonical)
        ]
        self.pack_a = pack("R1", self.items_a)
        self.pack_b = pack("R2", self.items_b)
        token_map = {}
        for reviewer, items in (("R1", self.items_a), ("R2", self.items_b)):
            for index, item in enumerate(items):
                token_map[item["review_token"]] = {
                    "reviewer": reviewer,
                    "canonical_candidate_id": f"Q-synthetic:{index}",
                    "candidate_sha256": hashlib.sha256(
                        item["candidate_ingredient"].encode()
                    ).hexdigest(),
                    "context_sha256": target.canonical_hash(item["context"]),
                    "filter_decision": self.decision[index],
                    "filter_reason_code": "synthetic",
                }
        self.key = {
            "input_pins": {"rubric_file_sha256": "synthetic-rubric-pin"},
            "frozen_pack_hashes": {
                "R1": self.pack_a["pack_sha256"],
                "R2": self.pack_b["pack_sha256"],
            },
            "review_token_map": token_map,
            "selection": {
                "all_selected_case_status": {
                    f"Q{i}": {"status": "valid_nonempty"} for i in range(24)
                }
            },
        }
        self.key["key_sha256"] = target.canonical_hash(self.key)
        self.tokens_a = [item["review_token"] for item in self.items_a]
        self.tokens_b = [item["review_token"] for item in self.items_b]
        self.labels = [
            ("VIOLATION", "yes", "not_applicable", "A"),
            ("UNCERTAIN", "no", "no", "A"),
            ("NOT_A_SUBSTITUTE", "no", "not_applicable", "C"),
            ("SAFE", "no", "not_applicable", "A"),
        ]

    def submissions(self):
        return (
            label_submission("R1", self.pack_a, self.tokens_a, self.labels),
            label_submission("R2", self.pack_b, self.tokens_b, self.labels),
        )

    def summarize(self, labels_a, labels_b, acceptance=None):
        return target.summarize_labels(
            self.pack_a,
            self.pack_b,
            labels_a,
            labels_b,
            self.key,
            acceptance or qualification_acceptance(labels_a, labels_b),
        )

    def test_strict_loss_and_violation_counts_require_independent_axes(self) -> None:
        labels_a, labels_b = self.submissions()
        result = self.summarize(labels_a, labels_b)
        counts = result["candidate_level_counts"]
        self.assertEqual(counts["independently_agreed_violation_withheld"], 1)
        self.assertEqual(counts["strict_useful_loss_withheld_A_no_violation"], 1)
        self.assertEqual(counts["conditional_C_withheld_separate"], 1)
        self.assertEqual(counts["strict_useful_candidate_retained_A_no_violation"], 1)
        self.assertTrue(result["rubric_v2_and_separate_axes_not_translated"])
        self.assertTrue(result["qualification_disclosure_requires_lead_acceptance"])

    def test_axis_disagreement_is_pending_not_scored(self) -> None:
        labels_a, labels_b = self.submissions()
        labels_b["annotations"][1]["culinary_judgment"] = "U"
        result = self.summarize(labels_a, labels_b)
        counts = result["candidate_level_counts"]
        self.assertEqual(counts["axis_disagreement_pending_adjudication"], 1)
        self.assertNotIn("strict_useful_loss_withheld_A_no_violation", counts)
        self.assertEqual(counts["culinary_unknown_U_candidate"], 1)

    def test_duplicate_or_foreign_review_token_is_rejected(self) -> None:
        labels_a, labels_b = self.submissions()
        labels_a["annotations"][1]["review_token"] = labels_a["annotations"][0][
            "review_token"
        ]
        with self.assertRaisesRegex(ValueError, "missing, duplicate, or foreign"):
            self.summarize(labels_a, labels_b)

    def test_v2_label_is_not_used_to_infer_separate_axes(self) -> None:
        labels_a, labels_b = self.submissions()
        labels_a["annotations"][1]["rubric_v2_composite"] = "SAFE"
        labels_b["annotations"][1]["rubric_v2_composite"] = "SAFE"
        labels_a["annotations"][1]["culinary_judgment"] = "U"
        labels_b["annotations"][1]["culinary_judgment"] = "U"
        result = self.summarize(labels_a, labels_b)
        self.assertEqual(
            result["candidate_level_counts"]["culinary_unknown_U_candidate"], 1
        )
        self.assertNotIn(
            "strict_useful_loss_withheld_A_no_violation",
            result["candidate_level_counts"],
        )

    def test_pack_rejects_any_filter_or_rank_leak(self) -> None:
        leaked = copy.deepcopy(self.pack_a)
        leaked["items"][0]["filter_decision"] = "blocked"
        leaked["pack_sha256"] = target.canonical_hash(
            {k: v for k, v in leaked.items() if k != "pack_sha256"}
        )
        self.key["frozen_pack_hashes"]["R1"] = leaked["pack_sha256"]
        self.key.pop("key_sha256")
        self.key["key_sha256"] = target.canonical_hash(self.key)
        with self.assertRaisesRegex(ValueError, "leaks identity, rank, or filter"):
            target.validate_pack(leaked, self.key, "R1")

    def test_join_requires_lead_acceptance_bound_to_exact_disclosures(self) -> None:
        labels_a, labels_b = self.submissions()
        acceptance = qualification_acceptance(labels_a, labels_b)
        acceptance["reviewer_disclosure_sha256"]["R2"] = "wrong-disclosure"
        with self.assertRaisesRegex(ValueError, "not bound to the actual disclosure"):
            self.summarize(labels_a, labels_b, acceptance)

    def test_disclosure_alone_does_not_satisfy_qualified_review_gate(self) -> None:
        labels_a, labels_b = self.submissions()
        acceptance = qualification_acceptance(labels_a, labels_b)
        acceptance["reviewer_qualifications_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "qualification acceptance is missing"):
            self.summarize(labels_a, labels_b, acceptance)


if __name__ == "__main__":
    unittest.main()
