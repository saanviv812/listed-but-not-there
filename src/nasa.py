"""The file check: asks NASA's public catalogue how many files exist for a place and dates.

A failed call is never read as zero. Some datasets are kept at a data centre and their files are not in the catalogue.
Their count is zero too, so they get their own answer, "kept elsewhere", with the download link of the listing.
"""
import asyncio
from datetime import date

import httpx
from pydantic import BaseModel, Field, field_validator, model_validator

GRANULES = "https://cmr.earthdata.nasa.gov/search/granules.json"
COLLECTIONS = "https://cmr.earthdata.nasa.gov/search/collections.json"
TRIES, TIME_LIMIT = 3, 15.0
MOST_WAITING = 25.0         # seconds for one group of datasets, with all tries
ID = r"^C\d+-[A-Z0-9_]+$"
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
    dataset_id: str = Field(pattern=ID)
    status: str                 # "files", "no files", "kept elsewhere", "not listed for this" or "could not check"
    files: int | None = None
    data_link: str | None = None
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


def data_link(listing):
    """The listing's own download link, if none of its files are in the catalogue. NASA's search pages do not count as one."""
    if listing.get("has_granules"):
        return None
    links = [x["href"] for x in listing.get("links") or [] if (x.get("rel") or "").endswith("/data#") and x.get("href")]
    return next((x for x in links if x.startswith("http") and not x.startswith(("https://search.earthdata", "https://appeears"))), None)


def read_listing(dataset_id, listing):
    if listing is None:
        return FileCheck(dataset_id=dataset_id, status="not listed for this")
    try:
        files = int(listing["granule_count"])
    except (KeyError, TypeError, ValueError):
        return FileCheck(dataset_id=dataset_id, status="could not check", reason="NASA's reply had no file count for this dataset")
    link = None if files else data_link(listing)
    recent = "near real-time data, which the data centre keeps only for recent days" if link and "-LANCE" in dataset_id else None
    return FileCheck(dataset_id=dataset_id, status="files" if files else "kept elsewhere" if link else "no files",
                     files=None if link else files, data_link=link, reason=recent)


def listings_in(reply):
    """The listings in NASA's reply, or None if the reply cannot be read."""
    try:
        return {e["id"]: e for e in reply.json()["feed"]["entry"]}
    except (ValueError, KeyError, TypeError):
        return None


async def check_together(client, dataset_ids, want, wait=1.0, limit=MOST_WAITING):
    """The file counts of up to 100 datasets in one request. NASA leaves out a dataset
    whose listing does not claim the place and dates, or whose ID it no longer returns."""
    params = [("concept_id[]", i) for i in dataset_ids] + [("include_granule_counts", "true"), ("include_has_granules", "true"), ("page_size", 100)]
    try:
        reply, reason = await asyncio.wait_for(ask(client, COLLECTIONS, params + place_and_dates(want), lambda r: listings_in(r) is not None, wait), limit)
    except TimeoutError:
        reply, reason = None, f"NASA's service did not answer in {limit:g} seconds"
    if reply is None:
        return [FileCheck(dataset_id=i, status="could not check", reason=reason) for i in dataset_ids]
    listings = listings_in(reply)
    return [read_listing(i, listings.get(i)) for i in dataset_ids]


async def check_all(dataset_ids, want, at_once=4, transport=None, wait=1.0):
    limit = asyncio.Semaphore(at_once)
    async with httpx.AsyncClient(transport=transport) as client:
        async def one(i):
            async with limit:
                return await count_files(client, i, want, wait)
        return await asyncio.gather(*(one(i) for i in dataset_ids))


if __name__ == "__main__":
    # An example: two versions of one plant greenness dataset, for Kerala in June 2020
    kerala = Request(box=(74.8, 8.2, 77.5, 12.8), start="2020-06-01", end="2020-06-30")
    versions = {"MOD13Q1 version 006": "C2763298064-LPCLOUD", "MOD13Q1 version 061": "C1748066515-LPCLOUD"}
    for name, result in zip(versions, asyncio.run(check_all(versions.values(), kerala))):
        print(name, "|", result.status, "|", result.files)
