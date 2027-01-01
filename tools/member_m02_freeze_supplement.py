"""Freeze reviewed local Wikimedia candidates before supplemental inference."""
import argparse
import csv
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

SELECTED = [
    "garlic-01", "garlic-02", "carrot-01", "carrot-03",
    "tomato-01", "tomato-03", "potato-01", "potato-03",
    "banana-01", "banana-03", "apple-01", "apple-03",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    candidates = json.loads((args.source / "candidates.json").read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in candidates}
    chosen = [by_id[key] for key in SELECTED]
    if len({item["sha256"] for item in chosen}) != len(chosen):
        raise ValueError("duplicate image")
    for item in chosen:
        if sha(args.source / item["file"]) != item["sha256"]:
            raise ValueError("candidate hash mismatch")
        if not item["licenseUrl"] or not item["creator"] or not item["page"]:
            raise ValueError("missing attribution")
    args.destination.mkdir(parents=True, exist_ok=False)
    images = args.destination / "images"
    images.mkdir()
    rows = []
    for item in chosen:
        shutil.copyfile(args.source / item["file"], images / item["file"])
        rows.append({
            "case_id": item["id"].upper(), "file": item["file"], "sha256": item["sha256"],
            "expected_present_supported_classes": item["target"],
        })
    manifest = args.destination / "frozen-manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    attribution = args.destination / "source-attribution.json"
    attribution.write_text(json.dumps(chosen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    receipt = {
        "frozenAtUtc": datetime.now(timezone.utc).isoformat(), "cases": len(rows),
        "manifestSha256": sha(manifest), "attributionSha256": sha(attribution),
        "labelBasis": "Assistant visual review and Commons description before inference",
        "independentAdjudication": False,
        "scope": "Two positive photographs per six classes, no new negative controls",
    }
    (args.destination / "freeze-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
