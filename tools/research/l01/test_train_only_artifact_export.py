import hashlib

import pytest
import torch

from tools.research.l01.train_only_artifact_export import (
    ARMS,
    FROZEN_CASE_IDS,
    FROZEN_CASES_COMMIT,
    FROZEN_CASES_SHA256,
    HOLDOUT_DENYLIST_SHA256,
    SEEDS,
    build_train_only_manifest,
    instrument_runner_source,
    load_fresh_labels,
    load_holdout_denylist,
    mask_train_candidates,
    validate_active_slate,
    validate_export_records,
)


def _locked_fixture():
    return {
        "program": "9a23118d261aa37846391e256f3f5f2e96601603590489d3b6dfbeb7c4a2eff2",
        "plan": {"seed": 1},
        "scopes": {
            "strict": {
                "features": {"a": {}, "b": {}, "c": {}, "d": {}},
                "parts": {
                    "train": [["a", "b"]],
                    "dev": [["a", "c"]],
                    "test": [["a", "d"]],
                },
            }
        },
    }


def _runner_fixture():
    return '''
def freeze():
    external_call()
class Attention(nn.Module):
    pass
def execute(pin):
    manifest=json.loads(bound(OUT,pin))
    for name,scope in manifest["scopes"].items():
        features,parts=scope["features"],scope["parts"]
        assert scope["test_sha256"]==sha(json.dumps(parts["test"]).encode())
        assert all(sw[idx[a],idx[b]]==0 for a,b in parts["test"]+parts["dev"])
        test=[(idx[a],idx[b],tuple(sorted((a,b)))) for a,b in parts["test"]]
        groups=sorted({g for _,_,g in test})
        for mode in ("gating","concat","semantic"):
            for seed in PLAN["seeds"]:
                valid=~torch.eye(size,dtype=torch.bool)
                with torch.no_grad():
                    scores=model(*args).masked_fill(~valid,-torch.inf).numpy()
                    logits=logits[list(tr[0])].masked_fill(~(valid[list(tr[0])]&train_nodes),-1e9)
                vals=c.defaultdict(list)
                for a,b,g in test:
                    rank=int(np.flatnonzero(np.argsort(-scores[a],kind="stable")==b)[0])+1
            arrays[mode]=np.mean(seeds,axis=0)
        rng=np.random.default_rng(4009)
if sys.argv[1:]==["freeze"]: freeze()
'''


def _previously_scored_fixture():
    return {"folds": {"a/b": 1, "a/c": 2}}


def _holdout_fixture():
    pairs = [("a", "b"), ("a", "c"), ("b", "c"), ("c", "d"), ("a", "d")]
    cases = [
        {
            "case_id": case_id,
            "query_ids": [left],
            "query_mapping_status": "exact",
            "candidate_ids": [right],
            "exact_form_eligible": True,
        }
        for case_id, (left, right) in zip(sorted(FROZEN_CASE_IDS), pairs)
    ]
    return {
        "frozen_manifest_commit": FROZEN_CASES_COMMIT,
        "frozen_manifest_sha256": FROZEN_CASES_SHA256,
        "cases": cases,
        "holdout_pair_keys": ["a/b", "a/c", "a/d", "b/c", "c/d"],
    }


def test_training_manifest_requires_fresh_labels_and_excludes_old_evaluation_pairs():
    locked = _locked_fixture()
    fresh = {"train_pairs": [["b", "d"], ["d", "b"]]}
    training, metadata = build_train_only_manifest(
        locked, fresh, "f" * 64, _previously_scored_fixture(), _holdout_fixture()
    )
    parts = training["scopes"]["strict"]["parts"]
    assert list(parts) == ["train"]
    assert parts["train"] == [["b", "d"], ["d", "b"]]
    assert "dev" not in parts and "test" not in parts
    assert metadata["excluded_old_or_locked_unordered_pair_count"] == 3
    assert metadata["evaluation_performed"] is False
    assert metadata["feature_universe_is_transductive"] is True


def test_previously_scored_pair_cannot_be_reused_for_training():
    with pytest.raises(ValueError, match="previously scored or locked-run"):
        build_train_only_manifest(
            _locked_fixture(),
            {"train_pairs": [["b", "a"]]},
            "f" * 64,
            _previously_scored_fixture(),
            _holdout_fixture(),
        )


def test_locked_evaluation_pair_cannot_be_reused_as_fresh_training():
    with pytest.raises(ValueError, match="previously scored or locked-run"):
        build_train_only_manifest(
            _locked_fixture(),
            {"train_pairs": [["d", "a"]]},
            "f" * 64,
            {"folds": {}},
            _holdout_fixture(),
        )


