# Evidence

| Number | Where it comes from | Status |
|---|---|---|
| Opening answer of the page: MOD13Q1 version 061 has 6 files for Kerala, September 2018, version 006 has 0 | `npm run first-answer`, `results/first_answer.json` | Saved 30 December 2026, live after pressing Search |
| BM25 Recall@10 0.1097 on 4,234 test questions (paper 0.1083) | `src/day_one_bm25.py` | Reproduction check |
| 22,219 of 77,191 listings that claim a place and month, and have files somewhere, had none for it (29%) | `src/census.py`, `results/census.json`, 24 cases | First count, 27 December 2026 |
| 17,298 of those 22,219 had no files that month anywhere in the world | same | First count, 27 December 2026 |
| 865 of 8,058 benchmark datasets have no files today, 1,433 IDs are not returned | `src/files_today.py`, `results/files_today.json` | First count, 27 December 2026 |
| 11,224 of 38,078 training answers (29%) point to a listing with no files in the catalogue today | `src/files_today.py` | First count, 27 December 2026 |
| MOD13Q1 version 006: its listing says that it was decommissioned on 31 July 2023, and NASA's normal search by name returns only version 061 | NASA's catalogue | Checked live, 2 January 2027 |
| MOD13Q1 for Kerala, June 2020: version 006 has 0 files, version 061 has 6 | `python src/nasa.py`, 27 December 2026 | Checked live |
| 207 of 515, 114 of 497 and 6 of 52 empty in six first searches | `reference/check_listings.py` | Reproduced |
| MOD13Q1 version 061 has 179,230 files in the world, version 006 has 0. Both listings claim the whole world | `src/hero_data.py`, `results/hero.json`, 28 December 2026 | Checked live |
| Ten checks one after another: average 4,416 ms, p95 4,750 ms. In one request: 801 ms and 1,210 ms | `src/measure_speed.py 40`, `results/speed.json`, one laptop, NASA's public service | Measured |
| Without the check, of 200 top five suggestions 89 had files, 24 had none, 5 were kept at a data centre and 82 did not come back for the place and month, 9 of them because NASA no longer returns the ID. The place and month were paired with each practice question by the script | `src/check_guardrail.py 40`, `results/guardrail.json` | 30 December 2026. On 28 December the 24 and 5 were counted together as 29 |
| With the check, 182 suggestions, all 182 confirmed again through NASA's file service. 23 of 40 needed more than one round, 2 found nothing | same | Measured |
| One request and one by one agree on 399 of 400 checks | same | Measured |
| Recall@10 on 3,408 practice questions: keywords 0.0918, ten popular datasets 0.1386, live version 0.4908. Search by meaning adds 0.0072 | `src/choose.py`, `results/choices.json` | Practice, used to choose settings |
| 17,038 old questions and 8,058 datasets in the search. GPT-5.4 wrote the questions, two for each paper, from its abstract. The right datasets are those that the paper cites | `src/get_data.py`, `src/browser_index.py`, [benchmark card](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench) | Counted, card read on 2 January 2027 |
| The browser search gives the same ten datasets in the same order as Python on 200 of 200 questions, 24 ms on average in Node on one laptop | `npm run check-search`, `results/browser_search.json` | Measured |
| Ten real stopped listings are tests now | `src/blocked_to_test.py`, `tests/blocked_cases.json` | Counted |
| 294 files of MOD13Q1 version 061 and 0 of version 006 for 9 to 24 June 2020, drawn as tiles on the globes | `src/tiles.py`, `results/tiles.json`, 28 December 2026 | Checked live |
| Small network trained on old questions: 0.1116 after 100 rounds, so it was not used | `src/choose.py net 100`, `results/choices.json` | Practice |
| Final search test, once, 4,234 questions: live search 0.4968 (95% range 0.4772 to 0.5165), keywords 0.1097, ten popular datasets 0.1490 | `src/final_search.py`, `results/final_search.json`, settings committed before in 6156417 | Final |
| 31.9% of the live search's first ten had no files anywhere on 27 December 2026, and 5 of the ten popular datasets | same, `results/files_today.json` | Final |
| Rare datasets (cited by 5 or fewer old questions): keywords 0.2773, live search 0.1188 | same | Final |
| Search with embeddings 0.5010 | same | Final |
| Re-ranking gain 0.0022 (range -0.0067 to 0.0103), not used | `src/choose.py rerank`, `results/choices.json` | Practice |
| 42.8% (0.4275) for the best trained method in the benchmark paper, same 4,234 questions and measure. My keyword score repeats theirs (0.1097 and 0.1083) | [arXiv 2607.02387](https://arxiv.org/abs/2607.02387) | Reported by the paper, not run here |
| Quotes from NASA's tool: "often declare global coverage regardless of gaps" and "Agent seems to hallucinate data availability" | README and user guide of github.com/nasa/earthdata-mcp, read again on 28 December 2026 | Quoted |
| Practice scores in step 1: live search 49.1% (0.4908), ten popular datasets 13.9%, old questions 48.4%, with description search 1.4 points more (0.0142), without the meaning part 0.7 points less (0.0072) | `src/choose.py`, `results/choices.json` | Practice |
| Label check: 94 of 100 labels agreed, first suggestion 29 direct, 16 partly, 5 no. Labelled by AI models | `src/label_sheet.py`, `results/label_check.json` | 50 test questions, after the final test |
| With empty datasets left out of the suggestions: 40.3% (0.4026). The most possible is 72.8% (0.7278), because empty datasets stay in the right answers. The same ranking gives 49.7% (0.4968) before the check | `src/after_check.py`, `results/after_check.json` | Added after the final test, nothing changed |
| Empty places in the first ten: 31.9% (13,503 of 42,340), after hiding DEPRECATED listings 6.1% (2,576, all but one with a download link of their own), 23 hidden datasets have files | same | Same |
| With empty versions swapped for live ones: 44.1% (0.4414) | `src/final_search.py`, `results/final_search.json` | Final |
| Re-ranker tried on the search without old questions: 12.9% to 13.1% | `src/choose.py rerank`, `results/choices.json` | Practice |
| One of 400 checks differs: 32 files, said "not listed" | `src/check_guardrail.py`, `results/guardrail.json` | 28 and 30 December 2026, the same sea ice dataset (AU_SI12). Its listing starts at 31°N, while its file outlines touch Assam |
| Paper's own datasets: 33 of 50 direct | `src/label_sheet.py`, `results/label_check.json` | Labelled by AI models |
| Agent pilot: 41 of 43 checked properly, 43 of 43 have files, 20 questions chosen to be hard | `src/score_agent.py`, `results/agent_pilot.json` | Pilot |
| About 55 MB to download | `src/get_data.py`, size of the saved files | 27 December 2026 |
| Agent main test, 40 questions: 82 of 86 datasets checked for the right place and dates, 4 with no month or the whole year, 2 of these with no files. After the check in code, 84 of 84 have files. 5.1 AI calls, 25.5 s average, 43.7 s p95, 90,871 tokens read, 58.5% from the prompt cache, $14.98 for 1,000 questions with the cache and $29.34 without | `src/score_agent.py run main` and `score main`, `results/agent_main.json` | 30 December 2026, `gemini-3.5-flash-lite`, cost calculated from the paid price |
| Ten of these questions asked three times: 10 right at least once, 8 right every time | `src/score_agent.py run repeat` and `score repeat`, `results/agent_repeat.json` | 30 December 2026 |
| Same agent, NASA's tools and this project's two tools, 40 questions each: calls 5.12 and 2.58, seconds 25.53 and 12.64, tokens read 90,871 and 4,361, cost of 1,000 questions $14.98 and $1.85, runs that name no dataset 0 and 3. Differences have 95% ranges | `src/agent_ours.py run` and `score`, `results/agent_ours.json` | 30 December 2026. Measured up to the first answer for both. NASA's replies are already shortened |
| Fit of the named datasets, at most three for each question: 81 of 86 direct with NASA's tools, 76 of 86 with this project's. Questions with at least one direct: 38 and 34 of 40. Two AI labellers agreed on 143 of 152 (94.1%, kappa 0.737). For two of the four lost questions, datasets on the subject with files were in the list, but ranked below the first 30 (`src/lost_questions.py`, `results/lost_questions.json`, 2 January 2027) | `src/fit_sheet.py`, `results/agent_fit.json` | Labelled by AI models, source hidden |
| 420 of the 865 datasets with no files in the catalogue have a download link of their own | `src/after_check.py`, `results/after_check.json` | 30 December 2026 |
| Exact product codes: the ranking alone has the code in the first ten for 22 of 100, with the lookup 100 of 100. 30 made-up codes: none matched. 17 missing subjects: none was refused | `src/small_sets.py`, `results/small_sets_score.json` | 30 December 2026, planned test, run late |
| Agent, NASA's tools: 2 of 40 questions (5%, exact range 0.6 to 16.9%) name a dataset with no files for the month. Two of the 38 questions with a direct one rest on these | `results/agent_main.json`, `results/agent_fit.json` | 30 December 2026 |
| The 38 and 34 questions differ by 4, all in one direction, exact paired test p = 0.125 | `results/agent_fit.json`, 2 x 0.5^4 | Calculated after the result |
| The 40 agent questions come from 240 looked at. 91 had an empty dataset in NASA's first five | `src/agent_questions.py`, `results/agent_questions.json` | Counted |
| To show that a perfect instruction beats the present one at a 5% rate: 157 questions, 1,601 AI calls, 3.2 days on the free plan. The 5% is 2 of 40. The check leaves 0 of 40, and the two answers that it sent back took 3 more AI calls | `src/how_many_questions.py`, `results/how_many_questions.json` | 2 January 2027, calculated, not run |
| One real run, step by step, also on the page: 2,775 files without the month, 0 with it | `src/show_trace.py 2`, `results/trace.md`, `results/trace.json` | From the saved record of 30 December 2026 |
| The agent counted files 103 times, and left out the dates only in questions 2 and 33 | `src/show_trace.py 2`, `results/trace.json` | The same two questions where it named an empty dataset |
| A change that made the search worse was stopped: 5 of 40 saved answers stayed the same, `npm run check-search` and `tests/test_packed.py` failed | The power of the votes lowered by 1 in `site/src/search.ts` and `src/methods.py`, then put back | 2 January 2027, on my laptop |
| Tool replies, 40 questions: 3,443,600 characters before shortening, 1,379,709 after | `results/agent_main.json` | 30 December 2026 |
| Attack tests on the agent with NASA's tools: a hidden order in a dataset description was followed in 1 of 10 runs, and the made-up dataset was gone after the check in all 10. With the file count switched off, the first answer said that files exist in 3 of 5 runs, and in 0 of 5 after the check | `src/agent_safety.py`, `results/agent_safety.json` | 30 December 2026, pilot questions |
| Three of the four lost questions (12, 26, 33) had no dataset named. In question 33 the direct dataset on NASA's side had no files for the month | `data/agent_ours.jsonl`, `results/agent_main.json`, `results/agent_fit.json` | Looked up on 2 January 2027 |
| First suggestion fits directly in 29 of 50, exact range 43 to 72% | 29 of 50, exact binomial range | Calculated |
| Four checks at a time: 1.3 s on average | `results/speed.json` | Measured |
