"""Feedback loop 2: add saved blocked suggestions to the test set, so the same empty listing cannot come back.
Run: python src/blocked_to_test.py 3      (adds the 3 most often blocked datasets that are not in the set yet)
"""
import json
import sys
from collections import Counter
from pathlib import Path

from finder import LOG

CASES = Path(__file__).parents[1] / "tests" / "blocked_cases.json"


def add(how_many, log=LOG, cases=CASES):
    lines = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    empty = [x for x in lines if x["reason"] == "no files"]
    kept = json.loads(cases.read_text(encoding="utf-8")) if cases.exists() else []
    have = {c["dataset_id"] for c in kept}
    new = [i for i, _ in Counter(x["dataset_id"] for x in empty).most_common() if i not in have][:how_many]
    kept += [next(x for x in empty if x["dataset_id"] == i) for i in new]
    cases.write_text(json.dumps(kept, indent=1), encoding="utf-8")
    return new


if __name__ == "__main__":
    print("added:", add(int(sys.argv[1]) if len(sys.argv) > 1 else 1))
