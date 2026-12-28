import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from swap import live_version, swap

ROWS = [{"shortName": "A", "cmrId": "a6"}, {"shortName": "A", "cmrId": "a61"}, {"shortName": "B", "cmrId": "b"},
        {"shortName": "C", "cmrId": "c1"}, {"shortName": "C", "cmrId": "c2"}]


def test_only_an_empty_version_is_swapped():
    show = live_version(ROWS, {"a6": 0, "a61": 9, "b": 0, "c1": None, "c2": 5})
    assert show == [1, 1, 2, 3, 4]          # B has no other version. C1 was not returned, which is not "empty"


def test_a_version_is_shown_once_and_the_order_stays():
    assert swap([[2, 0, 4, 1]], [1, 1, 2, 3, 4]) == [[2, 1, 4]]
