"""Does the guardrail hold? Runs the finder on practice questions, then counts the files of every
suggestion again through NASA's other service, one dataset at a time. Run: python src/check_guardrail.py 40

The place and month are paired with each question by this script, so they are not the question's own.
"""
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np

import corpus
from census import PLACES, cases, dates
from finder import Finder
from nasa import COLLECTIONS, Request, ask, check_together, count_files
from popular import split_training

OUT = Path(__file__).parents[1] / "results" / "guardrail.json"


async def main(n):
    rows = corpus.datasets()
    qs, answers, papers = corpus.questions("train", rows)
    fit = split_training(papers)
    finder = Finder([q for q, f in zip(qs, fit) if f], [a for a, f in zip(answers, fit) if f], rows, log=None)
    picked, months = np.random.default_rng(5).permutation(np.flatnonzero(~fit))[:n], cases()   # the questions of measure_speed.py
    limit, runs, differ = asyncio.Semaphore(4), [], []

    async with httpx.AsyncClient() as client:
        async def recount(i, want):
            async with limit:
                return await count_files(client, i, want)

        async def one(k, q):
            place, year, month = months[k % len(months)]
            start, end = (x[:10] for x in dates(year, month).split(","))
            want = Request(box=PLACES[place], start=start, end=end)
            ids = [rows[i]["cmrId"] for i in finder.search(qs[q], 10)]
            async with asks:
                r = await finder.find(qs[q], want, client)
                together = await check_together(client, ids, want)
            alone = await asyncio.gather(*(recount(i, want) for i in ids))
            again = await asyncio.gather(*(recount(s["dataset_id"], want) for s in r["suggestions"]))
            for a, b in zip(together, alone):
                if "could not check" not in (a.status, b.status) and bool(a.files) != bool(b.files):
                    differ.append({"dataset": a.dataset_id, "place": place, "from": start, "to": end,
                                   "one_request": a.status, "one_request_files": a.files, "one_by_one_files": b.files})
            first = [c.status for c in together[:5]]
            runs.append({"first_five": first, "not_listed": [c.dataset_id for c in together[:5] if c.status == "not listed for this"], "suggested": len(r["suggestions"]), "rounds": r["rounds"], "answer": r["answer"],
                         "recount": [c.status for c in again]})
        asks = asyncio.Semaphore(2)
        await asyncio.gather(*(one(k, q) for k, q in enumerate(picked)))
        left_out = [i for r in runs for i in r["not_listed"]]
        reply, reason = await ask(client, COLLECTIONS, [("concept_id[]", i) for i in sorted(set(left_out))] + [("page_size", 200)], lambda r: "cmr-hits" in r.headers, 1.0)
        if reply is None:
            raise RuntimeError(reason)
        known = {e["id"] for e in reply.json()["feed"]["entry"]}

    def count(key, status):
        return sum(r[key].count(status) for r in runs)
    out = {"measured": datetime.now(timezone.utc).isoformat(timespec="minutes"), "questions": n,
           "without_guardrail": {"suggestions": 5 * n, **{s.replace(" ", "_"): count("first_five", s)
                                 for s in ("files", "no files", "kept elsewhere", "not listed for this", "could not check")},
                                 "of_these_no_longer_in_the_catalogue": sum(i not in known for i in left_out)},
           "with_guardrail": {"suggestions": sum(r["suggested"] for r in runs),
                              "recounted_with_files": count("recount", "files"), "recounted_no_files": count("recount", "no files"),
                              "recount_failed": count("recount", "could not check"),
                              "needed_more_rounds": sum(r["rounds"] > 1 for r in runs),
                              "nothing_found": sum(r["answer"] == "nothing found" for r in runs),
                              "could_not_check": sum(r["answer"] == "could not check" for r in runs)},
           "pairs_compared": 10 * n, "answers_that_differ": differ}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 40))
