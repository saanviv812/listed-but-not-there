"""Gives any AI assistant two tools: find datasets that have files, and check datasets that it already has in mind.
An assistant cannot get a suggestion from here without a file count, because the count is done before the reply is made.
Run: python src/server.py
"""
import re
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import httpx
from mcp.server.fastmcp import FastMCP

from nasa import ID, Request, check_together
from packed import PackedFinder

MOST = 20           # datasets in one check
server = FastMCP("listed-but-not-there", instructions="Finds NASA Earth datasets that have files for a place and dates.")


@lru_cache(1)
def finder():
    return PackedFinder()


@server.tool()
async def find_datasets(question: str, west: float, south: float, east: float, north: float, first_day: date, last_day: date) -> dict:
    """Find NASA Earth datasets for a question, a place (degrees) and dates. Every suggestion has at least one file there,
    counted in NASA's catalogue during this call. "blocked" lists good matches that were left out, with the reason. If "not_answered" is above 0, NASA did not answer
    for that many datasets, so the list is not complete."""
    want = Request(box=(west, south, east, north), start=first_day, end=last_day)
    r = await finder().find(question, want)
    return {"answer": r["answer"], "not_answered": r["not_answered"], "suggestions": [{k: s[k] for k in ("dataset_id", "name", "title", "files", "link")} for s in r["suggestions"]],
            "blocked": [{k: b[k] for k in ("dataset_id", "name", "status", "data_link")} for b in r["blocked"]]}


@server.tool()
async def check_files(dataset_ids: list[str], west: float, south: float, east: float, north: float, first_day: date, last_day: date) -> list[dict]:
    """Count the files of up to 20 NASA datasets (IDs like C1748066515-LPCLOUD) for a place and dates.
    "could not check" means that NASA did not answer. It does not mean that there are no files.
    "not listed for this" means that NASA has no listing with this ID for the place and dates.
    A map that hardly changes, such as land height, may have only older files: check it again with wide dates.
    "kept elsewhere" means that the files are not in NASA's catalogue, but the listing has a download link."""
    if len(dataset_ids) > MOST:
        raise ValueError(f"at most {MOST} datasets in one check")
    want = Request(box=(west, south, east, north), start=first_day, end=last_day)
    async with httpx.AsyncClient() as client:
        good = [i for i in dataset_ids if re.fullmatch(ID, i)]
        rows = {c.dataset_id: c.model_dump() for c in (await check_together(client, good, want) if good else [])}
    return [rows.get(i) or {"dataset_id": i, "status": "not a dataset ID"} for i in dataset_ids]


def main():
    server.run()


if __name__ == "__main__":
    main()
