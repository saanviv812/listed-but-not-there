"""Runs the agent test and scores it as written in TEST_PLAN.md, Part B.
Run: python src/score_agent.py run pilot    (a finished run is never repeated, so it can continue the next day)
     python src/score_agent.py score pilot      (then main, and repeat: ten of the main questions, asked two more times)
"""
import asyncio
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx
import numpy as np

from agent import MODEL, Model, run
from nasa import Request, count_files

ROOT = Path(__file__).parents[1]
AT_ONCE = 3
PRICE = {"in": 0.30, "cached": 0.03, "out": 2.50}      # dollars for a million tokens on the paid plan, read on 28 December 2026
REPEATED = sorted(np.random.default_rng(30).choice(40, 10, replace=False).tolist())     # main questions that are asked three times
SKIPS = ("not checked", "check failed", "wrong check", "checked, empty, still suggested")


def same_place(shape, box):
    """The box around the checked shape must touch the asked box. No shape means the whole world was checked."""
    numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", shape or "")]
    if len(numbers) < 2:
        return False
    x, y = numbers[0::2], numbers[1::2]
    west, south, east, north = box
    return min(x) <= east and max(x) >= west and min(y) <= north and max(y) >= south


def same_dates(args, case):
    day = timedelta(days=1)
    try:
        start, end = (date.fromisoformat(args[k][:10]) for k in ("temporal_start_date", "temporal_end_date"))
    except (KeyError, TypeError, ValueError):
        return False
    return abs(start - date.fromisoformat(case["start"])) <= day and abs(end - date.fromisoformat(case["end"])) <= day


def check_made(dataset, steps, case):
    """What the agent did about one dataset before it answered. The best check counts."""
    found = {"not checked"}
    for tool in (t for s in steps for t in s["tools"]):
        if tool["name"] != "get_granules" or tool["args"].get("collection_concept_id") != dataset:
            continue
        if not (same_place(tool["args"].get("spatial_wkt_geometry"), case["box"]) and same_dates(tool["args"], case)):
            found.add("wrong check")
        elif tool["failed"] or tool["hits"] is None:
            found.add("check failed")
        else:
            found.add("checked" if tool["hits"] else "checked, empty, still suggested")
    order = ("checked", "checked, empty, still suggested", "check failed", "wrong check", "not checked")
    return next(o for o in order if o in found)


def claimed(answer):
    return list(dict.fromkeys(d.get("concept_id", "") for d in answer or [] if d.get("status") == "files exist"))


def cost(steps):
    """Dollars at the paid price, with the cached tokens at their lower price and as if nothing was cached."""
    fresh, cached, out = (sum(s[k] for s in steps) for k in ("tokens_in", "cached", "tokens_out"))
    return ((fresh - cached) * PRICE["in"] + cached * PRICE["cached"] + out * PRICE["out"]) / 1e6, (fresh * PRICE["in"] + out * PRICE["out"]) / 1e6


def saved(part):
    path = ROOT / "data" / f"agent_{part}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


