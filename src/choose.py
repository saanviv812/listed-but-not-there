"""Choose every setting on held-back training papers. Never opens the test questions.
Run one part at a time: python src/choose.py mix | old_words | similar | add | net | rerank
"""
import json
import sys
import time
from functools import cached_property
from pathlib import Path

import numpy as np

import corpus
import measure
import methods
from bm25 import BM25
from corpus import vectors
from popular import most_cited, split_training

OUT = Path(__file__).parents[1] / "results"
RERANKER = "cross-encoder/ms-marco-MiniLM-L6-v2"
NEIGHBOURS, POWERS = (20, 50, 100, 200, 400), (1, 2, 4, 8)


def saved(name, make):
    """Keyword scores on "choose" are the same in every part, so they are worked out once and kept."""
    path = corpus.DATA / "cache" / f"{name}.npy"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        np.save(path, make())
    return np.load(path)


class Setup:
    def __init__(self):
        self.rows = corpus.datasets()
        self.qs, self.answers, self.papers = corpus.questions("train", self.rows)
        self.fit = split_training(self.papers)
        self.c = np.flatnonzero(~self.fit)
        self.c_answers = [self.answers[i] for i in self.c]
        self.f_answers = [self.answers[i] for i in np.flatnonzero(self.fit)]

    @cached_property
    def words(self):
        return saved("words", lambda: BM25([corpus.text_for_words(d) for d in self.rows]).scores([self.qs[i] for i in self.c]))

    @cached_property
    def old_questions(self):
        return saved("old_questions", lambda: BM25([self.qs[i] for i in np.flatnonzero(self.fit)]).scores(
            [self.qs[i] for i in self.c]))

    @cached_property
    def data(self):
        return vectors("datasets")

    @cached_property
    def ask(self):
        return vectors("train")

    @cached_property
    def meaning(self):
        return self.ask[self.c] @ self.data.T

    def recall(self, scores):
        return measure.recall_each(measure.top(scores, 10), self.c_answers, 10)

    def gain(self, new, old):
        d = new - old
        return {"gain": round(float(d.mean()), 4), "range": measure.range95(d, [self.papers[i] for i in self.c])}


def save(part, found):
    path = OUT / "choices.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    old[part] = found
    path.write_text(json.dumps(old, indent=1))
    print(json.dumps(found, indent=1))


def mix(s):
    words, meaning = s.recall(s.words), s.recall(s.meaning)
    tries = {share / 10: float(s.recall(methods.mix(s.words, s.meaning, share / 10)).mean()) for share in range(1, 10)}
    share = max(tries, key=tries.get)
    both = s.recall(methods.mix(s.words, s.meaning, share))
    save("mix", {"words": round(float(words.mean()), 4), "meaning": round(float(meaning.mean()), 4),
                 "share_words": share, "tries": {k: round(v, 4) for k, v in tries.items()},
                 "both": round(float(both.mean()), 4), "against_words": s.gain(both, words)})


def try_neighbours(s, near):
    found = {}
    for n in NEIGHBOURS:
        for power in POWERS:
            found[f"{n} neighbours, power {power}"] = round(float(s.recall(
                methods.from_similar_questions(near, s.f_answers, len(s.rows), n, power)).mean()), 4)
    return found


def old_words(s):
    save("old_words", try_neighbours(s, s.old_questions))


def similar(s):
    save("similar", try_neighbours(s, s.ask[s.c] @ s.ask[s.fit].T))


def best(found):
    n, power = max(found, key=found.get).replace(" neighbours, power", "").split()
    return int(n), int(power)


