"""Recover candidate FDC provenance for the hand-authored USDA table.

The historical prototypes store a 119-row literal table with no FDC IDs. This
tool asks a narrow question: for each hand row, is there an SR Legacy food whose
description starts with that name and whose five nutrient values match the hand
row exactly (within rounding tolerance)?

A match is *evidence of provenance*, not proof of identity. Generic hand names
collapse distinct foods and preparations (`egg` matches `Egg, whole, cooked,
hard-boiled`), several hand rows match more than one FDC food, and most hand
names have no exact lexical candidate at all. The output is a review aid for the
member-owned identity mapping; it is not an approved mapping and is not used to
fill the nutrition block.

Usage:
    python -m tools.research.l50.audit_usda_table_provenance \
        --source-script D:/.../chefkix_hgat_sag.py \
        --fdc-dir D:/.../FoodData_Central_sr_legacy_food_csv_2018-04 \
        --out evidence/l50-real-graph-20261206/usda-5d-projection/provenance_audit.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tools.research.l50.project_usda_5d import (
    EXPECTED_TABLE_SHA256,
    canonical_table_bytes,
    extract_literal_dict,
    normalize_name,
    validate_table,
)

NUTRIENT_IDS = ("1008", "1004", "1005", "1003", "1079")
NUTRIENT_LABELS = (
    "calories_kcal",
    "total_fat_g",
    "carbs_g",
    "protein_g",
    "fiber_g",
)
TOLERANCE = (1.0, 0.051, 0.051, 0.051, 0.051)
EXPECTED_SR_LEGACY_ROWS = 7793


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _value_match(candidate: Sequence[Optional[float]], target: Sequence[float]) -> bool:
    for value, expected, tolerance in zip(candidate, target, TOLERANCE):
        if value is None or value != value:
            return False
        if abs(float(value) - float(expected)) > tolerance:
            return False
    return True


def audit(
    source_script: str,
    fdc_dir: str,
    out_path: str,
) -> Dict[str, Any]:
    import pandas as pd

    table = extract_literal_dict(open(source_script, "r", encoding="utf-8").read())
    validate_table(table)
    table_sha = hashlib.sha256(canonical_table_bytes(table)).hexdigest()
    if table_sha != EXPECTED_TABLE_SHA256:
        raise ValueError(f"hand-authored table SHA-256 mismatch: got {table_sha}")

    food_path = os.path.join(fdc_dir, "food.csv")
    nutrient_path = os.path.join(fdc_dir, "food_nutrient.csv")
    for path in (food_path, nutrient_path):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    foods = pd.read_csv(food_path, dtype={"fdc_id": str})
    foods = foods[foods["data_type"].astype(str).str.strip().eq("sr_legacy_food")].copy()
    if len(foods) != EXPECTED_SR_LEGACY_ROWS:
        raise ValueError(
            f"expected {EXPECTED_SR_LEGACY_ROWS} SR Legacy foods; got {len(foods)}"
        )
    foods["desc_norm"] = foods["description"].map(normalize_name)
    foods["head_norm"] = foods["description"].astype(str).str.split(",").str[0].map(normalize_name)

    nutrient_rows = pd.read_csv(
        nutrient_path,
        dtype={"fdc_id": str, "nutrient_id": str},
        usecols=["fdc_id", "nutrient_id", "amount"],
    )
    nutrient_rows = nutrient_rows[nutrient_rows["nutrient_id"].isin(NUTRIENT_IDS)]
    wide = nutrient_rows.pivot_table(
        index="fdc_id", columns="nutrient_id", values="amount", aggfunc="first"
    ).reindex(columns=list(NUTRIENT_IDS))
    wide = wide.apply(pd.to_numeric, errors="coerce")
    joined = foods.set_index("fdc_id").join(wide).reset_index()

    by_full = joined.groupby("desc_norm")
    by_head = joined.groupby("head_norm")

    rows: List[Dict[str, Any]] = []
    for hand_name in sorted(table):
        target = [float(value) for value in table[hand_name]]
        key = normalize_name(hand_name)
        pieces = []
        if key in by_full.groups:
            pieces.append(by_full.get_group(key))
        if key in by_head.groups:
            pieces.append(by_head.get_group(key))
        if pieces:
            candidates = pd.concat(pieces, ignore_index=True).drop_duplicates(subset=["fdc_id"])
        else:
            candidates = joined.iloc[0:0]

        matches = []
        for _, candidate in candidates.iterrows():
            values = [None if pd.isna(candidate[nid]) else float(candidate[nid]) for nid in NUTRIENT_IDS]
            if _value_match(values, target):
                matches.append(
                    {
                        "fdc_id": str(candidate["fdc_id"]),
                        "description": str(candidate["description"]),
                        "values": values,
                    }
                )

        if not candidates.empty and matches:
            status = "unique_value_match" if len(matches) == 1 else "multiple_value_matches"
        elif not candidates.empty:
            status = "name_candidates_no_value_match"
        else:
            status = "no_exact_name_candidate"

        closest = None
        if not candidates.empty and not matches:
            best = None
            best_l1 = None
            for _, candidate in candidates.iterrows():
                values = [None if pd.isna(candidate[nid]) else float(candidate[nid]) for nid in NUTRIENT_IDS]
                l1 = 0.0
                for value, expected in zip(values, target):
                    l1 += 100.0 if value is None else abs(value - expected)
                if best_l1 is None or l1 < best_l1:
                    best_l1 = l1
                    best = {
                        "fdc_id": str(candidate["fdc_id"]),
                        "description": str(candidate["description"]),
                        "values": values,
                        "l1_distance": round(l1, 6),
                    }
            closest = best

        rows.append(
            {
                "hand_name": hand_name,
                "target_values": target,
                "status": status,
                "exact_name_candidate_count": int(len(candidates)),
                "value_matches": matches,
                "closest_name_candidate": closest,
            }
        )

    unique = [row for row in rows if row["status"] == "unique_value_match"]
    multiple = [row for row in rows if row["status"] == "multiple_value_matches"]
    no_value = [row for row in rows if row["status"] == "name_candidates_no_value_match"]
    no_name = [row for row in rows if row["status"] == "no_exact_name_candidate"]

    receipt = {
        "record_type": "l50_usda_hand_table_provenance_audit",
        "state": "INFERRED_PROVENANCE_ONLY_NOT_IDENTITY_MAPPING",
        "claim_eligible": False,
        "source": {
            "source_script": os.path.abspath(source_script),
            "source_script_sha256": sha256_file(source_script),
            "table_sha256": table_sha,
            "table_rows": len(table),
            "fdc_release": "FoodData Central SR Legacy 2018-04 CSV",
            "fdc_dir": os.path.abspath(fdc_dir),
            "food_csv_sha256": sha256_file(food_path),
            "food_nutrient_csv_sha256": sha256_file(nutrient_path),
            "sr_legacy_food_rows": int(len(foods)),
            "nutrient_ids": dict(zip(NUTRIENT_LABELS, NUTRIENT_IDS)),
            "match_tolerance": dict(zip(NUTRIENT_LABELS, TOLERANCE)),
            "name_rule": "NFKC, strip, casefold, underscore-to-space, whitespace collapse; full description or first comma segment only; no fuzzy matching",
        },
        "summary": {
            "unique_value_match": len(unique),
            "multiple_value_matches": len(multiple),
            "name_candidates_no_value_match": len(no_value),
            "no_exact_name_candidate": len(no_name),
            "rows_with_any_name_candidate": len(rows) - len(no_name),
        },
        "limits": [
            "a value match is evidence of provenance, not proof of identity",
            "generic hand names collapse distinct foods and preparations; `egg` matches a hard-boiled entry",
            "several rows match more than one FDC food; none is selected here",
            "70 of 119 hand names have no exact lexical candidate in SR Legacy",
            "this audit does not create, approve, or apply a member-owned FDC mapping",
            "no model was trained or evaluated by this audit",
        ],
        "rows": rows,
    }

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    receipt["output_path"] = out_path
    receipt["output_sha256"] = sha256_file(out_path)
    return receipt


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-script", required=True)
    parser.add_argument("--fdc-dir", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = audit(args.source_script, args.fdc_dir, args.out)
    print(json.dumps({k: report[k] for k in ("state", "summary", "source", "output_sha256")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
