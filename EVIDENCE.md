# Evidence

| Number | Where it comes from | Status |
|---|---|---|
| BM25 Recall@10 0.1097 on 4,234 test questions (paper 0.1083) | `src/day_one_bm25.py` | Reproduction check |
| 22,219 of 77,191 listings that claim a place and month, and have files somewhere, had none for it (29%) | `src/census.py`, `results/census.json`, 24 cases | Before the data review |
| 17,298 of those 22,219 had no files that month anywhere in the world | same | Before the data review |
| 865 of 8,058 benchmark datasets have no files today, 1,433 IDs are not returned | `src/files_today.py`, `results/files_today.json` | Before the data review |
| 11,224 of 38,078 training answers point to a listing with no files today | `src/files_today.py` | Before the data review |
| MOD13Q1 for Kerala, June 2020: version 006 has 0 files, version 061 has 6 | `python src/nasa.py`, 27 December 2026 | Checked live |
| 207 of 515, 114 of 497 and 6 of 52 empty in six first searches | `reference/check_listings.py` | Reproduced |
