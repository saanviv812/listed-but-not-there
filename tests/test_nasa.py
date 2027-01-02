"""The file check must never confuse "NASA did not answer" with "there are no files"."""
import asyncio
import sys
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from nasa import Request, check_all, check_together, read_listing

KERALA = Request(box=(74.8, 8.2, 77.5, 12.8), start="2020-06-01", end="2020-06-30")


def run(handler):
    return asyncio.run(check_all(["C1-LPCLOUD"], KERALA, transport=httpx.MockTransport(handler), wait=0))[0]


def test_count_and_zero():
    assert run(lambda r: httpx.Response(200, headers={"cmr-hits": "12"})).files == 12
    zero = run(lambda r: httpx.Response(200, headers={"cmr-hits": "0"}))
    assert (zero.status, zero.files) == ("no files", 0)


def test_service_down_is_not_zero_and_stops_after_three_tries():
    calls = []

    def down(request):
        calls.append(1)
        raise httpx.ConnectError("off")
    result = run(down)
    assert (result.status, result.files, len(calls)) == ("could not check", None, 3)


def test_missing_count_is_not_zero():
    assert run(lambda r: httpx.Response(200)).status == "could not check"


def test_bad_request_is_not_repeated():
    calls = []

    def bad(request):
        calls.append(1)
        return httpx.Response(400)
    assert run(bad).status == "could not check" and len(calls) == 1


def test_recovers_after_one_failure():
    replies = iter([httpx.Response(503), httpx.Response(200, headers={"cmr-hits": "3"})])
    assert run(lambda r: next(replies)).files == 3


def test_place_and_dates_are_sent():
    seen = {}

    def keep(request):
        seen.update(request.url.params)
        return httpx.Response(200, headers={"cmr-hits": "1"})
    run(keep)
    assert seen["bounding_box"] == "74.8,8.2,77.5,12.8"
    assert seen["temporal"] == "2020-06-01T00:00:00Z,2020-06-30T23:59:59Z"


@pytest.mark.parametrize("box,start,end", [((0, 50, 1, 40), "2020-01-01", "2020-01-02"),
                                           ((0, 0, 200, 1), "2020-01-01", "2020-01-02"),
                                           ((0, 0, 1, 1), "2020-02-01", "2020-01-01")])
def test_wrong_place_or_dates_are_refused(box, start, end):
    with pytest.raises(ValidationError):
        Request(box=box, start=start, end=end)


def listing(files, has=False, link=None):
    links = [{"rel": "http://esipfed.org/ns/fedsearch/1.1/data#", "href": link}] if link else []
    return {"id": "C1-LPCLOUD", "granule_count": files, "has_granules": has, "links": links}


@pytest.mark.parametrize("entry, status", [
    (listing(4, True), "files"),
    (listing(0, True, "https://e4ftl01.cr.usgs.gov/x/"), "no files"),               # its files are in the catalogue, but not for this place
    (listing(0, False, "https://daacdata.apps.nsidc.org/pub/x/"), "kept elsewhere"),
    (listing(0, False, "https://search.earthdata.nasa.gov/search"), "no files"),
    (listing(0), "no files"),
    (listing(None, False, "https://daacdata.apps.nsidc.org/pub/x/"), "could not check"),
    ({"id": "C1-LPCLOUD", "granule_count": 0, "links": None}, "no files"),
    (None, "not listed for this")])
def test_zero_in_the_catalogue_is_not_always_no_files(entry, status):
    check = read_listing("C1-LPCLOUD", entry)
    assert check.status == status and (check.data_link is None) == (status != "kept elsewhere")


def together(handler, limit=25.0):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await check_together(client, ["C1-LPCLOUD", "C2-LPCLOUD"], KERALA, wait=0, limit=limit)
    return asyncio.run(go())


def test_a_reply_that_cannot_be_read_is_not_zero():
    page = lambda r: httpx.Response(200, headers={"cmr-hits": "2"}, text="<html>busy</html>")
    assert {c.status for c in together(page)} == {"could not check"}


def test_a_slow_service_is_given_up():
    async def slow(request):
        await asyncio.sleep(5)
    checks = together(slow, limit=0.1)
    assert {c.status for c in checks} == {"could not check"} and "0.1 seconds" in checks[0].reason


def test_a_wrong_id_does_not_lose_the_other_counts(monkeypatch):
    server = pytest.importorskip("server")
    asked = []

    async def fake(client, ids, want):
        asked.extend(ids)
        return [read_listing(i, listing(6, True)) for i in ids]
    monkeypatch.setattr(server, "check_together", fake)
    rows = asyncio.run(server.check_files(["C1-LPCLOUD", "MOD13Q1", "C2-LPCLOUD\n"], *KERALA.box, KERALA.start, KERALA.end))
    assert [r["status"] for r in rows] == ["files", "not a dataset ID", "not a dataset ID"] and asked == ["C1-LPCLOUD"]


def test_near_real_time_data_says_that_it_is_kept_only_for_recent_days():
    listing = {"granule_count": 0, "links": [{"rel": "http://esipfed.org/ns/fedsearch/1.1/data#", "href": "https://nrt3.modaps.eosdis.nasa.gov/"}]}
    assert "recent days" in read_listing("C1-LANCEMODIS", listing).reason
    assert read_listing("C1-LPDAAC_ECS", listing).reason is None
