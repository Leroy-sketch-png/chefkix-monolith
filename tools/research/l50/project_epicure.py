"""Project a pinned Epicure-Core table onto a local graph by exact identity.

This produces a feature-presence preparation artifact only. It never guesses
aliases, imputes missing values, opens labels, or runs a model. Unmatched rows
remain NaN and have a false presence mask; downstream training must refuse
until a missingness strategy and input contract are approved.

The only permitted name normalization is explicit and reversible for the source
pair seen here: NFKC, strip, casefold, replace `_` by space, collapse whitespace.
The receipt records that transformation. No fuzzy matching or ingredient
identity inference is performed.

Usage:
    python -m tools.research.l50.project_epicure \
        --epicure-dir D:/chefkix-inputs/epicure-core-d31ebb5 \
        --graph-names evidence/l50-real-graph-20261206/names.json \
        --graph evidence/l50-real-graph-20261206/graph.pt \
        --out-dir evidence/l50-real-graph-20261206/epicure-projection
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import unicodedata
from typing import Any, Dict, List, Optional, Sequence, Tuple

EXPECTED_DIM = 300
LICENSE_ID = "CC-BY-4.0"
MODELS = {
    "core": {
        "repo_id": "Kaikaku/epicure-core",
        "revision": "d31ebb5af8e92bbaf5cb67381d5006d4ea8368b7",
        "signal_kind": "blended FlavorDB ingredient-compound walks plus ingredient-ingredient walks",
    },
    "cooc": {
        "repo_id": "Kaikaku/epicure-cooc",
        "revision": "03edd311adde6e39a2eb6f9f3fa78f7396be6b53",
        "signal_kind": "ingredient-ingredient NPMI recipe-context walks only; no chemistry signal",
    },
}


def model_spec(model_kind: str) -> Dict[str, str]:
    try:
        return MODELS[model_kind]
    except KeyError as exc:
        raise ValueError(f"unsupported Epicure model kind: {model_kind}") from exc


EXPECTED_REPO = MODELS["core"]["repo_id"]
EXPECTED_REVISION = MODELS["core"]["revision"]


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_name(value: str) -> str:
    """Apply the one predeclared mechanical name transform; never fuzzy-match."""
    value = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    value = value.replace("_", " ")
    return re.sub(r"\s+", " ", value)


def verify_hf_tree(
    epicure_dir: str, expected_revision: str = EXPECTED_REVISION
) -> Dict[str, Any]:
    """Verify local download bytes against Hugging Face's pinned tree metadata."""
    tree_path = os.path.join(
        epicure_dir, ".cache", "huggingface", "trees", f"{expected_revision}.json"
    )
    if not os.path.isfile(tree_path):
        raise ValueError(
            "pinned Hugging Face tree manifest is missing; fetch with `hf download ... "
            f"--revision {expected_revision} --local-dir <dir>`"
        )
    manifest_bytes = open(tree_path, "rb").read()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    files = manifest.get("files", {})
    checked = {}
    for name in ("embeddings.safetensors", "vocab.json", "config.json", "LICENSE"):
        record = files.get(name)
        path = os.path.join(epicure_dir, name)
        if not record or not os.path.isfile(path):
            raise ValueError(f"pinned tree or local download lacks {name}")
        data = open(path, "rb").read()
        if len(data) != int(record["size"]):
            raise ValueError(f"size mismatch against pinned tree for {name}")
        if record.get("lfs_sha256"):
            digest = hashlib.sha256(data).hexdigest()
            expected = record["lfs_sha256"]
            algorithm = "sha256-lfs"
        else:
            git_header = f"blob {len(data)}\0".encode("ascii")
            digest = hashlib.sha1(git_header + data).hexdigest()
            expected = record["blob_id"]
            algorithm = "git-blob-sha1"
        if digest != expected:
            raise ValueError(f"{algorithm} mismatch against pinned tree for {name}")
        checked[name] = {
            "size": len(data),
            "digest_algorithm": algorithm,
            "digest": digest,
        }
    return {
        "revision": expected_revision,
        "tree_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "checked_files": checked,
    }