def test_bad_fresh_source_pin_and_missing_pairs_fail_closed():
    with pytest.raises(ValueError, match="SHA-256"):
        load_fresh_labels(b"{}", "F" * 64)
    with pytest.raises(ValueError, match="required"):
        build_train_only_manifest(
            _locked_fixture(), {"train_pairs": []}, "f" * 64,
            _previously_scored_fixture(),
            _holdout_fixture(),
        )


def test_frozen_case_pair_cannot_be_used_as_positive_training_label():
    with pytest.raises(ValueError, match="frozen score-slate pair"):
        build_train_only_manifest(
            _locked_fixture(),
            {"train_pairs": [["b", "c"]]},
            "f" * 64,
            {"folds": {}},
            _holdout_fixture(),
        )


def test_inexact_active_slate_fails_before_training():
    holdout = _holdout_fixture()
    holdout["cases"][0]["query_mapping_status"] = "proxy_only"
    with pytest.raises(ValueError, match="exact-form feature coverage"):
        build_train_only_manifest(
            _locked_fixture(),
            {"train_pairs": [["b", "d"]]},
            "f" * 64,
            {"folds": {}},
            holdout,
        )


def test_pinned_real_slate_denylist_is_complete_but_exact_coverage_blocks_run():
    repo = __import__("pathlib").Path(__file__).resolve().parents[3]
    denylist_path = repo / "evidence" / "lead-l01-cook-centered-holdout-pairs-20261211.json"
    holdout, digest = load_holdout_denylist(denylist_path.read_bytes())
    assert digest == HOLDOUT_DENYLIST_SHA256
    assert holdout["frozen_manifest_commit"] == FROZEN_CASES_COMMIT
    assert holdout["frozen_manifest_sha256"] == FROZEN_CASES_SHA256
    crlf_holdout, crlf_digest = load_holdout_denylist(
        denylist_path.read_bytes().replace(b"\n", b"\r\n")
    )
    assert crlf_digest == digest and crlf_holdout == holdout
    assert len(holdout["cases"]) == len(FROZEN_CASE_IDS) == 5
    assert len(holdout["holdout_pair_keys"]) == 6
    with pytest.raises(ValueError, match="bytes do not match"):
        load_holdout_denylist(denylist_path.read_bytes() + b" ")
    # 01096 is absent from strict features; the unresolved/proxy mappings also
    # fail exact-case admission before any train/score path can run.
    available = {node_id: {} for node_id in ("01001", "01077", "01124", "04053", "20080", "20081")}
    with pytest.raises(ValueError, match="exact-form feature coverage"):
        validate_active_slate(holdout, available)
    complete = _holdout_fixture()
    complete["holdout_pair_keys"].pop()
    with pytest.raises(ValueError, match="does not cover every"):
        validate_active_slate(complete, {node_id: {} for node_id in "abcd"})


def test_frozen_pairs_are_excluded_from_full_softmax_negative_candidates_both_directions():
    valid = torch.ones((4, 4), dtype=torch.bool)
    index = {key: pos for pos, key in enumerate(("a", "b", "c", "d"))}
    masked = mask_train_candidates(valid, index, [("a", "c"), ("b", "d")])
    assert not masked[0, 2] and not masked[2, 0]
    assert not masked[1, 3] and not masked[3, 1]
    assert masked[0, 1] and masked[1, 0]
    with pytest.raises(ValueError, match="absent"):
        mask_train_candidates(valid, index, [("a", "missing")])


def test_fresh_label_bytes_must_match_independent_pin():
    raw = b'{"train_pairs":[["b","d"]]}'
    digest = hashlib.sha256(raw).hexdigest()
    assert load_fresh_labels(raw, digest) == {"train_pairs": [["b", "d"]]}
    with pytest.raises(ValueError, match="does not match"):
        load_fresh_labels(raw + b" ", digest)


def test_export_instrumentation_removes_scoring_and_keeps_two_arms():
    source = _runner_fixture()
    instrumented = instrument_runner_source(
        source, hashlib.sha256(source.encode()).hexdigest()
    )
    assert 'for mode in ("gating","concat","semantic"):' in instrumented
    assert "external_call" not in instrumented
    assert "scores=model(" not in instrumented
    assert "rank=int(" not in instrumented
    assert 'parts["test"]' not in instrumented
    assert 'parts["dev"]' not in instrumented
    assert "torch.save(payload,artifact_path)" in instrumented
    assert "train_valid=mask_train_candidates(valid,idx,HOLDOUT_PAIR_KEYS)" in instrumented
    assert "masked_fill(~(train_valid[list(tr[0])]&train_nodes),-1e9)" in instrumented
    assert "masked_fill(~(valid[list(tr[0])]&train_nodes),-1e9)" not in instrumented


def test_export_requires_both_arms_for_every_seed():
    complete = [
        {"arm": arm, "seed": seed}
        for arm in ARMS
        for seed in SEEDS
    ]
    validate_export_records(complete)
    with pytest.raises(ValueError, match="all three arms"):
        validate_export_records(complete[:-1])
