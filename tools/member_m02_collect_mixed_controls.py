"""Collect a fixed Commons diagnostic inventory for visual review before inference.

The proposed labels are hypotheses. This script never runs a detector or grants
acceptance. Images stay in the caller's local-only directory.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageOps
from member_m02_collect_supplement import API, fetch, plain
import requests

TITLES = [
    ("Block of butter in butter dish.jpg", "oos", ["butter"]),
    ("Block of butter 2020-09-28 2952.jpg", "oos", ["butter"]),
    ("Bread 1.jpg", "oos", ["bread"]),
    ("Bread, fresh from the oven - Massachusetts.jpg", "oos", ["bread"]),
    ("Glass of Milk (33657535532).jpg", "oos", ["milk"]),
    ("Glass of milk.jpg", "oos", ["milk"]),
    ("Onions and garlic.jpg", "mixed", ["onion", "garlic"]),
    ("Fresh Carrots and Spring Onion.jpg", "mixed", ["carrot", "onion"]),
    ("VEGETABLES.jpg", "mixed", ["carrot", "pea", "cabbage"]),
    ("Mixed vegetables. Cucumbers, carrots, beetroots, garlic.jpg", "mixed", ["carrot", "garlic"]),
]
LICENSES = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    **{f"CC BY{suffix} {version}": f"https://creativecommons.org/licenses/by{slug}/{version}/"
       for suffix, slug in [("", ""), ("-SA", "-sa")] for version in ["2.0", "3.0", "4.0"]},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "images").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = "ChefKixResearchAudit/1.0 (local research)"
    result = fetch(session, API, params={
        "action": "query", "format": "json", "titles": "|".join("File:" + t[0] for t in TITLES),
        "redirects": 1, "prop": "imageinfo", "iiprop": "url|size|sha1|mime|extmetadata", "iiurlwidth": 1280,
    }).json()
    pages = {p["title"].replace("_", " ").casefold(): p for p in result["query"]["pages"].values()}
    rows, failures, tiles, seen = [], [], [], set()
    for i, (title, kind, proposed) in enumerate(TITLES, 1):
        try:
            page = pages.get(("File:" + title).casefold())
            if not page or not page.get("imageinfo"):
                raise ValueError("missing_page")
            info = page["imageinfo"][0]
            meta = info.get("extmetadata", {})
            field = lambda key: plain(meta.get(key, {}).get("value"))
            license_name = field("LicenseShortName")
            if license_name not in LICENSES or field("Restrictions") or info.get("mime") != "image/jpeg":
                raise ValueError("unsupported_license_or_format")
            if not field("Artist") or not info.get("descriptionurl") or info["sha1"] in seen:
                raise ValueError("missing_credit_or_duplicate")
            if urlparse(info["thumburl"]).hostname not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
                raise ValueError("unexpected_host")
            data = fetch(session, info["thumburl"]).content
            image = Image.open(io.BytesIO(data))
            if image.format != "JPEG" or min(image.size) < 720:
                raise ValueError("unsupported_thumbnail")
            image.load()
            case = f"CONTROL-{i:02}"
            filename = case + ".jpg"
            (dest / "images" / filename).write_bytes(data)
            seen.add(info["sha1"])
            rows.append({"caseId": case, "file": filename, "title": page["title"],
                "page": info["descriptionurl"], "creator": field("Artist"), "credit": field("Credit"),
                "attribution": field("Attribution"), "license": license_name, "licenseUrl": LICENSES[license_name],
                "downloadUrl": info["thumburl"], "sourceSha1": info["sha1"], "sha256": digest(data),
                "modification": "Wikimedia 1280px thumbnail", "proposedGroup": kind,
                "proposedObjects": proposed, "visualReview": "PENDING"})
            tile = Image.new("RGB", (280, 230), "white")
            thumb = ImageOps.contain(image.convert("RGB"), (270, 200))
            tile.paste(thumb, ((280-thumb.width)//2, 0))
            ImageDraw.Draw(tile).text((8, 210), case + " " + kind, fill="black")
            tiles.append(tile)
        except (ValueError, KeyError, requests.RequestException, OSError) as exc:
            failures.append({"title": title, "error": str(exc)[:160]})
    (dest / "inventory.json").write_text(json.dumps({"rows": rows, "failures": failures},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if tiles:
        sheet = Image.new("RGB", (840, 230 * ((len(tiles)+2)//3)), "white")
        for index, tile in enumerate(tiles):
            sheet.paste(tile, ((index % 3)*280, (index//3)*230))
        sheet.save(dest / "review-sheet.png")
    print(json.dumps({"requested": len(TITLES), "downloaded": len(rows), "failed": len(failures)}))


if __name__ == "__main__":
    main()
