"""Saves the shape on Earth of every file of MOD13Q1 for one 16-day period, for the globe on the page.
Version 061 has files and version 006 has none. Run: python src/tiles.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from nasa import GRANULES, HEADERS

OUT = Path(__file__).parents[1] / "results" / "tiles.json"
VERSIONS = {"061": "C1748066515-LPCLOUD", "006": "C2763298064-LPCLOUD"}
DAY = "2020-06-15"          # inside the period 9 to 24 June 2020


def corners(text):
    """NASA writes "lat lon lat lon ...". The globe needs [lon, lat] pairs."""
    n = [round(float(x), 2) for x in text.split()]
    return [[lon, lat] for lat, lon in zip(n[::2], n[1::2])]


if __name__ == "__main__":
    out = {"checked": datetime.now(timezone.utc).isoformat(timespec="minutes"), "period": "9 to 24 June 2020", "files": {}, "tiles": {}}
    for version, dataset in VERSIONS.items():
        reply = httpx.get(GRANULES, headers=HEADERS, timeout=60, params={
            "collection_concept_id": dataset, "temporal": f"{DAY}T00:00:00Z,{DAY}T23:59:59Z", "page_size": 2000}).raise_for_status()
        files = reply.json()["feed"]["entry"]
        assert len(files) == int(reply.headers["cmr-hits"])
        out["files"][version] = len(files)
        out["tiles"][version] = [corners(f["polygons"][0][0]) for f in files if f.get("polygons")]
        print(version, len(files), "files", len(out["tiles"][version]), "shapes")
    OUT.write_text(json.dumps(out, separators=(",", ":")))
