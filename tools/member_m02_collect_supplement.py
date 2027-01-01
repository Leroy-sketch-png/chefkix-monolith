"""Collect named Wikimedia photos for local visual review. Does not run inference."""
import argparse
import hashlib
import html
import io
import json
import re
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageOps

TITLES = {
    "garlic": ["Opened garlic bulb with garlic clove.jpg", "Liat Portal for Foodie Disorder - Garlic Bulbs and Cloves.jpg", "Single clove garlic (20240923).jpg"],
    "carrot": ["Carrot bunches.jpg", "Bunches of carrots.jpg", "Carrot harvest.jpg"],
    "tomato": ["Fresh Tomatoes.jpg", "Tomatoes.JPG", "Fresh Tomato's.jpg"],
    "potato": ["Potatoes - Massachusetts.jpg", "Kongo potato raw.jpg", "Red potatoes.jpg"],
    "banana": ["Ripe-bananas.jpg", "Banana-1206002 960 720.jpg", "Liat Portal for Foodie Disorder - Banana.jpg"],
    "apple": ["Apple15112024.jpg", "Red apple on white background.jpg", "Apple-2924531 1920.jpg"],
}
API = "https://commons.wikimedia.org/w/api.php"


def plain(value):
    return html.unescape(re.sub(r"<[^>]+>", " ", str(value or ""))).strip()


def fetch(session, url, **kwargs):
    for _ in range(3):
        response = session.get(url, timeout=60, **kwargs)
        if response.status_code != 429:
            response.raise_for_status()
            return response
        delay = response.headers.get("Retry-After", "60")
        time.sleep(max(60, int(delay) if delay.isdigit() else 60))
    raise RuntimeError("Wikimedia rate limit remains active")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    output = parser.parse_args().directory
    output.mkdir(parents=True, exist_ok=False)
    session = requests.Session()
    session.headers["User-Agent"] = "ChefKixResearchAudit/1.0 (local research)"
    titles = ["File:" + title for group in TITLES.values() for title in group]
    response = fetch(session, API, params={
        "action": "query", "format": "json", "titles": "|".join(titles),
        "redirects": 1, "prop": "imageinfo", "iiprop": "url|size|sha1|mime|extmetadata",
        "iiurlwidth": 1280,
    }).json()
    pages = response.get("query", {}).get("pages", {})
    normalized = {p["title"].replace("_", " ").casefold(): p for p in pages.values()}
    candidates, tiles, seen = [], [], set()
    for target, group in TITLES.items():
        for index, title in enumerate(group, 1):
            page = normalized.get(("File:" + title).casefold())
            if not page or not page.get("imageinfo"):
                continue
            info = page["imageinfo"][0]
            metadata = info.get("extmetadata", {})
            field = lambda name: plain(metadata.get(name, {}).get("value"))
            license_name = field("LicenseShortName")
            if not re.fullmatch(r"(CC0(?: 1\.0)?|CC BY(?:-SA)? [234](?:\.\d)|Public domain)", license_name, re.I):
                continue
            if field("Restrictions") or info.get("mime") != "image/jpeg" or info["sha1"] in seen:
                continue
            asset = fetch(session, info["thumburl"]).content
            opened = Image.open(io.BytesIO(asset))
            if opened.format != "JPEG" or min(opened.size) < 720:
                continue
            image = opened.convert("RGB")
            identifier = f"{target}-{index:02}"
            filename = identifier + ".jpg"
            (output / filename).write_bytes(asset)
            seen.add(info["sha1"])
            candidates.append({
                "id": identifier, "target": target, "file": filename,
                "title": page["title"], "page": info.get("descriptionurl"),
                "creator": field("Artist"), "credit": field("Credit"),
                "attribution": field("Attribution"), "license": license_name,
                "licenseUrl": field("LicenseUrl"), "sourceUrl": info["url"],
                "downloadUrl": info["thumburl"], "sourceSha1": info["sha1"],
                "originalSize": [info["width"], info["height"]],
                "downloadSize": list(image.size),
                "sha256": hashlib.sha256(asset).hexdigest(),
                "modification": "Wikimedia 1280px thumbnail",
            })
            tile = Image.new("RGB", (240, 190), "white")
            thumb = ImageOps.contain(image, (230, 165))
            tile.paste(thumb, ((240 - thumb.width) // 2, 0))
            ImageDraw.Draw(tile).text((8, 170), identifier, fill="black")
            tiles.append(tile)
            time.sleep(1)
    (output / "candidates.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=2), encoding="utf-8")
    if tiles:
        sheet = Image.new("RGB", (240 * 3, 190 * ((len(tiles) + 2) // 3)), "white")
        for index, tile in enumerate(tiles):
            sheet.paste(tile, ((index % 3) * 240, (index // 3) * 190))
        sheet.save(output / "review-sheet.png")
    print(json.dumps({target: sum(c["target"] == target for c in candidates) for target in TITLES}))


if __name__ == "__main__":
    main()
