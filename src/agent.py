"""A small AI agent that answers with NASA's own tools, written as a plain loop.

"told":     the agent only has NASA's instructions, which order it to check that files exist.
"enforced": the same, and the code counts the files of every dataset that the agent says has files.
            A wrong one goes back to the agent with the reason, at most twice. Then it is removed.
Both are the same until the first answer, so one "enforced" run also gives the "told" result: its first answer.
Limits: 12 steps, 4 minutes, 3 tries for one call, and a fixed number of AI calls a day. The free plan costs nothing.
"""
import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from google import genai
from google.genai import errors, types

from nasa import Request, count_files

ROOT = Path(__file__).parents[1]
MODEL = "gemini-3.5-flash-lite"
MAX_STEPS, MAX_SECONDS, TRIES, SEND_BACK = 12, 240, 3, 2
CALLS_A_DAY, GAP = 450, 4.3               # the free plan allows 500 a day and 15 a minute
ONE_TRY = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))      # the library would retry without telling us
CALLS = ROOT / "data" / "agent_calls.json"
ABOUT, FILES_SHOWN = 500, 3               # characters of a dataset description and number of files that are passed on
ADDED = """

### FINISHING (added for this task)
When you are done, call `final_answer` once. List each dataset you recommend by its concept ID with a status:
"files exist" if files exist for the user's place and dates, "no files" if there are none, "not checked" if you do not know."""
FINAL = types.FunctionDeclaration(name="final_answer", description="Give the final list of datasets to the user.", parameters_json_schema={
    "type": "object", "required": ["datasets"], "properties": {"datasets": {"type": "array", "items": {
        "type": "object", "required": ["concept_id", "status"], "properties": {
            "concept_id": {"type": "string"}, "status": {"type": "string", "enum": ["files exist", "no files", "not checked"]}}}}}})


def key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("GEMINI_API_KEY is missing in .env")


def count_call():
    """The free limit starts again at midnight in California. Stops before our own daily limit is crossed."""
    day = (datetime.now(timezone.utc) - timedelta(hours=8)).date().isoformat()
    used = json.loads(CALLS.read_text()) if CALLS.exists() else {}
    if used.get(day, 0) >= CALLS_A_DAY:
        raise RuntimeError("daily limit of AI calls reached")
    CALLS.write_text(json.dumps({**used, day: used.get(day, 0) + 1}))


class Model:
    def __init__(self):
        self.day_is_over = False
        self.client, self.last, self.turn = genai.Client(api_key=key(), http_options=ONE_TRY), 0.0, asyncio.Lock()

    async def ask(self, talk, config):
        for attempt in range(TRIES):
            async with self.turn:                           # questions run side by side, but calls start one gap apart
                await asyncio.sleep(max(0, self.last + GAP - time.monotonic()))
                self.last = time.monotonic()
                if self.day_is_over:
                    raise RuntimeError("daily limit of AI calls reached")
                count_call()
            try:
                start = time.perf_counter()
                reply = await self.client.aio.models.generate_content(model=MODEL, contents=talk, config=config)
                return reply, round(time.perf_counter() - start, 2)
            except errors.APIError as error:
                if error.code not in (429, 500, 503) or attempt == TRIES - 1 or "PerDay" in str(error):
                    self.day_is_over = "PerDay" in str(error)       # no more calls that can only fail
                    raise
                await asyncio.sleep(20 * (attempt + 1))


def shorten(name, text):
    """Leaves out what the choice does not need: link lists, the end of long descriptions, and all but a few files.
    Every dataset and every count stays."""
    try:
        reply = json.loads(text)
    except ValueError:
        return text
    if name == "get_collections":
        for dataset in reply.get("collections") or []:
            dataset.pop("related_urls", None)
            dataset["abstract"] = (dataset.get("abstract") or "")[:ABOUT]
    elif name == "get_granules":
        reply["granules"] = (reply.get("granules") or [])[:FILES_SHOWN]
    return json.dumps(reply, separators=(",", ":"))


def outcome(text):
    """What the tool itself said: its status and how many it found."""
    try:
        reply = json.loads(text)
        return reply.get("status"), reply.get("total_hits")
    except (ValueError, AttributeError):
        return None, None


def worked(trace):
    return sum(s["ai_seconds"] + sum(x["seconds"] for x in s["tools"]) for s in trace)


def question(case):
    west, south, east, north = case["box"]
    return (f"I need {case['subject']} data for {case['place']} (longitude {west} to {east}, latitude {south} to {north}) "
            f"from {case['start']} to {case['end']}. Which NASA datasets have files that I can use?")


