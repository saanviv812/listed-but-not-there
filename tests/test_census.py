import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import census


def row(ever, month, name="A"):
    return {"name": name, "files_ever": ever, "files_that_month": month}


@pytest.mark.parametrize("r,live,expected", [
    (row(0, None), set(), "no files in NASA's catalogue at all"),
    (row(None, None), set(), "could not check"),
    (row(9, None), set(), "could not check"),
    (row(9, 0), {"A"}, "another version has the files"),
    (row(9, 0), set(), "no files that month anywhere in the world"),
    (row(9, 4), set(), "files that month, but not matched to this place")])
def test_reason(r, live, expected):
    assert census.reason(r, live) == expected


def test_cases_are_fixed_and_months_are_whole():
    assert census.cases() == census.cases() and len(census.cases()) == 24
    assert census.dates(2020, 2) == "2020-02-01T00:00:00Z,2020-02-29T23:59:59Z"
