"""Freeze the reviewed diagnostic inputs before inference. No model calls."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from PIL import Image

# Assistant visual review of the downloaded thumbnails. Uncertain objects are
# kept separate. These are not independently adjudicated 30-class annotations.
REVIEW = {
    "CONTROL-01": ([], [], "Butter on dish; no supported ingredient obvious."),
    "CONTROL-02": ([], [], "Butter on plate; no supported ingredient obvious."),
    "CONTROL-03": ([], [], "Bread loaves; no supported ingredient obvious."),
    "CONTROL-04": ([], [], "Bread loaf; no supported ingredient obvious."),
    "CONTROL-05": ([], [], "Glass of milk; no supported ingredient obvious."),
    "CONTROL-06": ([], [], "Glass of milk; no supported ingredient obvious."),
    "CONTROL-07": (["onion"], ["garlic", "tomato"], "Sliced onion clear; minced material and packaged tomatoes uncertain."),
    "CONTROL-08": (["carrot"], ["onion"], "Carrots clear; spring onion taxonomy uncertain."),
    "CONTROL-09": (["carrot", "cabbage", "pea"], [], "Carrots, cabbage and bagged green peas visible."),
    "CONTROL-10": (["carrot", "garlic"], [], "Carrots and garlic visible with cucumber and beetroot."),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dhash(path):
    with Image.open(path) as image:
        pixels = list(image.convert("L").resize((9, 8)).getdata())
    return sum((pixels[y*9+x] > pixels[y*9+x+1]) << (y*8+x) for y in range(8) for x in range(8))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    inventory = json.loads((args.inventory_dir / "inventory.json").read_text(encoding="utf-8"))
    if inventory["failures"] or len(inventory["rows"]) != len(REVIEW):
        raise ValueError("incomplete_inventory")
    baseline = []
    for folder in ["m02-baseline-20261214", "m02-supplement-20261215"]:
        manifest = Path("evidence") / folder / "frozen-manifest.csv"
        with manifest.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                path = manifest.parent / "images" / row["file"]
                if sha(path.read_bytes()) != row["sha256"]:
                    raise ValueError("baseline_hash_mismatch")
                baseline.append((row["case_id"], row["sha256"], dhash(path)))
    rows, near, seen = [], [], list(baseline)
    for item in inventory["rows"]:
        case = item["caseId"]
        path = args.inventory_dir / "images" / item["file"]
        if path.name != item["file"] or sha(path.read_bytes()) != item["sha256"]:
            raise ValueError("image_hash_mismatch")
        fingerprint = dhash(path)
        duplicate_of = None
        for other, digest, previous in seen:
            if digest == item["sha256"]:
                duplicate_of = other
                continue
            distance = (fingerprint ^ previous).bit_count()
            if distance <= 6:
                near.append({"case": case, "other": other, "dHashDistance": distance})
        if duplicate_of is None:
            seen.append((case, item["sha256"], fingerprint))
        present, uncertain, note = REVIEW[case]
        row = {key: item[key] for key in ["caseId", "file", "title", "page", "creator", "credit", "attribution",
            "license", "licenseUrl", "sourceSha1", "sha256", "modification", "proposedGroup"]}
        row.update({"visibleSupported": present, "uncertainSupported": uncertain, "reviewNote": note,
                    "excludedExactDuplicateOf": duplicate_of})
        rows.append(row)
    result = {"scope": "Local diagnostic only; assistant visual review, no independent adjudication or full 30-class annotation",
        "baselineCases": len(baseline), "dHashScreenThreshold": 6, "nearDuplicateCandidates": near, "rows": rows}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
        out.write("\n")
    print(json.dumps({"cases": len(rows), "baseline": len(baseline), "nearCandidates": len(near),
        "manifestSha256": sha(args.output.read_bytes())}))


if __name__ == "__main__":
    main()