async def run(case, version, model, session, instructions, tools, nasa):
    """One question. Returns everything needed to score it, and a trace of every step."""
    want = Request(box=case["box"], start=case["start"], end=case["end"])
    config = types.GenerateContentConfig(
        system_instruction=instructions + ADDED, temperature=0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        tools=[types.Tool(function_declarations=[FINAL] + [types.FunctionDeclaration(
            name=t.name, description=t.description, parameters_json_schema=t.inputSchema) for t in tools])])
    talk = [types.Content(role="user", parts=[types.Part(text=question(case))])]
    out = {"case": case, "version": version, "model": MODEL, "first_answer": None, "answer": None, "stopped": None, "sent_back": 0, "removed": [], "trace": []}
    for step in range(MAX_STEPS):
        if worked(out["trace"]) > MAX_SECONDS:
            out["stopped"] = "time limit"
            break
        reply, seconds = await model.ask(talk, config)
        used = reply.usage_metadata
        line = {"ai_seconds": seconds, "tokens_in": used.prompt_token_count or 0, "cached": used.cached_content_token_count or 0,
                "tokens_out": (used.candidates_token_count or 0) + (used.thoughts_token_count or 0), "tools": []}
        out["trace"].append(line)
        calls = reply.function_calls or []
        if not calls:                                       # it answered in words only, so ask once more for the list
            line["text"] = (reply.text or "")[:3000]
            if out["stopped"] == "asked for the list":
                out["stopped"] = "no list given"
                break
            out["stopped"] = "asked for the list"
            talk += [reply.candidates[0].content or types.Content(role="model", parts=[types.Part(text=" ")]),
                     types.Content(role="user", parts=[types.Part(text="Please call final_answer with your list.")])]
            continue
        talk.append(reply.candidates[0].content)
        results = []
        for call in calls:
            args, start = dict(call.args or {}), time.perf_counter()
            if call.name == "final_answer":
                said = [d for d in args.get("datasets", []) if isinstance(d, dict)]
                if out["first_answer"] is None:
                    out["first_answer"], out["first_answer_step"] = said, step + 1
                wrong = []
                if version == "enforced":
                    ids = [d.get("concept_id", "") for d in said if d.get("status") == "files exist"]
                    checks = await asyncio.gather(*(check(nasa, i, want) for i in ids))
                    wrong = [(i, c) for i, c in zip(ids, checks) if c != "files"]
                line["tools"].append({"name": call.name, "args": args, "wrong": wrong, "seconds": round(time.perf_counter() - start, 2)})
                if wrong and out["sent_back"] < SEND_BACK:
                    out["sent_back"] += 1
                    text = "Not accepted. For the user's place and dates: " + "; ".join(f"{i}: {c}" for i, c in wrong) + ". Correct the list or look for others."
                else:
                    out["removed"] = [i for i, _ in wrong]
                    out["answer"] = [d for d in said if d.get("concept_id") not in out["removed"]]
                    out["stopped"] = None
                    text = "Accepted."
            else:
                try:
                    done = await asyncio.wait_for(session.call_tool(call.name, args), 60)
                    text, failed = "\n".join(c.text for c in done.content if c.type == "text"), bool(done.isError)
                except Exception as error:                  # the agent is told that the call failed, and the failure is kept
                    text, failed = f"The tool failed: {type(error).__name__}", True
                status, hits = outcome(text)
                full, text = len(text), shorten(call.name, text)
                line["tools"].append({"name": call.name, "args": args, "failed": failed or status == "error", "hits": hits,
                                      "full_size": full, "sent_size": len(text), "reply": text[:600], "seconds": round(time.perf_counter() - start, 2)})
            results.append(types.Part(function_response=types.FunctionResponse(id=call.id, name=call.name, response={"result": text})))
        if out["answer"] is not None:
            break
        talk.append(types.Content(role="user", parts=results))
    else:
        out["stopped"] = "step limit"
    out["seconds"] = round(worked(out["trace"]), 1)            # without the pauses between AI calls
    return out


async def check(nasa, dataset, want):
    try:
        return (await count_files(nasa, dataset, want)).status
    except ValueError:
        return "not a dataset ID"


async def one(case, version="told"):
    from nasa_server import connect
    async with connect() as (session, instructions, tools), httpx.AsyncClient() as nasa:
        return await run(case, version, Model(), session, instructions, tools, nasa)


if __name__ == "__main__":
    case = {"subject": "rainfall", "place": "Kerala, India", "box": [74.8, 8.2, 77.5, 12.8], "start": "2018-08-01", "end": "2018-08-31"}
    r = asyncio.run(one(case))                              # not one of the test questions
    (ROOT / "data" / "agent_first.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    for n, s in enumerate(r["trace"], 1):
        print(n, s["ai_seconds"], "s in", s["tokens_in"], "cached", s["cached"], "out", s["tokens_out"], [(t["name"], t["args"], t.get("failed"), t.get("full_size"), t.get("sent_size")) for t in s["tools"]], s.get("text", "")[:300])
    print(r["answer"], r["stopped"], r["seconds"], "s")
