from __future__ import annotations

import json

import pytest

from tools.research.l50.summarize_seed_sweep import build_summary


def _arm(name: str, ranks):
    n = len(ranks)
    hits = {k: sum(1 for r in ranks if r <= k) for k in (1, 5, 10)}
    block = {
        "n": n,
        "hit@k": {f"hit@{k}": hits[k] / n for k in (1, 5, 10)},
        "hit_counts": {f"hit@{k}": hits[k] for k in (1, 5, 10)},
        "mrr": sum(1.0 / r for r in ranks) / n,
        "hit@1_ci": [0.0, 1.0],
    }
    return {
        "name": name,
        "kind": "concat",
        "ranks": list(ranks),
        "failures": 0,
        "overall": block,
        "by_stratum": {
            "repeated": block,
            "unseen": block,
        },
        "mean_gate_weights": None,
    }


def _run(seed: int, left_ranks, right_ranks):
    return {
        "arms": [_arm("gated", left_ranks), _arm("concat", right_ranks)],
        "paired": {"gated_vs_concat": {"hit_rate_delta": 0.0}},
    }


def _write(tmp_path, runs):
    payload = {
        "record_type": "lead_l50_dev_seed_sweep",
        "state": "EXPLORATORY_DEVELOPMENT_SENSITIVITY_NOT_BENCHMARK",
        "claim_eligible": False,
        "claim_blockers": ["synthetic"],
        "seeds": {"model": [1, 2], "split": 1, "candidate_universe": 2},
        "epochs": 1,
        "holdout_definition": "synthetic",
        "runs": runs,
    }
    path = tmp_path / "sweep.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def test_summary_reports_hit_at_k_and_mrr(tmp_path) -> None:
    path = _write(tmp_path, [_run(1, [1, 2, 3, 4], [2, 2, 3, 4]), _run(2, [1, 1, 3, 4], [2, 2, 3, 4])])
    summary = build_summary(path)

    gated = summary["per_arm"]["gated"]["overall"]
    assert gated["hit"]["hit@1"]["mean"] == pytest.approx(0.375)
    assert gated["hit"]["hit@5"]["mean"] == pytest.approx(1.0)
    expected_mrr = (sum(1 / r for r in [1, 2, 3, 4]) / 4 + sum(1 / r for r in [1, 1, 3, 4]) / 4) / 2
    assert gated["mrr"]["mean"] == pytest.approx(expected_mrr)

    delta = summary["paired"]["gated_vs_concat"]
    assert delta["hit@1_delta"]["mean"] == pytest.approx(0.375)
    assert delta["mrr_delta"]["mean"] > 0


def test_summary_rejects_non_sweep_receipt(tmp_path) -> None:
    path = tmp_path / "other.json"
    path.write_text(json.dumps({"record_type": "not_a_sweep"}), encoding="utf-8")
    with pytest.raises(ValueError, match="not a lead_l50_dev_seed_sweep"):
        build_summary(str(path))
