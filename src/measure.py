"""Scores for a ranked list. The two measures are never mixed.

recall_at: share of a question's cited datasets in the top k, averaged over questions (as in the paper).
hit_at:    share of questions with at least one cited product in the top k, where old and new
           versions of one product count as the same product.
"""
import re

import numpy as np


def product(dataset):
    """Name of a product without its version, so CYGNSS_L2_V3.0 and CYGNSS_L2_V3.1 are one product.

    A plain two-digit ending is kept: AST_05 and AST_07 are different products, not versions."""
    name = dataset["shortName"].strip().lower()
    return re.sub(r"[._-](v\d+([.-]\d+)*|\d+\.\d+|\d{3})$", "", name)


def top(scores, k):
    """Best k columns for each row, best first. Ties go to the lower index, so runs repeat.

    Sorting only the best few is much faster than sorting all 8,058 datasets."""
    out = []
    for block in np.array_split(scores, len(scores) // 500 + 1):
        limit = -np.partition(-block, k - 1, axis=1)[:, k - 1]            # the k-th best score of each row
        for row, low in zip(block, limit):
            able = np.flatnonzero(row >= low)
            out.append(able[np.argsort(-row[able], kind="stable")][:k])
    return np.array(out)


def recall_each(ranked, answers, k):
    return np.array([len(set(r[:k].tolist()) & a) / len(a) for r, a in zip(ranked, answers)])


def hit_each(ranked, answers, products, k):
    """Versions are joined first, so k means k different products for every method."""
    out = []
    for r, a in zip(ranked, answers):
        first = list(dict.fromkeys(products[i] for i in r))[:k]
        out.append(bool(set(first) & {products[i] for i in a}))
    return np.array(out, dtype=float)


def reciprocal_rank_each(ranked, answers):
    out = []
    for r, a in zip(ranked, answers):
        places = [n for n, i in enumerate(r.tolist(), 1) if i in a]
        out.append(1 / places[0] if places else 0.0)
    return np.array(out)


def range95(values, papers, tries=2000, seed=7):
    """95% range from resampling papers, not questions, because each paper has two questions."""
    papers = np.asarray(papers)
    names, which = np.unique(papers, return_inverse=True)
    total = np.bincount(which, weights=values)
    count = np.bincount(which)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(names), (tries, len(names)))
    means = total[pick].sum(1) / count[pick].sum(1)
    return tuple(np.percentile(means, [2.5, 97.5]).round(4).tolist())
