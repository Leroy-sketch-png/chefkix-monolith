from __future__ import annotations

import math

import pytest

from tools.research.l50.design_feasibility import (
    mcnemar_exact,
    mde_paired,
    paired_counts,
    power_paired,
)


def test_paired_counts_only_counts_single_sided_changes() -> None:
    left = [1, 5, 12, 3]
    right = [2, 1, 12, 4]
    b, c = paired_counts(left, right, 1)
    assert b == 1  # position 0: left hit, right miss
    assert c == 1  # position 1: right hit, left miss

    b, c = paired_counts([1, 1, 9], [7, 1, 2], 1)
    assert (b, c) == (1, 0)


def test_mcnemar_exact_matches_symmetric_case() -> None:
    assert mcnemar_exact(5, 5) == pytest.approx(1.0)
    assert mcnemar_exact(0, 0) == pytest.approx(1.0)


def test_mcnemar_exact_is_two_sided_and_small_for_one_sided_split() -> None:
    assert mcnemar_exact(10, 0) == pytest.approx(2.0 / 1024.0)
    assert mcnemar_exact(0, 10) == pytest.approx(2.0 / 1024.0)
    assert mcnemar_exact(10, 0) == pytest.approx(mcnemar_exact(0, 10))


def test_mde_shrinks_as_cases_grow() -> None:
    small = mde_paired(0.25, 174)
    large = mde_paired(0.25, 1832)
    assert large < small
    assert large == pytest.approx(small * math.sqrt(174 / 1832), rel=1e-9)


def test_power_increases_with_effect_and_cases() -> None:
    assert power_paired(0.05, 0.25, 174) < power_paired(0.10, 0.25, 174)
    assert power_paired(0.05, 0.25, 174) < power_paired(0.05, 0.25, 1832)
    assert 0.0 <= power_paired(0.0, 0.25, 174) <= 1.0


def test_power_at_mde_is_about_target() -> None:
    discordance = 0.25
    n = 500
    delta = mde_paired(discordance, n)
    assert power_paired(delta, discordance, n) == pytest.approx(0.80, abs=0.01)
