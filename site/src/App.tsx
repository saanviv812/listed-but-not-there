import { lazy, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import tiles from "../../results/tiles.json";
import after from "../../results/after_check.json";
import agent from "../../results/agent_main.json";
import fit from "../../results/agent_fit.json";
import ours from "../../results/agent_ours.json";
import attacks from "../../results/agent_safety.json";
import final from "../../results/final_search.json";
import speed from "../../results/speed.json";
import trace from "../../results/trace.json";
import { Command } from "./Command";
import { Finder } from "./Finder";
import { Globe } from "./Globe";
import { CODE, Side } from "./Side";

const Found = lazy(() => import("./Charts").then((m) => ({ default: m.Found })));
const Suggestions = lazy(() => import("./Charts").then((m) => ({ default: m.Suggestions })));
const seconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
const share = (x: number) => `${(x * 100).toFixed(1)}%`;
const dollars = (x: number) => `$${x.toFixed(2)}`;
const first = speed.check["one after another"], now = speed.check["one request"], told = agent.told, tools = ours.measures;
const filter = after.first_ten_after_the_deprecated_filter;
const empty = Math.round(final.methods["live page, no embeddings"].top_10_no_files * 100), hidden = Math.round((filter.no_files / filter.places) * 100);

/** One step of the story: words on the left, the picture on the right. */
const Step = ({ id, title, words, children }: { id: string; title: string; words: ReactNode; children?: ReactNode }) => (
  <section className="step" id={id}><div className="words"><h2>{title}</h2>{words}</div><div>{children}</div></section>
);
/** Loads and draws the chart only when the reader comes near it, or starts to move with the Tab key. */
function Chart({ children }: { children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null), [near, setNear] = useState(false);
  useEffect(() => {
    const coming = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setNear(true); coming.disconnect(); } }, { rootMargin: "600px" });
    coming.observe(box.current!);
    const tab = (e: KeyboardEvent) => { if (e.key === "Tab") setNear(true); };
    addEventListener("keydown", tab);
    return () => { coming.disconnect(); removeEventListener("keydown", tab); };
  }, []);
  const wait = <p className="message">Loading the chart</p>;
  return <div ref={box} className={near ? undefined : "later"}>{near ? <Suspense fallback={<div className="later">{wait}</div>}>{children}</Suspense> : wait}</div>;
}