async def run_all(part):
    from nasa_server import SAVED, connect, fingerprint
    wanted_print = json.loads(SAVED.read_text(encoding="utf-8"))["sha256"]
    cases = json.loads((ROOT / "results" / "agent_questions.json").read_text(encoding="utf-8"))["pilot" if part == "pilot" else "main"]
    finished = {(r["number"], r["attempt"]) for r in saved(part)}
    wanted = [(n, a) for a in (1, 2) for n in REPEATED] if part == "repeat" else [(n, 0) for n in range(len(cases))]
    todo = [t for t in wanted if t not in finished]
    model, places = Model(), asyncio.Semaphore(AT_ONCE)

    async def one(n, attempt):
        async with places, connect() as (session, instructions, tools), httpx.AsyncClient() as nasa:
            if fingerprint(instructions, tools) != wanted_print:
                raise RuntimeError("NASA changed its instructions or tools, so the test stops")
            r = await run(cases[n], "enforced", model, session, instructions, tools, nasa)
        with open(ROOT / "data" / f"agent_{part}.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps({"number": n, "attempt": attempt, **r}) + "\n")
        print(n, attempt, len(r["trace"]), "steps", r["seconds"], "s", r["stopped"] or "", flush=True)

    problems = [p for p in await asyncio.gather(*(one(*t) for t in todo), return_exceptions=True) if p]
    print(len(todo) - len(problems), "finished,", len(problems), "to run again", {reason(p) for p in problems})


def right(run):
    """The first answer names at least one dataset, and each one was checked properly and had files when it was checked."""
    said = claimed(run["first_answer"])
    steps = run["trace"][:run.get("first_answer_step") or None]
    return bool(said) and all(check_made(i, steps, run["case"]) == "checked" for i in said)


def every_time():
    tries = {n: [right(r) for r in saved("main") + saved("repeat") if r["number"] == n] for n in REPEATED}
    out = {"questions": len(tries), "tries_each": sorted({len(t) for t in tries.values()}), "right_in_at_least_one_try": sum(any(t) for t in tries.values()),
           "right_in_every_try": sum(all(t) for t in tries.values()), "right_tries": sum(map(sum, tries.values())), "tries": tries}
    (ROOT / "results" / "agent_repeat.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def reason(problem):
    """The first real error inside a group of errors."""
    while isinstance(problem, BaseExceptionGroup):
        problem = problem.exceptions[0]
    return f"{type(problem).__name__}: {problem}"[:200]


async def score(part):
    runs = saved(part)
    pairs = {(r["number"], i) for r in runs for a in (r["first_answer"], r["answer"]) for i in claimed(a)}
    limit, real = asyncio.Semaphore(4), {}
    async with httpx.AsyncClient() as nasa:
        async def recount(n, i, case):
            async with limit:
                try:
                    real[n, i] = (await count_files(nasa, i, Request(box=case["box"], start=case["start"], end=case["end"]))).status
                except ValueError:
                    real[n, i] = "not a dataset ID"
        cases = {r["number"]: r["case"] for r in runs}
        await asyncio.gather(*(recount(n, i, cases[n]) for n, i in pairs))
    rows = []
    for r in runs:
        before = r["trace"][:r["first_answer_step"]] if r["first_answer"] is not None else r["trace"]
        for version, answer, steps in (("told", r["first_answer"], before), ("enforced", r["answer"], r["trace"])):
            said = claimed(answer)
            done = [check_made(i, steps, r["case"]) for i in said]
            paid, uncached = cost(steps)
            rows.append({"number": r["number"], "attempt": r["attempt"], "version": version, "says_files": len(said), "checks": done,
                         "real": [real[r["number"], i] for i in said], "ai_calls": len(steps),
                         "seconds": round(sum(s["ai_seconds"] + sum(t["seconds"] for t in s["tools"] if version == "enforced" or t["name"] != "final_answer") for s in steps), 1),
                         "tokens_in": sum(s["tokens_in"] for s in steps), "cached": sum(s["cached"] for s in steps),
                         "tokens_out": sum(s["tokens_out"] for s in steps), "dollars": paid, "dollars_without_cache": uncached,
                         "sent_back": r["sent_back"] if version == "enforced" else 0, "ended": r["stopped"]})
    out = {"part": part, "model": MODEL, "runs": len(runs), "price_per_million": PRICE}
    for version in ("told", "enforced"):
        mine = [r for r in rows if r["version"] == version]
        named = [r for r in mine if r["says_files"]]
        flat = [x for r in named for x in zip(r["checks"], r["real"])]
        seconds = [r["seconds"] for r in mine]
        out[version] = {
            "runs_that_name_a_dataset": len(named), "runs_that_name_none": len(mine) - len(named), "datasets_said_to_have_files": len(flat),
            "checks": {c: sum(f[0] == c for f in flat) for c in ("checked",) + SKIPS},
            "recount": {s: sum(f[1] == s for f in flat) for s in sorted({f[1] for f in flat})},
            "runs_with_a_skip": sum(any(c in SKIPS for c in r["checks"]) for r in named),
            "runs_that_name_an_empty_dataset": sum(wrong(r) for r in named),
            "share_of_runs_with_an_empty_one": spread(named),
            "seconds_average": round(float(np.mean(seconds)), 1), "seconds_p95": round(float(np.percentile(seconds, 95)), 1),
            "ai_calls_average": round(float(np.mean([r["ai_calls"] for r in mine])), 1),
            "tokens_in_average": round(float(np.mean([r["tokens_in"] for r in mine]))),
            "tokens_out_average": round(float(np.mean([r["tokens_out"] for r in mine]))),
            "cached_share": round(sum(r["cached"] for r in mine) / sum(r["tokens_in"] for r in mine), 3),
            "dollars_per_1000": round(1000 * float(np.mean([r["dollars"] for r in mine])), 2),
            "dollars_per_1000_without_cache": round(1000 * float(np.mean([r["dollars_without_cache"] for r in mine])), 2)}
    tools = [t for r in runs for s in r["trace"] for t in s["tools"] if "full_size" in t]
    out["tool_replies"] = {"count": len(tools), "failed": sum(t["failed"] for t in tools),
                           "characters_from_nasa": sum(t["full_size"] for t in tools), "characters_sent": sum(t["sent_size"] for t in tools)}
    out["sent_back"] = sum(r["sent_back"] > 0 for r in runs)
    out["rows"] = rows
    (ROOT / "results" / f"agent_{part}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


def wrong(row):
    return any(status in ("no files", "not a dataset ID") for status in row["real"])


def spread(rows):
    """Share of runs with an empty dataset, and its range. Whole questions are drawn again, because two tries of one question are alike."""
    if not rows:
        return None
    groups = {}
    for r in rows:
        groups.setdefault(r["number"], []).append(wrong(r))
    if len({x for g in groups.values() for x in g}) == 1:        # none or all: drawing again would give a range of zero width
        n = len(groups)
        exact = (0.0, 1 - 0.025 ** (1 / n))
        return [0.0, 0.0, round(exact[1], 3)] if not wrong(rows[0]) else [1.0, round(1 - exact[1], 3), 1.0]
    groups, rng = list(groups.values()), np.random.default_rng(28)
    draws = [np.mean(sum((groups[i] for i in rng.integers(len(groups), size=len(groups))), [])) for _ in range(2000)]
    return [round(float(x), 3) for x in (np.mean(sum(groups, [])), *np.percentile(draws, [2.5, 97.5]))]


if __name__ == "__main__":
    if sys.argv[1:] == ["score", "repeat"]:
        every_time()
    else:
        asyncio.run((run_all if sys.argv[1] == "run" else score)(sys.argv[2]))
