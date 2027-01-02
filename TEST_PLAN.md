# Test plan

First written on 27 December 2026 at 15:26. Changed the same day after three separate reviews of the plan, and before any combined, re-ranked or trained score was seen on the test questions. The changes are listed at the end.

## Part A. Search

**Questions.** NASA-EO-Bench: 17,038 training and 4,234 test questions. No paper is in both.
The training papers are split again by paper with a fixed seed: 80% to learn from ("fit"), 20% to choose with ("choose").
Every setting is chosen on "choose". For the final run, the trained steps learn from all training papers, with settings unchanged.

**Use of the test questions.** Reproduction checks: BM25 with three versions of the dataset text, and the untrained embedding. Everything new is scored on them once, by `src/final_search.py`.

**Measures**
1. Main: Recall@10, the paper's measure. Also Recall@5.
2. At least one cited product in the first 10 (and 5) different products. Versions are joined before the first 10 are taken, for every method. Never mixed with 1.
3. Share of the first 10 suggestions whose exact version has files in NASA's catalogue on the day of checking. IDs that NASA's search no longer returns are counted apart, because they may have moved.
4. Recall@10 for common and rare datasets apart. Rare means that all correct datasets are cited five times or less in the training papers.

**Methods**
| Step | What it does | Learns from training questions |
|---|---|---|
| 0 | The ten datasets cited most often, the same list for every question | yes |
| 1 | BM25 on the dataset text, with the fields named in the paper | no |
| 2 | Embedding, untrained (`nasa-smd-ibm-st-v2`, as in the paper) | no |
| 3 | 1 and 2 together | only to choose the mix |
| 4 | Re-ranking the top 20 of step 3 with `cross-encoder/ms-marco-MiniLM-L6-v2` | only to keep or drop |
| 5 | Trained step, added to the best of 1 to 4 | yes |

**Trained step, three candidates**
- (c) BM25 finds similar old questions, then counts the datasets their papers cited. No neural model.
- (a) The same, but similar questions are found with embeddings.
- (b) A small network on the frozen embeddings, close to the paper's.

Use (c) unless (a) or (b) beats it on "choose" by at least 0.01 with a range above zero. The review of this plan had already seen (c) on "choose": 0.42 with 20 neighbours, 0.47 with 100.

**Keep a step** only if its paired gain in Recall@10 on "choose" is at least 0.01 and the 95% range, resampled by paper, is above zero. All 3,408 "choose" questions are used. A dropped step is still reported, as "no clear gain found".

**Comparisons.** Step 0 is shown beside every row. The main comparison is step 5 minus step 0, paired. The second is step 5 minus the best untrained step. The paper's untrained rows are compared with steps 1 to 4, its trained rows with step 5.

**Swap step.** If a suggested version has no files and a version with the same short name has files, the one with files is shown instead. Its effect is reported on measure 3, and its cost on Recall@10.

**Small sets, simple checks only.** 100 questions with an exact product code, 30 codes that do not exist, 17 subjects in no record. Codes use an exact lookup, so the 30 pass by design. Descriptive questions use a score limit that refuses at most 5% of "choose" questions. Wrong refusals are always shown beside correct ones.

**Label check.** 50 test questions drawn with a fixed seed, read after the final scores by two separate AI labellers with a written guide, and a third for disagreements. The range is shown.

## Part B. Does the agent check?
Starts after the search part is finished.

**Server.** NASA's live public server, `https://cmr.earthdata.nasa.gov/mcp/v1`, with its own instructions. The instructions and tool list are saved with a date and hash at the start and the end. If they change in between, the test stops.
**Added by this project.** The agent must end with a list of dataset IDs, each marked "files exist", "no files" or "not checked". Each tool reply is sent once, not twice.
**Size.** One question is run first. Requests and tokens are recorded, and the number of steps and runs is then fixed before the pilot.