def project_rows(
    embeddings: Any,
    vocab: Dict[str, int],
    graph_names: Sequence[str],
) -> Tuple[Any, Any, Any, Dict[str, Any]]:
    """Return NaN-preserving projection, presence mask and row-index mapping.

    `embedding_rows[i]` is the Epicure vocabulary row for graph node i, or -1
    when the exact normalized name is absent/ambiguous. `features[i]` stays NaN
    in the latter cases; it must not be silently fed to a model.
    """
    import numpy as np

    array = np.asarray(embeddings)
    if array.ndim != 2 or array.shape[1] != EXPECTED_DIM:
        raise ValueError(f"expected [V,{EXPECTED_DIM}] embeddings; got {array.shape}")
    if not np.isfinite(array).all():
        raise ValueError("embedding matrix contains non-finite values")
    if len(vocab) != array.shape[0]:
        raise ValueError(f"vocab size {len(vocab)} != embedding rows {array.shape[0]}")

    indices = [int(value) for value in vocab.values()]
    if len(set(indices)) != len(indices) or set(indices) != set(range(array.shape[0])):
        raise ValueError("vocab indices must be a unique complete 0..V-1 permutation")

    by_name: Dict[str, List[int]] = {}
    for name, row in vocab.items():
        by_name.setdefault(normalize_name(name), []).append(int(row))

    graph_by_name: Dict[str, List[int]] = {}
    for node_index, name in enumerate(graph_names):
        graph_by_name.setdefault(normalize_name(name), []).append(node_index)

    features = np.full((len(graph_names), array.shape[1]), np.nan, dtype=np.float32)
    present = np.zeros(len(graph_names), dtype=np.bool_)
    embedding_rows = np.full(len(graph_names), -1, dtype=np.int64)
    ambiguous_vocab_names = {name for name, rows in by_name.items() if len(rows) != 1}
    ambiguous_graph_names = {name for name, rows in graph_by_name.items() if len(rows) != 1}
    ambiguous_graph_nodes = 0
    ambiguous_vocab_nodes = 0

    for node_index, name in enumerate(graph_names):
        key = normalize_name(name)
        if key in ambiguous_graph_names:
            ambiguous_graph_nodes += 1
            continue
        rows = by_name.get(key, [])
        if len(rows) > 1:
            ambiguous_vocab_nodes += 1
            continue
        if len(rows) == 1:
            source_row = rows[0]
            features[node_index] = array[source_row].astype(np.float32, copy=False)
            present[node_index] = True
            embedding_rows[node_index] = source_row

    coverage = int(present.sum())
    counts = {
        "graph_nodes": len(graph_names),
        "matched_one_to_one": coverage,
        "unmatched": int((embedding_rows == -1).sum()) - ambiguous_graph_nodes - ambiguous_vocab_nodes,
        "ambiguous_graph_nodes": ambiguous_graph_nodes,
        "ambiguous_vocab_nodes": ambiguous_vocab_nodes,
        "coverage_fraction": coverage / len(graph_names) if graph_names else None,
        "normalized_vocab_collisions": len(ambiguous_vocab_names),
        "normalized_graph_name_collisions": len(ambiguous_graph_names),
    }
    return features, present, embedding_rows, counts


