import shutil
from pathlib import Path

import pytest

from tools.research.c3.paired_allergen_screening import EvaluationError, evaluate
from tools.research.c3.verified_allergen_manifest import load_manifest


BUNDLE = Path(__file__).with_name("source-defined-replay")


def test_recorded_replay_keeps_conflicts_separate_from_unknowns():
    document, receipt = load_manifest(BUNDLE / "manifest.json")
    assert receipt["manifest_status"] == "referenced_bytes_verified"
    assert receipt["evidence_class"] == "source_bound_unadjudicated"
    report = evaluate(document)
    counts = report["known_candidate_violation_counts"]
    assert (counts["before"]["violations"], counts["after"]["violations"]) == (2, 0)
    assert report["case_counts"]["after_declared_group_violation_unknown"] == 1
    for label in document["labels"]:
        assert label["trace_policy_violation"] == "unknown"
        if label["declared_group_violation"] == "yes":
            assert label["sources"]
        else:
            assert label["declared_group_violation"] == "unknown"


def test_changed_labels_bytes_are_refused(tmp_path):
    bundle = tmp_path / "bundle"
    shutil.copytree(BUNDLE, bundle)
    labels = bundle / "labels.json"
    labels.write_bytes(labels.read_bytes() + b"\n")
    with pytest.raises(EvaluationError, match="labels artifact byte hash mismatch"):
        load_manifest(bundle / "manifest.json")
