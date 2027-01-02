"""Why did the agent with this project's tools lose four questions? For each one: are there datasets on the subject in the
list of 8,058, where does the search rank them, and do they have files for the place and month? Run: python src/lost_questions.py
The words were chosen after the result, to explain it. They are not used by the search."""
import asyncio
import json
from pathlib import Path

import httpx

from nasa import Request, check_together
from packed import PackedFinder

ROOT = Path(__file__).parents[1]
WORDS = {12: ["methane", "ch4"], 14: None, 26: ["carbon monoxide"], 33: ["elevation", "nasadem", "srtm"]}


async def main():
    questions = json.loads((ROOT / "results" / "agent_questions.json").read_text(encoding="utf-8"))["main"]
    ours = {r["number"]: r for r in map(json.loads, (ROOT / "data" / "agent_ours.jsonl").read_text(encoding="utf-8").splitlines())}
    finder, out = PackedFinder(), []
    async with httpx.AsyncClient() as client:
        for n, words in WORDS.items():
            case = questions[n]
            words = words or [case["subject"]]
            asked = [t["args"].get("question") for s in ours[n]["trace"] for t in s["tools"] if t["name"] == "find_datasets"] or [case["subject"]]
            order = finder.search(asked[0], len(finder.rows))
            want = Request(box=case["box"], start=case["start"], end=case["end"])
            named = [(place, finder.rows[i]) for place, i in enumerate(order, 1) if any(w in finder.rows[i]["longName"].lower() for w in words)]
            have = []
            for k in range(0, len(named), 100):
                part = named[k:k + 100]
                for (place, d), c in zip(part, await check_together(client, [d["cmrId"] for _, d in part], want)):
                    if c.status == "files":
                        have.append({"rank": place, "name": d["shortName"], "title": d["longName"][:90], "files": c.files})
            out.append({"number": n, "subject": case["subject"], "place": case["place"], "start": case["start"], "agent_asked": asked, "words": words, "with_these_words": len(named), "with_files": len(have), "best": have[:5]})
    (ROOT / "results" / "lost_questions.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


asyncio.run(main())
