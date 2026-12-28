"""Picks the questions for the agent test, before any AI answers them.

Each one is a subject, a place and a month where at least one of the first five datasets in NASA's own search
is listed for them but has no files. So these are cases where checking matters, not everyday questions.
Run: python src/agent_questions.py
"""
import asyncio
import json
from pathlib import Path

import httpx
import numpy as np

from census import PLACES, dates
from nasa import COLLECTIONS, Request, ask, place_and_dates

OUT = Path(__file__).parents[1] / "results" / "agent_questions.json"
SEED, PILOT, MAIN = 28, 20, 40
SUBJECTS = ["soil moisture", "land surface temperature", "vegetation index", "sea surface temperature", "precipitation", "snow cover",
            "aerosol optical depth", "nitrogen dioxide", "ozone", "surface reflectance", "leaf area index", "evapotranspiration",
            "burned area", "fire", "land cover", "elevation", "sulfur dioxide", "carbon monoxide", "water vapor", "albedo",
            "surface water", "groundwater", "wind speed", "chlorophyll", "cloud fraction", "carbon dioxide", "methane", "biomass"]


async def main():
    rng = np.random.default_rng(SEED)
    cases = [(s, p, int(y), int(m)) for s in SUBJECTS for p in PLACES
             for y, m in zip(rng.integers(2003, 2026, 2), rng.integers(1, 13, 2))]
    order, limit, found = rng.permutation(len(cases)), asyncio.Semaphore(4), {}
    async with httpx.AsyncClient() as client:
        async def look(i):
            subject, place, year, month = cases[i]
            start, end = (x[:10] for x in dates(year, month).split(","))
            want = Request(box=PLACES[place], start=start, end=end)
            params = [("keyword", subject), ("has_granules", "true"), ("include_granule_counts", "true"), ("page_size", 5)]
            async with limit:
                reply, _ = await ask(client, COLLECTIONS, params + place_and_dates(want), lambda r: "cmr-hits" in r.headers, 1.0)
            top = reply.json()["feed"]["entry"] if reply else []
            if len(top) == 5 and any(int(d["granule_count"]) == 0 for d in top):
                found[i] = {"subject": subject, "place": place, "box": list(want.box), "start": start, "end": end,
                            "empty_in_first_five": sum(int(d["granule_count"]) == 0 for d in top)}
        looked = order[:240]
        await asyncio.gather(*(look(int(i)) for i in looked))
    kept, seen = [], {}
    for i in map(int, looked):              # at most three questions about one subject, so no subject decides the result
        if i in found and seen.get(found[i]["subject"], 0) < 3:
            seen[found[i]["subject"]] = seen.get(found[i]["subject"], 0) + 1
            kept.append(found[i])
    for i in map(int, looked):              # fill the main test to 40, now with up to five about one subject
        if i in found and found[i] not in kept and len(kept) < PILOT + MAIN and seen[found[i]["subject"]] < 5:
            seen[found[i]["subject"]] += 1
            kept.append(found[i])
    print(len(found), "of", len(looked), "cases have an empty dataset in the first five.", len(kept), "after the limit per subject")
    OUT.write_text(json.dumps({"looked_at": len(looked), "with_an_empty_one": len(found), "pilot": kept[:PILOT], "main": kept[PILOT:PILOT + MAIN]}, indent=1))
    print(len(kept[:PILOT]), "pilot,", len(kept[PILOT:PILOT + MAIN]), "main")


if __name__ == "__main__":
    asyncio.run(main())
