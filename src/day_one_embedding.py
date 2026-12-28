"""Day one check, second half: does the untrained embedding give the paper's Recall@10 of 0.0755?"""
import corpus
import measure
from corpus import vectors

rows = corpus.datasets()
qs, answers, _ = corpus.questions("test", rows)
r = measure.top(vectors("test") @ vectors("datasets").T, 100)
print({f"R@{k}": round(float(measure.recall_each(r, answers, k).mean()), 4) for k in (10, 20, 100)},
      "MRR", round(float(measure.reciprocal_rank_each(r, answers).mean()), 4))
print("paper: R@10 0.0755, R@20 0.1147, R@100 0.2629, MRR 0.0538")
