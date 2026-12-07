"""Project the bounded hand-authored USDA table onto graph ingredient names.

Two historical Kaggle prototypes embed an identical 119-row literal table named
`USDA_NUTRITION`, documented as
`[calories, total_fat_g, carbs_g, protein_g, fiber_g]` per 100 g. The original
lookup function returns a zero vector for any absent name, so its "nutrition"
block silently conflates missing data with real zeros.

This tool does not copy that behaviour. It emits NaN for absent rows plus an
explicit presence mask, and records that the table is hand-authored with no FDC
IDs, no per-row source, and no verified serving basis. The output is a candidate
covariate block only; it is not accepted as the model's nutrition contract and
is not used for a scored run.

Usage:
    python -m tools.research.l50.project_usda_5d \
        --source-script D:/.../chefkix_hgat_sag.py \
        --graph-names evidence/l50-real-graph-20261206/names.json \
        --out-dir evidence/l50-real-graph-20261206/usda-5d-projection
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import unicodedata
from typing import Any, Dict, List, Optional

EXPECTED_TABLE_SHA256 = "38db9f2a542410926dff7fb2eba1f5bcde805e18c6062d2ee63c9b26a8e3005f"
EXPECTED_ROW_COUNT = 119
NUTRITION_DIM = 5
FIELD_ORDER = (
    "calories_kcal",
    "total_fat_g",
    "carbs_g",
    "protein_g",
    "fiber_g",
)
# Normalization factors written beside the table in both historical scripts.
HISTORICAL_SCALE = (1000.0, 100.0, 100.0, 100.0, 60.0)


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


def extract_literal_dict(source_text: str, variable: str = "USDA_NUTRITION") -> Dict[str, List[float]]:
    """Extract a JSON-compatible dict literal without importing the script."""
    match = re.search(rf"{variable}\s*=\s*\{{", source_text)
    if not match:
        raise ValueError(f"{variable} assignment not found in source")
    start = match.end() - 1
    depth = 0
    end = None
    for index in range(start, len(source_text)):
        char = source_text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    if end is None:
        raise ValueError(f"unterminated {variable} literal")
    block = source_text[start:end]
    block = re.sub(r",(\s*)\}", r"\1}", block)
    parsed = json.loads(block)
    if not isinstance(parsed, dict) or not parsed:
        raise ValueError(f"{variable} is not a non-empty object literal")
    return parsed


def canonical_table_bytes(table: Dict[str, List[float]]) -> bytes:
    return json.dumps(
        table, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def validate_table(table: Dict[str, List[float]]) -> None:
    if len(table) != EXPECTED_ROW_COUNT:
        raise ValueError(f"expected {EXPECTED_ROW_COUNT} table rows; got {len(table)}")
    for name, values in table.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("table keys must be non-empty strings")
        if len(values) != NUTRITION_DIM:
            raise ValueError(f"{name!r} has {len(values)} values; expected {NUTRITION_DIM}")
        for value in values:
            if not isinstance(value, (int, float)) or value != value:
                raise ValueError(f"{name!r} has a non-numeric value: {value!r}")
            if value < 0:
                raise ValueError(f"{name!r} has a negative value: {value!r}")


def project_usda_5d(
    source_script: str,
    graph_names_path: str,
    out_dir: str,
) -> Dict[str, Any]:
    import numpy as np

    source_text = open(source_script, "r", encoding="utf-8").read()
    table = extract_literal_dict(source_text)
    validate_table(table)

    table_sha = hashlib.sha256(canonical_table_bytes(table)).hexdigest()
    if table_sha != EXPECTED_TABLE_SHA256:
        raise ValueError(
            f"hand-authored table SHA-256 mismatch: expected {EXPECTED_TABLE_SHA256}, got {table_sha}"
        )

    hand_authored_documented = bool(
        re.search(r"hand-authored nutritional table", source_text, re.IGNORECASE)
    )
    silent_zero_fill = bool(
        re.search(r"return\s+np\.zeros\(\s*USDA_DIM\s*\)", source_text)
    )

    graph_payload = json.load(open(graph_names_path, "r", encoding="utf-8"))
    graph_names = graph_payload["nodes"]
    if not isinstance(graph_names, list) or not all(isinstance(name, str) for name in graph_names):
        raise ValueError("graph names must be an ordered list of strings")

    by_normalized_name: Dict[str, List[str]] = {}
    for name in table:
        by_normalized_name.setdefault(normalize_name(name), []).append(name)
    collisions = {key: values for key, values in by_normalized_name.items() if len(values) > 1}
    if collisions:
        raise ValueError(f"table names collide after normalization: {list(collisions.items())[:3]}")

    features = np.full((len(graph_names), NUTRITION_DIM), np.nan, dtype=np.float32)
    present = np.zeros(len(graph_names), dtype=np.bool_)
    row_map = np.full(len(graph_names), -1, dtype=np.int32)
    table_names = sorted(table)
    name_to_row = {name: index for index, name in enumerate(table_names)}

    matched_table_rows = set()
    for node_index, graph_name in enumerate(graph_names):
        key = normalize_name(graph_name)
        choices = by_normalized_name.get(key, [])
        if len(choices) != 1:
            continue
        table_name = choices[0]
        vector = np.asarray(table[table_name], dtype=np.float32)
        if vector.shape != (NUTRITION_DIM,):
            raise ValueError(f"nutrition width mismatch for graph node {node_index}")
        if not np.isfinite(vector).all():
            raise ValueError(f"non-finite nutrition value at graph node {node_index}")
        features[node_index] = vector
        present[node_index] = True
        row_map[node_index] = name_to_row[table_name]
        matched_table_rows.add(table_name)

    no_graph_match = sorted(set(table_names) - matched_table_rows)
    all_zero_rows = sorted(
        name for name, values in table.items() if all(float(value) == 0.0 for value in values)
    )

    os.makedirs(out_dir, exist_ok=True)
    features_path = os.path.join(out_dir, "nutrition_features_raw.npy")
    present_path = os.path.join(out_dir, "nutrition_present.npy")
    row_map_path = os.path.join(out_dir, "usda_row_map.npy")
    table_path = os.path.join(out_dir, "usda_table.json")
    receipt_path = os.path.join(out_dir, "projection_receipt.json")
    np.save(features_path, features, allow_pickle=False)
    np.save(present_path, present, allow_pickle=False)
    np.save(row_map_path, row_map, allow_pickle=False)
    with open(table_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(canonical_table_bytes(table).decode("utf-8") + "\n")

    receipt = {
        "record_type": "l50_usda_5d_hand_authored_projection",
        "state": "CANDIDATE_FEATURE_PREPARATION_HAND_AUTHORED_TABLE_NOT_SOURCE_VERIFIED",
        "claim_eligible": False,
        "source": {
            "source_script": os.path.abspath(source_script),
            "source_script_sha256": sha256_file(source_script),
            "table_sha256": table_sha,
            "row_count": len(table),
            "field_order": list(FIELD_ORDER),
            "claimed_basis": "per 100 g, as stated by the source comment",
            "basis_verified": False,
            "hand_authored": True,
            "hand_authored_label_found_in_source": hand_authored_documented,
            "provenance": "hand-authored table in historical Kaggle prototype scripts",
            "fdc_ids_present": False,
            "per_row_source_present": False,
            "license": "UNKNOWN",
            "historical_scale": list(HISTORICAL_SCALE),
            "historical_scale_applied_here": False,
        },
        "graph": {
            "names_path": os.path.abspath(graph_names_path),
            "names_sha256": sha256_file(graph_names_path),
            "node_count": len(graph_names),
        },
        "alignment": {
            "table_rows": len(table),
            "graph_nodes_matched": int(present.sum()),
            "graph_nodes_missing": int((~present).sum()),
            "matched_fraction": round(float(present.mean()), 6),
            "table_rows_without_graph_node": len(no_graph_match),
            "name_transform": "NFKC, strip, casefold, underscore-to-space, whitespace collapse; no fuzzy aliases",
            "ambiguous_table_name_matches": 0,
        },
        "output": {
            "features_path": features_path,
            "features_sha256": sha256_file(features_path),
            "present_path": present_path,
            "present_sha256": sha256_file(present_path),
            "row_map_path": row_map_path,
            "row_map_sha256": sha256_file(row_map_path),
            "table_path": table_path,
            "table_path_sha256": sha256_file(table_path),
            "shape": list(features.shape),
            "missing_values_are_nan": True,
            "raw_per_100g_values": True,
        },
        "diagnostics": {
            "historical_lookup_zero_fills_absent_names": silent_zero_fill,
            "all_zero_table_rows": all_zero_rows,
            "all_zero_row_count": len(all_zero_rows),
            "distinct_table_rows_used_by_graph": int(present.sum()),
            "table_rows_never_used_by_graph": len(no_graph_match),
        },
        "limits": [
            "the table is hand-authored and has no FDC IDs, per-row source, or verified serving basis",
            "299 of 359 graph nodes have no nutrition vector, so this cannot serve as a complete model input",
            "the historical lookup returned zeros for absent names; this projection preserves missingness instead",
            "raw per-100g values are stored; the historical normalization scale is recorded but not applied",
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
    parser.add_argument("--source-script", required=True)
    parser.add_argument("--graph-names", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)

    report = project_usda_5d(args.source_script, args.graph_names, args.out_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
