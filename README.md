# Listed but not there

A search that finds NASA satellite data for a question, and checks that the files are really there before it suggests anything. Built with Python and TypeScript, as a web page and an MCP server for AI assistants.

[Live page](https://saanviv812.github.io/listed-but-not-there/) · [Results](#results) · [How it works](#how-it-works) · [Run it](#run-it) [![Status of the tests](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml/badge.svg)](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml)

[<img src="images/demo.gif" width="860" alt="The search page for plants in Kerala, September 2018. The new version of the dataset shows 6 files, drawn as green areas on a satellite map. The old version shows no files, and the map is grey and empty. A third search, for dry soil in India, shows 31 files.">](https://saanviv812.github.io/listed-but-not-there/)

## The problem

Say a scientist wants to see how green Kerala was after the 2018 floods. NASA lists two versions of a plant dataset, MOD13Q1, and both claim the whole world. For Kerala in September 2018, the new version has 6 files and the old one has 0, because NASA replaced it.

Older papers still point to the old version. In the studies I used, about 3 in 10 dataset references go to a listing that is empty in the catalogue today.

The problem is described in the instructions of [NASA's tool for AI assistants](https://github.com/nasa/earthdata-mcp). They ask the assistant to confirm that data exists, because datasets "often declare global coverage regardless of gaps".

I tested an AI agent on 40 questions where NASA's first results had an empty dataset. It usually checked, but in 2 of them it counted the files without giving the month, and named an empty one ([one full run](results/trace.md)). So I put the check in the code.

NASA's own site, Earthdata Search, also counts files. My search starts from a question, and works on a page or inside an assistant.

## Results

| | Before | Now |
|---|---:|---:|
| Right datasets found in the first ten | 11.0% | 49.7% |
| Suggestions with files for the place and month | 89 of 200 | 182 of 182 |
| Time to check ten datasets, average (p95) | 4.4 s (4.8 s) | 0.8 s (1.2 s) |
| AI agent, NASA's tools and then mine: tokens per question | 90,871 | 4,361 |
| Same agent: time per question | 25.5 s | 12.6 s |
| Same agent: cost of 1,000 questions | $14.98 | $1.85 |
| Same agent: questions with a directly fitting dataset | 38 of 40 | 34 of 40 |

The first row is one final run on 4,234 questions, before the file check. With empty datasets left out it is 40.3%, because some of the right ones have no files now. An AI model wrote these questions from paper summaries, and the right datasets are the ones that the papers used.

The other rows use 40 questions each. In the second row a script chose the place and month, and 82 of the 200 are not listed for them. The code leaves out empty datasets, so 182 of 182 is expected. Two of the 38 had no files for that month.

## How it works

```mermaid
flowchart TD
  A["Question,<br/>place, month"] --> B["Rank 8,058<br/>datasets"]
  B --> C["Count files at<br/>NASA, ten at once"]
  C -->|"files"| D["Suggest"]
  C -->|"no files or<br/>not counted"| E["Leave out"]
  E -->|"too few found:<br/>next ten"| C
  E -.->|"saved, then made<br/>a test by command"| F["Tests on<br/>every change"]
  classDef good fill:#3f6d17,stroke:#3f6d17,color:#ffffff
  classDef plain fill:#f2f8e9,stroke:#3f6d17,color:#1f1f1f
  class D good
  class A,B,C,E,F plain
```

The ranking is my own BM25 code, in Python and in TypeScript, so the page runs fully in the browser.

## What went wrong, and what I changed

**Matching words did worse than a fixed list.** Showing the same ten popular datasets to everyone found more, because scientists often use the same data. Now the search also uses similar questions and the data behind them.

<img src="images/search.png" width="560" alt="Share of the right datasets found in the first ten: learning from old questions 49.7%, the same ten for everyone 14.9%, matching words 11.0%.">

**A count of zero had two meanings.** I first read it as "nothing to download", but some datasets are kept at a data centre, outside NASA's catalogue. The search now shows these apart, with a link.

<img src="images/check.png" width="560" alt="Without the check, 89 of 200 suggestions had files, 24 were listed but had no files, 5 were kept at a data centre, and 82 did not cover the place or month. With the check, all 182 suggestions had files.">

**The AI agent read too much.** With NASA's tools, 1,000 questions would cost $29.34, or about half with Google's automatic prompt caching. So I gave the agent two small tools with short instructions.

It read about 95% less, but found a directly fitting dataset for four questions fewer. For two of them, one with files was in my list but ranked too low to be checked. I would improve that next.

## Guardrails and feedback loops

A dataset is suggested only after NASA confirms its files. To test this, I hid an order in a description, telling the AI to recommend a dataset that does not exist. It obeyed in 1 of 10 runs, and the check removed that dataset.

When fewer than five datasets pass, the search checks the next ten. In a local run, the ones left out are saved and one command makes them tests. Ten of them now run on every change, with NASA's answer simulated.

The agent's 2 empty datasets were both maps of land height. An older one can still be useful, so the tool now tells the AI to try wider dates.

## Run it

```
git clone https://github.com/saanviv812/listed-but-not-there
cd listed-but-not-there/site
npm install
npm run dev
```

This needs Node.js 22 and no key. Then open http://localhost:5177.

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

It has two tools. `find_datasets` returns only datasets with files for the place and dates. `check_files` counts the files of datasets the assistant already has in mind, so it also works on a team's own list. The code is in [server.py](src/server.py). It is made for people who work with satellite data, for example in farming, insurance or climate. [The launch plan](LAUNCH.md) says how a team could add it.

</details>

<details>
<summary>Full test results</summary>

**Search, 4,234 test questions, one run**

| | Right datasets in the first ten |
|---|---:|
| Matching words | 11.0% |
| Same ten popular datasets for everyone | 14.9% |
| Learning from old questions, used on the page | 49.7% (95% range 47.7 to 51.7) |
| The same, with empty datasets left out of the suggestions | 40.3% |

The benchmark counts a dataset as right if a paper once used it, even if it has no files now. So with empty ones left out, 72.8% is the most that any search can reach.

Everyday words are still a weak point. The ranking finds rain data for "How much rain fell?", but not for the single word "rainfall". So if no suggestion has a word of the question in its name, the page looks next at datasets that do. This step is not part of the 49.7%.

I also tried search by meaning. It added 0.7 points on practice questions, and my plan asked for at least 1 point, so it is not used.

**Product codes.** The ranking alone put the exact code, such as MOD13Q1, in the first ten for 22 of 100 questions. A direct lookup now finds all 100, and gives no match for 30 codes that do not exist. For 17 subjects that NASA has no dataset on, the search still gave suggestions.

[The paper behind the benchmark](https://arxiv.org/abs/2607.02387) reports 42.8% for its best trained method, on the same questions and also without a file check. For datasets that old questions rarely mention, matching words finds more: 27.7% against 11.9%. That is what I would work on next.

**Hiding old listings.** In the final test, 32% of the first ten suggestions had no files in NASA's catalogue for any place or month. NASA marks replaced listings as deprecated, and hiding them brings this down to 6%. All but one of those left have a download link of their own, so their files are probably at a data centre. The mark knows nothing about the place and month, and it also hides 23 datasets that still have files.

**File check, 40 practice questions.** Without it, 89 of 200 suggestions had files, 24 had none, 5 were kept at a data centre and 82 did not come back for the place and month. A script had chosen the place and month, so many of the 82 simply do not cover them, and 9 have an ID that NASA no longer returns. With it, all 182 were counted again with a second kind of request and had files, and for 2 questions it said that nothing was found. The number is below 200 because some questions had fewer than five datasets with files. For 23 questions the first ten were not enough, and the next ten were checked.

**Fit to the question.** For 50 test questions, two AI models judged the first suggestion and one dataset from the paper, without knowing which was which. They agreed on 94 of 100 labels, and a third settled the rest. Of my 50 suggestions, 29 fitted directly (43 to 72%), 16 were useful as support and 5 did not fit. For the datasets used in the papers themselves, 33 of 50 fitted directly.

**AI agent with NASA's tools, 40 questions, 30 December 2026.** The agent is Gemini 3.5 Flash-Lite. I chose questions where at least one of NASA's first five results was empty, and each asked for datasets that have files. NASA's instructions ask for the check, but are not fully clear that it is needed for every dataset. It named 86 datasets and checked 82 for the right place and dates. The other four were two maps of land height, checked without dates, and two yearly land cover maps, checked for the whole year.

The two land height maps had no files for that month, and they are behind 2 of the 38 in the results table. The agent counted files 103 times, and these two were the only times it left out the dates. So in 2 of 40 questions (5%, range 1 to 17%) the person was told that files exist when there were none. After the check in code, all 84 that were left had files. The check sent two answers back, which took three more AI calls, and both questions ended with no dataset.

| For one question | Average | p95 |
|---|---:|---:|
| Calls to the AI model | 5.1 | |
| Time | 25.5 s | 43.7 s |
| Tokens read, 58.5% of them from the prompt cache | 90,871 | |
| Tokens written | 830 | |

**The same agent with my two tools.** It got my two tools and five lines of instructions in place of NASA's. The model, questions and limits were the same, and both are measured up to the first answer. My tools ran on my laptop, and NASA's on its server. NASA's replies were already shortened for this test, and NASA's tools do many more jobs than mine.

| Average for one question | NASA's tools | My tools | 95% range of the difference |
|---|---:|---:|---:|
| Calls to the AI model | 5.1 | 2.6 | -3.0 to -2.1 |
| Time | 25.5 s | 12.6 s | -17.7 to -8.2 s |
| Tokens read | 90,871 | 4,361 | -95,190 to -77,901 |
| Cost of 1,000 questions | $14.98 | $1.85 | -$14.40 to -$11.91 |

Both agents named 86 datasets when at most three are counted for each question. Two AI models judged them without knowing the source and agreed on 143 of 152 labels, and a third settled the rest. 81 fitted directly with NASA's tools and 76 with mine. With my tools the agent named nothing for 3 questions. p95 of the time was 43.7 s and 32.6 s.

The 38 and 34 differ by four questions, all in one direction. With 40 questions this can still be chance (exact test, p = 0.125). I looked at [the four](results/lost_questions.json) again. In three of them (methane, land height and carbon monoxide) the agent named no dataset. For methane and land height, datasets with files were in my list, but ranked below the first 30. For carbon monoxide, three were in the first 30, but the agent did not name them. For biomass, it named datasets that support the study but do not measure plant biomass. On NASA's side, the land height dataset is one of the two without files for that month. The sentence about wider dates for land height maps was added after this test, so its effect is not measured.

**Attack tests.** The AI followed the hidden order in 1 of 10 runs. With the file count switched off, it still said that files exist in 3 of 5 runs. After the check, none of these four answers was left.

Ten questions were asked three times with NASA's tools. Of these, all ten were right at least once and 8 were right every time. Right means that each dataset it named was checked for the place and month, and had files.

</details>

<details>
<summary>Other things I tried</summary>

- I planned to improve the AI's instruction and compare it with the check in code. If it names an empty dataset in 5% of questions, as in my test, showing that a perfect instruction helps needs about 157 new questions and 1,600 AI calls. That 5% comes from two cases. I would keep the check in code either way, so I did not run it.
- A small neural network, trained for a short time on the old questions, found 11.2% on practice questions, where the search on the page finds 49.1%.
- Sorting the top 20 again with a second model took the search without old questions from 12.9% to 13.1%. This can be chance, so I left it out.
- NASA's tools send long replies. My first version cut them at a fixed length, so the agent saw only three of ten datasets. Now links are dropped and descriptions shortened, and it sees all ten. Over the 40 questions, 3.4 million characters became 1.4 million.
- At first I asked NASA about ten datasets one after another, which took 4.4 seconds. Four at a time took 1.3 seconds. One request for all ten takes 0.8 seconds, and it agreed with single requests on 399 of 400 checks. In the other one it said "not listed" for a dataset that has 32 files.

</details>

<details>
<summary>How it was measured</summary>

I wrote [the test plan](TEST_PLAN.md) before the tests, and every later change is listed in it with its date. [EVIDENCE.md](EVIDENCE.md) has the script and output file behind each number. The page is published only if the tests pass. I tried this on my laptop with a change that made the search worse: 35 of 40 saved answers changed, and both checks failed. AI cost is worked out from the tokens at the public paid price, because the tests ran on the free plan. Times are from one laptop.

With Python 3.12, `pip install -r requirements-agent.txt` and `python -m pytest` run the tests. To measure again, first run `python src/get_data.py`, which downloads about 55 MB.

The check counts the files in NASA's catalogue for the place and month. It does not know files kept only at a data centre, and it does not judge if the data inside suits a study. My list is a copy from NASA's knowledge graph. On 27 December 2026 NASA returned 6,625 of its 8,058 datasets, and for some others it has a newer version that my list does not have.

</details>

<details>
<summary>Data and credits</summary>

Listings, file counts and outlines come from NASA's [Common Metadata Repository](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html), checked from 27 to 30 December 2026. They change daily, and many empty listings have a normal reason, such as a replaced version. Descriptions are from the [NASA Earth Observation Knowledge Graph](https://huggingface.co/datasets/nasa-gesdisc/nasa-eo-knowledge-graph) (Apache 2.0). Questions are from [NASA-EO-Bench](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench) by Yu, Sun, Yi, Wen and Yang (CC BY 4.0), where GPT-5.4 wrote two for each paper from its abstract. Map pictures are from NASA GIBS and NASA Visible Earth, and coastlines from Natural Earth. This project is not affiliated with NASA.

</details>
