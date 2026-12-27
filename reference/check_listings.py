"""Reproduce the starting numbers for Project 7. Run: python check_listings.py
nasa_sample.csv: six live searches of NASA's catalogue on 24 December 2026, up to 100 results each.
files_for_request is NASA's own count of files matching the requested place and dates."""
import csv
from collections import Counter
from pathlib import Path

rows = list(csv.DictReader(open(Path(__file__).with_name("nasa_sample.csv"), encoding="utf-8")))
for query, label in (("all_listed", "every matching listing"),
                     ("files_exist_somewhere", "only listings that have files somewhere")):
    part = [r for r in rows if r["query"] == query]
    empty = [r for r in part if int(r["files_for_request"]) == 0]
    top = [r for r in part if int(r["rank"]) <= 10]
    top_empty = sum(int(r["files_for_request"]) == 0 for r in top)
    print(f"{label}: {len(empty)} of {len(part)} had no files; in the top ten results, {top_empty} of {len(top)}")
    print("   by topic:", dict(Counter(r["topic"] for r in empty)))
