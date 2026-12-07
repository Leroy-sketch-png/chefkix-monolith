from __future__ import annotations

import numpy as np
import pytest

from tools.research.l50.feature_coverage import summarize_coverage


def test_coverage_counts_case_and_candidate_missingness_by_stratum() -> None:
    source = np.asarray([0, 1, 2, 3], dtype=np.int64)
    positive = np.asarray([1, 2, 3, 0], dtype=np.int64)
    candidates = np.asarray([[1, 2], [2, 3], [3, 0], [0, 1]], dtype=np.int64)
    present = np.asarray([True, True, False, False])
    strata = ["repeated", "repeated", "unseen", "unseen"]

    report = summarize_coverage(source, positive, candidates, strata, present)
    overall = report["overall"]

    assert overall["cases"] == 4
    assert overall["source_present"] == 2
    assert overall["positive_present"] == 2
    assert overall["source_and_positive_present"] == 1
    assert overall["all_candidates_present"] == 1
    assert overall["candidate_slots"] == 8
    assert overall["missing_candidate_slots"] == 4
    assert report["by_stratum"]["repeated"]["cases"] == 2
    assert report["by_stratum"]["repeated"]["all_candidates_present"] == 0
    assert report["by_stratum"]["unseen"]["cases"] == 2
    assert report["by_stratum"]["unseen"]["all_candidates_present"] == 1


def test_coverage_refuses_misaligned_case_arrays() -> None:
    with pytest.raises(ValueError, match="share the same case count"):
        summarize_coverage(
            np.asarray([0]),
            np.asarray([1]),
            np.asarray([[1, 2]]),
            [],
            np.asarray([True, True, True]),
        )
