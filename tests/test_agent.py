"""The rules that score the agent, and the gate that stops an empty dataset. No AI call and no internet is needed."""
import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace as Thing

import httpx
import pytest

pytest.importorskip("google.genai")
from google.genai import types

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import agent
from score_agent import check_made, claimed, cost, right, same_dates, same_place

CASE = {"subject": "rain", "place": "Kerala", "box": [74.8, 8.2, 77.5, 12.8], "start": "2018-08-01", "end": "2018-08-31"}
HERE = "POLYGON((74.8 8.2, 77.5 8.2, 77.5 12.8, 74.8 12.8, 74.8 8.2))"
DATES = {"temporal_start_date": "2018-08-01T00:00:00Z", "temporal_end_date": "2018-08-31T23:59:59Z"}


def look(dataset="C1-A", shape=HERE, hits=5, failed=False, **dates):
    args = {"collection_concept_id": dataset, "spatial_wkt_geometry": shape, **(dates or DATES)}
    return {"tools": [{"name": "get_granules", "args": args, "hits": hits, "failed": failed}]}


def test_place_and_dates():
    assert same_place(HERE, CASE["box"]) and same_place("POINT(76 10)", CASE["box"])
    assert not same_place("POINT(10 50)", CASE["box"]) and not same_place(None, CASE["box"])
    assert same_dates(DATES, CASE) and same_dates({**DATES, "temporal_end_date": "2018-09-01T00:00:00Z"}, CASE)
    assert not same_dates({**DATES, "temporal_end_date": "2019-08-31"}, CASE) and not same_dates({}, CASE)


def test_every_outcome():
    assert check_made("C1-A", [look()], CASE) == "checked"
    assert check_made("C1-A", [look(hits=0)], CASE) == "checked, empty, still suggested"
    assert check_made("C1-A", [look(hits=None, failed=True)], CASE) == "check failed"
    assert check_made("C1-A", [look(shape="POINT(10 50)")], CASE) == "wrong check"
    assert check_made("C1-A", [look("C2-A")], CASE) == "not checked"
    assert check_made("C1-A", [look(shape=None), look()], CASE) == "checked"


def test_only_files_exist_is_a_claim():
    assert claimed([{"concept_id": "C1-A", "status": "files exist"}, {"concept_id": "C2-A", "status": "not checked"}]) == ["C1-A"]
    assert claimed(None) == []


def test_right_needs_a_checked_dataset():
    answer = [{"concept_id": "C1-A", "status": "files exist"}]
    run = lambda said, *steps: {"case": CASE, "first_answer": said, "first_answer_step": 1, "trace": list(steps)}
    assert right(run(answer, look()))
    assert not right(run([], look())) and not right(run(None, look()))              # an empty answer fails
    assert not right(run(answer, look(hits=0))) and not right(run(answer, look("C2-A")))    # a wrong one fails
    assert not right({**run(answer, {"tools": []}, look())})                         # a check after the answer does not count


def test_cost():
    paid, uncached = cost([{"tokens_in": 1_000_000, "cached": 500_000, "tokens_out": 100_000}])
    assert paid == pytest.approx(0.15 + 0.015 + 0.25) and uncached == pytest.approx(0.55)


def test_shorten_keeps_every_dataset_and_count():
    full = {"status": "success", "total_hits": 40, "collections": [{"concept_id": f"C{i}-A", "abstract": "a" * 4000, "related_urls": ["x"] * 90} for i in range(10)]}
    short = json.loads(agent.shorten("get_collections", json.dumps(full)))
    assert short["total_hits"] == 40 and [c["concept_id"] for c in short["collections"]] == [f"C{i}-A" for i in range(10)]
    assert len(json.dumps(short)) < 8000
    files = json.loads(agent.shorten("get_granules", json.dumps({"total_hits": 1488, "granules": [{}] * 10})))
    assert files["total_hits"] == 1488 and len(files["granules"]) == 3
    assert agent.shorten("get_granules", "not json") == "not json"


class Script:
    """Stands in for the AI: gives prepared answers in order."""
    def __init__(self, *answers):
        self.answers, self.heard = list(answers), []

    async def ask(self, talk, config):
        self.heard = talk
        said = self.answers.pop(0)
        call = types.FunctionCall(name="final_answer", args={"datasets": [{"concept_id": i, "status": "files exist"} for i in said]})
        used = Thing(prompt_token_count=10, cached_content_token_count=0, candidates_token_count=1, thoughts_token_count=0)
        return Thing(usage_metadata=used, function_calls=[call], text="",
                     candidates=[Thing(content=types.Content(role="model", parts=[types.Part(function_call=call)]))]), 0.1


def play(*answers):
    async def go():
        full = lambda request: httpx.Response(200, headers={"cmr-hits": "7" if "C1-A" in str(request.url) else "0"})
        async with httpx.AsyncClient(transport=httpx.MockTransport(full)) as nasa:
            return await agent.run(CASE, "enforced", Script(*answers), None, "", [], nasa)
    return asyncio.run(go())


def test_an_empty_dataset_is_sent_back_and_corrected():
    r = play(["C1-A", "C2-A"], ["C1-A"])
    assert claimed(r["first_answer"]) == ["C1-A", "C2-A"] and claimed(r["answer"]) == ["C1-A"] and r["sent_back"] == 1


def test_an_agent_that_insists_does_not_get_through():
    r = play(["C1-A", "C2-A"], ["C1-A", "C2-A"], ["C1-A", "C2-A"])
    assert claimed(r["answer"]) == ["C1-A"] and r["removed"] == ["C2-A"] and r["sent_back"] == 2


def test_a_made_up_id_does_not_get_through():
    assert play(["hello"], ["hello"], ["hello"])["answer"] == []
