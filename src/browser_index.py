"""Packs the search into two small files, so the page can run it in the visitor's browser without a server.

It keeps which words are in each dataset description and each old question, and how often, not the texts themselves.
Run: python src/browser_index.py
"""
import json
from pathlib import Path

import numpy as np

import corpus
from bm25 import words
from finder import Finder

OUT = Path(__file__).parents[1] / "site" / "public" / "search"


def number(out, n):
    """A whole number in as few bytes as possible: 7 bits in each, and the top bit says that more follow."""
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)


def pack(texts, out):
    """For each word: how many texts have it, then the gap to the next text and the count in it."""
    found, lengths = {}, []
    for i, text in enumerate(texts):
        doc = words(text)
        lengths.append(len(doc))
        for w in doc:
            places = found.setdefault(w, {})
            places[i] = places.get(i, 0) + 1
    for places in found.values():
        number(out, len(places))
        last = 0
        for i, times in places.items():
            number(out, i - last)
            number(out, times)
            last = i
    return {"words": " ".join(found), "lengths": lengths}


def main():
    rows = corpus.datasets()
    old, answers, _ = corpus.questions("train", rows)
    chosen, data = Finder(old, answers, rows, log=None), bytearray()
    info = {"neighbours": chosen.neighbours, "power": chosen.power, "share": chosen.share,
            "datasets": pack([corpus.text_for_words(d) for d in rows], data), "questions": pack(old, data)}
    for a in answers:
        number(data, len(a))
        for d in sorted(a):
            number(data, d)
    info["names"] = [[d["cmrId"], d["shortName"], d["longName"]] for d in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "words.json").write_text(json.dumps(info, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "counts.bin").write_bytes(data)

    # Practice questions with the Python answers, to check that the browser gives the same ones
    test = np.random.default_rng(11).permutation(len(old))[:200]
    check = [{"question": old[i], "top": chosen.search(old[i], 10)} for i in test]
    (corpus.DATA / "browser_check.json").write_text(json.dumps(check))
    (OUT.parents[1] / "search-check.json").write_text(json.dumps(check[:40], indent=0))      # a small sample for the automatic check
    for f in OUT.iterdir():
        print(f.name, round(f.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
