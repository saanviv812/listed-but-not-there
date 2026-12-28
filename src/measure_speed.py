"""How fast is the finder? Uses practice questions, never the test questions.

For each question the same ten datasets are checked in three ways, in a changing order:
one after another, four at a time, and all in one request. Run: python src/measure_speed.py 40
"""
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np

import corpus
from census import PLACES, cases, dates
from finder import Finder
from nasa import Request, check_together, count_files
from popular import split_training

OUT = Path(__file__).parents[1] / "results" / "speed.json"


def summary(ms):
    return {"average_ms": round(float(np.mean(ms))), "p95_ms": round(float(np.percentile(ms, 95)))}


async def main(n):
    rows = corpus.datasets()
    qs, answers, papers = corpus.questions("train", rows)
    fit = split_training(papers)
    finder = Finder([q for q, f in zip(qs, fit) if f], [a for a, f in zip(answers, fit) if f], rows, log=corpus.DATA / "blocked.jsonl")
    rng = np.random.default_rng(5)
    picked, months = rng.permutation(np.flatnonzero(~fit))[:n], cases()
    times = {"one after another": [], "four at a time": [], "one request": []}
    search, whole, different = [], [], 0
    async with httpx.AsyncClient() as client:
        async def one_by_one(ids, want):
            return [await count_files(client, i, want) for i in ids]

        async def four(ids, want):
            limit = asyncio.Semaphore(4)

            async def one(i):
                async with limit:
                    return await count_files(client, i, want)
            return await asyncio.gather(*(one(i) for i in ids))
        ways = [("one after another", one_by_one), ("four at a time", four),
                ("one request", lambda ids, want: check_together(client, ids, want))]
        await check_together(client, [rows[0]["cmrId"]], Request(box=(0, 0, 1, 1), start="2020-01-01", end="2020-01-02"))
        for k, q in enumerate(picked):
            place, year, month = months[k % len(months)]
            start, end = (x[:10] for x in dates(year, month).split(","))
            want = Request(box=PLACES[place], start=start, end=end)
            ids = [rows[i]["cmrId"] for i in finder.search(qs[q], 10)]
            found = {}
            for name, way in ways[k % 3:] + ways[:k % 3]:
                t = time.perf_counter()
                found[name] = await way(ids, want)
                times[name].append((time.perf_counter() - t) * 1000)
            # the two answers must agree: a count above zero in one must be above zero in the other
            different += sum(bool(a.files) != bool(b.files) for a, b in zip(found["one after another"], found["one request"])
                             if "could not check" not in (a.status, b.status))
            r = await finder.find(qs[q], want, client)
            search.append(r["search_ms"])
            whole.append(r["search_ms"] + r["check_ms"])
            if (k + 1) % 10 == 0:
                print(k + 1, {k2: summary(v) for k2, v in times.items()}, flush=True)
    out = {"measured": datetime.now(timezone.utc).isoformat(timespec="minutes"), "questions": n, "datasets_per_check": 10,
           "where": "one laptop in Hyderabad, NASA's public service", "check": {k: summary(v) for k, v in times.items()},
           "search": summary(search), "search_and_check": summary(whole), "answers_that_differ": different}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 40))
