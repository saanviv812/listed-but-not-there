"""Two questions asked after the final test. The search is not changed, only described.

1. The benchmark counts an empty dataset as a right answer. What is the score when datasets without files are left out?
2. NASA marks many old listings as DEPRECATED. How much would a simple filter on that mark do, without any file check?
Run: python src/after_check.py
"""
import asyncio
import json

import httpx
import numpy as np

import corpus
import measure
import methods
from finder import MAX_ROUNDS, RESULTS, ROUND
from packed import PackedFinder

URL = "https://cmr.earthdata.nasa.gov/search/collections.umm_json"


async def progress(ids):
    """What NASA writes in each listing: ACTIVE, COMPLETE, DEPRECATED and so on."""
    limit, out = asyncio.Semaphore(4), {}
    async with httpx.AsyncClient(timeout=60, headers={"Client-Id": "dataset-file-check"}) as client:
        async def part(some):
            async with limit:
                reply = await client.get(URL, params=[("concept_id[]", i) for i in some] + [("page_size", 100)])
                reply.raise_for_status()
                out.update({x["meta"]["concept-id"]: x["umm"].get("CollectionProgress", "not given") for x in reply.json()["items"]})
        await asyncio.gather(*(part(ids[i:i + 100]) for i in range(0, len(ids), 100)))
    return out


def main():
    rows, finder = corpus.datasets(), PackedFinder()
    questions, answers, _ = corpus.questions("test", rows)
    ranked = []
    for i in range(0, len(questions), 200):
        part = questions[i:i + 200]
        votes = methods.from_similar_questions(finder.old.scores(part), finder.old_answers, len(rows), finder.neighbours, finder.power)
        ranked += measure.top(methods.mix(votes, finder.words.scores(part), finder.share), ROUND * MAX_ROUNDS).tolist()
    files = json.loads((RESULTS / "files_today.json").read_text())["files"]
    ids = [d["cmrId"] for d in rows]
    marks = asyncio.run(progress(ids))
    old = [marks.get(i) == "DEPRECATED" for i in ids]
    recall = lambda lists: round(float(np.mean([len(set(l[:10]) & a) / len(a) for l, a in zip(lists, answers) if a])), 4)
    first_ten = [d for l in ranked for d in l[:10]]
    state = lambda places: {"places": len(places), "files": sum(bool(files[ids[d]]) for d in places),
                            "no_files": sum(files[ids[d]] == 0 for d in places), "not_returned": sum(files[ids[d]] is None for d in places)}
    without_old = [[d for d in l if not old[d]] for l in ranked]
    out = {"questions": len(questions), "recall_at_10_before_the_check": recall(ranked),
           "recall_at_10_only_with_files": recall([[d for d in l if files[ids[d]]] for l in ranked]),
           "first_ten": state(first_ten),
           "first_ten_no_files_and_deprecated": sum(old[d] and files[ids[d]] == 0 for d in first_ten),
           "first_ten_after_the_deprecated_filter": state([d for l in without_old for d in l[:10]]),
           "deprecated_datasets": sum(old), "deprecated_datasets_that_have_files": sum(o and bool(files[i]) for o, i in zip(old, ids))}
    (RESULTS / "after_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
