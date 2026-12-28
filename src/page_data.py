"""Small file of well-known datasets for the live check on the page. Titles and dates come from NASA's listings.
Run: python src/page_data.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from census import PLACES, URL

OUT = Path(__file__).parents[1] / "results" / "live_check.json"
# plain name, NASA's short name, version
PICK = [("Plant greenness, new version", "MOD13Q1", "061"), ("Plant greenness, old version", "MOD13Q1", "006"),
        ("Rainfall", "GPM_3IMERGDF", "07"), ("Land temperature", "MOD11A1", "061"),
        ("Soil moisture", "SPL3SMP_E", "006"), ("Dust and haze", "MCD19A2", "061")]
OLD_GREENNESS = "C2763298064-LPCLOUD"          # NASA's name search does not return this one, its ID does


def main():
    found = []
    for plain, name, version in PICK:
        by = {"concept_id": OLD_GREENNESS} if version == "006" and name == "MOD13Q1" else {"short_name": name}
        entries = httpx.get(URL, params=by | {"include_granule_counts": "true"}, timeout=60).json()["feed"]["entry"]
        match = [e for e in entries if e["version_id"].lstrip("0") == version.lstrip("0")]
        if not match:
            raise SystemExit(f"{name} {version} not found. Versions: {[e['version_id'] for e in entries]}")
        e = max(match, key=lambda x: int(x["granule_count"]))
        found.append({"plain": plain, "name": name, "version": e["version_id"], "id": e["id"], "title": e["title"],
                      "from": e["time_start"][:10], "to": (e.get("time_end") or "")[:10] or None})
    OUT.write_text(json.dumps({"checked": datetime.now(timezone.utc).isoformat(timespec="minutes"), "datasets": found,
                               "places": [{"name": k, "box": v} for k, v in PLACES.items()]}, indent=1))
    print(*found, sep="\n")


if __name__ == "__main__":
    main()
