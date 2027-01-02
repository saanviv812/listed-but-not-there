"""Runs the small sets on the search of the page. Nothing in the search is changed for them.

Codes: is the dataset with this exact code in the first ten? With the ranking alone, and with the lookup by code before it.
No answer: does the search say that it knows none of the words? If not, a person sees suggestions.
Run: python src/small_sets.py
"""
import json

import corpus
from packed import PackedFinder

RESULTS = corpus.DATA.parent / "results"


def main():
    rows, finder = corpus.datasets(), PackedFinder()
    sets = json.loads((RESULTS / "small_sets.json").read_text(encoding="utf-8"))
    code_of = [d["shortName"] for d in rows]
    first_ten = [[code_of[i] for i in finder.search(q["question"], 10)] for q in sets["codes"]]
    codes = [q["code"] for q in sets["codes"]]
    lookup = [[code_of[i] for i in finder.by_code(q["question"])] for q in sets["codes"]]
    out = {"codes": len(codes), "in_first_ten": sum(c in f for c, f in zip(codes, first_ten)),
           "first": sum(c == f[0] for c, f in zip(codes, first_ten)),
           "with_lookup_first": sum(bool(l) and all(c == x for x in l) for c, l in zip(codes, lookup)), "no_answer": {}}
    for q in sets["no_answer"]:
        kind = out["no_answer"].setdefault(q["kind"], {"questions": 0, "said_no_known_words": 0, "wrong_code_found": 0})
        kind["questions"] += 1
        kind["wrong_code_found"] += bool(finder.by_code(q["question"]))
        kind["said_no_known_words"] += not finder.words.scores([q["question"]]).any()
    (RESULTS / "small_sets_score.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
