"""Finds datasets for a question, a place and dates, and suggests only those whose files were confirmed.

Guardrail: a dataset without a confirmed file count never reaches the person. This is a rule in the code.
Feedback loop 1: if too few of the first ten pass, the next ten are checked, at most three times. Then it says so.
Feedback loop 2: every blocked suggestion is saved with its reason. src/blocked_to_test.py turns one into a test.
"""
import json
import time
from pathlib import Path

import httpx

import corpus
import measure
import methods
from bm25 import BM25
from nasa import check_together

RESULTS = Path(__file__).parents[1] / "results"
LOG = corpus.DATA / "blocked.jsonl"
WANTED, ROUND, MAX_ROUNDS = 5, 10, 3
LONGEST_QUESTION = 500


class Finder:
    def __init__(self, old_questions, old_answers, rows=None, log=LOG):
        chosen = json.loads((RESULTS / "choices.json").read_text())
        self.rows, self.old_answers, self.log = rows or corpus.datasets(), old_answers, log
        self.words = BM25([corpus.text_for_words(d) for d in self.rows])
        self.old = BM25(old_questions)
        self.neighbours, self.power = (int(x) for x in max(chosen["old_words"], key=chosen["old_words"].get)
                                       .replace(" neighbours, power", "").split())
        self.share = chosen["light"]["share_old_questions"]

    def search(self, question, k=ROUND * MAX_ROUNDS):
        votes = methods.from_similar_questions(self.old.scores([question]), self.old_answers, len(self.rows),
                                               self.neighbours, self.power)
        return measure.top(methods.mix(votes, self.words.scores([question]), self.share), k)[0].tolist()

    def by_code(self, question):
        """Datasets whose exact product code, such as MOD13Q1, is written in the question. All versions, at most ten."""
        said = {w.strip("?!.,;:()\"'").upper() for w in question.split()}
        said = {w for w in said if any(c.isdigit() or c == "_" for c in w)}
        return [i for i, d in enumerate(self.rows) if d["shortName"].upper() in said][:ROUND] if said else []

    async def find(self, question, want, client=None):
        question = question.strip()
        if not 3 <= len(question) <= LONGEST_QUESTION:
            raise ValueError(f"The question must have 3 to {LONGEST_QUESTION} characters")
        coded = self.by_code(question)
        if not coded and not self.words.scores([question]).any():     # no word of it is in any description, so a ranking would be random
            return {"suggestions": [], "blocked": [], "rounds": 0, "answer": "no known words", "not_answered": 0, "search_ms": 0.0, "check_ms": 0.0}
        own = client is None
        client = client or httpx.AsyncClient()
        start = time.perf_counter()
        ranked = (coded + [i for i in self.search(question) if i not in coded])[:ROUND * MAX_ROUNDS]
        searched = time.perf_counter()
        good, blocked, rounds = [], [], 0
        try:
            while len(good) < WANTED and rounds < MAX_ROUNDS:
                part = ranked[rounds * ROUND:(rounds + 1) * ROUND]
                rounds += 1
                checks = await check_together(client, [self.rows[i]["cmrId"] for i in part], want)
                for place, (i, check) in enumerate(zip(part, checks), (rounds - 1) * ROUND + 1):
                    item = {"place": place, "name": self.rows[i]["shortName"], "title": self.rows[i]["longName"],
                            "link": f"https://cmr.earthdata.nasa.gov/search/concepts/{check.dataset_id}.html",
                            **check.model_dump()}
                    (good if check.status == "files" else blocked).append(item)
                if all(c.status == "could not check" for c in checks):
                    break                       # NASA is not answering, so more rounds would not help
        finally:
            if own:
                await client.aclose()
        self.save(question, want, blocked)
        failed = sum(b["status"] == "could not check" for b in blocked)
        return {"suggestions": good[:WANTED], "blocked": blocked, "rounds": rounds, "not_answered": failed,
                "answer": "found" if good else "could not check" if failed else "nothing found",
                "search_ms": round((searched - start) * 1000, 1), "check_ms": round((time.perf_counter() - searched) * 1000, 1)}

    def save(self, question, want, blocked):
        if self.log and blocked:
            self.log.parent.mkdir(exist_ok=True)
            with open(self.log, "a", encoding="utf-8") as out:
                for b in blocked:
                    out.write(json.dumps({"question": question, "box": want.box, "start": str(want.start),
                                          "end": str(want.end), "dataset_id": b["dataset_id"], "name": b["name"],
                                          "reason": b["status"]}) + "\n")
