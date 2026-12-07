from __future__ import annotations

import pytest

from tools.research.l50.run_eligible_comparison import summarize


def _arm(name, ranks, mrr):
    return {
        "name": name,
        "ranks": ranks,
        "overall": {
            "hit@k": {
                "hit@1": sum(1 for r in ranks if r <= 1) / len(ranks),
                "hit@5": sum(1 for r in ranks if r <= 5) / len(ranks),
                "hit@10": sum(1 for r in ranks if r <= 10) / len(ranks),
            },
            "mrr": mrr,
        },
        "mean_gate_weights": [1.0, 0.0],
    }


def _run(seed_delta):
    gated_callable = [1, 2, 11, 20]
    concat = [2 + seed_delta, 3, 12, 21]
    return {
        "arms": [
            _arm("gated", gated_callable, 0.5),
            _arm("concat", concat, 0.4),
            _arm("semantic_only", [1, 1, 1, 1], 0.6),
            _arm("chemical_only", [4, 5, 6, 7], 0.3),
        ]
    }


def test_summarize_counts_paired_gated_wins() -> None:
    runs = [_run(0), _run(0)]
    summary = summarize(runs, (1, 5, 10))

    assert set(summary["per_arm"]) == {"gated", "concat", "semantic_only", "chemical_only"}
    assert summary["per_arm"]["gated"]["hit@1"]["mean"] == 0.25
    assert summary["per_arm"]["gated"]["hit@1"]["sample_sd"] == 0.0

    delta = summary["paired"]["gated_vs_concat"]["hit@1_delta"]
    assert delta["mean"] == 0.25
    assert delta["seeds_positive"] == 2
    assert delta["seeds_negative"] == 0
    assert delta["per_seed_only_left_hits"] == [1, 1]
    assert delta["per_seed_only_right_hits"] == [0, 0]

    mrr = summary["paired"]["gated_vs_concat"]["mrr_delta"]
    assert mrr["mean"] == pytest.approx(0.1)
    assert mrr["seeds_positive"] == 2


def test_summarize_reports_negative_comparator() -> None:
    runs = [_run(0)]
    summary = summarize(runs, (1, 5, 10))
    delta = summary["paired"]["gated_vs_semantic_only"]["hit@1_delta"]
    assert delta["mean"] < 0
    assert delta["seeds_positive"] == 0
