"""Turn texts into vectors with a free model on the laptop. Saved in parts, so it can be stopped and continued.
Run: python src/embed.py datasets|test|train
"""
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

import corpus

MODEL = "nasa-impact/nasa-smd-ibm-st-v2"
REVISION = "e4a3e22048f0173ef150470cfbf67e9e8aaf4f8c"
OUT = corpus.DATA / "vectors"
PART = 2000


def load():
    torch.set_num_threads(6)          # leaves room for other programs on the laptop
    return SentenceTransformer(MODEL, revision=REVISION, device="cpu")


def main(name):
    rows = corpus.datasets()
    texts = [corpus.text_for_meaning(d) for d in rows] if name == "datasets" else corpus.questions(name, rows)[0]
    OUT.mkdir(parents=True, exist_ok=True)
    model = load()
    for start in range(0, len(texts), PART):
        path = OUT / f"{name}_{start:06d}.npy"
        if path.exists():
            continue
        t = time.time()
        v = model.encode(texts[start:start + PART], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        np.save(path, v.astype(np.float32))
        print(name, start + len(v), "of", len(texts), f"{time.time() - t:.0f}s", flush=True)


def vectors(name):
    return np.concatenate([np.load(p) for p in sorted(OUT.glob(f"{name}_*.npy"))])


if __name__ == "__main__":
    main(sys.argv[1])
