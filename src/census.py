"""How often does a listing claim a place and month, yet hold no file for them?

For 12 fixed places and 2 random months each, take every NASA listing that claims to cover them,
with NASA's own count of matching files. Then sort the empty ones by reason.
Run: python src/census.py collect      (saves one file per place and month, can be continued)
     python src/census.py count
"""
import asyncio
import calendar
import json
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx

import corpus

URL = "https://cmr.earthdata.nasa.gov/search/collections.json"
SAVED = corpus.DATA / "census"
OUT = Path(__file__).parents[1] / "results"
PAGE, AT_ONCE = 500, 3
# west, south, east, north. Chosen for different climates, before any count was seen.
PLACES = {"Kerala, India": (74.8, 8.2, 77.5, 12.8), "Punjab, India": (73.8, 29.5, 76.9, 32.5),
          "Assam, India": (89.7, 24.1, 96.0, 28.0), "Rajasthan, India": (69.5, 23.1, 78.3, 30.2),
          "Sundarbans": (88.0, 21.5, 89.9, 22.8), "Amazon near Manaus": (-61.5, -4.5, -58.5, -1.5),
          "Niger, the Sahel": (0.2, 12.0, 14.0, 17.0), "California, United States": (-124.4, 32.5, -114.1, 42.0),
          "West Greenland": (-54.0, 66.0, -46.0, 72.0), "Luzon, Philippines": (119.8, 13.5, 122.5, 18.7),
          "Germany": (5.9, 47.3, 15.0, 55.1), "Tasmania, Australia": (144.5, -43.7, 148.5, -40.6)}


def cases(seed=7):
    rng = random.Random(seed)
    months = [(y, m) for y in range(2015, 2026) for m in range(1, 13)]
    return [(place, *ym) for place in PLACES for ym in sorted(rng.sample(months, 2))]


def dates(year, month):
    return f"{year}-{month:02d}-01T00:00:00Z,{year}-{month:02d}-{calendar.monthrange(year, month)[1]}T23:59:59Z"


async def get(client, limit, params):
    async with limit:
        for attempt in range(4):
            try:
                reply = await client.get(URL, params=params)
                reply.raise_for_status()
                return reply.json()["feed"]["entry"], int(reply.headers["cmr-hits"])
            except httpx.HTTPError:
                if attempt == 3:
                    raise
                await asyncio.sleep(3 * 2 ** attempt)


async def by_ids(client, limit, ids, extra):
    ids = sorted(ids)
    parts = await asyncio.gather(*(get(client, limit, [("concept_id[]", i) for i in ids[k:k + 100]]
        + [("page_size", 100), ("include_granule_counts", "true")] + extra) for k in range(0, len(ids), 100)))
    return {e["id"]: int(e["granule_count"]) for part, _ in parts for e in part}


async def one_case(client, limit, place, year, month):
    path = SAVED / f"{place.split(',')[0].replace(' ', '_')}_{year}_{month:02d}.json"
    if path.exists():
        return
    base = [("bounding_box", ",".join(map(str, PLACES[place]))), ("temporal", dates(year, month)),
            ("include_granule_counts", "true"), ("page_size", PAGE)]
    first, hits = await get(client, limit, base + [("page_num", 1)])
    rest = await asyncio.gather(*(get(client, limit, base + [("page_num", n)]) for n in range(2, -(-hits // PAGE) + 1)))
    entries = {e["id"]: e for part in [first] + [r[0] for r in rest] for e in part}
    empty = [i for i, e in entries.items() if int(e["granule_count"]) == 0]
    ever = await by_ids(client, limit, empty, [])                                      # files at any time, anywhere
    month_anywhere = await by_ids(client, limit, [i for i in empty if ever.get(i)], [("temporal", dates(year, month))])
    rows = [{"id": i, "name": e["short_name"], "version": e["version_id"], "title": e["title"],
             "start": e.get("time_start"), "end": e.get("time_end"),
             "has_place": any(k in e for k in ("boxes", "polygons", "points", "lines")),
             "files": int(e["granule_count"]), "files_ever": ever.get(i), "files_that_month": month_anywhere.get(i)}
            for i, e in entries.items()]
    path.write_text(json.dumps({"place": place, "year": year, "month": month, "hits": hits, "rows": rows,
                                "checked": datetime.now(timezone.utc).isoformat(timespec="minutes")}), encoding="utf-8")
    print(place, year, month, "listings", hits, "saved", len(rows), "empty", len(empty), flush=True)


async def collect(only=None):
    SAVED.mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(AT_ONCE)
    async with httpx.AsyncClient(timeout=90, headers={"Client-Id": "dataset-file-check"}) as client:
        for case in cases()[:only]:
            await one_case(client, limit, *case)


def reason(row, names_with_files):
    """Why a listing that claims this place and month has no file for it."""
    if row["files_ever"] is None:
        return "could not check"
    if row["files_ever"] == 0:
        return "no files in NASA's catalogue at all"
    if row["name"] in names_with_files:
        return "another version has the files"
    if row["files_that_month"] is None:
        return "could not check"
    if row["files_that_month"] == 0:
        return "no files that month anywhere in the world"
    return "files that month, but not matched to this place"


def count():
    total, empty_rows, per_case = Counter(), Counter(), []
    for path in sorted(SAVED.glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        rows = case["rows"]
        live = {r["name"] for r in rows if r["files"]}
        holds = [r for r in rows if r["files"] or r["files_ever"]]            # listings with files somewhere
        empty = [r for r in holds if not r["files"]]
        reasons = Counter(reason(r, live) for r in rows if not r["files"])
        empty_rows.update(reasons)
        total.update(listings=len(rows), with_files_somewhere=len(holds), empty=len(empty))
        per_case.append({"place": case["place"], "year": case["year"], "month": case["month"], "checked": case["checked"],
                         "listings": len(rows), "with_files_somewhere": len(holds), "empty": len(empty), "reasons": reasons})
    OUT.mkdir(exist_ok=True)
    (OUT / "census.json").write_text(json.dumps({"total": total, "reasons": empty_rows, "cases": per_case}, indent=1))
    print(total, empty_rows, sep="\n")
    for c in per_case:
        print(c["place"], c["year"], c["month"], f'{c["empty"]} of {c["with_files_somewhere"]} = {c["empty"] / c["with_files_somewhere"]:.0%}')


if __name__ == "__main__":
    if sys.argv[1] == "collect":
        asyncio.run(collect(int(sys.argv[2]) if len(sys.argv) > 2 else None))
    else:
        count()
