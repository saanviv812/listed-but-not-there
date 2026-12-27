"""Step 0: always suggest the ten datasets cited most often in the "fit" training papers."""
from collections import Counter

import numpy as np

import corpus
import measure


def split_training(papers, share=0.8, seed=7):
    """True for questions to learn from, False for questions to choose settings with. Split by paper."""
    names = np.unique(papers)
    fit = set(np.random.default_rng(seed).permutation(names)[: int(len(names) * share)].tolist())
    return np.array([p in fit for p in papers])


def most_cited(answers, k=10):
    return np.array([i for i, _ in sorted(Counter(i for a in answers for i in a).items(), key=lambda x: (-x[1], x[0]))[:k]])


if __name__ == "__main__":
    rows = corpus.datasets()
    _, answers, papers = corpus.questions("train", rows)
    fit = split_training(papers)
    top10 = most_cited([a for a, f in zip(answers, fit) if f])
    chosen = [a for a, f in zip(answers, fit) if not f]
    r = np.tile(top10, (len(chosen), 1))
    print("fit", fit.sum(), "choose", len(chosen))
    print("same ten for everyone, Recall@10 on choose:", measure.recall_each(r, chosen, 10).mean().round(4))
    print([rows[i]["shortName"] for i in top10])
