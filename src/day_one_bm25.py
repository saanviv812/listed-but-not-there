"""Day one check, first half: does BM25 give the paper's Recall@10 of 0.1083?"""
import time
import numpy as np
import corpus, measure
from bm25 import BM25

rows = corpus.datasets()
qs, answers, papers = corpus.questions("test", rows)
print("questions", len(qs), "pairs", sum(map(len, answers)), "no answer in corpus", sum(not a for a in answers), "papers", len(set(papers)))
t = time.time()
fields = {"all fields in the paper": [corpus.text_for_words(d) for d in rows],
          "names and abstract": [" ".join([d.get("shortName") or "", d.get("longName") or "", d.get("abstract") or ""]) for d in rows],
          "names and 512 characters": [corpus.text_for_meaning(d) for d in rows]}
for name, texts in fields.items():
    s = BM25(texts).scores(qs)
    r = measure.top(s, 100)
    print(name, {f"R@{k}": round(float(measure.recall_each(r, answers, k).mean()), 4) for k in (10, 20, 100)},
          "MRR", round(float(measure.reciprocal_rank_each(r, answers).mean()), 4), f"{time.time()-t:.0f}s")
print("paper: R@10 0.1083, R@20 0.1529, R@100 0.3026, MRR 0.0805")
