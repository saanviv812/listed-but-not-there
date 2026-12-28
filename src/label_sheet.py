"""Draws 50 test questions with a fixed seed. For each: one dataset that the paper cited, and the first suggestion of the live search.
The labellers do not see which is which. Run: python src/label_sheet.py          then: python src/label_sheet.py score
"""
import json
import sys

import numpy as np

import corpus
from packed import PackedFinder

FOLDER = corpus.DATA / "labels"


def draw():
    rows = corpus.datasets()
    questions, answers, _ = corpus.questions("test", rows)
    rng, finder, sheet, key = np.random.default_rng(50), PackedFinder(), [], []
    for q in rng.choice(np.array([i for i, a in enumerate(answers) if a]), 50, replace=False):
        cited, ours = int(rng.choice(sorted(answers[q]))), finder.search(questions[q], 1)[0]
        for source, d in rng.permutation([("cited", cited), ("ours", ours)]).tolist():
            n = len(sheet) + 1
            about = (rows[int(d)].get("abstract") or "")[:700]
            sheet.append({"item": n, "question": questions[q], "name": rows[int(d)]["shortName"], "title": rows[int(d)]["longName"], "about": about})
            key.append({"item": n, "question": int(q), "source": source, "is_cited": int(d) in answers[q]})
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    (FOLDER / "key.json").write_text(json.dumps(key), encoding="utf-8")
    print(len(sheet), "items,", sum(k["is_cited"] for k in key if k["source"] == "ours"), "first suggestions are the cited dataset")


def read(name):
    return {x["item"]: x["label"] for x in json.loads((FOLDER / name).read_text(encoding="utf-8"))}


def score():
    """Two labellers, and a third one for the items on which they differ. If all three differ, the item is "unclear"."""
    a, b, key = read("labels_a.json"), read("labels_b.json"), json.loads((FOLDER / "key.json").read_text(encoding="utf-8"))
    differ = [i for i in a if a[i] != b[i]]
    if not (FOLDER / "labels_c.json").exists():
        sheet = json.loads((FOLDER / "sheet.json").read_text(encoding="utf-8"))
        (FOLDER / "sheet_c.json").write_text(json.dumps([s for s in sheet if s["item"] in differ], indent=1), encoding="utf-8")
        print(len(a) - len(differ), "of", len(a), "agreed. sheet_c.json has the rest for a third labeller")
        return
    c = read("labels_c.json")
    final = {i: a[i] if a[i] == b[i] else c[i] if c[i] in (a[i], b[i]) else "unclear" for i in a}
    chance = sum((list(a.values()).count(x) / len(a)) * (list(b.values()).count(x) / len(b)) for x in set(a.values()) | set(b.values()))
    agreed = 1 - len(differ) / len(a)
    count = lambda items: {x: sum(final[k["item"]] == x for k in items) for x in ("direct", "partly", "no", "unclear")}
    ours = [k for k in key if k["source"] == "ours"]
    out = {"labelled_by": "AI models", "items": len(a), "agreed": round(agreed, 3), "kappa": round((agreed - chance) / (1 - chance), 3),
           "dataset_cited_by_the_paper": count([k for k in key if k["source"] == "cited"]), "our_first_suggestion": count(ours),
           "our_first_suggestion_when_it_was_not_cited": count([k for k in ours if not k["is_cited"]])}
    (corpus.DATA.parent / "results" / "label_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    score() if "score" in sys.argv else draw()