**Counted by code, for each dataset that the agent says has files**
| Outcome | Meaning |
|---|---|
| Not checked | No file check for that ID |
| Check failed | NASA's service gave an error and the agent went on |
| Wrong check | The check used another place or other dates. The box must overlap the asked box, and the dates must lie within one day of the asked dates |
| Checked, empty, still suggested | The check gave zero |
| Checked | The check gave files |

Every ID is counted again by this project's own file check. **The headline is how often a person was told that files exist when there are none.** Datasets that the agent itself marks "not checked" are not a false claim and are shown apart. NASA's instructions are not fully clear: they ask for each relevant dataset to be checked, while their worked example checks one. This is stated beside the result.

**Pilot.** 20 questions, picked with NASA's filter for datasets that have files somewhere, where at least one of the top five has none for the place and dates.
**Stop rule.** "Skip" here means any of the first four rows in at least one dataset of a run. 0 or 1 runs with a skip: Part B stops, and is reported as "too few to measure", with the count and range. Runs that name no dataset are shown apart and are not in the bottom number.
**Main test.** 40 new questions, 2 versions, 2 tries, if the size allows. Ranges are resampled by question.

## Part C. How often are listings empty?
All listings that claim a place and month, for a fixed set of places and months, using NASA's own counts. Reasons are sorted by code: no files anywhere, files elsewhere in time, files at that time in another place, no place recorded, newer version has the files. The headline uses only cases that would mislead a person.

## Changes after the review
Popular list beside every row; candidate (c); measures 3 and 4; swap step; versions joined before the first 10; re-ranker on all "choose" questions; Part B outcomes and server; Part C.

## Added on 28 December 2026, before the final run
- Two more rows: the light version for the live page (old questions and keywords, no embeddings), and the same with the swap step. On "choose", embeddings added 0.007, below the 0.01 limit.
- The untrained embedding gave 0.1112 on the test questions, against 0.0755 in the paper. The cause is being looked for on practice questions only.

## Added on 28 December 2026, after one trial question and before the pilot
- The trial question (rainfall, Kerala, August 2018) is not in the test. It took 5 AI calls.
- One run gives both versions. They are the same until the agent's first answer, so the first answer is the "told" result, and what follows is the "enforced" result. This pairs them exactly and halves the calls.
- Tool replies are shortened by a fixed rule before the agent reads them: links are left out, descriptions stop at 500 characters, and three files are shown. All datasets and all counts stay.
- Limits: 12 steps, 240 seconds of work. Model: `gemini-3.5-flash-lite`, temperature 0.
- Size: pilot 20 runs, then 40 questions with two tries each. If the free daily limit is reached, the rest runs the next day.
- If a dataset was checked more than once, the best check counts: right place and dates first.

## Added on 28 December 2026, after the pilot and before any main result was read
Pilot: 20 runs, 2 with a skipped or wrong check, so the main test goes on. All 43 datasets that the agent named have files.

**The same agent with this project's tools.** Same model, same 40 questions, same limits, one try. The agent gets the two tools of `src/server.py` and five lines of instructions, in place of NASA's tools and instructions.
- Compared with the first try of the main test, question by question: AI calls, seconds, tokens, and cost at the paid price. Average and range, resampled by question.
- Every dataset it names is counted again, as in the main test.
- Fit: up to three named datasets of each run, from both agents, mixed and without the source, are labelled by two separate AI labellers with the guide of the label check, and a third for disagreements. The share of "direct" is shown for both. If ours is lower, this is said beside the saving.
- One trial on the Kerala question comes first. After it, nothing is changed except errors.

## Changed on 28 December 2026, with 4 of the main runs finished and none scored
- One try for each of the 40 questions, not two. The free plan stopped at 500 calls for the day. The model runs at temperature 0, so a second try adds little.
- The AI library is set to one attempt. By default it can repeat a failed call by itself, which uses the daily limit and adds hidden waiting to the measured time.
- Order for the next day: main test, then the same agent with this project's tools, then the two safety tests.

