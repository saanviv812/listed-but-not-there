"""Do the datasets that the two agents named fit the question? The first three of each run, from both agents, mixed.
The labellers see the question, name, title and description, all read from NASA's catalogue. They do not see the agent, ID or file count.
Run: python src/fit_sheet.py          then: python src/fit_sheet.py score (twice, the second time after the third labeller)
"""
import json
import sys

import httpx
import numpy as np

import corpus
import label_sheet
from score_agent import claimed, saved

FOLDER = label_sheet.FOLDER = corpus.DATA / "labels_fit"
MOST = 3


def named():
    """(question number, dataset) -> the agents that named it."""
    pairs = {}
    for agent, part in (("nasa_tools", "main"), ("our_tools", "ours")):
        for r in saved(part):
            for i in claimed(r["first_answer"])[:MOST]:
                pairs.setdefault((r["number"], i), []).append(agent)
    return pairs


def draw():
    pairs, cases = named(), {r["number"]: r["case"] for r in saved("main") + saved("ours")}
    ids, about = sorted({i for _, i in pairs}), {}
    for start in range(0, len(ids), 50):
        reply = httpx.get("https://cmr.earthdata.nasa.gov/search/collections.json", params=[("page_size", 100)] + [("concept_id[]", i) for i in ids[start:start + 50]], timeout=60)
        reply.raise_for_status()
        about |= {e["id"]: e for e in reply.json()["feed"]["entry"]}
    order, sheet, key = np.random.default_rng(60).permutation(len(pairs)), [], []
    for item, at in enumerate(order, 1):
        (number, i), agents = list(pairs.items())[at]
        case, e = cases[number], about.get(i, {})
        sheet.append({"item": item, "question": f"I want to study {case['subject']} for {case['place']}, from {case['start']} to {case['end']}.",
                      "name": e.get("short_name", "not found"), "title": e.get("title", "not found"), "about": (e.get("summary") or "")[:700]})
        key.append({"item": item, "number": number, "dataset": i, "agents": agents})
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    (FOLDER / "key.json").write_text(json.dumps(key), encoding="utf-8")
    print(len(sheet), "items")


def score():
    a, b = label_sheet.read("labels_a.json"), label_sheet.read("labels_b.json")
    key = json.loads((FOLDER / "key.json").read_text(encoding="utf-8"))
    differ = [i for i in a if a[i] != b[i]]
    if not (FOLDER / "labels_c.json").exists():
        sheet = json.loads((FOLDER / "sheet.json").read_text(encoding="utf-8"))
        (FOLDER / "sheet_c.json").write_text(json.dumps([s for s in sheet if s["item"] in differ], indent=1), encoding="utf-8")
        return print(len(a) - len(differ), "of", len(a), "agreed. sheet_c.json has the rest for a third labeller")
    c = label_sheet.read("labels_c.json")
    final = {i: a[i] if a[i] == b[i] else c[i] if c[i] in (a[i], b[i]) else "unclear" for i in a}
    chance = sum((list(a.values()).count(x) / len(a)) * (list(b.values()).count(x) / len(b)) for x in set(a.values()) | set(b.values()))
    agreed = 1 - len(differ) / len(a)
    out = {"labelled_by": "AI models", "items": len(a), "agreed": round(agreed, 3), "kappa": round((agreed - chance) / (1 - chance), 3)}
    questions = sorted({k["number"] for k in key})
    for agent in ("nasa_tools", "our_tools"):
        mine = [k for k in key if agent in k["agents"]]
        out[agent] = {"datasets": len(mine), **{x: sum(final[k["item"]] == x for k in mine) for x in ("direct", "partly", "no", "unclear")},
                      "questions": len(questions), "questions_with_a_direct_one": len({k["number"] for k in mine if final[k["item"]] == "direct"})}
    direct = {agent: {k["number"] for k in key if agent in k["agents"] and final[k["item"]] == "direct"} for agent in ("nasa_tools", "our_tools")}
    listed = {d[0] for d in json.loads((corpus.DATA.parent / "site" / "public" / "search" / "words.json").read_text(encoding="utf-8"))["names"]}
    out["direct_only_with_nasa_tools"] = [
        {"number": n, "datasets": {k["dataset"]: "in our list" if k["dataset"] in listed else "not in our list"
                                   for k in key if k["number"] == n and "nasa_tools" in k["agents"] and final[k["item"]] == "direct"}}
        for n in sorted(direct["nasa_tools"] - direct["our_tools"])]
    # Added after the result: the same count when a dataset must also have files for the month. Our tools give only such datasets.
    main = json.loads((corpus.DATA.parent / "results" / "agent_main.json").read_text(encoding="utf-8"))
    real = {r["number"]: r["real"] for r in main["rows"] if r["version"] == "told" and r["attempt"] == 0}
    empty = {(r["number"], i) for r in saved("main") if r["attempt"] == 0 for i, state in zip(claimed(r["first_answer"]), real[r["number"]]) if state == "no files"}
    out["nasa_tools"]["questions_with_a_direct_one_that_has_files"] = len({k["number"] for k in key if "nasa_tools" in k["agents"]
                                                                          and final[k["item"]] == "direct" and (k["number"], k["dataset"]) not in empty})
    both = np.array([[n in direct["nasa_tools"], n in direct["our_tools"]] for n in questions], float)
    draws = np.random.default_rng(61).integers(len(both), size=(2000, len(both)))
    out["difference_in_questions_range"] = [round(float(x)) for x in np.percentile((both[:, 1] - both[:, 0])[draws].sum(1), [2.5, 97.5])]
    (corpus.DATA.parent / "results" / "agent_fit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    score() if "score" in sys.argv else draw()
