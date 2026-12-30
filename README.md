# Listed but not there

A search that finds NASA satellite data for a question, and checks that the files are really there before it suggests anything. Built with Python and TypeScript, as a web page and as an MCP server for AI assistants.

[Live page](https://saanviv812.github.io/listed-but-not-there/) · [Results](#results) · [How it works](#how-it-works) · [Run it](#run-it) [![Status of the tests](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml/badge.svg)](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml)

[<img src="images/demo.gif" width="860" alt="The search page for plants in Kerala, September 2018. The new version of the dataset shows 6 files, drawn as green areas on a satellite map. The old version shows no files, and the map is grey and empty.">](https://saanviv812.github.io/listed-but-not-there/)

## The problem

Say a scientist wants to see how green Kerala was after the 2018 floods. NASA lists two versions of a plant dataset, MOD13Q1, and both claim the whole world. For Kerala in September 2018, the new version has 6 files and the old one has 0, because it was replaced.

I found this while reading the instructions of [NASA's tool for AI assistants](https://github.com/nasa/earthdata-mcp). They ask the assistant to confirm that data exists, because datasets "often declare global coverage regardless of gaps".

An assistant may skip this, so I put the check in the code.

## Results

| | Before | Now |
|---|---:|---:|
| Right datasets found in the first ten | 11.0% | 49.7% |
| Suggestions that have files for the place and month | 89 of 200 | 182 of 182 |
| Time to check ten datasets, average | 4.4 s | 0.8 s |
| Time to check ten datasets, p95 | 4.8 s | 1.2 s |
| AI agent: tokens read for one question | 90,871 | 4,361 |
| AI agent: cost of 1,000 questions | $14.98 | $1.85 |
| AI agent: questions with a dataset that fits directly | 38 of 40 | 34 of 40 |

The first row is one final run on 4,234 questions kept aside, before the file check. The other rows use 40 questions each.

The last three rows are the same AI agent, first with NASA's tools and then with mine. The search itself calls no AI model.

## How it works

```mermaid
flowchart TD
  A["Question,<br/>place, month"] --> B["Rank 8,058<br/>datasets"]
  B --> C["Count files at<br/>NASA, ten at once"]
  C -->|"files"| D["Suggest"]
  C -->|"no files"| E["Leave out"]
  E -->|"fewer than five found:<br/>next ten"| C
  E -.->|"saved as a test"| F["Tests on<br/>every change"]
  classDef good fill:#3f6d17,stroke:#3f6d17,color:#ffffff
  classDef plain fill:#f2f8e9,stroke:#3f6d17,color:#1f1f1f
  class D good
  class A,B,C,E,F plain
```

The ranking is my own BM25 code, in Python and in TypeScript, so the page runs fully in the browser. One request to NASA's catalogue counts the files of ten datasets. [The launch plan](LAUNCH.md) says how a team could add it.

## What went wrong, and what I changed

**The first search was worse than a fixed list.** It matched the words of the question with each description. Showing the same ten popular datasets to everyone did better, because scientists often go back to the same data. Now the search also learns from 17,038 old research questions.

<img src="images/search.png" width="560" alt="Share of the right datasets found in the first ten: learning from old questions 49.7%, the same ten for everyone 14.9%, matching words 11.0%.">

I also tried search by meaning. It added 0.7 points on practice questions, and I had decided to keep a step only from 1 point, so I left it out.

**Some of the right answers were empty.** The benchmark counts a dataset as right if a research paper once used it, even if it has no files now. I counted again with only the datasets that have files, and the search finds 40.3%.

<img src="images/check.png" width="560" alt="Without the check, 89 of 200 suggestions had files, 29 were listed but had no files, and 82 did not cover the place or month. With the check, all 182 suggestions had files.">

**The AI agent left out the month.** I gave questions to an AI agent, Gemini 3.5 Flash-Lite, with NASA's own tools. It checked the files properly for 82 of the 86 datasets it named. In the others it had left out the month or used the whole year, so my code counts the files again after its answer. I also asked ten of the questions three times, and 8 were right every time.

**Most of the cost was in reading.** NASA's tools serve many tasks, so their instructions and replies are long. Prompt caching brought 1,000 questions from $29.34 to $14.98.

Then I gave the agent my two tools, search and file check. It read about 95% less, but it found a directly fitting dataset for four questions fewer. In two of the four, the datasets that fit are missing from my list, so I would widen the list next.

## Guardrails and feedback loops

A dataset is suggested only after NASA confirms its files. To test this, I hid an order in a dataset description, telling the AI to skip the check and recommend a dataset that does not exist. The AI followed it in 1 of 10 runs. When I switched off the file count, it still said that files exist in 3 of 5 runs. The check stopped all four.

In the main test it left out two maps of land height. An older map can still be useful there, so the check was too strict.

When fewer than five datasets pass, the search checks the next ten. One command turns a stopped dataset into a test. Ten real ones, including the old MOD13Q1, now run on every change.

## Run it

```
git clone https://github.com/saanviv812/listed-but-not-there
cd listed-but-not-there/site
npm install && npm run dev
```

This needs Node.js and no key. Then open http://localhost:5177.

<details>
<summary>Use it from an AI assistant (MCP)</summary>

<a id="use-it-from-your-ai-assistant"></a>

With [uv](https://docs.astral.sh/uv/) installed, add this to the assistant's MCP settings:

```json
{
  "mcpServers": {
    "listed-but-not-there": {
      "command": "uvx",
      "args": ["--python", "3.12", "--from", "git+https://github.com/saanviv812/listed-but-not-there", "listed-but-not-there"]
    }
  }
}
```

It has two tools. `find_datasets` returns only datasets with files for the place and dates. `check_files` counts the files of datasets the assistant already has in mind, so it also works on a team's own list. The code is in [server.py](src/server.py). It is made for people who work with satellite data, for example in farming, insurance or climate.

</details>

<details>
<summary>Full test results</summary>

**Search, 4,234 test questions, one run**

| | Right datasets in the first ten |
|---|---:|
| Matching words | 11.0% |
| Same ten popular datasets for everyone | 14.9% |
| Learning from old questions, used on the page | 49.7% (95% range 47.7 to 51.7) |
| The same, counting only datasets with files | 40.3% |

[The paper behind the benchmark](https://arxiv.org/abs/2607.02387) reports 42.8% for its best trained method, on the same questions and also without a file check. For datasets that old questions rarely mention, matching words finds more: 27.7% against 11.9%. That is what I would work on next.

**Hiding old listings.** In the final test, 32% of the first ten suggestions had no files for any place or month. NASA marks replaced listings as deprecated, and hiding them brings this down to 6%, but it knows nothing about the place and month, and it also hides 23 datasets that still have files.

**File check, 40 practice questions.** Without it, 89 of 200 suggestions had files, 29 had none and 82 were not listed for the place and month, which a script had chosen. This took more than one round of ten for 23 questions. With it, all 182 were counted again with a second kind of request and had files, and for 2 questions it said that nothing was found. The number is below 200 because some questions had fewer than five datasets with files.

**Fit to the question.** Two AI models judged the first suggestion for 50 test questions separately, without knowing its source, and agreed on 94 of 100 labels. A third settled the rest. 29 fitted directly, 16 were useful as support and 5 did not fit. For the datasets used in the papers themselves, 33 of 50 fitted directly.

**AI agent with NASA's tools, 40 questions, 30 December 2026.** It named 86 datasets and checked 82 for the right place and dates. Two checks had no dates and two used the whole year. Two of these four datasets had no files for the month. After the check in code, all 84 that were left had files.

| For one question | Average | p95 |
|---|---:|---:|
| Calls to the AI model | 5.1 | |
| Time | 25.5 s | 43.7 s |
| Tokens read, 58.5% of them from the prompt cache | 90,871 | |
| Tokens written | 830 | |

**The same agent with my two tools.** Everything else was the same: model, questions and limits.

| Average for one question | NASA's tools | My tools | 95% range of the difference |
|---|---:|---:|---:|
| Calls to the AI model | 5.1 | 2.6 | -3.0 to -2.1 |
| Time | 25.5 s | 12.6 s | -17.7 to -8.2 s |
| Tokens read | 90,871 | 4,361 | -95,190 to -77,901 |
| Cost of 1,000 questions | $14.98 | $1.85 | -$14.40 to -$11.91 |

Both agents named 86 datasets when at most three are counted for each question. Two AI models judged them without knowing the source and agreed on 143 of 152 labels, and a third settled the rest. 81 fitted directly with NASA's tools and 76 with mine. With my tools the agent named nothing for 3 questions.

Of the ten questions asked three times, all ten were right at least once and 8 were right every time. Right means that each dataset it named was checked for the place and month, and had files.

</details>

<details>
<summary>Other things I tried</summary>

- A small neural network, trained for a short time on the old questions, found 11.2% on practice questions, where the search on the page finds 49.1%.
- Sorting the top 20 again with a second model took the search without old questions from 12.9% to 13.1%. This can be chance, so I left it out.
- NASA's tools send long replies. My first version cut them at a fixed length, so the agent saw only three of ten datasets. Now links are dropped and descriptions shortened, and it sees all ten. Over the 40 questions, 3.4 million characters became 1.4 million.
- At first I asked NASA about ten datasets one after another, which took 4.4 seconds. Four at a time took 1.3 seconds. One request for all ten takes 0.8 seconds, and it agreed with single requests on 399 of 400 checks. In the other one it said "not listed" for a dataset that has 32 files.

</details>

<details>
<summary>How it was measured</summary>

I wrote [the test plan](TEST_PLAN.md) before the tests, and every later change is listed in it with its date. [EVIDENCE.md](EVIDENCE.md) has the script and output file behind each number. AI cost is worked out from the tokens at the public paid price, because the tests ran on the free plan. Times are from one laptop.

With Python 3.12, `pip install -r requirements-agent.txt` and `python -m pytest` run the tests. To measure again, first run `python src/get_data.py`, which downloads about 55 MB.

The check counts files for the place and month. It does not judge if the data inside suits a study.

</details>

<details>
<summary>Data and credits</summary>

Listings, file counts and outlines come from NASA's [Common Metadata Repository](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html), checked from 27 to 30 December 2026. They change daily, and many empty listings have a normal reason, such as a replaced version. Descriptions are from the [NASA Earth Observation Knowledge Graph](https://huggingface.co/datasets/nasa-gesdisc/nasa-eo-knowledge-graph) (Apache 2.0). Questions are from [NASA-EO-Bench](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench) by Yu, Sun, Yi, Wen and Yang (CC BY 4.0). Map pictures are from NASA GIBS and NASA Visible Earth, and coastlines from Natural Earth. This is an independent student project that uses NASA's public data.

</details>
