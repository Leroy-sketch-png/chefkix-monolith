from __future__ import annotations

import pytest

from tools.research.l50.project_foodb_206 import select_dimension_columns


def test_selects_by_stable_ids_and_preserves_source_order() -> None:
    dimensions = [
        {"id": 71, "name": "first"},
        {"id": 92, "name": "second"},
        {"id": 19, "name": "third"},
        {"id": 35, "name": "fourth"},
    ]
    # The input ID set order is irrelevant; output columns follow source order.
    assert select_dimension_columns(dimensions, {35, 71, 19}) == [0, 2, 3]


def test_refuses_missing_selected_compound_id() -> None:
    dimensions = [{"id": 71}, {"id": 92}]
    with pytest.raises(ValueError, match="absent from fingerprints: 1"):
        select_dimension_columns(dimensions, {71, 93})


def test_refuses_duplicate_dimension_ids() -> None:
    dimensions = [{"id": 71}, {"id": 71}]
    with pytest.raises(ValueError, match="duplicate FooDB dimension id 71"):
        select_dimension_columns(dimensions, {71})
