
import csv
import json
import re
import time
from pathlib import Path

import requests
from PIL import Image
from io import BytesIO

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "dataset" / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1"
CSV_FILE = DATASET / "dishes.csv"
OUTPUT = ROOT / "frontend" / "src" / "assets" / "food" / "dishes"
REPORT = OUTPUT / "image-sources.json"

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "TwiggyGenieStudentProject/1.0 (educational use)"}

# First test only 20 dishes. Increase to 3000 after checking results.
MAX_DISHES = 20

session = requests.Session()
session.headers.update(HEADERS)
OUTPUT.mkdir(parents=True, exist_ok=True)

with open(CSV_FILE, encoding="utf-8-sig", newline="") as f:
    dishes = list(csv.DictReader(f))

used_titles = set()
records = []
success = 0

def search_image(name):
    queries = [
        f'"{name}" food',
        f'{name} Indian food',
        f'{name} dish'
    ]

    for query in queries:
        try:
            params = {
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,
                "gsrlimit": 20,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 700
            }

            data = session.get(API, params=params, timeout=30).json()
            pages = data.get("query", {}).get("pages", {})

            for page in pages.values():
                title = page.get("title", "")
                if title in used_titles:
                    continue

                info = page.get("imageinfo", [{}])[0]
                url = info.get("thumburl") or info.get("url")
                if not url:
                    continue

                metadata = info.get("extmetadata", {})
                license_name = metadata.get("LicenseShortName", {}).get("value", "")
                artist = metadata.get("Artist", {}).get("value", "")
                description = metadata.get("ImageDescription", {}).get("value", "")

                if not license_name:
                    continue

                response = session.get(url, timeout=30)
                response.raise_for_status()

                image = Image.open(BytesIO(response.content)).convert("RGB")
                if image.width < 250 or image.height < 150:
                    continue

                used_titles.add(title)
                return image, {
                    "source_title": title,
                    "source_page": "https://commons.wikimedia.org/wiki/" + title.replace(" ", "_"),
                    "license": license_name,
                    "artist": re.sub("<[^>]+>", "", artist),
                    "description": re.sub("<[^>]+>", "", description)
                }

        except Exception as error:
            print("Search issue:", error)

        time.sleep(1)

    return None, None


for index, dish in enumerate(dishes[:MAX_DISHES], start=1):
    dish_id = dish["id"]
    name = dish["name"]
    target = OUTPUT / f"{dish_id}.jpg"

    if target.exists():
        print(f"[{index}] Already exists: {dish_id}")
        continue

    print(f"[{index}/{min(MAX_DISHES, len(dishes))}] Searching: {name}")

    image, source = search_image(name)

    if image is None:
        print("  NOT FOUND")
        records.append({"id": dish_id, "name": name, "status": "not_found"})
        continue

    image.save(target, "JPEG", quality=88, optimize=True)
    success += 1

    records.append({
        "id": dish_id,
        "name": name,
        "status": "downloaded",
        "file": target.name,
        **source
    })

    print(f"  SAVED: {target.name}")
    time.sleep(1)

with open(REPORT, "w", encoding="utf-8") as f:
    json.dump(records, f, indent=2, ensure_ascii=False)

print("\n--- TEST COMPLETE ---")
print("Downloaded:", success)
print("Not found:", sum(r["status"] == "not_found" for r in records))
print("Report:", REPORT)
