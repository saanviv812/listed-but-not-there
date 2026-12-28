import { useEffect, useRef, useState, type FormEvent } from "react";
import data from "../../results/live_check.json";
import { find, type Found, type Item } from "./find";
import { loadSearch } from "./search";

const FIRST = "1980-01", NOW = new Date().toISOString().slice(0, 7), LONGEST = 500;
const place = (name: string) => data.places.findIndex((p) => p.name === name);
type Ask = { question: string; place: number; month: string };
const EXAMPLES: Ask[] = [
  { question: "How green were the plants after the Kerala floods?", place: place("Kerala, India"), month: "2018-09" },
  { question: "Is there more smoke in the air when farmers burn crop stubble?", place: place("Punjab, India"), month: "2023-11" },
  { question: "How much ice did Greenland lose?", place: place("West Greenland"), month: "2012-07" },
];
const REASON = { "no files": "Listed, but no files", "not listed for this": "Not listed for this place and month", "could not check": "NASA did not answer", files: "" };

function Row({ item }: { item: Item }) {
  const { check } = item;
  return (
    <li className={check.status.replaceAll(" ", "-")}>
      <i aria-hidden="true" />
      <span>
        <a href={`https://cmr.earthdata.nasa.gov/search/concepts/${item.id}.html`} target="_blank" rel="noreferrer">{item.title}</a>
        <small>{item.name}</small>
      </span>
      <b>{check.status === "files" ? `${check.files.toLocaleString("en-US")} ${check.files === 1 ? "file" : "files"}` : REASON[check.status]}</b>
    </li>
  );
}

function Answer({ found }: { found: Found }) {
  const { suggestions, known } = found;
  const blocked = [...found.blocked].sort((a, b) => Number(b.check.status === "no files") - Number(a.check.status === "no files"));
  const unanswered = blocked.length > 0 && blocked.every((b) => b.check.status === "could not check");
  if (!known) return <p className="note">None of these words are in NASA's dataset descriptions. Try words like rain, forest, ice or temperature.</p>;
  if (!suggestions.length && unanswered) return <p className="note">NASA's catalogue did not answer, so I cannot say if the files exist. Please try again in a minute.</p>;
  return (
    <>
      <h3>{suggestions.length ? "Files are there" : `Checked ${blocked.length} datasets and found no files for this place and month`}</h3>
      <ul className="answers">{suggestions.map((s) => <Row key={s.id} item={s} />)}</ul>
      {blocked.length > 0 && (
        <>
          <h3>Stopped before suggesting</h3>
          <ul className="answers">{blocked.slice(0, 3).map((b) => <Row key={b.id} item={b} />)}</ul>
          {blocked.length > 3 && (
            <details><summary>Show {blocked.length - 3} more</summary>
              <ul className="answers">{blocked.slice(3).map((b) => <Row key={b.id} item={b} />)}</ul>
            </details>
          )}
        </>
      )}
    </>
  );
}

export function TryIt() {
  const [ask, setAsk] = useState(EXAMPLES[0]);
  const [found, setFound] = useState<Found>();
  const [message, setMessage] = useState("");
  const running = useRef<AbortController>(null);
  const area = useRef<HTMLDivElement>(null);

  async function run(next: Ask) {
    running.current?.abort();
    const stop = (running.current = new AbortController());
    setFound(undefined);
    const question = next.question.trim();
    if (question.length < 3) return setMessage("Please write a question first, for example: how much rain fell?");
    if (!/^\d{4}-\d{2}$/.test(next.month) || next.month < FIRST || next.month > NOW) return setMessage(`Please choose a month from ${FIRST} to ${NOW}.`);
    setMessage("Searching, then asking NASA about the files");
    try {
      const search = await loadSearch();
      const answer = await find(search, question, data.places[next.place].box, next.month, stop.signal);
      if (stop.signal.aborted) return;
      setFound(answer);
      setMessage("");
    } catch {
      if (!stop.signal.aborted) setMessage("The search did not load. Please check your connection and press Find data again.");
    }
  }

  // The first example runs when the visitor reaches this part, so the page itself opens fast
  useEffect(() => {
    const seen = new IntersectionObserver(([e]) => { if (e.isIntersecting) { seen.disconnect(); if (!running.current) run(EXAMPLES[0]); } });
    seen.observe(area.current!);
    return () => { seen.disconnect(); running.current?.abort(); running.current = null; };
  }, []);

  function submit(e: FormEvent) { e.preventDefault(); run(ask); }
  return (
    <div ref={area} className="try">
      <div className="examples">
        {EXAMPLES.map((x) => (
          <button key={x.question} type="button" aria-pressed={x.question === ask.question} onClick={() => { setAsk(x); run(x); }}>{x.question}</button>
        ))}
      </div>
      <form className="choose" onSubmit={submit}>
        <label className="wide">Your question
          <input type="text" maxLength={LONGEST} value={ask.question} onChange={(e) => setAsk({ ...ask, question: e.target.value })} />
        </label>
        <label>Place
          <select value={ask.place} onChange={(e) => setAsk({ ...ask, place: Number(e.target.value) })}>
            {data.places.map((p, i) => <option key={p.name} value={i}>{p.name}</option>)}
          </select>
        </label>
        <label>Month
          <input type="month" min={FIRST} max={NOW} value={ask.month} onChange={(e) => setAsk({ ...ask, month: e.target.value })} />
        </label>
        <button type="submit">Find data</button>
      </form>
      <div aria-live="polite">
        {message && <p className="note">{message}</p>}
        {found && <Answer found={found} />}
      </div>
    </div>
  );
}
