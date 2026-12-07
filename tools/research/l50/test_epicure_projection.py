from __future__ import annotations

import hashlib
import json
import os

import numpy as np
import pytest

from tools.research.l50.project_epicure import (
    EXPECTED_DIM,
    EXPECTED_REVISION,
    project_rows,
    verify_hf_tree,
)


def _git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _write_tree(root, files, revision=EXPECTED_REVISION):
    tree_dir = os.path.join(root, ".cache", "huggingface", "trees")
    os.makedirs(tree_dir, exist_ok=True)
    manifest_files = {}
    for name, data in files.items():
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        if name == "embeddings.safetensors":
            manifest_files[name] = {
                "size": len(data),
                "lfs_size": len(data),
                "lfs_sha256": hashlib.sha256(data).hexdigest(),
            }
        else:
            manifest_files[name] = {
                "size": len(data),
                "blob_id": _git_blob_sha1(data),
            }
    manifest = {"format_version": 1, "files": manifest_files}
    path = os.path.join(tree_dir, f"{revision}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle)
    return path


def test_projection_maps_only_one_to_one_normalized_names() -> None:
    embeddings = np.arange(3 * EXPECTED_DIM, dtype=np.float32).reshape(3, EXPECTED_DIM)
    vocab = {"olive_oil": 0, "garlic": 1, "fish_sauce": 2}
    graph_names = ["olive oil", "garlic", "unmatched", "fish sauce"]

    features, present, rows, counts = project_rows(embeddings, vocab, graph_names)

    assert features.shape == (4, EXPECTED_DIM)
    assert present.tolist() == [True, True, False, True]
    assert rows.tolist() == [0, 1, -1, 2]
    assert np.array_equal(features[0], embeddings[0])
    assert np.isnan(features[2]).all()
    assert counts["matched_one_to_one"] == 3
    assert counts["unmatched"] == 1
    assert counts["ambiguous_graph_nodes"] == 0
    assert counts["ambiguous_vocab_nodes"] == 0


def test_projection_marks_vocab_normalization_collision_ambiguous() -> None:
    embeddings = np.ones((2, EXPECTED_DIM), dtype=np.float32)
    vocab = {"olive_oil": 0, "olive oil": 1}

    features, present, rows, counts = project_rows(embeddings, vocab, ["olive oil"])

    assert present.tolist() == [False]
    assert rows.tolist() == [-1]
    assert np.isnan(features[0]).all()
    assert counts["ambiguous_vocab_nodes"] == 1
    assert counts["unmatched"] == 0


def test_projection_marks_duplicate_graph_names_ambiguous() -> None:
    embeddings = np.ones((1, EXPECTED_DIM), dtype=np.float32)

    features, present, rows, counts = project_rows(
        embeddings, {"olive_oil": 0}, ["olive oil", "olive_oil"]
    )

    assert present.tolist() == [False, False]
    assert rows.tolist() == [-1, -1]
    assert np.isnan(features).all()
    assert counts["ambiguous_graph_nodes"] == 2


def test_projection_rejects_wrong_width_nonfinite_and_nonpermutation_vocab() -> None:
    with pytest.raises(ValueError, match="expected"):
        project_rows(np.ones((1, 299), dtype=np.float32), {"x": 0}, ["x"])
    with pytest.raises(ValueError, match="non-finite"):
        bad = np.ones((1, EXPECTED_DIM), dtype=np.float32)
        bad[0, 0] = np.nan
        project_rows(bad, {"x": 0}, ["x"])
    with pytest.raises(ValueError, match="permutation"):
        project_rows(np.ones((2, EXPECTED_DIM), dtype=np.float32), {"x": 0, "y": 0}, ["x"])


def test_pinned_tree_verification_checks_git_and_lfs_hashes(tmp_path) -> None:
    files = {
        "embeddings.safetensors": b"safe tensor bytes",
        "vocab.json": b'{"x": 0}',
        "config.json": b'{"d_model": 300}',
        "LICENSE": b"CC-BY-4.0",
    }
    tree_path = _write_tree(str(tmp_path), files)
    report = verify_hf_tree(str(tmp_path))
    assert report["revision"] == EXPECTED_REVISION
    assert report["checked_files"]["embeddings.safetensors"]["digest_algorithm"] == "sha256-lfs"
    assert report["checked_files"]["vocab.json"]["digest_algorithm"] == "git-blob-sha1"
    assert os.path.isfile(tree_path)


def test_pinned_tree_verification_rejects_tampered_file(tmp_path) -> None:
    files = {
        "embeddings.safetensors": b"safe tensor bytes",
        "vocab.json": b'{"x": 0}',
        "config.json": b'{"d_model": 300}',
        "LICENSE": b"CC-BY-4.0",
    }
    _write_tree(str(tmp_path), files)
    with open(os.path.join(str(tmp_path), "vocab.json"), "wb") as handle:
        handle.write(b'{"x": 4}')
    with pytest.raises(ValueError, match="mismatch"):
        verify_hf_tree(str(tmp_path))


def test_pinned_tree_reports_requested_model_revision(tmp_path) -> None:
    files = {
        "embeddings.safetensors": b"cooc bytes",
        "vocab.json": b'{"x": 0}',
        "config.json": b'{"d_model": 300}',
        "LICENSE": b"CC-BY-4.0",
    }
    revision = "03edd311adde6e39a2eb6f9f3fa78f7396be6b53"
    _write_tree(str(tmp_path), files, revision=revision)
    report = verify_hf_tree(str(tmp_path), expected_revision=revision)
    assert report["revision"] == revision
