"""Writes one real run of the agent, step by step, from the saved record: results/trace.md, and the short form for the page.
Run: python src/show_trace.py 2"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def file_counts(run):
    """Every time the agent counted files: how many, and if it gave the dates."""
    calls = [t for step in run["trace"] for t in step["tools"] if t["name"] == "get_granules"]
    return [{"files": t.get("hits"), "with_dates": any("temporal" in k for k in t.get("args") or {})} for t in calls]


def main(number):
    runs = [json.loads(line) for line in (ROOT / "data" / "agent_main.jsonl").read_text(encoding="utf-8").splitlines()]
    run = next(r for r in runs if r["number"] == number)
    case = run["case"]
    lines = [f"# One run of the agent: {case['subject']}, {case['place']}, {case['start']} to {case['end']}", "",
             f"Question {number} of the main test, with NASA's tools. Model: {run['model']}. Written by `src/show_trace.py` from the saved record.",
             "In step 3 the agent counted the files for the place but left out the month. The check in code counted them for the month.", "",
             "| Step | AI time | Tokens read | From cache | What the agent did | Result |", "|---:|---:|---:|---:|---|---|"]
    for n, step in enumerate(run["trace"], 1):
        if not step["tools"]:
            lines.append(f"| {n} | {step['ai_seconds']:.1f} s | {step['tokens_in']:,} | {step['cached'] or 0:,} | no tool was called | |")
        for t in step["tools"]:
            args = ", ".join(f"{k}: {str(v)[:70]}" for k, v in (t.get("args") or {}).items())
            result = "failed" if t.get("failed") else f"{t['hits']:,} found" if t.get("hits") is not None else ""
            if t.get("wrong"):
                result = "sent back by the check in code: " + "; ".join(f"{i}: {c}" for i, c in t["wrong"])
            lines.append(f"| {n} | {step['ai_seconds']:.1f} s | {step['tokens_in']:,} | {step['cached'] or 0:,} | `{t['name']}` {args.replace('|', ' ')} | {result} |")
    say = lambda a: ", ".join(f"{x['concept_id']}: {x['status']}" for x in a or []) or "no dataset"
    every = [c for r in runs for c in file_counts(r)]
    short = {"question": number, "subject": case["subject"], "place": case["place"], "start": case["start"], "counts": file_counts(run),
             "first_answer": run["first_answer"], "check_in_code": [t["wrong"] for s in run["trace"] for t in s["tools"] if t.get("wrong")],
             "last_answer": run["answer"], "all_questions": {"file_counts": len(every), "without_dates": sum(not c["with_dates"] for c in every),
             "questions_without_dates": [r["number"] for r in runs if any(not c["with_dates"] for c in file_counts(r))]}}
    (ROOT / "results" / "trace.json").write_text(json.dumps(short, indent=1), encoding="utf-8")
    lines += ["", f"- First answer of the AI: {say(run['first_answer'])}", f"- After the file check in code: {say(run['answer'])}", ""]
    (ROOT / "results" / "trace.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(int(sys.argv[1]))
