"""The same AI agent, with this project's two tools in place of NASA's. Plan: TEST_PLAN.md.
Run: python src/agent_ours.py trial    then: python src/agent_ours.py run    then: python src/agent_ours.py score
"""
import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import numpy as np
from mcp.shared.memory import create_connected_server_and_client_session

import server
from agent import Model, run
from score_agent import AT_ONCE, claimed, cost, reason, saved
from nasa import Request, count_files

ROOT = Path(__file__).parents[1]
FILE = ROOT / "data" / "agent_ours.jsonl"
TRIAL = {"subject": "rainfall", "place": "Kerala, India", "box": [74.8, 8.2, 77.5, 12.8], "start": "2018-08-01", "end": "2018-08-31"}
INSTRUCTIONS = """You help people find NASA Earth datasets.
Call find_datasets with what the person wants to measure, the place in degrees and the dates.
Every suggestion it returns has files for that place and those dates.
Recommend only suggestions that measure what the person asked for. Read their names and titles to decide.
If none fits, search once more with other words. Use check_files only for a dataset that find_datasets did not return."""


@asynccontextmanager
async def ours():
    async with create_connected_server_and_client_session(server.server._mcp_server) as session:
        yield session, (await session.list_tools()).tools


async def answer(case, model):
    async with ours() as (session, tools), httpx.AsyncClient() as nasa:
        return await run(case, "enforced", model, session, INSTRUCTIONS, tools, nasa)


async def run_all():
    cases = json.loads((ROOT / "results" / "agent_questions.json").read_text(encoding="utf-8"))["main"]
    finished = {r["number"] for r in saved("ours")}
    model, places = Model(), asyncio.Semaphore(AT_ONCE)
    server.finder()                                         # a running server has its search files loaded already

    async def one(n):
        async with places:
            r = await answer(cases[n], model)
        with open(FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps({"number": n, "attempt": 0, **r}) + "\n")
        print(n, len(r["trace"]), "steps", r["seconds"], "s", len(claimed(r["answer"])), "datasets", flush=True)

    todo = [n for n in range(len(cases)) if n not in finished]
    problems = [p for p in await asyncio.gather(*(one(n) for n in todo), return_exceptions=True) if p]
    print(len(todo) - len(problems), "finished,", len(problems), "to run again", {reason(p) for p in problems})


def measures(r):
    """Up to the first answer, for both agents, so that our own last check is not counted for one of them only."""
    steps = r["trace"][:r["first_answer_step"]] if r["first_answer"] is not None else r["trace"]
    paid, uncached = cost(steps)
    return {"ai_calls": len(steps), "seconds": sum(s["ai_seconds"] + sum(t["seconds"] for t in s["tools"] if t["name"] != "final_answer") for s in steps),
            "tokens_in": sum(s["tokens_in"] for s in steps), "tokens_out": sum(s["tokens_out"] for s in steps),
            "dollars_per_1000": 1000 * paid, "dollars_per_1000_without_cache": 1000 * uncached, "datasets": len(claimed(r["first_answer"]))}


async def score():
    nasas = {r["number"]: r for r in saved("main") if r["attempt"] == 0}
    mine = {r["number"]: r for r in saved("ours")}
    both = sorted(nasas.keys() & mine.keys())
    a, b = [measures(nasas[n]) for n in both], [measures(mine[n]) for n in both]
    rng, out = np.random.default_rng(40), {"questions": len(both), "missing": {"nasa_tools": 40 - len(nasas), "our_tools": 40 - len(mine)}, "measures": {}}
    draws = rng.integers(len(both), size=(2000, len(both)))
    for name in a[0]:
        x, y = np.array([r[name] for r in a], float), np.array([r[name] for r in b], float)
        low, high = np.percentile((y - x)[draws].mean(1), [2.5, 97.5])
        out["measures"][name] = {"nasa_tools": round(x.mean(), 2), "our_tools": round(y.mean(), 2), "difference": round((y - x).mean(), 2),
                                 "range": [round(low, 2), round(high, 2)], "p95": [round(np.percentile(x, 95), 2), round(np.percentile(y, 95), 2)]}
    counts = {}
    async with httpx.AsyncClient() as nasa:
        for n in both:
            want = Request(box=mine[n]["case"]["box"], start=mine[n]["case"]["start"], end=mine[n]["case"]["end"])
            for i in claimed(mine[n]["first_answer"]):
                try:
                    status = (await count_files(nasa, i, want)).status
                except ValueError:
                    status = "not a dataset ID"
                counts[status] = counts.get(status, 0) + 1
    out["our_tools_recount"] = counts
    out["runs_that_name_none"] = {"nasa_tools": sum(not r["datasets"] for r in a), "our_tools": sum(not r["datasets"] for r in b)}
    (ROOT / "results" / "agent_ours.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


async def trial():
    r = await answer(TRIAL, Model())
    for s in r["trace"]:
        print(s["ai_seconds"], s["tokens_in"], s["cached"], s["tokens_out"], [(t["name"], t["args"], t.get("failed"), t["seconds"], t.get("full_size")) for t in s["tools"]])
    print(r["answer"], measures(r))


if __name__ == "__main__":
    asyncio.run({"trial": trial, "run": run_all, "score": score}[sys.argv[1]]())
