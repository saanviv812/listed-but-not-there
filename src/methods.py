"""The search steps that are compared. Each takes scores or vectors and gives one score per question and dataset."""
import numpy as np
from scipy.sparse import csr_matrix


def spread(scores):
    """Bring each question's scores to 0..1, so keyword and meaning scores can be mixed."""
    low, high = scores.min(1, keepdims=True), scores.max(1, keepdims=True)
    return (scores - low) / np.maximum(high - low, 1e-9)


def mix(a, b, share_a):
    return share_a * spread(a) + (1 - share_a) * spread(b)


def from_similar_questions(near, known_answers, size, neighbours=50, power=4):
    """Trained steps (a) and (c). Take the most similar training questions and add up the datasets their papers cited.
    "near" has one row per new question and one column per training question."""
    best = np.argpartition(-near, neighbours, axis=1)[:, :neighbours]
    likeness = np.maximum(np.take_along_axis(near, best, axis=1), 0)
    weight = (likeness / np.maximum(likeness.max(1, keepdims=True), 1e-9)) ** power
    rows = np.repeat(np.arange(len(near)), neighbours)
    votes = csr_matrix((weight.ravel(), (rows, best.ravel())), shape=near.shape)
    pairs = [(i, d) for i, a in enumerate(known_answers) for d in a]
    cited = csr_matrix((np.ones(len(pairs), dtype=np.float32), tuple(zip(*pairs))), shape=(len(known_answers), size))
    return (votes @ cited).toarray().astype(np.float32)
