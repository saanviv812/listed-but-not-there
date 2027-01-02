import { useEffect, useRef, useState, type FormEvent } from "react";
import saved from "../../results/first_answer.json";
import data from "../../results/live_check.json";
import allCountries from "./countries.json";
import { find, type Found, type Item } from "./find";
import { Icon } from "./Icon";
import { matches } from "./match";
import { outlines, type Files } from "./nasa";
import { aroundTheWorld, PlaceMap } from "./PlaceMap";
import { plain } from "./plain";
import { loadSearch } from "./search";

const FIRST = "1980-01", NOW = new Date().toISOString().slice(0, 7), LONGEST = 500;
const countries = allCountries.filter((c) => !data.places.some((p) => p.name === c.name));
const PLACES = [...data.places, ...countries];
const place = (name: string) => PLACES.findIndex((p) => p.name === name);
type Ask = { question: string; place: number; month: string };
type Asked = { question: string; box: number[]; month: string; place: string; when: string; saved?: Record<string, Files> };
const EXAMPLES: (Ask & { short: string })[] = [
  { short: "plants after the Kerala floods", question: "How green were the plants after the Kerala floods?", place: place("Kerala, India"), month: "2018-09" },
  { short: "smoke over Punjab", question: "Is there more smoke in the air when farmers burn crop stubble?", place: place("Punjab, India"), month: "2023-11" },
  { short: "dry soil in India", question: "How dry is the soil for crops?", place: place("India"), month: "2023-08" },
];
const words = (month: string) => { const [y, m] = month.split("-").map(Number); return new Date(y, m - 1).toLocaleString("en-US", { month: "long", year: "numeric" }); };
// The page opens with this saved answer, so that nobody waits. Pressing Search asks NASA again.
const OPENING: Asked = { question: saved.question, box: PLACES[EXAMPLES[0].place].box, month: saved.month, place: PLACES[EXAMPLES[0].place].name, when: words(saved.month), saved: saved.files as unknown as Record<string, Files> };
const SAVED_ON = new Date(saved.checked).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
const many = (n: number, one: string) => `${n.toLocaleString("en-US")} ${n === 1 ? one : `${one}s`}`;
const says = ({ check }: Item) => (check.status === "files" ? many(check.files, "file") : check.status === "no files" ? "No files" : check.status === "kept elsewhere" ? "Not counted" : "No answer");

// NASA's own search page for the same dataset, place and month, so that anyone can check the count
function atNasa(id: string, { box, month }: Asked) {
  const [year, m] = month.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  return `https://search.earthdata.nasa.gov/search/granules?p=${id}&sb[0]=${box.join(",")}&qt=${month}-01T00:00:00.000Z,${month}-${last}T23:59:59.999Z`;
}

