"""Download only the parts of two public datasets that this project needs.

NASA's knowledge graph is about 12 GB. The 8,058 dataset descriptions sit together
in one small block of graph.json, so only that block is fetched, in pieces.
Run: python src/get_data.py
"""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).parents[1] / "data"
HF = "https://huggingface.co/datasets/"
GRAPH = HF + "nasa-gesdisc/nasa-eo-knowledge-graph/resolve/main/graph.json"
BENCH = HF + "HamiltonMYu/NASA-EO-Bench/resolve/main/"
START, END, PIECE = 12_000_000, 48_000_000, 4_000_000   # found by sampling the file
EXPECTED = 8058                                         # count given on NASA's dataset page


def fetch(offset):
    request = urllib.request.Request(GRAPH, headers={"Range": f"bytes={offset}-{offset + PIECE - 1}"})
    for attempt in range(3):
        try:
            return urllib.request.urlopen(request, timeout=90).read()
        except OSError:
            if attempt == 2:
                raise


def get_datasets():
    with ThreadPoolExecutor(6) as pool:
        block = b"".join(pool.map(fetch, range(START, END, PIECE)))
    lines = block.split(b"\n")[1:-1]          # the first and last lines are cut in half
    rows = [json.loads(line) for line in lines]
    datasets = [r["properties"] for r in rows if r.get("labels") == ["Dataset"]]
    assert rows[0].get("labels") != ["Dataset"] and rows[-1].get("labels") != ["Dataset"], "block is cut"
    assert len(datasets) == EXPECTED, f"found {len(datasets)} datasets, expected {EXPECTED}"
    with open(DATA / "datasets.jsonl", "w", encoding="utf-8") as out:
        for d in datasets:
            out.write(json.dumps(d, ensure_ascii=False) + "\n")
    return datasets


def get_benchmark():
    (DATA / "bench").mkdir(parents=True, exist_ok=True)
    for name in ("test", "train"):
        path = DATA / "bench" / f"{name}.jsonl"
        if not path.exists():
            urllib.request.urlretrieve(BENCH + f"{name}.jsonl", path)


if __name__ == "__main__":
    get_benchmark()
    print(len(get_datasets()), "dataset descriptions saved")
