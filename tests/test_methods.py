import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import methods


def test_mix_puts_both_scores_on_one_scale():
    words = np.array([[0.0, 50.0, 100.0]])
    meaning = np.array([[0.9, 0.8, 0.7]])
    assert np.allclose(methods.mix(words, meaning, 0.5), [[0.5, 0.5, 0.5]])
    assert methods.mix(words, meaning, 1.0).argmax() == 2
    assert methods.mix(words, meaning, 0.0).argmax() == 0


def test_a_question_with_no_keyword_match_does_not_break():
    assert np.isfinite(methods.spread(np.zeros((1, 4)))).all()


def test_similar_questions_vote_for_their_datasets():
    known = np.eye(3, dtype=np.float32)
    ask = np.array([[0.9, 0.1, 0.0]], dtype=np.float32)
    s = methods.from_similar_questions(ask @ known.T, [{4}, {2}, {1}], 6, neighbours=2)
    assert s[0].argmax() == 4 and s[0, 4] > s[0, 2] > 0 and s[0, 1] == 0
