import json

import pytest
import torch
from torch import nn

from tools.research.l01.train_score_replacement_slate import (
    REPLACEMENT_CASE_IDS,
    _original_holdout_pairs,
    compare_arms,
    load_holdout_denylist,
    reused_train_manifest,
    validate_replacement_slate,
)


def _actual_slate_inputs():
    repo = __import__("pathlib").Path(__file__).resolve().parents[3]
    slate_path = repo / "evidence" / "lead-l01-cook-centered-replacement-slate-20261211.json"
    original_path = repo / "evidence" / "lead-l01-cook-centered-holdout-pairs-20261211.json"
    slate = json.loads(slate_path.read_bytes())
    feature_identity = {}
    for case in slate["cases"]:
        feature_identity.update(case["feature_identity"])
    source_features = {
        node_id: {"fdc": item["fdc_id"], "desc": item["description"]}
        for node_id, item in feature_identity.items()
    }
    locked_features = {node_id: {} for node_id in source_features}
    locked = {"scopes": {"strict": {"features": locked_features, "parts": {}}}}
    prior = {"folds": {}}
    original, _ = load_holdout_denylist(original_path.read_bytes())
    return slate_path, locked, {"features": source_features}, prior, original


def test_frozen_replacement_slate_has_exact_source_forms_and_unseen_pairs():
    slate_path, locked, source_frame, prior, original = _actual_slate_inputs()
    slate, pairs = validate_replacement_slate(
        slate_path.read_bytes(), locked, source_frame, prior, original
    )
    assert {case["case_id"] for case in slate["cases"]} == REPLACEMENT_CASE_IDS
    active_pairs = {
        tuple(sorted(pair.split("/"))) for pair in slate["all_new_case_pair_keys"]
    }
    assert active_pairs.issubset(set(pairs))
    assert len(pairs) == 9  # Includes one representable historical pair among active nodes.
    assert len(slate["all_new_case_pair_keys"]) == 8
    assert sum(
        label == "source_supported"
        for case in slate["cases"]
        for label in case["candidate_labels"].values()
    ) == 4


def test_replacement_slate_fails_closed_on_prior_pair_overlap():
    slate_path, locked, source_frame, _, original = _actual_slate_inputs()
    prior = {"folds": {"09181/09184": 4}}
    with pytest.raises(ValueError, match="previously scored or occurs"):
        validate_replacement_slate(
            slate_path.read_bytes(), locked, source_frame, prior, original
        )


def test_replacement_slate_fails_closed_on_wrong_source_description():
    slate_path, locked, source_frame, prior, original = _actual_slate_inputs()
    source_frame["features"]["11252"]["desc"] = "Lettuce, romaine, raw"
    with pytest.raises(ValueError, match="source form mismatch"):
        validate_replacement_slate(
            slate_path.read_bytes(), locked, source_frame, prior, original
        )


def test_original_holdout_pair_coverage_uses_pair_values_not_json_keys():
    assert _original_holdout_pairs(
        {"holdout_pair_keys": ["01001/01124", "01124/04053"]}
    ) == {("01001", "01124"), ("01124", "04053")}
    with pytest.raises(ValueError, match="canonical endpoint keys"):
        _original_holdout_pairs({"holdout_pair_keys": ["01124/01001"]})


def test_train_refit_contains_locked_train_only_and_discloses_prior_exposure():
    pairs = [[f"{i:05d}", f"{i + 500:05d}"] for i in range(185)]
    pairs.extend([[b, a] for a, b in pairs[:60]])
    locked = {
        "plan": {"seeds": [31, 67, 101]},
        "program": "pinned-runner",
        "scopes": {
            "strict": {
                "features": {},
                "parts": {"train": pairs, "dev": [["d", "e"]], "test": [["x", "y"]]},
            }
        },
    }
    manifest, metadata = reused_train_manifest(locked)
    parts = manifest["scopes"]["strict"]["parts"]
    assert set(parts) == {"train"}
    assert len(parts["train"]) == 245
    assert metadata["train_unordered_groups"] == 185
    assert "not independent/fresh training" in metadata["fit_source"]
    assert metadata["excluded_dev_and_test"] is True
    assert metadata["old_scores_or_ranks_read"] is False


def test_synthetic_checkpoint_write_load_round_trip(tmp_path):
    original = nn.Linear(3, 2)
    payload = {"metadata": {"synthetic": True}, "state_dict": original.state_dict()}
    checkpoint = tmp_path / "synthetic-checkpoint.pt"
    torch.save(payload, checkpoint)
    loaded = torch.load(checkpoint, map_location="cpu", weights_only=True)
    restored = nn.Linear(3, 2)
    restored.load_state_dict(loaded["state_dict"], strict=True)
    probe = torch.tensor([[0.25, -1.0, 2.0]])
    assert torch.equal(original(probe), restored(probe))


def test_comparison_leaves_unknowns_unpaired_and_counts_forced_contra_control():
    rows = []
    for arm in ("gating", "concat", "semantic"):
        for seed in (31, 67, 101):
            for case_id in sorted(REPLACEMENT_CASE_IDS):
                if case_id == "N-WHITES-CONTROL-01":
                    label = "explicitly_contraindicated_for_this_step"
                elif seed == 31:
                    label = "source_supported"
                else:
                    label = "unknown_not_listed"
                rows.append({"case_id": case_id, "arm": arm, "seed": seed, "top_label": label})
    summary = compare_arms(rows)
    assert summary["gating_vs_concat"]["ties"] == 5
    assert summary["gating_vs_concat"]["unpaired_unknown"] == 4
    assert summary["top_choice_counts_by_arm_case_seed"]["gating"]["N-WHITES-CONTROL-01"] == {
        "explicitly_contraindicated_for_this_step": 3
    }
