"""Prepare a candidate 206-D FooDB block by exact compound identity.

The local native FooDB product-graph package contains 206 resolved compound
nodes. This tool checks whether those exact FooDB IDs occur in the official
255-D fingerprint artifact and, if so, projects the fingerprint to those
columns in the original FooDB dimension order.

The result is only a local research candidate. The product graph's compound
selection is not proven to be the feature contract consumed by
`research.hgat_model.py`; the output must not be used for a scored run until
that column manifest is accepted. No labels are read and no model is trained.

Usage:
    python -m tools.research.l50.project_foodb_206 \
        --fingerprints D:/.../foodb_fingerprints.json \
        --graph-names evidence/l50-real-graph-20261206/names.json \
        --native-nodes evidence/member-foodb-native-output-20261111/nodes.jsonl \
        --native-manifest evidence/member-foodb-native-output-20261111/manifest.json \
        --out-dir evidence/l50-real-graph-20261206/foodb-206-projection
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import unicodedata
from typing import Any, Dict, List, Optional, Sequence, Tuple

EXPECTED_FINGERPRINTS_SHA256 = "e4940b6f3c6092fa32f061da4011dd446caa58122f563afdad83ce7e1cf5b3e1"
EXPECTED_NATIVE_NODES_SHA256 = "ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94"
EXPECTED_NATIVE_MANIFEST_SHA256 = "a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f"
EXPECTED_FINGERPRINT_DIM = 255
EXPECTED_SELECTED_DIM = 206


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    value = value.replace("_", " ")
    return re.sub(r"\s+", " ", value)


def load_native_compound_ids(nodes_path: str) -> List[int]:
    ids = []
    with open(nodes_path, "r", encoding="utf-8") as handle:
        for line in handle:
            node = json.loads(line)
            if node.get("node_type") != "Compound":
                continue
            prefix = "foodb:1.0:compound-id:"
            node_id = node.get("node_id", "")
            if not node_id.startswith(prefix):
                raise ValueError(f"unexpected FooDB compound node ID form: {node_id!r}")
            ids.append(int(node_id[len(prefix) :]))
    if len(ids) != len(set(ids)):
        raise ValueError("native FooDB compound IDs are not unique")
    if len(ids) != EXPECTED_SELECTED_DIM:
        raise ValueError(f"expected {EXPECTED_SELECTED_DIM} native compound nodes; got {len(ids)}")
    return ids


def select_dimension_columns(dimensions: Sequence[Dict[str, Any]], selected_ids: set) -> List[int]:
    """Project a known compound-ID set into source dimension order, never by width."""
    id_to_index: Dict[int, int] = {}
    for index, dimension in enumerate(dimensions):
        foodb_id = int(dimension["id"])
        if foodb_id in id_to_index:
            raise ValueError(f"duplicate FooDB dimension id {foodb_id}")
        id_to_index[foodb_id] = index
    missing_ids = sorted(selected_ids - set(id_to_index))
    if missing_ids:
        raise ValueError(f"selected FooDB compound IDs absent from fingerprints: {len(missing_ids)}")
    columns = [
        index for index, dimension in enumerate(dimensions) if int(dimension["id"]) in selected_ids
    ]
    if len(columns) != len(selected_ids):
        raise ValueError(f"selected-ID projection is not one-to-one: {len(columns)} of {len(selected_ids)}")
    return columns


def project_foodb_206(
    fingerprints_path: str,
    graph_names_path: str,
    native_nodes_path: str,
    native_manifest_path: str,
    out_dir: str,
) -> Dict[str, Any]:
    import numpy as np

    pins = {
        "fingerprints": (fingerprints_path, EXPECTED_FINGERPRINTS_SHA256),
        "native_nodes": (native_nodes_path, EXPECTED_NATIVE_NODES_SHA256),
        "native_manifest": (native_manifest_path, EXPECTED_NATIVE_MANIFEST_SHA256),
    }
    actual = {name: sha256_file(path) for name, (path, _expected) in pins.items()}
    for name, (_path, expected) in pins.items():
        if actual[name] != expected:
            raise ValueError(f"{name} SHA-256 mismatch: expected {expected}, got {actual[name]}")

    payload = json.load(open(fingerprints_path, "r", encoding="utf-8"))
    if int(payload.get("dim", -1)) != EXPECTED_FINGERPRINT_DIM:
        raise ValueError(f"expected official FooDB dim {EXPECTED_FINGERPRINT_DIM}; got {payload.get('dim')}")
    dimensions = payload.get("dimensions", [])
    if len(dimensions) != EXPECTED_FINGERPRINT_DIM:
        raise ValueError(f"expected {EXPECTED_FINGERPRINT_DIM} dimension records; got {len(dimensions)}")

    native_manifest = json.load(open(native_manifest_path, "r", encoding="utf-8"))
    manifest_node_hash = native_manifest.get("outputs", {}).get("nodes.jsonl")
    if manifest_node_hash != actual["native_nodes"]:
        raise ValueError("native nodes file hash does not match its manifest")
    declared_count = native_manifest.get("counts", {}).get("selected_resolved_compound_nodes")
    if declared_count != EXPECTED_SELECTED_DIM:
        raise ValueError(f"native manifest declares {declared_count} selected compound nodes")

    selected_ids = set(load_native_compound_ids(native_nodes_path))
    selected_columns = select_dimension_columns(dimensions, selected_ids)
    if len(selected_columns) != EXPECTED_SELECTED_DIM:
        raise ValueError(f"expected {EXPECTED_SELECTED_DIM} selected columns; got {len(selected_columns)}")

    graph_payload = json.load(open(graph_names_path, "r", encoding="utf-8"))
    graph_names = graph_payload["nodes"]
    if not isinstance(graph_names, list) or not all(isinstance(name, str) for name in graph_names):
        raise ValueError("graph names must be an ordered list of strings")

    fingerprints = payload.get("fingerprints", {})
    by_normalized_name: Dict[str, List[str]] = {}
    for name in fingerprints:
        by_normalized_name.setdefault(normalize_name(name), []).append(name)
    collisions = {name: values for name, values in by_normalized_name.items() if len(values) != 1}

    features = np.full((len(graph_names), EXPECTED_SELECTED_DIM), np.nan, dtype=np.float32)
    present = np.zeros(len(graph_names), dtype=np.bool_)
    graph_food_names: List[Optional[str]] = [None] * len(graph_names)
    ambiguous = 0
    for node_index, graph_name in enumerate(graph_names):
        key = normalize_name(graph_name)
        choices = by_normalized_name.get(key, [])
        if len(choices) > 1:
            ambiguous += 1
            continue
        if len(choices) == 1:
            vector = np.asarray(fingerprints[choices[0]], dtype=np.float32)
            if vector.shape != (EXPECTED_FINGERPRINT_DIM,):
                raise ValueError(f"fingerprint width mismatch for graph node {node_index}")
            if not np.isfinite(vector).all() or not np.isin(vector, [0.0, 1.0]).all():
                raise ValueError(f"non-binary or non-finite FooDB fingerprint at graph node {node_index}")
            features[node_index] = vector[selected_columns]
            present[node_index] = True
            graph_food_names[node_index] = choices[0]

    os.makedirs(out_dir, exist_ok=True)
    features_path = os.path.join(out_dir, "chemical_features.npy")
    present_path = os.path.join(out_dir, "chemical_present.npy")
    column_map_path = os.path.join(out_dir, "fooDB_206_column_map.json")
    receipt_path = os.path.join(out_dir, "projection_receipt.json")
    np.save(features_path, features, allow_pickle=False)
    np.save(present_path, present, allow_pickle=False)

    column_map = [
        {
            "model_candidate_column": output_index,
            "official_fingerprint_column": source_index,
            "foodb_compound_id": int(dimensions[source_index]["id"]),
            "foodb_public_id": dimensions[source_index].get("public_id"),
            "name": dimensions[source_index].get("name"),
        }
        for output_index, source_index in enumerate(selected_columns)
    ]
    with open(column_map_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(column_map, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    receipt = {
        "record_type": "l50_foodb_206_dimension_projection",
        "state": "CANDIDATE_FEATURE_PREPARATION_NOT_MODEL_CONTRACT_APPROVAL",
        "claim_eligible": False,
        "source": {
            "fingerprints_sha256": actual["fingerprints"],
            "native_nodes_sha256": actual["native_nodes"],
            "native_manifest_sha256": actual["native_manifest"],
            "fooDB_release": payload.get("provenance", {}).get("authority"),
            "license": payload.get("provenance", {}).get("license"),
            "selection": "206 native resolved compound IDs, projected in the original official 255-dimension order",
        },
        "graph": {
            "names_path": os.path.abspath(graph_names_path),
            "names_sha256": sha256_file(graph_names_path),
            "node_count": len(graph_names),
        },
        "alignment": {
            "selected_compound_nodes": len(selected_ids),
            "official_dimensions": len(dimensions),
            "matched_compound_ids": len(selected_ids),
            "candidate_chemical_dim": len(selected_columns),
            "fingerprint_rows_matched_to_graph_names": int(present.sum()),
            "graph_nodes_unmatched": int((~present).sum()),
            "ambiguous_graph_name_matches": ambiguous,
            "name_transform": "NFKC, strip, casefold, underscore-to-space, whitespace collapse; no fuzzy aliases",
        },
        "output": {
            "features_path": features_path,
            "features_sha256": sha256_file(features_path),
            "present_path": present_path,
            "present_sha256": sha256_file(present_path),
            "column_map_path": column_map_path,
            "column_map_sha256": sha256_file(column_map_path),
            "shape": list(features.shape),
            "missing_values_are_nan": True,
            "is_binary": bool(np.isin(features[present], [0.0, 1.0]).all()),
        },
        "limits": [
            "the 206 native compound selection belongs to graph_product_v4; no source links it to the old model's exact feature order",
            "candidate map is not an approved replacement for the feature contract",
            "FooDB is CC BY-NC 4.0; use only with attribution and non-commercially",
            "the product graph package's own publication/redistribution boundary remains narrower",
            "no model was trained or evaluated by this projection",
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
    parser.add_argument("--fingerprints", required=True)
    parser.add_argument("--graph-names", required=True)
    parser.add_argument("--native-nodes", required=True)
    parser.add_argument("--native-manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)

    report = project_foodb_206(
        args.fingerprints,
        args.graph_names,
        args.native_nodes,
        args.native_manifest,
        args.out_dir,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
