"""How many questions would show that a better instruction stops the AI from naming an empty dataset?
It uses the main agent test only, and makes no AI call. The present and the better instruction would answer the same questions.
The 5% comes from only two cases, so the real need can be far smaller or larger. An instruction that always works can only remove the misses, so the exact test needs six questions that change (p = 0.03).
Run: python src/how_many_questions.py
"""
import json
from math import comb
from pathlib import Path

RESULTS = Path(__file__).parents[1] / "results"
CHANGES, CHANCE, FREE_CALLS = 6, 0.8, 500        # free calls of Gemini 3.5 Flash-Lite in a day


def questions_needed(rate):
    """The smallest number of questions with an 80% chance of at least six misses, if misses happen at this rate."""
    n = CHANGES
    while sum(comb(n, k) * rate ** k * (1 - rate) ** (n - k) for k in range(CHANGES)) > 1 - CHANCE:
        n += 1
    return n


def main():
    agent = json.loads((RESULTS / "agent_main.json").read_text(encoding="utf-8"))
    main_test = agent["told"]
    speed = json.loads((RESULTS / "speed.json").read_text(encoding="utf-8"))["check"]["one request"]
    runs = [json.loads(r) for r in (RESULTS.parent / "data" / "agent_main.jsonl").read_text(encoding="utf-8").splitlines()]
    more = sum(len(r["trace"]) - r["first_answer_step"] for r in runs)
    missed, _, most = main_test["share_of_runs_with_an_empty_one"]
    need = questions_needed(missed)
    calls = round(need * 2 * main_test["ai_calls_average"])
    out = {"missed_in_main_test": missed, "questions_needed": need, "questions_needed_if_the_rate_is_at_the_top_of_its_range": questions_needed(most),
           "ai_calls_for_the_final_comparison": calls, "days_on_the_free_plan": round(calls / FREE_CALLS, 1),
           "the_check_in_code": {"missed": agent["enforced"]["recount"].get("no files", 0), "ai_calls_of_the_check": 0, "more_ai_calls_after_two_answers_were_sent_back": more, "seconds_average": round(speed["average_ms"] / 1000, 1)}}
    (RESULTS / "how_many_questions.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
