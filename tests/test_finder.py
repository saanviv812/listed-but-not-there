"""The guardrail and both feedback loops, with NASA's service replaced by a stand-in."""
import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import blocked_to_test
from finder import Finder
from nasa import Request
from packed import PackedFinder

ROWS = [{"shortName": f"RAIN{i}", "longName": "rain data", "abstract": "rain " * (40 - i), "cmrId": f"C{i}-TEST"} for i in range(40)]
WANT = Request(box=(74.8, 8.2, 77.5, 12.8), start="2020-06-01", end="2020-06-30")


def run(tmp_path, counts, question="rain in kerala", down=False):
    """counts: file count for a dataset ID, or None if NASA leaves it out of the reply."""
    calls = []

    def nasa(request):
        calls.append(request)
        if down:
            return httpx.Response(400)
        ids = request.url.params.get_list("concept_id[]")
        entries = [{"id": i, "granule_count": counts(i)} for i in ids if counts(i) is not None]
        return httpx.Response(200, headers={"cmr-hits": str(len(entries))}, json={"feed": {"entry": entries}})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(nasa)) as client:
            finder = Finder([f"rain question {i}" for i in range(500)], [{i % 40} for i in range(500)], ROWS, tmp_path / "log.jsonl")
            return await finder.find(question, WANT, client)
    return asyncio.run(go()), calls


def test_a_dataset_without_files_never_reaches_the_person(tmp_path):
    r, calls = run(tmp_path, lambda i: 0 if int(i[1:].split("-")[0]) % 2 else 7)
    assert len(r["suggestions"]) == 5 and all(s["files"] == 7 for s in r["suggestions"])
    assert len(calls) == r["rounds"] <= 3


def test_goes_down_the_list_three_times_then_says_nothing_found(tmp_path):
    r, calls = run(tmp_path, lambda i: 0)
    assert (r["answer"], r["suggestions"], len(calls)) == ("nothing found", [], 3)


def test_nasa_down_is_said_and_not_called_nothing_found(tmp_path):
    r, calls = run(tmp_path, None, down=True)
    assert (r["answer"], len(calls)) == ("could not check", 1)


def test_not_listed_is_kept_apart_from_no_files(tmp_path):
    r, _ = run(tmp_path, lambda i: None)
    assert {b["status"] for b in r["blocked"]} == {"not listed for this"}


@pytest.mark.parametrize("question", ["", "  a ", "x" * 501])
def test_question_length_is_checked_before_any_call(tmp_path, question):
    with pytest.raises(ValueError):
        run(tmp_path, lambda i: 1, question)


def test_blocked_suggestions_become_test_cases_once(tmp_path):
    run(tmp_path, lambda i: 0)
    log, cases = tmp_path / "log.jsonl", tmp_path / "cases.json"
    assert len(blocked_to_test.add(2, log, cases)) == 2
    assert len(blocked_to_test.add(2, log, cases)) == 2
    kept = [c["dataset_id"] for c in json.loads(cases.read_text())]
    assert len(kept) == len(set(kept)) == 4


def test_a_question_with_no_known_word_gets_no_suggestion(tmp_path):
    r, calls = run(tmp_path, lambda i: 9, "xylophone")
    assert (r["answer"], r["suggestions"], calls) == ("no known words", [], [])


@pytest.fixture(scope="module")
def released():
    return PackedFinder()


@pytest.mark.parametrize("case", json.loads(blocked_to_test.CASES.read_text(encoding="utf-8")), ids=lambda c: c["name"])
def test_an_empty_listing_that_was_stopped_before_is_stopped_again(released, case):
    """Each case is a real one from the log. The released search is asked for its product code, at the saved place and
    dates, and NASA answers "0 files" for the saved listing."""
    seen = []

    def nasa(request):
        seen.append(request.url.params)
        ids = request.url.params.get_list("concept_id[]")
        return httpx.Response(200, headers={"cmr-hits": str(len(ids))}, json={"feed": {"entry": [
            {"id": i, "granule_count": 0 if i == case["dataset_id"] else 7} for i in ids]}})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(nasa)) as client:
            return await released.find(f"files of {case['name']}", Request(box=case["box"], start=case["start"], end=case["end"]), client)
    r = asyncio.run(go())
    assert seen[0]["bounding_box"] == ",".join(map(str, case["box"])) and seen[0]["temporal"].startswith(case["start"])
    assert (case["dataset_id"], "no files") in [(b["dataset_id"], b["status"]) for b in r["blocked"]]
    assert r["suggestions"] and case["dataset_id"] not in [s["dataset_id"] for s in r["suggestions"]]


def test_a_failed_second_round_is_said(tmp_path):
    replies = []

    def nasa(request):
        ids = request.url.params.get_list("concept_id[]")
        replies.append(ids)
        if len(replies) > 1:
            return httpx.Response(400)
        return httpx.Response(200, headers={"cmr-hits": "10"}, json={"feed": {"entry": [{"id": i, "granule_count": int(n < 2)} for n, i in enumerate(ids)]}})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(nasa)) as client:
            finder = Finder([f"rain question {i}" for i in range(500)], [{i % 40} for i in range(500)], ROWS, tmp_path / "log.jsonl")
            return await finder.find("rain in kerala", WANT, client)
    r = asyncio.run(go())
    assert (len(r["suggestions"]), r["answer"], r["not_answered"]) == (2, "found", 10)


def test_a_product_code_in_the_question_is_checked_first(tmp_path):
    r, _ = run(tmp_path, lambda i: 3, "Where can I get rain33?")
    assert r["suggestions"][0]["name"] == "RAIN33"


def test_a_code_that_does_not_exist_is_not_matched(tmp_path):
    r, _ = run(tmp_path, lambda i: 3, "rain files of RAIN99")
    assert "RAIN99" not in [s["name"] for s in r["suggestions"]] and len(r["suggestions"]) == 5
