"""The untrained embedding scores higher here than in the paper. Which unstated detail could explain it?

Uses 400 practice questions and a small catalogue of 1,000 datasets (their correct ones plus random others),
so only the comparison between rows has meaning, not the scores themselves.
"""
import json
from pathlib import Path

import numpy as np
import torch

import corpus
import measure
from embed import load
from popular import split_training


@torch.no_grad()
def encode(model, texts, size=16):
    """Three ways to turn the model's output into one vector: average, average with padding, first token."""
    out = {"average": [], "average with padding": [], "first token": []}
    for i in range(0, len(texts), size):
        batch = model.tokenizer(texts[i:i + size], padding=True, truncation=True, max_length=512, return_tensors="pt")
        h, mask = model[0].auto_model(**batch).last_hidden_state, batch["attention_mask"].unsqueeze(-1)
        out["average"].append((h * mask).sum(1) / mask.sum(1))
        out["average with padding"].append(h.mean(1))
        out["first token"].append(h[:, 0])
    return {k: torch.nn.functional.normalize(torch.cat(v), dim=1).numpy() for k, v in out.items()}


def main():
    rows = corpus.datasets()
    qs, answers, papers = corpus.questions("train", rows)
    rng = np.random.default_rng(11)
    pick = rng.permutation(np.flatnonzero(~split_training(papers)))[:400]
    need = sorted(set().union(*(answers[i] for i in pick)))
    others = rng.permutation(np.setdiff1d(np.arange(len(rows)), need))[:max(1000 - len(need), 0)]
    small = np.sort(np.concatenate([need, others])).astype(int)
    place = {d: n for n, d in enumerate(small)}
    right = [{place[d] for d in answers[i]} for i in pick]
    model = load()
    ask = encode(model, [qs[i] for i in pick])
    texts = {"names and abstract": corpus.text_for_meaning,
             "names only": lambda d: f'{d["shortName"]} {d["longName"]}',
             "abstract only": lambda d: d["abstract"][:512]}
    found = {"questions": len(pick), "datasets": len(small)}
    for name, build in texts.items():
        data = encode(model, [build(rows[d]) for d in small])
        for way in ask:
            r = measure.top(ask[way] @ data[way].T, 10)
            found[f"{name}, {way}"] = round(float(measure.recall_each(r, right, 10).mean()), 4)
        print(name, found, flush=True)
    out = Path(__file__).parents[1] / "results" / "embedding_difference.json"
    out.write_text(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()
