import hashlib

import pytest

from tools.research.l01.train_only_artifact_export import (
    ARMS,
    SEEDS,
    build_train_only_manifest,
    instrument_runner_source,
    load_fresh_labels,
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
                with torch.no_grad():
                    scores=model(*args).masked_fill(~valid,-torch.inf).numpy()
                vals=c.defaultdict(list)
                for a,b,g in test:
                    rank=int(np.flatnonzero(np.argsort(-scores[a],kind="stable")==b)[0])+1
            arrays[mode]=np.mean(seeds,axis=0)
        rng=np.random.default_rng(4009)
if sys.argv[1:]==["freeze"]: freeze()
'''


def _previously_scored_fixture():
    return {"folds": {"a/b": 1, "a/c": 2}}


def test_training_manifest_requires_fresh_labels_and_excludes_old_evaluation_pairs():
    locked = _locked_fixture()
    fresh = {"train_pairs": [["b", "d"], ["d", "b"]]}
    training, metadata = build_train_only_manifest(
        locked, fresh, "f" * 64, _previously_scored_fixture()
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
        )


def test_locked_evaluation_pair_cannot_be_reused_as_fresh_training():
    with pytest.raises(ValueError, match="previously scored or locked-run"):
        build_train_only_manifest(
            _locked_fixture(),
            {"train_pairs": [["d", "a"]]},
            "f" * 64,
            {"folds": {}},
        )


def test_bad_fresh_source_pin_and_missing_pairs_fail_closed():
    with pytest.raises(ValueError, match="SHA-256"):
        load_fresh_labels(b"{}", "F" * 64)
    with pytest.raises(ValueError, match="required"):
        build_train_only_manifest(
            _locked_fixture(), {"train_pairs": []}, "f" * 64,
            _previously_scored_fixture(),
        )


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
    assert 'for mode in ("gating","concat"):' in instrumented
    assert "external_call" not in instrumented
    assert "scores=model(" not in instrumented
    assert "rank=int(" not in instrumented
    assert 'parts["test"]' not in instrumented
    assert 'parts["dev"]' not in instrumented
    assert "torch.save(payload,artifact_path)" in instrumented


def test_export_requires_both_arms_for_every_seed():
    complete = [
        {"arm": arm, "seed": seed}
        for arm in ARMS
        for seed in SEEDS
    ]
    validate_export_records(complete)
    with pytest.raises(ValueError, match="both arms"):
        validate_export_records(complete[:-1])
