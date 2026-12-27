"""Does each of the 8,058 benchmark datasets have any file in NASA's catalogue today?

Three outcomes: files, no files, or the ID is no longer returned. The last is not read as "no files".
Run: python src/files_today.py
"""
import asyncio
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx

import corpus

URL = "https://cmr.earthdata.nasa.gov/search/collections.json"
OUT = Path(__file__).parents[1] / "results"
BATCH = 100


async def ask(client, limit, ids):
    params = [("concept_id[]", i) for i in ids] + [("page_size", BATCH), ("include_granule_counts", "true")]
    async with limit:
        for attempt in range(4):
            try:
                reply = await client.get(URL, params=params)
                reply.raise_for_status()
                return {e["id"]: int(e["granule_count"]) for e in reply.json()["feed"]["entry"]}
            except (httpx.HTTPError, KeyError):
                if attempt == 3:
                    raise
                await asyncio.sleep(2 ** attempt)


async def count(ids):
    limit = asyncio.Semaphore(4)
    async with httpx.AsyncClient(timeout=60, headers={"Client-Id": "dataset-file-check"}) as client:
        parts = await asyncio.gather(*(ask(client, limit, ids[i:i + BATCH]) for i in range(0, len(ids), BATCH)))
    return {k: v for part in parts for k, v in part.items()}


def main():
    rows = corpus.datasets()
    found = asyncio.run(count([d["cmrId"] for d in rows]))
    OUT.mkdir(exist_ok=True)
    (OUT / "files_today.json").write_text(json.dumps(
        {"checked": datetime.now(timezone.utc).isoformat(timespec="minutes"),
         "files": {d["cmrId"]: found.get(d["cmrId"]) for d in rows}}))

    def state(d):
        n = found.get(d["cmrId"])
        return "ID not returned" if n is None else "files" if n else "no files"
    states = [state(d) for d in rows]
    print("datasets:", Counter(states))
    _, answers, _ = corpus.questions("train", rows)
    print("training answers:", Counter(states[i] for a in answers for i in a), "of", sum(map(len, answers)))
    print("questions with an answer that has no files:", sum(any(states[i] == "no files" for i in a) for a in answers), "of", len(answers))
    live_names = {d["shortName"] for d, s in zip(rows, states) if s == "files"}
    empty = [d for d, s in zip(rows, states) if s == "no files"]
    print("no files, but another version with the same name has files:", sum(d["shortName"] in live_names for d in empty), "of", len(empty))


if __name__ == "__main__":
    main()