def build_projection(
    epicure_dir: str,
    graph_names_path: str,
    graph_path: str,
    out_dir: str,
    model_kind: str = "core",
) -> Dict[str, Any]:
    import numpy as np
    from safetensors.numpy import load_file

    spec = model_spec(model_kind)
    epicure_dir = os.path.abspath(epicure_dir)
    graph_names_path = os.path.abspath(graph_names_path)
    graph_path = os.path.abspath(graph_path)

    expected_files = ["embeddings.safetensors", "vocab.json", "config.json", "LICENSE"]
    missing = [name for name in expected_files if not os.path.isfile(os.path.join(epicure_dir, name))]
    if missing:
        raise FileNotFoundError(f"missing Epicure files: {missing}")
    source_integrity = verify_hf_tree(epicure_dir, spec["revision"])

    config = json.load(open(os.path.join(epicure_dir, "config.json"), encoding="utf-8"))
    if int(config.get("d_model", -1)) != EXPECTED_DIM:
        raise ValueError(f"config d_model is not {EXPECTED_DIM}: {config.get('d_model')}")
    if int(config.get("vocab_size", -1)) != 1790:
        raise ValueError(f"unexpected pinned Epicure vocab_size: {config.get('vocab_size')}")

    tensors = load_file(os.path.join(epicure_dir, "embeddings.safetensors"))
    if set(tensors) != {"embeddings"}:
        raise ValueError(f"expected only the embeddings tensor, got {sorted(tensors)}")
    vocab = json.load(open(os.path.join(epicure_dir, "vocab.json"), encoding="utf-8"))
    name_payload = json.load(open(graph_names_path, encoding="utf-8"))
    graph_names = name_payload["nodes"]
    if not isinstance(graph_names, list) or not all(isinstance(name, str) for name in graph_names):
        raise ValueError("graph names must be an ordered list of strings")

    features, present, embedding_rows, overlap = project_rows(
        tensors["embeddings"], vocab, graph_names
    )

    os.makedirs(out_dir, exist_ok=True)
    features_path = os.path.join(out_dir, "semantic_features.npy")
    mask_path = os.path.join(out_dir, "semantic_present.npy")
    rows_path = os.path.join(out_dir, "epicure_row_by_graph_node.npy")
    receipt_path = os.path.join(out_dir, "projection_receipt.json")

    np.save(features_path, features, allow_pickle=False)
    np.save(mask_path, present, allow_pickle=False)
    np.save(rows_path, embedding_rows, allow_pickle=False)

    receipt = {
        "record_type": "l50_epicure_identity_projection",
        "state": "FEATURE_PREPARATION_ONLY_NOT_MODEL_INPUT_APPROVAL",
        "claim_eligible": False,
        "source": {
            "repo_id": spec["repo_id"],
            "revision": spec["revision"],
            "signal_kind": spec["signal_kind"],
            "license": LICENSE_ID,
            "files": {
                name: sha256_file(os.path.join(epicure_dir, name)) for name in expected_files
            },
            "hub_tree_verification": source_integrity,
            "config": {
                "schema": config.get("schema"),
                "d_model": config.get("d_model"),
                "vocab_size": config.get("vocab_size"),
            },
        },
        "graph": {
            "names_path": graph_names_path,
            "names_sha256": sha256_file(graph_names_path),
            "graph_path": graph_path,
            "graph_sha256": sha256_file(graph_path),
        },
        "name_match": {
            "method": "exact equality after NFKC, strip, casefold, underscore-to-space, whitespace collapse",
            "fuzzy_aliases_used": False,
            "counts": overlap,
        },
        "output": {
            "features_path": features_path,
            "features_sha256": sha256_file(features_path),
            "presence_mask_path": mask_path,
            "presence_mask_sha256": sha256_file(mask_path),
            "embedding_row_map_path": rows_path,
            "embedding_row_map_sha256": sha256_file(rows_path),
            "shape": list(features.shape),
            "missing_values_are_nan": True,
            "missingness_is_not_imputed": True,
        },
        "limits": [
            "the 300-D table is one feature block only; nutrition/chemistry remain absent",
            "identity projection is lexical after the recorded transform, not semantic equivalence",
            "no model was trained or evaluated by this projection step",
            "MISKG-derived labels and Recipe1MSubs rights remain separate acceptance gates",
            "the official Recipe1MSubs test partition was not read",
        ],
    }
    with open(receipt_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    receipt["receipt_path"] = receipt_path
    receipt["receipt_sha256"] = sha256_file(receipt_path)
    return receipt


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epicure-dir", required=True)
    parser.add_argument("--graph-names", required=True)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--model-kind", choices=sorted(MODELS), default="core")
    args = parser.parse_args(argv)

    receipt = build_projection(
        args.epicure_dir,
        args.graph_names,
        args.graph,
        args.out_dir,
        model_kind=args.model_kind,
    )
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
