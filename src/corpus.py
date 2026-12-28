"""Reads the saved datasets and benchmark questions."""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).parents[1] / "data"
VECTORS = DATA / "vectors"


def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def datasets():
    return read(DATA / "datasets.jsonl")


def questions(split, rows):
    """Questions, their correct dataset positions, and the paper each came from."""
    place = {d["globalId"]: i for i, d in enumerate(rows)}
    bench = read(DATA / "bench" / f"{split}.jsonl")
    answers = [{place[a["globalId"]] for a in q["answer"] if a["globalId"] in place} for q in bench]
    return [q["question"] for q in bench], answers, [q["publication_id"] for q in bench]


def text_for_words(d):
    """BM25 fields named in the paper: names, abstract, DOI, data centre and dates."""
    return " ".join(str(d.get(k) or "") for k in
                    ("shortName", "longName", "abstract", "doi", "daac", "temporalExtentStart", "temporalExtentEnd"))


def text_for_meaning(d):
    """Embedding text in the paper: names plus the first 512 characters of the abstract."""
    return " ".join([d.get("shortName") or "", d.get("longName") or "", (d.get("abstract") or "")[:512]])


def vectors(name):
    """Saved embeddings of "datasets", "test" or "train", in the original order."""
    return np.concatenate([np.load(p) for p in sorted(VECTORS.glob(f"{name}_*.npy"))])
