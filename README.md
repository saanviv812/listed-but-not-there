# Listed but not there

[![Status of the tests](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml/badge.svg)](https://github.com/saanviv812/listed-but-not-there/actions/workflows/tests.yml)

NASA shares satellite data that anyone can use to study floods, forests or heat. Its catalogue lists thousands of these datasets, but some of them have no files.

Say you want to see how green Kerala was after the 2018 floods. NASA has a dataset for this, called MOD13Q1, in two versions. Both say they cover the whole world. The new one has 179,230 files. The old one has none. NASA marks the old one as deprecated, which means replaced, but older research and saved lists still point to it. Follow one of them, and there is nothing to download.

I built a search that finds the right dataset and then asks NASA if the files are really there, before it suggests anything.

**[Try it here](https://saanviv812.github.io/listed-but-not-there/).** It opens in the browser, on a phone too, with no sign-in. Pick an example or write your own question.

[<img src="images/page.png" width="860" alt="Two versions of one NASA dataset. The new version is an Earth covered in green tiles, one for each of 294 files from June 2020. The old version is an empty wire frame with 0 files.">](https://saanviv812.github.io/listed-but-not-there/)

In the picture, each green tile is the real shape of one file, for 9 to 24 June 2020.

## Why this, and why now

I found this problem while reading the instructions NASA gives to AI assistants. NASA has its own [tool that lets an assistant search the catalogue](https://github.com/nasa/earthdata-mcp), and it tells the assistant to confirm that data exists, because datasets "often declare global coverage regardless of gaps". Its [user guide](https://github.com/nasa/earthdata-mcp/blob/main/docs/consumers/earthdata-mcp-server-user-guide.md) also lists a problem people can meet: "Agent seems to hallucinate data availability". The cause it gives is that the assistant skipped the check.

A person can open one listing and see that it is empty. But more people now ask an AI assistant which data to use, and it can suggest many datasets without opening any of them. An instruction can be skipped. So I put the check in the code, where it runs every time, and then measured how often a good search still points to empty data.

## How it works

```mermaid
flowchart TD
  A["Your question,<br/>place and month"] --> B["Search 8,058 datasets<br/>and 17,038 old questions"]
  B --> C["Ask NASA about<br/>ten datasets at once"]
  C -->|"files are there"| D["Suggested, with<br/>the number of files"]
  C -->|"no files"| E["Stopped, with<br/>the reason"]
  E -->|"fewer than five found:<br/>check the next ten"| C
  E -.->|"saved as a test"| F["Tests run on<br/>every change"]
  classDef sea fill:#0a6f94,stroke:#0a6f94,color:#ffffff
  classDef plain fill:#f2f6f8,stroke:#48606e,color:#0d1c26
  class D sea
  class A,B,C,E,F plain
```

## How I built it, step by step

### 1. Find the right dataset

I started with a normal keyword search, which matches the words of the question with the words in each description. It found only 11.0% of the right datasets. Then I tried something very simple: suggest the same ten popular datasets to everyone, without reading the question. That got 14.9%, better than my search, and half of those ten have no files today.

This told me that scientists return to the same few datasets, so what earlier scientists used is a strong clue. Now the search also looks at 17,038 old research questions, finds the ones most like yours, and sees which datasets those studies used. That took it to 49.7%.

Next I tried bigger models, on practice questions, where this search finds 49.1%. A small neural network, trained for a short time on the old questions, found only 11.2%. A second model that sorts the top 20 again was tried on the simpler search without old questions, and took it from 12.9% to 13.1%, which can be chance. Search by meaning, where a language model compares the sense of two texts, added 0.7 points to the 49.1%. I had decided before testing that a step must add at least 1 point, so all three were left out. Without them, the search is small enough to run fully in your browser, with no server to pay for.

### 2. Check that the files are there

The right name is not enough if the dataset is empty, so every suggestion is now checked with NASA for your place and month. This was slow at first. I asked NASA about ten datasets one after another, which took 4.4 seconds. Asking four at a time took 1.3 seconds. NASA's catalogue can also answer for many datasets in one request, and that takes 0.8 seconds. I compared the slow and the fast way on 400 checks, and on 399 they agreed on whether there are files. In the other one, the faster way said "not listed" for a dataset that has 32 files, so it was stopped and not suggested.

### 3. Guardrails and feedback loops

The guardrail, which means a rule that stops a bad answer before it reaches you, is one line of normal code: no confirmed files, no suggestion. If NASA does not answer, the search says "could not check" and never calls it "no files". It checks that files exist for the place and month. Whether the data inside suits your study is for you to judge.

There are two feedback loops, where a mistake is used to make the next answer better. While searching, if fewer than five datasets pass, it checks the next ten, up to 30 datasets in all. This was needed in 23 of 40 practice questions, and in 2 it said that nothing was found. After searching, the Python version saves every stopped dataset with its reason, and one command turns it into a test. The page in the browser saves nothing. Ten real ones are in the tests now, including the empty version of MOD13Q1. The code is in [finder.py](src/finder.py) and [blocked_to_test.py](src/blocked_to_test.py).

### 4. Test it once, on new questions

I kept 4,234 research questions aside and ran the search on them once, before any file check. It found 49.7% of the right datasets in its first ten suggestions. But 32% of those suggestions had no files at all, for any place or month. So finding the right name is not enough.

The benchmark counts an empty dataset as right if a paper once used it. When I count only datasets that have files, the search finds 40.3% of the right ones. That is the number a person feels, because an empty dataset is of no use to them.

Is the file check needed, or is it enough to hide the listings that NASA marks as deprecated? I measured that too. Hiding them brings the empty suggestions down from 32% to 6%. It is a good first step, but it knows nothing about your place and month, and it also hides 23 datasets that still have files. The file check handles both.

I tested the check itself with the same search on 40 practice questions, and a script paired each one with a place and a month. Without the check, 89 of its 200 suggestions had files, 29 had none, and 82 were not listed for that place and month. With the check, it gave 182 suggestions, and for 2 questions it said that nothing was found. I counted the files of all 182 again with a second kind of request to NASA's catalogue, and every one had files.

"Right" means a dataset that was used in the research paper behind that question, according to [NASA-EO-Bench](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench), a public benchmark. [The paper behind it](https://arxiv.org/abs/2607.02387) reports 42.8% for its best trained method, on the same questions and also without a file check.

A suggestion can also be useful when the paper used something else. Two AI models, working separately, judged the first suggestion for 50 test questions without knowing where it came from, and a third settled the few they disagreed on (they agreed on 94 of 100 labels). 29 suggestions fitted the question directly, 16 were useful as support and 5 did not fit. For the datasets used in the papers themselves, 33 of 50 fitted directly.

The test also showed what to work on next. For datasets that old questions rarely mention, matching the description alone finds more (27.7% against 11.9%).

### 5. From the first version to now

| | First version | Now | Measured on |
|---|---:|---:|---|
| Right datasets found in the first ten, before the file check | 11.0% | 49.7% | 4,234 test questions |
| Time to check ten datasets, average | 4.4 s | 0.8 s | 40 questions |
| Time to check ten datasets, slowest 5% start at | 4.8 s | 1.2 s | 40 questions |

## Run it

The [live page](https://saanviv812.github.io/listed-but-not-there/) needs nothing. To run it on your own computer you need Node.js, and no key or account.

```
git clone https://github.com/saanviv812/listed-but-not-there
cd listed-but-not-there/site
npm install && npm run dev
```

Open http://localhost:5177, choose one of the three examples or write your own question.

### Use it from your AI assistant

The same search and check also work as a tool for AI assistants that support MCP, a common way to connect tools to them. With [uv](https://docs.astral.sh/uv/) installed, add this to the assistant's MCP settings:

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

It gives the assistant two tools: `find_datasets`, which returns only datasets with files for the place and dates, and `check_files`, which counts the files of datasets it already has in mind. No key is needed. The code is in [server.py](src/server.py).

### Python code and tests

For the Python code, use Python 3.12. `pip install -r requirements.txt` and then `python src/nasa.py` checks the two versions from the example above, and `python -m pytest` runs the tests. To measure everything again, first run `python src/get_data.py`, which downloads about 55 MB. Each number here has its script in [EVIDENCE.md](EVIDENCE.md), and I wrote [the test plan](TEST_PLAN.md) before the tests.

## What comes next

NASA's instructions tell an AI agent to check for files. In a first try with 20 questions, the agent did it properly for 41 of the 43 datasets it named, and all 43 had files. So the next test asks what this checking costs in time and money, and if one tool that searches and checks together can bring it down.

## Data and credits

The listings and file counts come from NASA's [Common Metadata Repository](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html), checked on 27 and 28 December 2026. They change daily. Many empty listings have a normal reason, such as an old version being replaced. The descriptions come from the [NASA Earth Observation Knowledge Graph](https://huggingface.co/datasets/nasa-gesdisc/nasa-eo-knowledge-graph) (Apache 2.0). The questions come from [NASA-EO-Bench](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench) by Yu, Sun, Yi, Wen and Yang (CC BY 4.0), described in [their paper](https://arxiv.org/abs/2607.02387). The Earth picture is from NASA Visible Earth and the coastlines from Natural Earth. This is an independent student project that uses NASA's public data.
