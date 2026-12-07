from __future__ import annotations

from tools.research.l50.audit_eligible_receipt import audit
from tools.research.l50.run_eligible_comparison import summarize

TEST_CASES = 144
K_LIST = (1, 5, 10)


def _ranks(spec):
    ranks = []
    for rank, count in spec:
        ranks.extend([rank] * count)
    assert len(ranks) == TEST_CASES, len(ranks)
    return ranks


def _arm(name, ranks, weights=None):
    return {
        "name": name,
        "kind": "gated" if name == "gated" else "concat",
        "denominator": len(ranks),
        "failures": 0,
        "ranks": ranks,
        "mean_gate_weights": weights,
        "overall": {
            "n": len(ranks),
            "hit@k": {
                "hit@1": sum(1 for rank in ranks if rank <= 1) / len(ranks),
                "hit@5": sum(1 for rank in ranks if rank <= 5) / len(ranks),
                "hit@10": sum(1 for rank in ranks if rank <= 10) / len(ranks),
            },
            "mrr": sum(1.0 / rank for rank in ranks) / len(ranks),
        },
    }


def _paired(left, right, k=1):
    only_left = sum(1 for a, b in zip(left, right) if a <= k < b)
    only_right = sum(1 for a, b in zip(left, right) if b <= k < a)
    return {
        "comparable": True,
        "k": k,
        "n": len(left),
        "only_a": only_left,
        "only_b": only_right,
        "hit_rate_delta": (only_left - only_right) / len(left),
    }


def _run(seed_offset: int):
    gated = _ranks([(1, 20), (5, 20), (20, 104)])
    concat = _ranks([(1, 25 + seed_offset), (7, 15), (30, 104 - seed_offset)])
    semantic = _ranks([(1, 22), (3, 20), (15, 102)])
    chemical = _ranks([(2, 10), (8, 20), (40, 114)])

    arms = [
        _arm("concat", concat),
        _arm("gated", gated, [0.25, 0.75]),
        _arm("semantic_only", semantic),
        _arm("chemical_only", chemical),
    ]

    def _run_paired(left_name, right_name):
        entry = _paired(_arm_map(arms, left_name)["ranks"], _arm_map(arms, right_name)["ranks"])
        return {
            "comparable": True,
            "k": 1,
            "n": TEST_CASES,
            "both_hit": 0,
            "only_" + left_name: entry["only_a"],
            "only_" + right_name: entry["only_b"],
            "neither_hit": 0,
            "hit_rate_delta": entry["hit_rate_delta"],
            "mcnemar_exact_p": 1.0,
        }

    return {
        "claim_eligible": False,
        "state": "REAL_MEASUREMENT_NOT_CONTRACT_BENCHMARK",
        "claim_blockers": ["a", "b", "c", "d", "e"],
        "split": {"train": 1152, "validation": 144, "test": TEST_CASES},
        "strata_counts": {"repeated": 138, "unseen": 6},
        "candidate_universe": {
            "mode": "full_catalog",
            "positive_column": 0,
            "catalog_size": 266,
            "candidates_per_case": 266,
        },
        "arms": arms,
        "paired": {
            "gated_vs_concat": _run_paired("gated", "concat"),
            "gated_vs_semantic_only": _run_paired("gated", "semantic_only"),
            "semantic_only_vs_concat": _run_paired("semantic_only", "concat"),
            "gated_vs_chemical_only": _run_paired("gated", "chemical_only"),
            "chemical_only_vs_concat": _run_paired("chemical_only", "concat"),
        },
    }


def _arm_map(arms, name):
    return {arm["name"]: arm for arm in arms}[name]


def _synthetic_report():
    runs = [_run(0), _run(1)]
    summary = summarize(runs, K_LIST)
    return {
        "claim_eligible": False,
        "state": "REAL_MEASUREMENT_ELIGIBLE_TWO_BLOCK_COHORT_NOT_CONTRACT",
        "exact_input_still_missing": ["approved USDA ingredient-to-FDC mapping"],
        "cohort": {"feature_layout": {"semantic": [0, 300], "chemical": [300, 506]}, "feature_width": 506},
        "contract": {"catalog_size": 266, "candidates_per_case": 266, "k_list": list(K_LIST)},
        "runs": runs,
        "summary": summary,
        "headline": {
            "gated_minus_concat_hit@1_mean": summary["paired"]["gated_vs_concat"]["hit@1_delta"]["mean"]
        },
    }


def _synthetic_cohort():
    return {
        "nodes": {"total": 359, "eligible": 266, "excluded": 93},
        "feature_width": 506,
        "feature_layout": {"semantic": [0, 300], "chemical": [300, 506]},
        "substitution_cases": {"directed_edges": 1440, "unique_undirected_pairs": 1137},
    }


def test_audit_passes_on_consistent_receipt() -> None:
    report = audit(_synthetic_cohort(), _synthetic_report())
    assert report["passed"], report["failures"]
    assert report["checks_total"] > 40
    assert report["checks_failed"] == 0


def test_audit_fails_when_a_published_delta_is_tampered() -> None:
    data = _synthetic_report()
    data["summary"]["paired"]["gated_vs_concat"]["hit@1_delta"]["mean"] += 0.01
    report = audit(_synthetic_cohort(), data)
    assert not report["passed"]
    assert any("gated_vs_concat_hit@1_mean" in failure["check"] for failure in report["failures"])


def test_audit_fails_when_ranks_do_not_match_published_hit_rate() -> None:
    data = _synthetic_report()
    concat = _arm_map(data["runs"][0]["arms"], "concat")
    concat["ranks"] = [rank + 5 for rank in concat["ranks"]]
    report = audit(_synthetic_cohort(), data)
    assert not report["passed"]
    assert any("concat_hit@1" in failure["check"] for failure in report["failures"])


def test_audit_fails_when_gate_weights_are_not_a_simplex() -> None:
    data = _synthetic_report()
    _arm_map(data["runs"][0]["arms"], "gated")["mean_gate_weights"] = [0.25, 0.25]
    report = audit(_synthetic_cohort(), data)
    assert not report["passed"]
    assert any("weights_simplex" in failure["check"] for failure in report["failures"])


def test_audit_fails_when_the_wrong_cohort_receipt_is_supplied() -> None:
    cohort = _synthetic_cohort()
    cohort["nodes"]["eligible"] = 359
    report = audit(cohort, _synthetic_report())
    assert not report["passed"]
    assert any("cohort_eligible_nodes" in failure["check"] for failure in report["failures"])


def test_audit_fails_when_claim_is_marked_eligible() -> None:
    data = _synthetic_report()
    data["runs"][0]["claim_eligible"] = True
    report = audit(_synthetic_cohort(), data)
    assert not report["passed"]
    assert any("run0_claim_eligible" in failure["check"] for failure in report["failures"])
