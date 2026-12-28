"""The server for AI assistants must give the same ranking as the page and the measured search."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from packed import PackedFinder, numbers


def test_numbers_of_one_and_two_bytes():
    assert numbers(bytes([5, 0b10101100, 0b10, 127])).tolist() == [5, 300, 127]


def test_same_ranking_as_the_measured_search():
    finder = PackedFinder()
    for case in json.loads((ROOT / "site" / "search-check.json").read_text(encoding="utf-8")):
        assert finder.search(case["question"], 10) == case["top"]
