import { lazy, Suspense } from "react";
import tiles from "../../results/tiles.json";
import after from "../../results/after_check.json";
import final from "../../results/final_search.json";
import speed from "../../results/speed.json";
import { Globe } from "./Globe";
import { TryIt } from "./TryIt";

const Found = lazy(() => import("./Charts").then((m) => ({ default: m.Found })));
const Suggestions = lazy(() => import("./Charts").then((m) => ({ default: m.Suggestions })));
const CODE = "https://github.com/saanviv812/listed-but-not-there";
const seconds = (ms: number) => (ms / 1000).toFixed(1);
const slow = seconds(speed.check["one after another"].average_ms), fast = seconds(speed.check["one request"].average_ms);

const withFiles = (after.recall_at_10_only_with_files * 100).toFixed(1);
const hidden = Math.round((after.first_ten_after_the_deprecated_filter.no_files / after.first_ten_after_the_deprecated_filter.places) * 100);
const empty = Math.round(final.methods["live page, no embeddings"].top_10_no_files * 100);

const STEPS = [
  ["You ask", "Write your question in normal words, with a place and a month."],
  ["It searches", "It looks through 8,058 NASA datasets, and at which ones earlier scientists used for similar questions."],
  ["It asks NASA", "For the best ten, it asks NASA's catalogue how many files exist for your place and month."],
  ["You see what exists", "A dataset with no files is never suggested. If fewer than five are left, it checks the next ten, up to 30 in all."],
];

export function App() {
  return (
    <>
      <nav>
        <a href="#top">Listed but not there</a>
        <span><a href="#try">Try it</a><a href="#how">How it works</a><a href="#results">Results</a><a href={CODE}>Code</a></span>
      </nav>
      <main id="top">
        <header className="tile dark">
          <h1>Find NASA data that is really there</h1>
          <p className="lead">NASA shares satellite data that anyone can use to study floods, forests or heat. But some of the data it lists has no files. This search checks before it suggests.</p>
          <p className="actions"><a className="primary" href="#try">Try it</a><a className="ghost" href="#how">How it works</a></p>
          <p className="example">Here is one NASA dataset about plants, in two versions. NASA lists both as covering the whole world.</p>
          <div className="pair globes">
            <figure>
              <Globe tiles={tiles.tiles["061"]} label={`Earth covered by ${tiles.files["061"]} green tiles, one for each file`} />
              <figcaption><b>New version: {tiles.files["061"]} files</b>Each green tile is one file you can use.</figcaption>
            </figure>
            <figure>
              <Globe tiles={tiles.tiles["006"]} label="An empty wire frame of Earth, because there are no files" />
              <figcaption><b>Old version: {tiles.files["006"]} files</b>Replaced, but older research still points to it. Nothing to download.</figcaption>
            </figure>
          </div>
          <p className="fine">Dataset MOD13Q1, versions 061 and 006, for {tiles.period}.</p>
        </header>

        <section className="tile soft" id="try">
          <h2>What do you want to study?</h2>
          <p className="lead">Pick an example or write your own. The file counts come live from NASA.</p>
          <TryIt />
        </section>

        <section className="tile white" id="how">
          <h2>How it works</h2>
          <ol className="steps">{STEPS.map(([title, text]) => <li key={title}><h3>{title}</h3><p>{text}</p></li>)}</ol>
        </section>

        <section className="tile dark" id="results">
          <h2>Why the check matters</h2>
          <p className="lead">A person can open one listing and see that it is empty. An AI assistant can suggest many without opening any. NASA's own guide for AI tools warns about this. So I tested 40 practice questions, five suggestions each. One square is one suggestion.</p>
          <Suspense fallback={<div className="wait" />}><Suggestions /></Suspense>
          <p className="fine">A script chose the place and month for each question. I counted the files of all 182 a second time. With the check, some questions had fewer than five suggestions. In a bigger test of 4,234 questions, {empty}% of the first ten suggestions had no files for any place or month. Hiding the listings that NASA marks as replaced brings that down to {hidden}%, but only the file check knows about your place and month.</p>
        </section>

        <section className="tile soft">
          <h2>What earlier scientists used was the best clue</h2>
          <p className="lead">Matching the words of a question found few of the right datasets. Showing everyone the same ten popular ones did better. So my search also learns from 17,038 old research questions.</p>
          <Suspense fallback={<div className="wait" />}><Found /></Suspense>
          <p className="fine">Share of the right datasets, the ones used in the research paper behind each question, found in the first ten suggestions, on 4,234 test questions that were kept aside until the search was finished. They come from a public benchmark, whose paper reports 42.8% for its best trained method. All of these are before the file check. Counting only datasets that have files, my search finds {withFiles}%.</p>
        </section>

        <section className="tile white">
          <h2>{slow} seconds became {fast}</h2>
          <p className="lead">First I asked NASA about ten datasets one after another. Now I ask about all ten in one request. That is the average of 40 questions on my laptop.</p>
          <p className="actions"><a className="primary" href={CODE}>See the code</a></p>
        </section>
      </main>
      <footer>
        <p>The listings and file counts come from NASA's Common Metadata Repository. The dataset descriptions come from the NASA Earth Observation Knowledge Graph (Apache 2.0) and the questions from <a href="https://arxiv.org/abs/2607.02387">NASA-EO-Bench</a> by Yu, Sun, Yi, Wen and Yang (CC BY 4.0). Earth picture: NASA Visible Earth.</p>
        <p>Built by <a href="https://github.com/saanviv812">Saanvi Varma</a>. An independent student project that uses NASA's public data. Old versions are often emptied after a new one replaces them.</p>
      </footer>
    </>
  );
}