def add(s):
    """Does dataset search still help when it is added to the old-questions method (c)?"""
    choices = json.loads((OUT / "choices.json").read_text())
    n, power = best(choices["old_words"])
    votes = methods.from_similar_questions(s.old_questions, s.f_answers, len(s.rows), n, power)
    both = methods.mix(s.words, s.meaning, choices["mix"]["share_words"])
    alone = s.recall(votes)
    tries = {share: s.recall(methods.mix(votes, both, share)) for share in (0.3, 0.5, 0.6, 0.7, 0.8, 0.9)}
    share = max(tries, key=lambda k: tries[k].mean())
    seen = np.bincount([d for a in s.f_answers for d in a], minlength=len(s.rows))
    rare = np.array([max(seen[list(a)]) <= 5 for a in s.c_answers])
    popular = measure.recall_each(np.tile(most_cited(s.f_answers), (len(s.c), 1)), s.c_answers, 10)

    def split(r):
        return {"common": round(float(r[~rare].mean()), 4), "rare": round(float(r[rare].mean()), 4)}
    save("add", {"neighbours": n, "power": power, "old_questions_alone": round(float(alone.mean()), 4),
                 "tries": {k: round(float(v.mean()), 4) for k, v in tries.items()}, "share_old_questions": share,
                 "gain_from_adding": s.gain(tries[share], alone), "gain_over_popular": s.gain(tries[share], popular),
                 "rare_questions": int(rare.sum()), "alone_split": split(alone), "added_split": split(tries[share]),
                 "dataset_search_split": split(s.recall(both)), "popular_split": split(popular)})


def light(s):
    """Can the live search run without the embedding model? Old questions plus keywords only."""
    choices = json.loads((OUT / "choices.json").read_text())
    n, power = best(choices["old_words"])
    votes = methods.from_similar_questions(s.old_questions, s.f_answers, len(s.rows), n, power)
    tries = {share: s.recall(methods.mix(votes, s.words, share)) for share in (0.6, 0.7, 0.8, 0.9)}
    share = max(tries, key=lambda k: tries[k].mean())
    full = s.recall(methods.mix(votes, methods.mix(s.words, s.meaning, choices["mix"]["share_words"]),
                                choices["add"]["share_old_questions"]))
    save("light", {"tries": {k: round(float(v.mean()), 4) for k, v in tries.items()}, "share_old_questions": share,
                   "with_embeddings": round(float(full.mean()), 4), "gain_from_embeddings": s.gain(full, tries[share])})


def net(s):
    import pair_net                 # loads PyTorch, which only this part needs
    start, log = time.time(), {}

    def report(epoch, model):
        log[epoch] = round(float(s.recall(pair_net.pair_scores(model, s.ask[s.c], s.data)).mean()), 4)
        print(epoch, log[epoch], f"{time.time() - start:.0f}s", flush=True)
    pair_net.train_pair_net(s.ask[s.fit], s.f_answers, s.data, int(sys.argv[2]) if len(sys.argv) > 2 else 100, report=report)
    save("net", {"recall_by_epoch": log, "best_epoch": max(log, key=log.get)})


def rerank(s):
    """Reads the top 20 again with a slower model. Saved in parts of 200 questions, so it can be continued."""
    from sentence_transformers import CrossEncoder
    share = json.loads((OUT / "choices.json").read_text())["mix"]["share_words"]
    first = measure.top(methods.mix(s.words, s.meaning, share), 20)
    model = CrossEncoder(RERANKER, device="cpu", max_length=256)
    folder = corpus.DATA / "rerank_choose"
    folder.mkdir(exist_ok=True)
    for start in range(0, len(s.c), 200):
        path = folder / f"{start:06d}.npy"
        if not path.exists():
            block = range(start, min(start + 200, len(s.c)))
            pairs = [(s.qs[s.c[i]], corpus.text_for_meaning(s.rows[d])) for i in block for d in first[i]]
            np.save(path, model.predict(pairs, batch_size=32, show_progress_bar=False).reshape(-1, 20))
            print(start, flush=True)
    score = np.concatenate([np.load(p) for p in sorted(folder.glob("*.npy"))])
    new = np.take_along_axis(first, np.argsort(-score, axis=1, kind="stable"), axis=1)
    before, after = (measure.recall_each(r, s.c_answers, 10) for r in (first, new))
    save("rerank", {"questions": len(s.c), "before": round(float(before.mean()), 4), "after": round(float(after.mean()), 4),
                    **s.gain(after, before),
                    "first_correct_before": round(float(measure.reciprocal_rank_each(first, s.c_answers).mean()), 4),
                    "first_correct_after": round(float(measure.reciprocal_rank_each(new, s.c_answers).mean()), 4)})


if __name__ == "__main__":
    {"mix": mix, "old_words": old_words, "add": add, "light": light, "similar": similar, "net": net, "rerank": rerank}[sys.argv[1]](Setup())
