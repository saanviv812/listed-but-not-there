"""The final search test. Scores every method on the 4,234 test questions, once, with settings already chosen.
It stops if a result is already saved. Run: python src/final_search.py
"""
import json
import sys
from pathlib import Path

import numpy as np

import corpus
import measure
import methods
from bm25 import BM25
from choose import best
from corpus import vectors
from popular import most_cited
from swap import live_version, swap

OUT = Path(__file__).parents[1] / "results"
DEPTH = 100


def states(rows, files):
    n = [files.get(d["cmrId"]) for d in rows]
    return np.array(["not returned" if x is None else "files" if x else "no files" for x in n])


def score(name, ranked, ctx):
    """All measures for one method. ranked: a list of dataset positions for each question, best first."""
    firsts = {k: measure.recall_each([np.array(r) for r in ranked], ctx["answers"], k) for k in (5, 10)}
    state = np.array([ctx["states"][r[:10]] for r in ranked])
    out = {"recall_at_10": round(float(firsts[10].mean()), 4), "range": measure.range95(firsts[10], ctx["papers"]),
           "recall_at_5": round(float(firsts[5].mean()), 4),
           "common": round(float(firsts[10][~ctx["rare"]].mean()), 4), "rare": round(float(firsts[10][ctx["rare"]].mean()), 4)}
    for k in (5, 10):
        out[f"one_correct_product_in_{k}"] = round(float(measure.hit_each(ranked, ctx["answers"], ctx["products"], k).mean()), 4)
    for s in ("files", "no files", "not returned"):
        out[f"top_10_{s.replace(' ', '_')}"] = round(float((state == s).mean()), 4)
    print(name, out, flush=True)
    return out, firsts[10]


def main():
    path = OUT / "final_search.json"
    if path.exists():
        sys.exit("The final test has already been run. Its result is in results/final_search.json.")
    chosen = json.loads((OUT / "choices.json").read_text())
    today = json.loads((OUT / "files_today.json").read_text())
    rows = corpus.datasets()
    qs, answers, papers = corpus.questions("test", rows)
    old_qs, old_answers, _ = corpus.questions("train", rows)
    seen = np.bincount([d for a in old_answers for d in a], minlength=len(rows))
    ctx = {"answers": answers, "papers": papers, "products": [measure.product(d) for d in rows],
           "states": states(rows, today["files"]), "rare": np.array([max(seen[list(a)]) <= 5 for a in answers])}

    words = BM25([corpus.text_for_words(d) for d in rows]).scores(qs)
    meaning = vectors("test") @ vectors("datasets").T
    both = methods.mix(words, meaning, chosen["mix"]["share_words"])
    n, power = best(chosen["old_words"])
    votes = methods.from_similar_questions(BM25(old_qs).scores(qs), old_answers, len(rows), n, power)
    added = methods.mix(votes, both, chosen["add"]["share_old_questions"])
    light = methods.mix(votes, words, chosen["light"]["share_old_questions"])         # what the live page runs

    ranked = {"ten popular datasets": np.tile(most_cited(old_answers, DEPTH), (len(qs), 1)),
              "keywords": measure.top(words, DEPTH), "meaning": measure.top(meaning, DEPTH),
              "keywords and meaning": measure.top(both, DEPTH), "similar old questions": measure.top(votes, DEPTH),
              "old questions and dataset search": measure.top(added, DEPTH),
              "live page, no embeddings": measure.top(light, DEPTH)}
    ranked["old questions and dataset search, live versions"] = swap(
        ranked["old questions and dataset search"], live_version(rows, today["files"]))
    ranked["live page, live versions"] = swap(ranked["live page, no embeddings"], live_version(rows, today["files"]))
    results, each = {}, {}
    for name, r in ranked.items():
        results[name], each[name] = score(name, r, ctx)

    def gain(new, old):
        d = each[new] - each[old]
        return {"new": new, "old": old, "gain": round(float(d.mean()), 4), "range": measure.range95(d, papers)}
    last = "old questions and dataset search"
    path.write_text(json.dumps({"questions": len(qs), "papers": len(set(papers)), "rare_questions": int(ctx["rare"].sum()),
                                "files_checked": today["checked"], "methods": results,
                                "main_comparison": gain(last, "ten popular datasets"),
                                "other_comparisons": [gain(last, "keywords and meaning"), gain(last, "similar old questions"),
                                                      gain("keywords and meaning", "ten popular datasets"),
                                                      gain(last + ", live versions", last),
                                                      gain("live page, no embeddings", last),
                                                      gain("live page, live versions", "ten popular datasets")]}, indent=1))


if __name__ == "__main__":
    main()
