"""The finder without the 19 MB of training data: it reads the small search files that the web page uses.
src/browser_index.py makes them. Only small whole numbers are inside: which text has which word, and how often."""
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

import methods
from bm25 import BM25
from finder import Finder

HERE = Path(__file__).parent
FILES = HERE / "search" if (HERE / "search").exists() else HERE.parent / "site" / "public" / "search"


def numbers(data):
    """Each number takes as few bytes as it needs. A byte below 128 is the last one of its number."""
    data = np.frombuffer(data, dtype=np.uint8)
    last = np.flatnonzero(data < 128)
    first = np.concatenate([[0], last[:-1] + 1])
    place = np.arange(len(data)) - np.repeat(first, last - first + 1)
    return np.add.reduceat((data & 127).astype(np.int64) << (7 * place), first)


def read_index(info, values, at):
    """The word lists of one set of texts. Returns the search and the position after it."""
    names, texts, words, times = info["words"].split(" "), [], [], []
    for w in range(len(names)):
        have = int(values[at])
        pairs = values[at + 1:at + 1 + 2 * have]
        texts.append(np.cumsum(pairs[0::2]))        # saved as steps from the text before
        times.append(pairs[1::2])
        words.append(np.full(have, w))
        at += 1 + 2 * have
    length = np.array(info["lengths"], dtype=np.float32)
    counts = csr_matrix((np.concatenate(times).astype(np.float32), (np.concatenate(texts), np.concatenate(words))), shape=(len(length), len(names)))
    search = BM25.__new__(BM25)
    search.vocab = {name: w for w, name in enumerate(names)}
    search.weigh(counts, length)
    return search, at


class PackedFinder(Finder):
    def __init__(self, folder=FILES):
        info = json.loads((folder / "words.json").read_text(encoding="utf-8"))
        values = numbers((folder / "counts.bin").read_bytes())
        self.words, at = read_index(info["datasets"], values, 0)
        self.old, at = read_index(info["questions"], values, at)
        self.old_answers = []
        for _ in info["questions"]["lengths"]:
            many = int(values[at])
            self.old_answers.append(values[at + 1:at + 1 + many].tolist())
            at += 1 + many
        self.rows = [{"cmrId": i, "shortName": name, "longName": title} for i, name, title in info["names"]]
        self.neighbours, self.power, self.share, self.log = info["neighbours"], info["power"], info["share"], None