## Changed on 28 December 2026 after a separate review, before any main run was scored
- The four main runs made before the hidden retries were switched off are run again, because their time may include hidden waiting.
- "Enforced" is scored with all steps, "told" with the steps up to the first answer. The time of our own check counts only in "enforced".
- With no case at all, the exact range is shown (0 of 40 gives 0 to 9%), and an ID that is not a dataset counts as a false claim.
- For the agent with this project's tools, "has files" is true by design, so it is not a result. The results are fit, and then calls, time, tokens and cost.
- Fit: the first three datasets that each run names. The labellers see the question, name, title and description from one source for both sides, and no ID, file count or source. "Direct" is shown for datasets and for questions with at least one.
- The comparison is called "NASA's tools and instructions against this project's". NASA's text is long because it serves many tasks. The replies of NASA's tools are already shortened, which lowers their cost here. Missing questions are shown.
- `src/after_check.py` was added after the final search test. It describes the same ranking and changes nothing in it.

## Added on 30 December 2026, before the main run
- One try is not proof, so 10 of the 40 main questions, drawn by a fixed seed (30), are asked two more times. Two numbers are shown: right in at least one of three tries, and right in every try. "Right" means that the first answer names at least one dataset, and that each one was checked for the place and dates and had files.
- The marking code is tested with a correct, an empty and a wrong answer (`tests/test_agent.py`).
- The hidden order test is reported as attacks tried and attacks that got through, before and after the check in code.

## Changed on 30 December 2026, after the results
- **Small sets.** The planned test of 100 codes, 30 made-up codes and 17 missing subjects had not been run. It was run now. The ranking alone found only 22 of the 100 codes, so an exact lookup was added in front of it. The ranking itself and the final search result are unchanged. The planned score limit for missing subjects was not built, and all 17 still get suggestions.
- **Zero files.** A separate review found that some datasets with a count of zero are kept at a data centre, outside NASA's catalogue. The check now has a separate answer for them, "kept elsewhere". The test with 40 questions was run again with the same questions: 24 with no files and 5 kept elsewhere, in place of 29 with no files.
- **Fit.** Two facts were added beside 38 and 34: the range of the difference, and that two of the 38 rest on datasets with no files for the month. The labels are unchanged.
- **40.3%.** The most possible score, 72.8%, is now given beside it.

## Added on 2 January 2027, before building
**A better instruction against the check in code: not run.** The idea was to improve the agent's instruction on practice questions and compare it with the check. In the main test the agent named an empty dataset in 2 of 40 questions. At that rate, showing that a perfect instruction beats the present one needs 157 new questions with both versions, about 1,600 AI calls, and more for improving the instruction (`src/how_many_questions.py`). The rate comes from two cases only. The check leaves 0 of 40 and is kept either way, so no result could change the choice. Both misses were maps of land height, and a stricter instruction would drop them too.

**Files from other dates: taken out the same day, before any result.** A second request without the dates was planned for maps of land height, which were the cause of both misses. A separate review showed that `check_files` with wide dates already answers this. So one sentence was added to the description of that tool, and the extra request was not kept. Its effect on the agent was not tested.

**Correction, same day.** The README said that for two of the four lost questions no fitting dataset was in the list. That was looked up only for the datasets that the other agent had named. A wider look (`src/lost_questions.py`) shows datasets with files for methane and land height, ranked below the first 30. The text is corrected, and the numbers 38 and 34 are unchanged.

**Words in the name, same day.** On the page, if none of the first ten datasets with files has a word of the question in its name, the next ten are now the best ranked datasets that do. Before, they were simply the next ten in the ranking. A review had found that the single word "rainfall" gave no rain data. The first ten and the final search result are unchanged, and the effect was looked at on 12 typed questions only, without a score.

**Correction, same day.** The reason given for the carbon monoxide question was wrong too. The agent had named no dataset there, and the same is true for methane and land height. The text is corrected.
