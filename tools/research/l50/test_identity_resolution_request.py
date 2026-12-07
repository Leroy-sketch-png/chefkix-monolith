from __future__ import annotations

from tools.research.l50.identity_resolution_request import _classify, normalize_name


def _crosswalk_row(pid: str, name: str, fid: int, cosine: float):
    return {
        "ingredient": pid,
        "flavordb": name,
        "flavordb_id": fid,
        "cosine_similarity": cosine,
    }


def _epicure(*names):
    return {normalize_name(name): [{"name": name, "row": index}] for index, name in enumerate(names)}


def test_no_processed_id() -> None:
    result = _classify([], {}, {})
    assert result["status"] == "no_miskg_processed_id"


def test_processed_id_without_crosswalk_row() -> None:
    result = _classify(["abc"], {}, {})
    assert result["status"] == "processed_id_without_flavordb_row"


def test_multiple_distinct_flavordb_candidates_are_ambiguous() -> None:
    crosswalk = {
        "a": _crosswalk_row("a", "Onion", 1, 0.9),
        "b": _crosswalk_row("b", "Shallot", 2, 0.8),
    }
    result = _classify(["a", "b"], crosswalk, _epicure("Onion", "Shallot"))
    assert result["status"] == "ambiguous_flavordb_mapping"
    assert len(result["flavordb_candidates"]) == 2


def test_single_candidate_absent_from_epicure() -> None:
    crosswalk = {"a": _crosswalk_row("a", "Ackee", 9, 1.0)}
    result = _classify(["a"], crosswalk, _epicure("Onion"))
    assert result["status"] == "flavordb_name_absent_from_epicure_vocab"


def test_single_candidate_non_unit_cosine() -> None:
    crosswalk = {"a": _crosswalk_row("a", "Onion", 1, 0.97)}
    result = _classify(["a"], crosswalk, _epicure("Onion"))
    assert result["status"] == "epicure_name_exact_cosine_below_one"


def test_single_candidate_unit_cosine_is_still_review_only() -> None:
    crosswalk = {"a": _crosswalk_row("a", "Onion", 1, 1.0)}
    result = _classify(["a"], crosswalk, _epicure("Onion"))
    assert result["status"] == "exact_name_and_unit_cosine"
    assert result["flavordb_candidates"][0]["epicure_rows"] == [{"vocabulary_name": "Onion", "row": 0}]