type Group = { title: string; items: Item[]; show: number; chosen?: string; choose: (item: Item) => void };
function List({ title, items, show, chosen, choose }: Group) {
  const [all, setAll] = useState(false);
  if (!items.length) return null;
  return (
    <section className="group">
      <h2>{title}</h2>
      <ul>
        {(all ? items : items.slice(0, show)).map((item) => {
          const name = plain(item.title);
          return (
            <li key={item.id}>
              <button type="button" className={{ files: "", "kept elsewhere": "none kept" }[item.check.status as string] ?? "none"} aria-pressed={item.id === chosen} onClick={() => choose(item)}>
                <b>{says(item)}</b><span>{name}{name !== item.title && <small>{item.title}</small>}</span>
              </button>
            </li>
          );
        })}
      </ul>
      {items.length > show && <button type="button" className="link" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Show less" : `Show ${items.length - show} more`}</button>}
    </section>
  );
}

/** The map and the words under it, for the dataset that is chosen in the list. */
function Chosen({ item, asked }: { item: Item; asked: Asked }) {
  const [files, setFiles] = useState<Files | "no answer" | undefined>(asked.saved?.[item.id]);
  const { check } = item, has = check.status === "files";
  useEffect(() => {
    const stop = new AbortController();
    setFiles(asked.saved?.[item.id]);
    if (has && !asked.saved) outlines(item.id, asked.box, asked.month, stop.signal).then(setFiles, () => stop.signal.aborted || setFiles("no answer"));
    return () => stop.abort();
  }, [item.id, asked, has]);

  const shapes = typeof files === "object" ? files.outlines : [];
  const where = `${asked.place}, ${asked.when}`;
  let line = "";
  if (check.status === "no files") line = `NASA lists this dataset for ${where}, but its catalogue has no files for it.`;
  else if (check.status === "kept elsewhere" && item.id.includes("-LANCE")) line = "This is near real-time data. Its files are not in NASA's catalogue, and the data centre keeps them only for recent days.";
  else if (check.status === "kept elsewhere") line = "NASA's catalogue does not hold the files of this dataset, so I cannot count them. The listing has a link to a data centre, where you can look for them.";
  else if (!has) line = "NASA did not answer, so I cannot say if the files exist.";
  else if (!files) line = "Getting the outlines of the files.";
  else if (files === "no answer") line = "NASA counted the files, but did not send their outlines.";
  else if (!shapes.length) line = "NASA gives no outline for these files.";
  else if (aroundTheWorld(shapes, asked.box)) line = `Each file covers the whole world${files.days > 1 ? `, and they are from ${files.days} dates` : ""}. Green marks only ${asked.place}.`;
  else {
    const first = check.files > files.read ? `The map shows the first ${files.read} files. ` : "";
    line = `${first}Green shows the area of the files${files.days > 1 ? `, from ${files.days} dates` : ""}. The dashed box is ${asked.place}.`;
  }
  return (
    <figure className="chosen">
      <div className="frame">
        <PlaceMap box={asked.box} outlines={shapes} empty={!has} label={`Map of ${asked.place}. ${says(item)}. ${line}`} />
        <span className="count">{says(item)}</span>
      </div>
      <figcaption>
        <p>{line}</p>
        {check.status === "kept elsewhere"
          ? <a href={check.data_link} target="_blank" rel="noreferrer">Open the data centre</a>
          : <a href={atNasa(item.id, asked)} target="_blank" rel="noreferrer">{has ? "Open at NASA" : "Check at NASA"}</a>}
      </figcaption>
    </figure>
  );
}

function Answer({ found, asked }: { found: Found; asked: Asked }) {
  const { suggestions, blocked, known } = found;
  const empty = blocked.filter((b) => b.check.status === "no files"), silent = blocked.filter((b) => b.check.status === "could not check");
  const named = (s: Item) => matches(asked.question, `${plain(s.title)} ${s.title} ${s.name}`);
  const kept = blocked.filter((b) => b.check.status === "kept elsewhere" && named(b));
  const close = suggestions.filter(named);
  const others = suggestions.filter((s) => !close.includes(s));
  const outside = blocked.filter((b) => b.check.status === "not listed for this").length;
  const [chosen, setChosen] = useState<Item | undefined>(close[0] ?? others[0] ?? kept[0] ?? empty[0]);
  const list = { chosen: chosen?.id, choose: setChosen };
  if (!known) return <p className="message">None of these words are in NASA's dataset descriptions. Try words like rain, forest, ice or temperature.</p>;
  if (!suggestions.length && silent.length) return <p className="message">NASA's catalogue did not answer, so I cannot say if the files exist. Please try again in a minute.</p>;
  if (!chosen) return <p className="message">None of the {blocked.length} datasets I checked covers {asked.place} in {asked.when}. Try another month or place.</p>;
  return (
    <div className="answer">
      <div>
        {!suggestions.length && <p>I checked {blocked.length} datasets. NASA's catalogue has no files for {asked.place} in {asked.when}.</p>}
        {silent.length > 0 && <p className="partly">NASA did not answer for {many(silent.length, "dataset")}, so this list is not complete. Press Search to try again.</p>}
        {suggestions.length > 0 && !close.length && <p>No dataset with your words in its name has files here. Similar studies used these, so they may not answer your question.</p>}
        <List title="Has files" items={close} show={3} {...list} />
        <List title={close.length ? "Also used in similar studies" : "Used in similar studies"} items={others} show={close.length ? 1 : 3} {...list} />
        <List title="Listed, but no files" items={empty} show={2} {...list} />
        <List title="Kept at a data centre, not counted" items={kept} show={1} {...list} />
        {outside > 0 && <p className="note">{many(outside, "other dataset")} {outside === 1 ? "is" : "are"} not listed by NASA for this place and month.</p>}
        {asked.saved && <p className="note">Saved answer from {SAVED_ON}. Press Search to count again.</p>}
      </div>
      <Chosen item={chosen} asked={asked} />
    </div>
  );
}

export function Finder() {
  const [ask, setAsk] = useState<Ask>(EXAMPLES[0]);
  const [asked, setAsked] = useState<Asked>(OPENING);
  const [found, setFound] = useState<Found | undefined>(saved.found as Found);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const running = useRef<AbortController>(null);

  async function run(next: Ask) {
    running.current?.abort();
    const stop = (running.current = new AbortController());
    setBusy(false);
    setFound(undefined);
    const question = next.question.trim();
    if (question.length < 3) return setMessage("Please write a question first, for example: how much rain fell?");
    if (!/^\d{4}-\d{2}$/.test(next.month) || next.month < FIRST || next.month > NOW) return setMessage(`Please choose a month from ${words(FIRST)} to ${words(NOW)}.`);
    setMessage("Counting the files at NASA");
    setBusy(true);
    try {
      const { box, name } = PLACES[next.place];
      const answer = await find(await loadSearch(), question, box, next.month, stop.signal);
      if (stop.signal.aborted) return;
      setAsked({ question, box, month: next.month, place: name, when: words(next.month) });
      setFound(answer);
      setMessage("");
    } catch {
      if (!stop.signal.aborted) setMessage("The search did not load. Please check your connection and press Search again.");
    }
    if (!stop.signal.aborted) setBusy(false);
  }

  useEffect(() => () => running.current?.abort(), []);
  // The search files are 5 MB, so they load when the visitor comes to the form
  const prepare = () => { loadSearch().catch(() => {}); };

  const edited = ask.question.trim() !== asked.question || PLACES[ask.place].name !== asked.place || words(ask.month || FIRST) !== asked.when;
  function submit(e: FormEvent) { e.preventDefault(); run(ask); }
  return (
    <div id="search" onPointerEnter={prepare} onFocus={prepare}>
      <form className="ask" role="search" noValidate onSubmit={submit}>
        <label>What do you want to study?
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
        <button type="submit" className="button main"><Icon name="search" />{busy ? "Searching" : "Search"}</button>
      </form>
      <div className="examples">
        Examples: {EXAMPLES.map((x, i) => <span key={x.short}>{["", ", ", " and "][i]}<button type="button" onClick={() => { setAsk(x); run(x); }}>{x.short}</button></span>)}
      </div>
      <div className={found && edited ? "answers old" : "answers"} aria-live="polite" aria-busy={busy}>
        {message && (busy ? <><p className="note">{message}</p><div className="answer waiting" aria-hidden="true"><div>{[0, 1, 2, 3, 4].map((i) => <i key={i} />)}</div><i className="frame" /></div></> : <p className="message">{message}</p>)}
        {found && edited && <p className="note">This is the answer for {asked.place}, {asked.when}. Press Search to update it.</p>}
        {found && <Answer key={asked.question + asked.place + asked.when} found={found} asked={asked} />}
      </div>
    </div>
  );
}
