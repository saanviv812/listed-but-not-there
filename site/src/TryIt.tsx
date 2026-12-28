import { useEffect, useRef, useState, type FormEvent } from "react";
import data from "../../results/live_check.json";
import countries from "./countries.json";
import { find, type Found, type Item } from "./find";
import { matches } from "./match";
import { plain } from "./plain";
import { loadSearch } from "./search";

const FIRST = "1980-01", NOW = new Date().toISOString().slice(0, 7), LONGEST = 500;
const PLACES = [...data.places, ...countries];
const place = (name: string) => PLACES.findIndex((p) => p.name === name);

// NASA's own search page, opened for the same dataset, place and month, so the visitor can see the files or that there are none
function atNasa(id: string, { box, month }: Asked) {
  const [year, m] = month.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  return `https://search.earthdata.nasa.gov/search/granules?p=${id}&sb[0]=${box.join(",")}&qt=${month}-01T00:00:00.000Z,${month}-${last}T23:59:59.999Z`;
}
type Asked = { question: string; box: number[]; month: string; where: string };
type Ask = { question: string; place: number; month: string };
const EXAMPLES: (Ask & { short: string })[] = [
  { short: "Plants after the Kerala floods", question: "How green were the plants after the Kerala floods?", place: place("Kerala, India"), month: "2018-09" },
  { short: "Smoke over Punjab", question: "Is there more smoke in the air when farmers burn crop stubble?", place: place("Punjab, India"), month: "2023-11" },
  { short: "Ice loss in Greenland", question: "How much ice did Greenland lose?", place: place("West Greenland"), month: "2012-07" },
];
const files = (n: number) => `${n.toLocaleString("en-US")} ${n === 1 ? "file" : "files"}`;

function Card({ item, asked }: { item: Item; asked: Asked }) {
  const { check } = item;
  const name = plain(item.title);
  return (
    <li className={check.status === "files" ? "card there" : "card"}>
      <h4>{name}</h4>
      {name !== item.title && <p>{item.title}</p>}
      <div>
        <b><i aria-hidden="true" />{check.status === "files" ? files(check.files) : check.status === "no files" ? "0 files" : "NASA did not answer"}</b>
        <a href={atNasa(item.id, asked)} target="_blank" rel="noreferrer" aria-label={`${name}: see it at NASA`}>{check.status === "files" ? "See the files at NASA" : "Check at NASA"}</a>
      </div>
    </li>
  );
}

function Answer({ found, asked }: { found: Found; asked: Asked }) {
  const { where } = asked;
  const { suggestions, blocked, known } = found;
  const empty = blocked.filter((b) => b.check.status === "no files");
  const unanswered = blocked.filter((b) => b.check.status === "could not check");
  const close = suggestions.filter((s) => matches(asked.question, `${plain(s.title)} ${s.title}`));
  const others = suggestions.filter((s) => !close.includes(s));
  const elsewhere = blocked.length - empty.length - unanswered.length;
  if (!known) return <p className="note">None of these words are in NASA's dataset descriptions. Try words like rain, forest, ice or temperature.</p>;
  if (!suggestions.length && unanswered.length) return <p className="note">NASA's catalogue did not answer, so I cannot say if the files exist. Please try again in a minute.</p>;
  return (
    <div className="answer">
      {!suggestions.length && <><h3>Nothing to suggest</h3><p>I checked {blocked.length} datasets. None has files for {where}. Try another month or place.</p></>}
      {close.length > 0 && (
        <>
          <h3>Matches your words</h3>
          <p>NASA has files for {where}.</p>
          <ul className="cards">{close.map((s) => <Card key={s.id} item={s} asked={asked} />)}</ul>
        </>
      )}
      {others.length > 0 && (
        <>
          <h3>{close.length ? "Often used with it" : "No name matches your words"}</h3>
          <p>{close.length ? "Scientists with similar questions used these too. They also have files." : `These were used for the most similar old questions, so please check if they fit. They have files for ${where}.`}</p>
          <ul className="cards">{others.slice(0, 2).map((s) => <Card key={s.id} item={s} asked={asked} />)}</ul>
          {others.length > 2 && <details><summary>See {others.length - 2} more</summary><ul className="cards">{others.slice(2).map((s) => <Card key={s.id} item={s} asked={asked} />)}</ul></details>}
        </>
      )}
      {empty.length > 0 && (
        <>
          <h3>I stopped these</h3>
          <p>NASA lists them for {where}, but there is nothing to download.</p>
          <ul className="cards">{empty.slice(0, 2).map((b) => <Card key={b.id} item={b} asked={asked} />)}</ul>
          {empty.length > 2 && <details><summary>See {empty.length - 2} more</summary><ul className="cards">{empty.slice(2).map((b) => <Card key={b.id} item={b} asked={asked} />)}</ul></details>}
        </>
      )}
      {elsewhere > 0 && <p className="fine">{elsewhere} more {elsewhere === 1 ? "was" : "were"} left out because {elsewhere === 1 ? "it does" : "they do"} not cover this place and month.</p>}
    </div>
  );
}

export function TryIt() {
  const [ask, setAsk] = useState<Ask>(EXAMPLES[0]);
  const [asked, setAsked] = useState<Asked>();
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
    setMessage("Asking NASA");
    try {
      const search = await loadSearch();
      const answer = await find(search, question, PLACES[next.place].box, next.month, stop.signal);
      if (stop.signal.aborted) return;
      const [year, month] = next.month.split("-").map(Number);
      setAsked({ question, box: PLACES[next.place].box, month: next.month, where: `${PLACES[next.place].name}, ${new Date(year, month - 1).toLocaleString("en-US", { month: "long", year: "numeric" })}` });
      setFound(answer);
      setMessage("");
    } catch {
      if (!stop.signal.aborted) setMessage("The search did not load. Please check your connection and press Search again.");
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
      <div className="chips">
        {EXAMPLES.map((x) => (
          <button key={x.short} type="button" className="chip" aria-pressed={x.question === ask.question} onClick={() => { setAsk(x); run(x); }}>{x.short}</button>
        ))}
      </div>
      <form onSubmit={submit}>
        <label className="wide">Your question
          <input type="text" maxLength={LONGEST} value={ask.question} placeholder="How much rain fell?" onChange={(e) => setAsk({ ...ask, question: e.target.value })} />
        </label>
        <label>Where?
          <select value={ask.place} onChange={(e) => setAsk({ ...ask, place: Number(e.target.value) })}>
            <optgroup label="Regions">{data.places.map((p, i) => <option key={p.name} value={i}>{p.name}</option>)}</optgroup>
            <optgroup label="Countries">{countries.map((c, i) => <option key={c.name} value={data.places.length + i}>{c.name}</option>)}</optgroup>
          </select>
        </label>
        <label>When?
          <input type="month" min={FIRST} max={NOW} value={ask.month} onChange={(e) => setAsk({ ...ask, month: e.target.value })} />
        </label>
        <button type="submit" className="primary">Search</button>
      </form>
      <div aria-live="polite">
        {message && <p className="note">{message}</p>}
        {found && asked && <Answer found={found} asked={asked} />}
      </div>
    </div>
  );
}