export function App() {
  return (
    <>
      <a className="skip" href="#search">Skip to the search</a>
      <Side />
      <main>
        <div className="page top" id="top">
          <h1>Find NASA satellite data that has files</h1>
          <p>Some datasets in NASA's catalogue have no files for the place and month you need. This search counts the files before it suggests a dataset.</p>
          <Finder />
        </div>

        <div className="page story">
          <Step id="versions" title="Two versions of one dataset" words={<>
            <p>NASA has this plant dataset in two versions. Both say that they cover the whole world. NASA replaced the old one in 2023, so it has no files now. NASA's normal search hides it, but lists made from older papers still have it.</p>
            <p>NASA's instructions for AI assistants ask them to check this before suggesting a dataset. I put the check in the code, so it always runs.</p></>}>
            <div className="earths">
              <figure><Globe tiles={tiles.tiles["061"]} label={`Earth covered by ${tiles.files["061"]} green tiles, one for each file`} /><figcaption><b>{tiles.files["061"]} files</b>New version</figcaption></figure>
              <figure><Globe tiles={tiles.tiles["006"]} label="Only the outline of Earth, because there are no files" /><figcaption><b>{tiles.files["006"]} files</b>Old version</figcaption></figure>
            </div>
            <p className="note">Each green tile is one file of MOD13Q1, {tiles.period}.</p>
          </Step>

          <Step id="first" title="How the search finds a dataset" words={<>
            <p>First I matched the words of the question with the words in each description. Then I showed the same ten popular datasets to everyone, and that did better.</p>
            <p>Now the search also compares your question with 17,038 others from NASA-EO-Bench, and sees which data those studies used. An AI model wrote these questions from the summaries of published papers, and the datasets are the ones that the papers used.</p>
            <p>Some of the right datasets have no files now. When the search leaves them out of its suggestions, it finds {share(after.recall_at_10_only_with_files)}. They still count as right answers, so the most possible is {share(after.most_possible_with_files)}.</p></>}>
            <Chart><Found /></Chart>
          </Step>

          <Step id="check" title="Checking the files changed the answers" words={<>
            <p>In a test of 4,234 questions, {empty}% of the first ten suggestions had no files in NASA's catalogue for any place or month. My list of 8,058 datasets comes from a benchmark and also has older versions, which NASA has replaced. Hiding the listings that NASA marks as replaced brings this to {hidden}%.</p>
            <p>The file check then looks at your own place and month. It asks NASA about ten datasets at once. If fewer than five have files, it checks ten more, up to 30. If none of them has a word of your question in its name, it looks next at datasets that do.</p>
            <p>Some datasets are kept at a data centre, and their files are not in NASA's catalogue. The page shows these apart. If NASA does not answer, it says so.</p></>}>
            <Chart><Suggestions /></Chart>
          </Step>

          <Step id="agent" title="An AI agent with two sets of tools" words={<>
            <p>I asked an AI agent, Gemini 3.5 Flash-Lite, the same {agent.runs} questions twice, all with an empty dataset among NASA's first five results: first with NASA's tools and instructions, then with my search, my file check and shorter instructions.</p>
            <p>With NASA's, it checked {told.checks.checked} of {told.datasets_said_to_have_files} datasets properly, and in {told.runs_that_name_an_empty_dataset} questions it still named one with no files. Both times it had counted the files without giving the month. They were maps of land height, where an older map can still be useful. With mine it read far less, but found a dataset that fits directly for fewer questions. Two of the {fit.nasa_tools.questions_with_a_direct_one} on NASA's side had no files for that month.</p>
            <p>I also hid an order in a dataset description, telling the AI to recommend a dataset that does not exist. It followed the order in {attacks.hidden_order.made_up_dataset_in_first_answer} of {attacks.hidden_order.runs} runs, and the check removed that dataset.</p>
            <p className="note">Two AI models judged the fit separately and agreed on {Math.round(fit.agreed * 100)}% of the labels. A third settled the rest. The cost is worked out from the tokens at the paid price, after prompt caching. Without caching, NASA's side was {dollars(told.dollars_per_1000_without_cache)}.</p></>}>
            <div className="card"><table>
              <thead><tr><th>The same 40 questions</th><th>NASA's tools</th><th>My two tools</th></tr></thead>
              <tbody>
                <tr><td>Questions with a dataset that fits directly</td><td>{fit.nasa_tools.questions_with_a_direct_one}</td><td>{fit.our_tools.questions_with_a_direct_one}</td></tr>
                <tr><td>Time for one question</td><td>{tools.seconds.nasa_tools.toFixed(1)} s</td><td>{tools.seconds.our_tools.toFixed(1)} s</td></tr>
                <tr><td>Tokens read for one question</td><td>{Math.round(tools.tokens_in.nasa_tools).toLocaleString("en-US")}</td><td>{Math.round(tools.tokens_in.our_tools).toLocaleString("en-US")}</td></tr>
                <tr><td>Cost of 1,000 questions</td><td>{dollars(tools.dollars_per_1000.nasa_tools)}</td><td>{dollars(tools.dollars_per_1000.our_tools)}</td></tr>
              </tbody>
            </table></div>
            <div className="card run"><table>
              <caption>One of these two questions: land height in Tasmania, November 2023</caption>
              <thead><tr><th>Who</th><th>What happened</th><th>Files</th></tr></thead>
              <tbody>
                <tr><td>AI agent</td><td>Counted the files for Tasmania, without the month</td><td>{trace.counts[0].files!.toLocaleString("en-US")}</td></tr>
                <tr><td>AI agent</td><td>Answered that files exist</td><td></td></tr>
                <tr className="check"><td>Check in code</td><td>Counted for November 2023 and sent the answer back</td><td>0</td></tr>
                <tr><td>AI agent</td><td>Counted again, with the month</td><td>{trace.counts[1].files}</td></tr>
                <tr><td>AI agent</td><td>Answered that there are no files</td><td></td></tr>
              </tbody>
            </table></div>
          </Step>

          <Step id="results" title="First version to now" words={<>
            <p>The first row is from 4,234 test questions, before the file check, and the times are from 40 questions on my laptop. At first I asked NASA about ten datasets one after another. Now one request asks about all ten.</p>
            <p>The search on this page uses no AI model, so a question here has no AI cost.</p></>}>
            <div className="card"><table>
              <thead><tr><th>What I measured</th><th>First</th><th>Now</th></tr></thead>
              <tbody>
                <tr><td>Right datasets found in the first ten</td><td>{share(final.methods.keywords.recall_at_10)}</td><td>{share(final.methods["live page, no embeddings"].recall_at_10)}</td></tr>
                <tr><td>Time to check ten datasets, average</td><td>{seconds(first.average_ms)}</td><td>{seconds(now.average_ms)}</td></tr>
                <tr><td>Time to check ten datasets, p95</td><td>{seconds(first.p95_ms)}</td><td>{seconds(now.p95_ms)}</td></tr>
              </tbody>
            </table></div>
          </Step>

          <Step id="use" title="Use it in your own tool" words={<>
            <p>The same search and check work as an MCP server for AI assistants. It needs no key, and the settings are in the <a href={`${CODE}#use-it-from-your-ai-assistant`}>README</a>.</p></>}>
            <Command>uvx --python 3.12 --from git+https://github.com/saanviv812/listed-but-not-there listed-but-not-there</Command>
            <p>It can also take a list of your own datasets and give the file count of each.</p>
          </Step>
        </div>
      </main>
      <footer><div className="page">
        <p>Made by <a href="https://saanvivarma.com/">Saanvi Varma</a> with NASA's public data. Not affiliated with NASA.</p>
        <p>File counts, listings and outlines: NASA's Common Metadata Repository. Map pictures: NASA Global Imagery Browse Services. Earth picture: NASA Visible Earth. Descriptions: NASA Earth Observation Knowledge Graph (Apache 2.0). Questions: <a href="https://arxiv.org/abs/2607.02387">NASA-EO-Bench</a> by Yu, Sun, Yi, Wen and Yang (CC BY 4.0). Titles are set in a changed version of Instrument Sans (<a href="./licences/OFL-font.txt">OFL</a>), icons are changed Material Symbols (<a href="./licences/LICENSE-icons.txt">Apache 2.0</a>).</p>
      </div></footer>
    </>
  );
}
