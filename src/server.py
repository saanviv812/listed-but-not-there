"""Gives any AI assistant two tools: find datasets that have files, and check datasets that it already has in mind.
An assistant cannot get a suggestion from here without a file count, because the count is done before the reply is made.
Run: python src/server.py
"""
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import httpx
from mcp.server.fastmcp import FastMCP

from nasa import Request, count_files
from packed import PackedFinder

MOST = 20           # datasets in one check
server = FastMCP("listed-but-not-there", instructions="Finds NASA Earth datasets that have files for a place and dates.")


@lru_cache(1)
def finder():
    return PackedFinder()


@server.tool()
async def find_datasets(question: str, west: float, south: float, east: float, north: float, first_day: date, last_day: date) -> dict:
    """Find NASA Earth datasets for a question, a place (degrees) and dates. Every suggestion has at least one file there,
    counted in NASA's catalogue during this call. "blocked" lists good matches that were left out, with the reason."""
    want = Request(box=(west, south, east, north), start=first_day, end=last_day)
    r = await finder().find(question, want)
    return {"answer": r["answer"], "suggestions": [{k: s[k] for k in ("dataset_id", "name", "title", "files", "link")} for s in r["suggestions"]],
            "blocked": [{k: b[k] for k in ("dataset_id", "name", "status")} for b in r["blocked"]]}


@server.tool()
async def check_files(dataset_ids: list[str], west: float, south: float, east: float, north: float, first_day: date, last_day: date) -> list[dict]:
    """Count the files of up to 20 NASA datasets (IDs like C1748066515-LPCLOUD) for a place and dates.
    "could not check" means that NASA did not answer. It does not mean that there are no files."""
    if len(dataset_ids) > MOST:
        raise ValueError(f"at most {MOST} datasets in one check")
    want, out = Request(box=(west, south, east, north), start=first_day, end=last_day), []
    async with httpx.AsyncClient() as client:
        for i in dataset_ids:
            out.append((await count_files(client, i, want)).model_dump())
    return out


def main():
    server.run()


if __name__ == "__main__":
    main()
