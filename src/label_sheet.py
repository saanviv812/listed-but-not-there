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


if __name__ == "__main__":
    draw()
