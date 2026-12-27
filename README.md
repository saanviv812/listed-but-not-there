# Listed but not there

NASA has a dataset called MOD13Q1, which measures how green the plants are. I asked NASA's catalogue for its files for Kerala in June 2020. Version 061 has 6 files. Version 006 is also listed, and its listing says it covers the whole world, but it has no files.

An AI assistant that reads only the listing can send a student to the empty one. I am building a search that finds the right dataset and then checks that the files are really there.

I am still working on this, and I add each part here as I finish it.

## What works now

The file check takes a dataset, a place and dates, and asks NASA's public catalogue how many files match. It gives one of three answers: files, no files, or could not check. If NASA's service does not reply, it says so and never reports that as "no files".

The keyword search runs on 8,058 NASA dataset descriptions. To make sure I am measuring correctly, I repeated a score from a [published paper](https://arxiv.org/abs/2607.02387) on its 4,234 test questions. The share of correct datasets found in the top ten is 0.110 in my run and 0.108 in the paper.

Next, I am comparing keyword search with search by meaning, both together, and a method that learns from old questions. After that, I will test whether an AI agent that is told to check for files really does it. I wrote [the test plan](TEST_PLAN.md) before running these tests. Every number has its script in [EVIDENCE.md](EVIDENCE.md).

## Run it

It needs Python 3.12. The file check needs no account or key.

```
pip install -r requirements.txt
python src/nasa.py
```

For the search, `python src/get_data.py` downloads the descriptions and questions (about 55 MB), and `python src/day_one_bm25.py` gives the score. `python -m pytest` runs the tests.

## Data and credits

The listings and file counts come from NASA's [Common Metadata Repository](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html). They change daily, so the results carry the date of the check. The descriptions come from the [NASA Earth Observation Knowledge Graph](https://huggingface.co/datasets/nasa-gesdisc/nasa-eo-knowledge-graph) (Apache 2.0). The questions come from [NASA-EO-Bench](https://huggingface.co/datasets/HamiltonMYu/NASA-EO-Bench) by Yu, Sun, Yi, Wen and Yang (CC BY 4.0).

This is my own student project. NASA is not involved in it. Many gaps have a normal reason, such as an old version being replaced or a mission that covered only some years.
