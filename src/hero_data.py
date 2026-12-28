"""Data for the first screen: what two versions of MOD13Q1 claim, and how many files they hold for each year.
Run: python src/hero_data.py
"""
import asyncio
import json
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

from census import PLACES
from nasa import Request, count_files

VERSIONS = {"006": "C2763298064-LPCLOUD", "061": "C1748066515-LPCLOUD"}
YEARS = range(2000, 2027)
OUT = Path(__file__).parents[1] / "results" / "hero.json"


async def main():
    limit = asyncio.Semaphore(6)
    today = date.today()
    async with httpx.AsyncClient() as client:
        async def files(dataset, box, year):
            async with limit:
                found = await count_files(client, dataset, Request(box=box, start=date(year, 1, 1),
                                                                   end=min(date(year, 12, 31), today)))
            if found.files is None:
                raise SystemExit(f"{dataset} {year}: {found.reason}")
            return found.files
        out = {"checked": datetime.now(timezone.utc).isoformat(timespec="minutes"), "place": "Kerala, India",
               "box": PLACES["Kerala, India"], "years": list(YEARS), "versions": []}
        for version, dataset in VERSIONS.items():
            reply = await client.get("https://cmr.earthdata.nasa.gov/search/collections.json",
                                     params={"concept_id": dataset, "include_granule_counts": "true"}, timeout=30)
            listing = reply.json()["feed"]["entry"][0]
            out["versions"].append({
                "version": version, "id": dataset, "title": listing["title"], "claims_from": listing["time_start"][:10],
                "claims_to": (listing.get("time_end") or "")[:10] or None, "claims_boxes": listing.get("boxes"),
                "files_anywhere": int(listing["granule_count"]),
                "files": await asyncio.gather(*(files(dataset, PLACES["Kerala, India"], y) for y in YEARS))})
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["versions"], indent=None))

if __name__ == "__main__":
    asyncio.run(main())
