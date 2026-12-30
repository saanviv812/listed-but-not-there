# Launch plan: a file check inside a data assistant

A plan for a team whose AI assistant suggests satellite datasets. The measured numbers are in [EVIDENCE.md](EVIDENCE.md). The stages and limits are proposals and have not been tried with users.

## The problem
A person asks for data about a place and a month. The assistant finds a dataset whose description fits, and suggests it. The listing says that it covers the whole world, but for that place and month there is nothing to download. The person finds out only after opening it.

In my test with 40 questions, 29 of the first 200 suggestions were listed but had no files, and 82 did not cover the place or month.

## The decision
**A dataset is suggested only after the catalogue confirms files for the place and dates.** This runs in code after every search, so the assistant cannot skip it.

Two other choices were looked at:

| Choice | Why it was not enough |
|---|---|
| Tell the AI to check | It checked 82 of 86 datasets properly. For the other four it left out the month or used the whole year |
| Hide listings marked as replaced | Suggestions with no files anywhere fall from 32% to 6%, but it knows nothing about the place and month |

## What the person sees
| Case | Answer |
|---|---|
| Files are there | The dataset, the number of files, and a link to check it at NASA |
| Listed, but no files | Shown apart, with the words "No files" |
| The catalogue does not answer | "I cannot say if the files exist". It is never shown as "no files" |
| Nothing passes after 30 datasets | "None covers this place and month", with a hint to try another month or place |

## Who would use it
Teams that build search or assistants over satellite data, for example in farming, insurance and climate. The MCP server also has a tool that takes a list of dataset IDs, so a team can check its own list first.

## Stages
| Stage | What happens | Move on when |
|---|---|---|
| 1. Beside the old search | The check runs on real questions for two weeks. Users see nothing new | A person agrees with at least 95 of 100 datasets that the check left out |
| 2. One team | The team sees file counts, with a button "this is wrong" | Two weeks with no "no files" for a dataset that has them |
| 3. Everyone | The check is on for all suggestions | The limits below hold |

## When it is switched off or changed
- The catalogue does not answer for more than 1 in 20 questions in a day: suggestions are shown with "not checked".
- More than 2 of 100 left-out datasets were useful: the rule for that kind of dataset is changed. Maps of land height are the known case. They hardly change, so an older one can still be used, and the check left out two of them in my test.

## What is measured every week
- Suggestions opened that had no files
- Questions with no suggestion
- Time of the check, average and p95. It was 0.8 and 1.2 seconds in my test, from one laptop
- Datasets left out, with the reason. Each wrong one becomes a test with one command (`src/blocked_to_test.py`)

## Not covered
Files that exist but are damaged, cloudy or not suitable for the study, and mistakes in the catalogue's own count.
