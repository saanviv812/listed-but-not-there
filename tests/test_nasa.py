"""The file check must never confuse "NASA did not answer" with "there are no files"."""
import asyncio
import sys
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from nasa import Request, check_all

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
