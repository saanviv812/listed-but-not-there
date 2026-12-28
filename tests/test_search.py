"""Tests for the logic that every search score depends on."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import measure
from bm25 import BM25


def test_bm25_matches_formula_worked_by_hand():
    texts = ["rain rain india", "snow", "wind speed ocean data"]
    s = BM25(texts).scores(["rain"])[0]
    idf = np.log(1 + (3 - 1 + 0.5) / (1 + 0.5))
    mean = 8 / 3
    expected = idf * 2 * 2.5 / (2 + 1.5 * (1 - 0.75 + 0.75 * 3 / mean))
    assert s[0] == pytest.approx(expected, rel=1e-5)
    assert s[1] == s[2] == 0


def test_unknown_words_score_zero():
    assert BM25(["rain", "snow"]).scores(["zebra"]).sum() == 0


def test_recall_is_a_share_of_the_correct_datasets():
    ranked = np.array([[5, 1, 2], [0, 1, 2]])
    assert measure.recall_each(ranked, [{1, 9}, {7}], 3).tolist() == [0.5, 0.0]
    assert measure.recall_each(ranked, [{2}, {0}], 1).tolist() == [0.0, 1.0]


def test_hit_counts_versions_as_one_product_but_recall_does_not():
    products = ["mod13q1", "mod13q1", "other"]
    ranked = np.array([[0, 2]])
    assert measure.hit_each(ranked, [{1}], products, 2).tolist() == [1.0]
    assert measure.recall_each(ranked, [{1}], 2).tolist() == [0.0]
    assert measure.hit_each(np.array([[0, 1, 2]]), [{2}], products, 2).tolist() == [1.0]    # two products, not two rows


@pytest.mark.parametrize("name,expected", [("MOD13Q1", "mod13q1"), ("MOD13Q1.061", "mod13q1"),
                                           ("SPL1A_002", "spl1a"),
                                           ("CYGNSS_L2_V3.1", "cygnss_l2"), ("AST_05", "ast_05"),
                                           ("CAL_LID_L1-Standard-V4-51", "cal_lid_l1-standard")])
def test_product_name_drops_only_the_version(name, expected):
    assert measure.product({"shortName": name}) == expected


def test_reciprocal_rank():
    assert measure.reciprocal_rank_each(np.array([[4, 3, 2]]), [{2, 3}]).tolist() == [0.5]


def test_range_keeps_both_questions_of_a_paper_together():
    values = np.array([1, 1, 0, 0] * 50, dtype=float)
    papers = np.repeat(np.arange(100), 2)
    low, high = measure.range95(values, papers)
    assert low < 0.5 < high
    assert high - low > 0.17        # treating 200 questions as separate would give about 0.14


def test_fast_ranking_equals_a_full_sort_even_with_ties():
    scores = np.random.default_rng(3).integers(0, 6, (40, 300)).astype("f4")
    full = np.argsort(-scores, axis=1, kind="stable")
    for k in (1, 10, 100):
        assert (measure.top(scores, k) == full[:, :k]).all()
