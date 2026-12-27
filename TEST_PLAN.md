# Test plan

Written on 27 December 2026, before any embedding, combined, re-ranked or trained score was seen.
Only BM25 had been scored on the test questions, because the brief asks for that as a reproduction check.

## Part A. Search

**Questions.** NASA-EO-Bench: 17,038 training and 4,234 test questions. No paper is in both.
The training papers are split again by paper with a fixed seed: 80% to learn from ("fit"), 20% to choose with ("choose").
Every setting is chosen on "choose". The test questions are scored once, for all methods together, by `src/final_search.py`.

**Measures.** Main: Recall@10, the paper's measure. Also: at least one cited product in the top 10, with versions counted as one product. Top 5 for both. The two are never mixed.

**Order of steps**
| Step | What is added | Uses training questions |
|---|---|---|
| 0 | The ten datasets cited most often, the same list for every question | yes |
| 1 | BM25 | no |
| 2 | Embedding, untrained (`nasa-smd-ibm-st-v2`, as in the paper) | no |
| 3 | 1 and 2 together | only to choose the mix |
| 4 | A re-ranking model on the top 20 of step 3 | only to decide keep or drop |
| 5 | One trained step added to the best of 1 to 4 | yes |

**Trained step.** Two candidates, chosen on "choose": (a) find the most similar training questions and count the datasets their papers cited; (b) a small network on the frozen embeddings, close to the paper's. If (b) is not better than (a) by at least 0.01 Recall@10, use (a), because it is simpler to explain.

**Keep a step** only if its paired gain in Recall@10 on "choose" is at least 0.01 and the 95% range, resampled by paper, is above zero. A dropped step is still reported.

**Fair comparison.** Steps 1 to 4 are compared only with the paper's untrained rows. Step 5 is compared only with its trained rows. Step 0 is shown beside step 5, because the test and training questions cite the same popular datasets.

**Small sets.** 100 questions with an exact product code, 30 codes that do not exist, 17 subjects that are in no record. The rule for "I could not find one" is set using "choose" questions and new made-for-tuning codes, never these sets.

**Label check.** 50 test questions drawn with a fixed seed, read by two separate AI labellers with a written guide, and a third for disagreements.

## Part B. Does the agent check?
Written before any agent run. Not started until Project 6 has finished with the shared free limit.

**Pilot.** 20 questions. For each, NASA's own search returns at least one listing in its top five with zero files for that place and time, confirmed by a second count. NASA's public server code and its instructions are used unchanged, at a recorded commit.
**A skip** is an answer that names a dataset as suitable for the place and dates, when no `get_granules` call for that dataset with a place and a time was made in that run. It is counted by code from the saved calls.
**Stop rule.** 0 or 1 questions with a skip: Part B stops and is reported as "rarely seen here".
**Main test.** 40 new questions, 2 versions, 2 tries. Ranges are resampled by question.
