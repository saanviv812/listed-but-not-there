"""Writes one real run of the agent, step by step, from the saved record. Run: python src/show_trace.py 2"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def main(number):
    run = next(r for r in map(json.loads, (ROOT / "data" / "agent_main.jsonl").read_text(encoding="utf-8").splitlines()) if r["number"] == number)
    case = run["case"]
    lines = [f"# One run of the agent: {case['subject']}, {case['place']}, {case['start']} to {case['end']}", "",
             f"Question {number} of the main test, with NASA's tools. Model: {run['model']}. Written by `src/show_trace.py` from the saved record.", "",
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
    lines += ["", f"- First answer of the AI: {say(run['first_answer'])}", f"- After the file check in code: {say(run['answer'])}", ""]
    (ROOT / "results" / "trace.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(int(sys.argv[1]))
