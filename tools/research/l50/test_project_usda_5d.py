from __future__ import annotations

import pytest

from tools.research.l50.project_usda_5d import (
    extract_literal_dict,
    normalize_name,
    validate_table,
)
from tools.research.l50.audit_usda_table_provenance import _value_match


def test_extracts_dict_literal_with_trailing_comma() -> None:
    source = 'x = 1\nUSDA_NUTRITION = {\n    "Butter": [717, 81.1, 0.1, 0.9, 0.0],\n}\n'
    table = extract_literal_dict(source)
    assert table == {"Butter": [717, 81.1, 0.1, 0.9, 0.0]}


def test_normalizes_names_the_same_way_as_other_projections() -> None:
    assert normalize_name("  Olive_Oil  ") == "olive oil"
    assert normalize_name("Bok  Choy") == "bok choy"


def test_rejects_wrong_value_width() -> None:
    with pytest.raises(ValueError, match="4 values; expected 5"):
        validate_table({f"item{i}": [0, 0, 0, 0] for i in range(119)})


def test_rejects_negative_values() -> None:
    table = {f"item{i}": [1, 1, 1, 1, 1] for i in range(119)}
    table["item0"] = [1, 1, 1, 1, -1]
    with pytest.raises(ValueError, match="negative value"):
        validate_table(table)


def test_value_match_uses_rounding_tolerance_per_field() -> None:
    target = [155.0, 10.6, 1.1, 12.6, 0.0]
    assert _value_match([155.4, 10.64, 1.14, 12.64, 0.04], target)
    assert not _value_match([157.0, 10.6, 1.1, 12.6, 0.0], target)
    assert not _value_match([155.0, 10.7, 1.1, 12.6, 0.0], target)
    assert not _value_match([None, 10.6, 1.1, 12.6, 0.0], target)
