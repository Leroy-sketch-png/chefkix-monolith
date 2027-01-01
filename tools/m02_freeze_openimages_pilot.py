"""Freeze a local-only, descriptive M-02 cohort before running predictions.

Labels come from Open Images human-verified image-level annotations where a
target has an exact taxonomy mapping, with prior MEMBER visual review used to
confirm visible positives and form. Unknowns remain unknown. This is a small
diagnostic cohort, not the LEAD's full acceptance inventory.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageOps


REPO = Path(__file__).resolve().parents[1]
PILOT = REPO / "evidence" / "local-only" / "m02-openimages-v7" / "pilot"
SOURCE = REPO / "evidence" / "local-only" / "m02-openimages-v7"
OUT = REPO / "evidence" / "local-only" / "m02-diagnostic-20261210"
BASELINE = REPO / "evidence" / "member-m02-baseline-20261208.json"
CLASSES = [
    "apple", "banana", "beef", "bell pepper", "cabbage", "carrot", "chicken", "chili",
    "crab", "egg", "eggplant", "garlic", "ginger", "jalapeno", "kiwi", "lemon", "lettuce",
    "mango", "mushroom", "onion", "oyster", "pea", "pork", "potato", "rice", "salmon",
    "shrimp", "spinach", "tofu", "tomato",
]
SIMPLE_RAW_SINGLE_IDS = {
    "87eb61aff5425f3e", "123c5bfc13f1c62d", "4449db3e28d372c6", "4324a0d324ef6a2a",
    "73255feb9bba4e3c", "2a9caba20f7b7dfd", "c5e14c78cab95229", "4a583d13c1dfdf57",
    "c82f2d3b1d3198bc", "cb614d8545d6b06c", "03445ea091823225", "ed42d098a24d64d0",
    "b41f7a234ae90d8e", "b5c55dd0602cf07e", "8c4dd6a9b3af8ab8", "04cb2c1f30189eec",
    "9eabf321c2bd0218", "4f17a8127c98d757", "0c4c073ca5aeaac7", "93efda6cf8fcb86c",
    "e55831b8154c6742", "f58a2f90811a02a4", "0c7c670d8ee7677e", "4410e31efb6ddfef",
    "0270db05fb2107ad", "51621d36222ca5b2", "bbefb83903673cfe", "95550054b7ba4db0",
    "5382ed28f4fe8c6c", "3d920f6f08ab15f0", "8d7cdc0194204008", "0fe79b500bce814d",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dhash(path: Path) -> int:
    with Image.open(path) as image:
        gray = ImageOps.exif_transpose(image).convert("L").resize((9, 8))
        pixels = list(gray.getdata())
    value = 0
    for y in range(8):
        for x in range(8):
            value = (value << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
    return value


def bit_distance(left: int, right: int) -> int:
    return (left ^ right).bit_count()


def load_labels(image_ids: set[str]) -> dict[tuple[str, str], set[str]]:
    wanted_mids = {
        row["chefkix_class"]: row["openimages_label_mid"]
        for row in csv.DictReader((REPO / "evidence" / "m02_openimages_human_label_availability_20261210.csv").open(encoding="utf-8-sig", newline=""))
        if row.get("exact_class_mapping_available", "").lower() == "true" and row.get("openimages_label_mid")
    }
    mid_to_class = {mid: name for name, mid in wanted_mids.items()}
    found: dict[tuple[str, str], set[str]] = {}
    for subset, name in (("test", "oidv7-test-annotations-human-imagelabels.csv"), ("validation", "oidv7-val-annotations-human-imagelabels.csv")):
        path = SOURCE / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                image_id = row.get("ImageID", "")
                cls = mid_to_class.get(row.get("LabelName", ""))
                if image_id not in image_ids or cls is None:
                    continue
                confidence = row.get("Confidence", "")
                status = "present" if confidence in {"1", "1.0"} else "absent" if confidence in {"0", "0.0"} else "unknown"
                found.setdefault((subset, image_id, cls), set()).add(status)
    return found


def main(download_root: Path) -> None:
    manifest_path = PILOT / "m02_openimages_pilot_cvdf_manifest.csv"
    rows = [
        row for row in csv.DictReader(manifest_path.open(encoding="utf-8-sig", newline=""))
        if row.get("cvdf_download_status", "").startswith("downloaded_cvdf_valid_jpeg")
    ]
    if len(rows) != 66:
        raise SystemExit(f"Expected frozen 66-image pilot inventory, found {len(rows)}")

    ids = {row["image_id"] for row in rows}
    labels = load_labels(ids)
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["records"]
    baseline_hashes = {row["sha256"].lower() for row in baseline}
    baseline_dhashes: dict[str, int] = {}
    missing_baseline_files: list[str] = []
    for item in baseline:
        path = download_root / item["file"]
        if path.exists():
            baseline_dhashes[item["file"]] = dhash(path)
        else:
            missing_baseline_files.append(item["file"])

    frozen_images: list[dict[str, str]] = []
    label_rows: list[dict[str, str]] = []
    hashes: dict[str, str] = {}
    dhashes: dict[str, int] = {}
    exact_overlap: list[str] = []
    baseline_near_pairs: list[dict[str, object]] = []

    for row in rows:
        subset = row["subset"]
        image_id = row["image_id"]
        path = PILOT / row["cvdf_local_path"]
        if not path.exists():
            raise SystemExit(f"Missing candidate image file for {image_id}")
        actual_hash = sha256_file(path)
        if actual_hash.lower() != row["cvdf_sha256"].lower():
            raise SystemExit(f"Image hash mismatch for {image_id}")
        if actual_hash.lower() in baseline_hashes:
            exact_overlap.append(image_id)
        image_dhash = dhash(path)
        hashes[image_id] = actual_hash
        dhashes[image_id] = image_dhash

        with Image.open(path) as image:
            width, height = ImageOps.exif_transpose(image).size
        visual_classes = {token.strip().lower() for token in row.get("visual_candidate_classes", "").split(";") if token.strip()}
        candidate_classes = {token.strip().lower() for token in row.get("openimages_candidate_classes", "").split(";") if token.strip()}
        prep = row.get("preparation_state", "unknown")
        if prep.startswith("raw_") and "uncertain" not in prep and "growing" not in prep and "packaged" not in prep:
            form_scope = "IN_SCOPE_RAW"
        elif prep.startswith("prepared_") or prep.startswith("smoked_") or prep in {"live_animal_oos", "market_state_uncertain"}:
            form_scope = "OOS_FORM" if "uncertain" not in prep else "UNKNOWN_FORM"
        else:
            form_scope = "UNKNOWN_FORM"

        image_record = {
            "image_id": image_id,
            "file": Path(row["cvdf_local_path"]).name,
            "sha256": actual_hash,
            "width": str(width),
            "height": str(height),
            "source_split": subset,
            "source_title": row.get("title", ""),
            "source_author": row.get("author", ""),
            "source_license_metadata": row.get("license", ""),
            "source_landing_url": row.get("landing_url", ""),
            "member_visual_form": prep,
            "form_scope": form_scope,
            "form_review_basis": "MEMBER review of the four 66-image source contact sheets; unclear form retained UNKNOWN",
            "source_model_prediction_seen_before_freeze": "NO",
            "baseline_12_exact_sha_match": "YES" if actual_hash.lower() in baseline_hashes else "NO",
        }
        frozen_images.append(image_record)

        for cls in CLASSES:
            states = labels.get((subset, image_id, cls), set())
            if len(states) == 1:
                status = next(iter(states)).upper()
                label_basis = "OPEN_IMAGES_HUMAN_VERIFIED_IMAGE_LABEL"
            elif len(states) > 1:
                status = "UNKNOWN"
                label_basis = "CONFLICTING_SOURCE_LABELS"
            else:
                status = "UNKNOWN"
                label_basis = "NO_EXACT_SOURCE_LABEL"

            if cls in visual_classes:
                # The visual confirmation is based on the displayed pilot
                # sheets, before any model predictions. It may only promote a
                # source unknown; a source disagreement remains unknown.
                status = "PRESENT" if not states or states == {"present"} else "UNKNOWN"
                label_basis = "MEMBER_PREINFERENCE_VISUAL_CONFIRMATION"
            elif cls in candidate_classes and status == "present" and cls not in visual_classes:
                status = "UNKNOWN"
                label_basis = "SOURCE_POSITIVE_NOT_VISUALLY_CONFIRMED"

            # For a small predeclared set of clean, single-ingredient raw
            # photos, the pre-inference visual review checked the full image:
            # unlisted checkpoint classes are verified absent. Ambiguous and
            # mixed market scenes stay UNKNOWN rather than becoming negatives.
            if image_id in SIMPLE_RAW_SINGLE_IDS and cls not in visual_classes:
                if states == {"present"} or len(states) > 1:
                    status = "UNKNOWN"
                    label_basis = "SOURCE_LABEL_NOT_VISUALLY_CONFIRMED_OR_CONFLICTING"
                else:
                    status = "ABSENT"
                    label_basis = "MEMBER_PREINFERENCE_VISUAL_ABSENCE_SINGLE_INGREDIENT"
            elif form_scope == "IN_SCOPE_RAW" and cls in visual_classes and len(visual_classes) > 1:
                # In a mixed raw-market photo, only visible positives are
                # scored; all other class labels stay UNKNOWN.
                pass

            label_rows.append({
                "image_id": image_id,
                "image_sha256": actual_hash,
                "class_name": cls,
                "truth_status": status,
                "form_scope": form_scope,
                "label_basis": label_basis,
                "frozen_before_inference": "YES",
            })

    for image_id, value in dhashes.items():
        for baseline_name, baseline_hash in baseline_dhashes.items():
            distance = bit_distance(value, baseline_hash)
            if distance <= 6:
                baseline_near_pairs.append({"image_id": image_id, "baseline_file": baseline_name, "dhash_hamming": distance})

    cohort_near_pairs: list[dict[str, object]] = []
    image_ids_ordered = list(dhashes)
    for index, image_id in enumerate(image_ids_ordered):
        for other_id in image_ids_ordered[index + 1 :]:
            distance = bit_distance(dhashes[image_id], dhashes[other_id])
            if distance <= 6:
                cohort_near_pairs.append({"image_id_a": image_id, "image_id_b": other_id, "dhash_hamming": distance})

    OUT.mkdir(parents=True, exist_ok=True)
    image_file = OUT / "m02_oi66_frozen_manifest_20261210.csv"
    label_file = OUT / "m02_oi66_frozen_label_matrix_20261210.csv"
    pair_file = OUT / "m02_oi66_dhash_pairs_20261210.json"
    summary_file = OUT / "m02_oi66_freeze_summary_20261210.json"

    def write_csv(path: Path, values: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)

    write_csv(image_file, frozen_images)
    write_csv(label_file, label_rows)
    pairs = {"threshold": "grayscale 9x8 dHash; review flag Hamming <= 6", "within_cohort_pairs": cohort_near_pairs, "against_frozen_12": baseline_near_pairs}
    pair_file.write_text(json.dumps(pairs, indent=2) + "\n", encoding="utf-8")

    status_counts: dict[str, int] = {}
    for row in label_rows:
        key = row["truth_status"]
        status_counts[key] = status_counts.get(key, 0) + 1
    per_class_counts: dict[str, dict[str, int]] = {}
    for cls in CLASSES:
        eligible = [r for r in label_rows if r["class_name"] == cls and r["form_scope"] == "IN_SCOPE_RAW"]
        per_class_counts[cls] = {
            "positive": sum(r["truth_status"] == "PRESENT" for r in eligible),
            "verified_negative": sum(r["truth_status"] == "ABSENT" for r in eligible),
            "unknown": sum(r["truth_status"] == "UNKNOWN" for r in eligible),
        }
    oos_only = sum(row["form_scope"] == "OOS_FORM" for row in frozen_images)
    summary = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_kind": "MEMBER local descriptive diagnostic; not an acceptance cohort",
        "source": "Open Images V7 pilot CVDF images; source split preserved per row",
        "source_license_note": "CC BY 2.0 is recorded in per-image metadata; source pages were not independently rechecked; files remain local-only",
        "image_count": len(frozen_images),
        "label_matrix_rows": len(label_rows),
        "label_status_counts": status_counts,
        "in_scope_truth_counts_by_class": per_class_counts,
        "images_by_form_scope": {key: sum(r["form_scope"] == key for r in frozen_images) for key in sorted({r["form_scope"] for r in frozen_images})},
        "oos_only_images": oos_only,
        "formal_minimums_met": False,
        "formal_minimums_note": "This 66-image descriptive slice is below 50 positive + 50 verified-negative images per class and below 60 OOS-only images; do not label its scores a pass.",
        "source_train_independence": "UNKNOWN; LEAD/trainer split/hash evidence not present",
        "previous_12_exact_hash_matches": exact_overlap,
        "previous_12_files_missing_for_dhash_check": missing_baseline_files,
        "dhash_pairs_within_cohort": len(cohort_near_pairs),
        "dhash_pairs_against_previous_12": len(baseline_near_pairs),
        "dhash_review_required_before_scoring": len(cohort_near_pairs) > 0 or len(baseline_near_pairs) > 0,
        "all_images_verified_against_download_manifest": True,
        "prediction_or_training_seen_before_freeze": False,
        "threshold": 0.20,
        "checkpoint_sha256_observed_in_code_modelcard_and_containers": "06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f",
        "checkpoint_sha256_in_2026_12_10_lead_proposal_mismatch": "06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f",
        "image_manifest_sha256": sha256_file(image_file),
        "label_matrix_sha256": sha256_file(label_file),
        "dhash_pairs_file_sha256": sha256_file(pair_file),
        "image_manifest": image_file.name,
        "label_matrix": label_file.name,
        "dhash_pairs": pair_file.name,
    }
    summary_file.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-images-dir", type=Path, required=True,
                        help="Directory containing the frozen baseline images")
    args = parser.parse_args()
    if not args.baseline_images_dir.is_dir():
        parser.error("--baseline-images-dir must be an existing directory")
    main(args.baseline_images_dir.resolve())
