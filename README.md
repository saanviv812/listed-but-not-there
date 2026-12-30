# Listed but not there

A search that finds NASA satellite data for a question, and checks that the files are really there before it suggests anything. Built with Python and TypeScript, as a web page and as an MCP server for AI assistants.

[Live page](https://saanviv812.github.io/listed-but-not-there/) · [Results](#results) · [How it works](#how-it-works) · [Run it](#run-it) [![Status of the tests](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml/badge.svg)](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml)

[<img src="images/demo.gif" width="860" alt="The search page for plants in Kerala, September 2018. The new version of the dataset shows 6 files, drawn as green areas on a satellite map. The old version shows no files, and the map is grey and empty.">](https://saanviv812.github.io/listed-but-not-there/)

## The problem

Say a scientist wants to see how green Kerala was after the 2018 floods. NASA lists two versions of a plant dataset, MOD13Q1, and both claim the whole world. For Kerala in September 2018, the new version has 6 files and the old one has 0, because it was replaced.

I found this while reading the instructions of [NASA's tool for AI assistants](https://github.com/nasa/earthdata-mcp). They ask the assistant to confirm that data exists, because datasets "often declare global coverage regardless of gaps". The [user guide](https://github.com/nasa/earthdata-mcp/blob/main/docs/consumers/earthdata-mcp-server-user-guide.md) also lists the complaint "Agent seems to hallucinate data availability".

An assistant can suggest many datasets at once and may skip the check, so I put it in the code, where it always runs.

## Results

| | Before | Now |
|---|---:|---:|
| Right datasets found in the first ten | 11.0% | 49.7% |
| Suggestions that have files for the place and month | 89 of 200 | 182 of 182 |
| Time to check ten datasets, average | 4.4 s | 0.8 s |
| Time to check ten datasets, p95 | 4.8 s | 1.2 s |
| Text the AI agent reads from NASA's tools, 40 questions | 3.4 million characters | 1.4 million |
| Cost of 1,000 agent questions, with prompt caching now | $29.34 | $14.98 |

The first row is one final run on 4,234 questions kept aside, before the file check. The other rows use 40 questions each. Now 182 are suggested and not 200, because some questions had fewer than five datasets with files.

The last two rows are from my test of an AI agent. The search itself calls no AI model, so it has no AI cost.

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

The ranking is my own BM25 code, in Python and again in TypeScript, so the page runs fully in the browser. One request to NASA's catalogue counts the files of ten datasets.

## What went wrong, and what I changed

**The first search was worse than a fixed list.** It matched the words of the question with each description. Showing the same ten popular datasets to everyone did better, because scientists often go back to the same data. Now the search also learns from 17,038 old research questions.

<img src="images/search.png" width="560" alt="Share of the right datasets found in the first ten: learning from old questions 49.7%, the same ten for everyone 14.9%, matching words 11.0%.">

I also tried search by meaning, with a language model. It added 0.7 points on practice questions. I had decided before the test to keep a step only if it adds at least 1 point, so I left it out.

**Some of the right answers were empty.** The benchmark counts a dataset as right if a research paper once used it, even if it has no files now. I counted the final test again with only the datasets that have files, and the search finds 40.3%. The file check leaves out the empty ones before they are shown.

<img src="images/check.png" width="560" alt="Without the check, 89 of 200 suggestions had files, 29 were listed but had no files, and 82 did not cover the place or month. With the check, all 182 suggestions had files.">

**The AI agent left out the month.** I gave questions to an AI agent, Gemini 3.5 Flash-Lite, with NASA's own tools. It checked the files properly for 82 of the 86 datasets it named. In the others it had left out the month or used the whole year, so my code counts the files again after its answer.

NASA's tools send long replies. My first version cut them at a fixed length, so the agent saw only three of ten datasets. Now links are dropped and descriptions shortened, and it sees all ten.

Each question was asked once, so I asked ten of them two more times. In 8 of them, every dataset it named had been checked and had files in all three tries.

## Guardrails and feedback loops

A dataset is suggested only after NASA confirms its files. If NASA does not answer, the search says so. In the agent test, it removed 2 datasets. Both were maps of land height, where an older map can still be useful, so the check was too strict there.

When fewer than five datasets pass, the search checks the next ten. This was needed in 23 of 40 practice questions. One command turns a stopped dataset into a test. Ten real ones, including the old MOD13Q1, now run on every change.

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

**File check, 40 practice questions.** Without it, 89 of 200 suggestions had files, 29 had none and 82 were not listed for the place and month, which a script had chosen. With it, all 182 were counted again with a second kind of request and had files, and for 2 questions it said that nothing was found.

**Fit to the question.** Two AI models judged the first suggestion for 50 test questions separately, without knowing its source, and agreed on 94 of 100 labels. A third settled the rest. 29 fitted directly, 16 were useful as support and 5 did not fit. For the datasets used in the papers themselves, 33 of 50 fitted directly.

**AI agent with NASA's tools, 40 questions, 30 December 2026.** It named 86 datasets and checked 82 for the right place and dates. Two checks had no dates and two used the whole year. Two of these four datasets had no files for the month. After the check in code, all 84 that were left had files.

| For one question | Average | p95 |
|---|---:|---:|
| Calls to the AI model | 5.1 | |
| Time | 25.5 s | 43.7 s |
| Tokens read, 58.5% of them from the prompt cache | 90,871 | |
| Tokens written | 830 | |

Of the ten questions asked three times, all ten were right at least once and 8 were right every time. Right means that each dataset it named was checked for the place and month, and had files.

</details>

<details>
<summary>Other things I tried</summary>

- A small neural network, trained for a short time on the old questions, found 11.2% on practice questions, where the search on the page finds 49.1%.
- Sorting the top 20 again with a second model took the search without old questions from 12.9% to 13.1%. This can be chance, so I left it out.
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
