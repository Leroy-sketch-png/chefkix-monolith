from __future__ import annotations

import numpy as np

from tools.research.l50.identity_decisiveness import _counts


def test_counts_separates_case_eligibility_from_slate_completeness() -> None:
    present = np.array([True, True, False, True, False])
    source = np.array([0, 2])
    positive = np.array([1, 4])
    candidates = np.array([[0, 1, 2], [0, 1, 3]])

    counts = _counts(present, source, positive, candidates, ["repeated", "unseen"])

    assert counts["cases"] == 2
    assert counts["source_present"] == 1
    assert counts["positive_present"] == 1
    assert counts["source_and_positive_present"] == 1
    assert counts["full_sampled_slates"] == 1
    assert counts["by_stratum"]["repeated"]["source_and_positive_present"] == 1
    assert counts["by_stratum"]["repeated"]["full_sampled_slates"] == 0
    assert counts["by_stratum"]["unseen"]["source_and_positive_present"] == 0
    assert counts["by_stratum"]["unseen"]["full_sampled_slates"] == 1
