from __future__ import annotations

import math

from tools.research.l50.design_feasibility import mde_paired, power_paired
from tools.research.l50.plan_eligible_power import plan

N_TEST = 144
DIRECTED = 1440
UNIQUE = 1137


def _comparison(b, c):
    # b cases hit by gated only, c cases hit by concat only.
    gated = [1] * b + [20] * c + [20] * (N_TEST - b - c)
    concat = [20] * b + [1] * c + [20] * (N_TEST - b - c)
    return {
        "contract": {"model_seeds": [1, 2, 3, 4, 5]},
        "runs": [
            {
                "arms": [
                    {"name": "gated", "ranks": gated},
                    {"name": "concat", "ranks": concat},
                ]
            }
        ],
    }


def _build():
    return {
        "substitution_cases": {
            "directed_edges": DIRECTED,
            "unique_undirected_pairs": UNIQUE,
        }
    }


def test_discordance_and_delta_are_measured_from_ranks() -> None:
    report = plan(_comparison(b=10, c=26), _build())
    assert report["observed"]["test_cases"] == N_TEST
    assert report["observed"]["only_gated_hits"] == [10]
    assert report["observed"]["only_concat_hits"] == [26]
    assert report["observed"]["discordance_mean"] == 36 / N_TEST
    assert report["observed"]["gated_minus_concat_hit@1_mean"] == (10 - 26) / N_TEST


def test_mde_matches_the_shared_paired_formula() -> None:
    report = plan(_comparison(b=10, c=26), _build())
    discordance = 36 / N_TEST
    for key, n in (
        ("single_split", N_TEST),
        ("cross_fitting_directed_cases", DIRECTED),
        ("cross_fitting_unique_pairs", UNIQUE),
    ):
        assert report[key]["n"] == n
        assert math.isclose(
            report[key]["mde_pp_at_80pct_power"], 100.0 * mde_paired(discordance, n), rel_tol=1e-12
        )

    single = report["single_split"]["mde_pp_at_80pct_power"]
    directed = report["cross_fitting_directed_cases"]["mde_pp_at_80pct_power"]
    unique = report["cross_fitting_unique_pairs"]["mde_pp_at_80pct_power"]
    assert unique > directed
    assert single > unique


def test_power_matches_the_shared_paired_formula() -> None:
    report = plan(_comparison(b=10, c=26), _build())
    delta = (10 - 26) / N_TEST
    discordance = 36 / N_TEST
    assert math.isclose(
        report["cross_fitting_unique_pairs"]["power_at_observed_delta"],
        power_paired(delta, discordance, UNIQUE),
        rel_tol=1e-12,
    )


def test_reading_follows_the_sign_of_the_delta() -> None:
    negative = plan(_comparison(b=10, c=26), _build())
    positive = plan(_comparison(b=26, c=10), _build())
    zero = plan(_comparison(b=0, c=0), _build())
    assert "negative" in negative["reading"]
    assert "positive" in positive["reading"]
    assert "zero" in zero["reading"]


def test_planned_counts_come_from_the_build_receipt() -> None:
    report = plan(_comparison(b=10, c=26), _build())
    assert report["cross_fitting_directed_cases"]["n"] == DIRECTED
    assert report["cross_fitting_unique_pairs"]["n"] == UNIQUE
    assert report["claim_eligible"] is False
