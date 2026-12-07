from __future__ import annotations

import pytest

from tools.research.l50.compare_conditions import ARMS, compare

N = 4


def _arm(name, hit1, loss=2.0, weights=None):
    ranks = [1] * int(round(hit1 * N)) + [50] * (N - int(round(hit1 * N)))
    return {
        "name": name,
        "ranks": ranks,
        "denominator": N,
        "failures": 0,
        "train_loss_last_epoch": loss,
        "mean_gate_weights": weights,
        "overall": {
            "hit@k": {
                "hit@1": hit1,
                "hit@5": hit1,
                "hit@10": hit1,
            },
            "mrr": hit1,
        },
    }


def _report(hit1_map, weights, loss_map=None):
    loss_map = loss_map or {name: 2.0 for name in ARMS}
    arms = [
        _arm(name, hit1_map[name], loss_map[name], weights if name == "gated" else None)
        for name in ARMS
    ]
    runs = [
        {
            "arms": arms,
            "split": {"train": 10, "validation": 2, "test": N},
            "strata_counts": {"repeated": 3, "unseen": 1},
        }
    ]
    delta = hit1_map["gated"] - hit1_map["concat"]
    return {
        "state": "REAL_MEASUREMENT_NOT_CONTRACT_BENCHMARK",
        "claim_eligible": False,
        "cohort": {"nodes": 266},
        "contract": {"model_seeds": [1, 2], "epochs": 30},
        "split": {"train": 10, "validation": 2, "test": N},
        "strata_counts": {"repeated": 3, "unseen": 1},
        "runs": runs,
        "summary": {
            "paired": {
                "gated_vs_concat": {
                    "hit@1_delta": {
                        "mean": delta,
                        "per_seed": [delta],
                        "seeds_positive": 1 if delta > 0 else 0,
                        "seeds_negative": 1 if delta < 0 else 0,
                        "seeds_exact_p_below_0_05": 0,
                    }
                }
            }
        },
    }


def test_compare_reports_per_arm_delta_and_keeps_direction() -> None:
    left = _report({"concat": 0.25, "gated": 0.0, "semantic_only": 0.5, "chemical_only": 0.25}, [0.0, 1.0])
    right = _report({"concat": 0.5, "gated": 0.25, "semantic_only": 0.5, "chemical_only": 0.0}, [0.5, 0.5])

    report = compare(left, right)
    assert report["design_controlled"] is True
    assert report["standardized_minus_unnormalized"]["concat"]["hit@1"] == pytest.approx(0.25)
    assert report["standardized_minus_unnormalized"]["gated"]["hit@1"] == pytest.approx(0.25)
    assert report["standardized_minus_unnormalized"]["chemical_only"]["hit@1"] == pytest.approx(-0.25)
    assert report["conditions"]["standardized"]["gate_weights_mean"] == pytest.approx([0.5, 0.5])


def test_compare_flags_an_uncontrolled_pair() -> None:
    left = _report({"concat": 0.25, "gated": 0.25, "semantic_only": 0.25, "chemical_only": 0.25}, [0.0, 1.0])
    right = _report({"concat": 0.25, "gated": 0.25, "semantic_only": 0.25, "chemical_only": 0.25}, [0.0, 1.0])
    right["contract"]["epochs"] = 60
    report = compare(left, right)
    assert report["design_controlled"] is False
    assert "not a controlled pair" in report["control_note"]
