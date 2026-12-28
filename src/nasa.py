"""The file check: asks NASA's public catalogue how many files exist for a place and dates.

Three outcomes, never mixed: a count, zero, or "could not check". A failed call is never read as zero.
"""
import asyncio
from datetime import date

import httpx
from pydantic import BaseModel, Field, field_validator, model_validator

GRANULES = "https://cmr.earthdata.nasa.gov/search/granules.json"
COLLECTIONS = "https://cmr.earthdata.nasa.gov/search/collections.json"
TRIES, TIME_LIMIT = 3, 15.0
HEADERS = {"Client-Id": "dataset-file-check"}


class Request(BaseModel):
    """A place (west, south, east, north in degrees) and the first and last day needed."""
    box: tuple[float, float, float, float]
    start: date
    end: date

    @field_validator("box")
    @classmethod
    def real_place(cls, box):
        west, south, east, north = box
        if not (-180 <= west <= 180 and -180 <= east <= 180 and -90 <= south <= north <= 90):
            raise ValueError("box must be west, south, east, north in degrees")
        return box

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.end < self.start:
            raise ValueError("the last day is before the first day")
        return self


class FileCheck(BaseModel):
    dataset_id: str = Field(pattern=r"^C\d+-[A-Z0-9_]+$")
    status: str                 # "files", "no files", "not listed for this" or "could not check"
    files: int | None = None
    reason: str | None = None


async def ask(client, url, params, good, wait):
    """One question to NASA with a time limit and a fixed number of tries. Returns the reply, or the reason it failed."""
    reason = ""
    for attempt in range(TRIES):
        try:
            reply = await client.get(url, params=params, headers=HEADERS, timeout=TIME_LIMIT)
            if reply.status_code == 200 and good(reply):
                return reply, None
            reason = f"NASA's service answered with code {reply.status_code}"
            if 400 <= reply.status_code < 500 and reply.status_code != 429:
                break               # asking again would give the same answer
        except httpx.HTTPError as error:
            reason = f"NASA's service did not answer ({type(error).__name__})"
        if attempt < TRIES - 1:
            await asyncio.sleep(wait * 2 ** attempt)
    return None, reason


def place_and_dates(want):
    return [("bounding_box", ",".join(map(str, want.box))),
            ("temporal", f"{want.start}T00:00:00Z,{want.end}T23:59:59Z")]


async def count_files(client, dataset_id, want, wait=1.0):
    """The file count of one dataset."""
    params = [("collection_concept_id", dataset_id), ("page_size", 0)] + place_and_dates(want)
    reply, reason = await ask(client, GRANULES, params, lambda r: "cmr-hits" in r.headers, wait)
    if reply is None:
        return FileCheck(dataset_id=dataset_id, status="could not check", reason=reason)
    files = int(reply.headers["cmr-hits"])
    return FileCheck(dataset_id=dataset_id, status="files" if files else "no files", files=files)


async def check_together(client, dataset_ids, want, wait=1.0):
    """The file counts of up to 100 datasets in one request. NASA leaves out a dataset
    whose listing does not claim the place and dates, or whose ID it no longer returns."""
    params = [("concept_id[]", i) for i in dataset_ids] + [("include_granule_counts", "true"), ("page_size", 100)]
    reply, reason = await ask(client, COLLECTIONS, params + place_and_dates(want), lambda r: "cmr-hits" in r.headers, wait)
    if reply is None:
        return [FileCheck(dataset_id=i, status="could not check", reason=reason) for i in dataset_ids]
    counts = {e["id"]: int(e["granule_count"]) for e in reply.json()["feed"]["entry"]}
    return [FileCheck(dataset_id=i, files=counts.get(i),
                      status="not listed for this" if i not in counts else "files" if counts[i] else "no files")
            for i in dataset_ids]


async def check_all(dataset_ids, want, at_once=4, transport=None, wait=1.0):
    limit = asyncio.Semaphore(at_once)
    async with httpx.AsyncClient(transport=transport) as client:
        async def one(i):
            async with limit:
                return await count_files(client, i, want, wait)
        return await asyncio.gather(*(one(i) for i in dataset_ids))


if __name__ == "__main__":
    # The example in the README: two versions of one plant greenness dataset, for Kerala in June 2020
    kerala = Request(box=(74.8, 8.2, 77.5, 12.8), start="2020-06-01", end="2020-06-30")
    versions = {"MOD13Q1 version 006": "C2763298064-LPCLOUD", "MOD13Q1 version 061": "C1748066515-LPCLOUD"}
    for name, result in zip(versions, asyncio.run(check_all(versions.values(), kerala))):
        print(name, "|", result.status, "|", result.files)
