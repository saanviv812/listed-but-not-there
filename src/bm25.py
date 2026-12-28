"""BM25 keyword search (Okapi form, k1=1.5, b=0.75, as in the NASA-EO-Bench paper).

A word counts more when it is rare in the catalogue, and less when the description is long.
All word weights are worked out once and kept in a sparse matrix, so a search is one multiplication.
"""
import re

import numpy as np
from scipy.sparse import csr_matrix

K1, B = 1.5, 0.75
WORD = re.compile(r"[a-z0-9]+")


def words(text):
    return WORD.findall(text.lower())


class BM25:
    def __init__(self, texts):
        docs = [words(t) for t in texts]
        self.vocab = {}
        rows, cols = [], []
        for i, doc in enumerate(docs):
            for w in doc:
                rows.append(i)
                cols.append(self.vocab.setdefault(w, len(self.vocab)))
        shape = (len(docs), len(self.vocab))
        counts = csr_matrix((np.ones(len(rows), dtype=np.float32), (rows, cols)), shape=shape)
        counts.sum_duplicates()
        self.weigh(counts, np.array([len(d) for d in docs], dtype=np.float32))

    def weigh(self, counts, length):
        """counts: one row per text, one column per word."""
        size = counts.shape[0]
        in_docs = np.bincount(counts.indices, minlength=counts.shape[1])
        rarity = np.log(1 + (size - in_docs + 0.5) / (in_docs + 0.5))
        doc_of = np.repeat(np.arange(size), np.diff(counts.indptr))
        tf = counts.data
        counts.data = rarity[counts.indices] * tf * (K1 + 1) / (
            tf + K1 * (1 - B + B * length[doc_of] / length.mean()))
        self.weights = counts.T.tocsr().astype(np.float32)      # one row per word

    def scores(self, queries):
        """One row per query, one column per dataset. Repeated query words count again."""
        rows, cols = [], []
        for i, q in enumerate(queries):
            for w in words(q):
                if w in self.vocab:
                    rows.append(i)
                    cols.append(self.vocab[w])
        q = csr_matrix((np.ones(len(rows), dtype=np.float32), (rows, cols)),
                       shape=(len(queries), len(self.vocab)))
        return (q @ self.weights).toarray()
