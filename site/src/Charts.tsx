import { ResponsiveBar } from "@nivo/bar";
import { ResponsiveWaffle } from "@nivo/waffle";
import guardrail from "../../results/guardrail.json";
import final from "../../results/final_search.json";
import { EMPTY, FILES, GREEN, GREY, INK, QUIET } from "./colours";

const font = 'system-ui, -apple-system, "Inter Variable", sans-serif';
const before = guardrail.without_guardrail, after = guardrail.with_guardrail;

function Squares({ parts, label }: { parts: { id: string; label: string; value: number; color: string }[]; label: string }) {
  return (
    <div className="squares" role="img" aria-label={label}>
      <ResponsiveWaffle
        data={parts} total={before.suggestions} rows={10} columns={20} padding={3} fillDirection="right" borderRadius={3}
        colors={{ datum: "color" }} emptyColor="#173443" emptyOpacity={1} motionConfig="gentle"
        tooltip={({ data }) => <span className="tip">{data.label}: {data.value}</span>}
      />
    </div>
  );
}

export function Suggestions() {
  const bad = before.no_files + before.not_listed_for_this;
  return (
    <div className="pair">
      <section>
        <h3>Without the check</h3>
        <p><b className="big">{bad} of {before.suggestions}</b> had nothing for that place and month</p>
        <Squares label={`${before.files} had files, ${before.no_files} were listed but empty, ${before.not_listed_for_this} did not cover the place or month`} parts={[
          { id: "a", label: "Files are there", value: before.files, color: FILES },
          { id: "b", label: "Listed, but empty", value: before.no_files, color: EMPTY },
          { id: "c", label: "Does not cover this place or month", value: before.not_listed_for_this, color: QUIET }]} />
      </section>
      <section>
        <h3>With the check</h3>
        <p><b className="big">{after.recounted_with_files} of {after.suggestions}</b> had files, counted a second time</p>
        <Squares label={`${after.recounted_with_files} suggestions, all with files`} parts={[
          { id: "a", label: "Files are there", value: after.recounted_with_files, color: FILES }]} />
      </section>
      <ul className="legend">
        <li><i style={{ background: FILES }} />Files are there</li>
        <li><i style={{ background: EMPTY }} />Listed, but empty ({before.no_files})</li>
        <li><i style={{ background: QUIET }} />Does not cover this place or month ({before.not_listed_for_this})</li>
      </ul>
    </div>
  );
}

const share = (x: number) => Math.round(x * 1000) / 10;
const BARS = [
  { way: "My search", found: share(final.methods["live page, no embeddings"].recall_at_10) },
  { way: "Same ten for all", found: share(final.methods["ten popular datasets"].recall_at_10) },
  { way: "Matching words", found: share(final.methods.keywords.recall_at_10) },
];

export function Found() {
  return (
    <div className="bars" role="img" aria-label={BARS.map((b) => `${b.way}: ${b.found}%`).join(", ")}>
      <ResponsiveBar
        data={BARS} keys={["found"]} indexBy="way" layout="horizontal" margin={{ left: 138, right: 62, top: 0, bottom: 0 }} padding={0.42}
        valueScale={{ type: "linear", min: 0, max: 52 }} colors={({ indexValue }) => (indexValue === "My search" ? GREEN : GREY)} borderRadius={4}
        enableGridX={false} enableGridY={false} axisBottom={null} axisLeft={{ tickSize: 0, tickPadding: 14 }}
        enableLabel={false} enableTotals totalsOffset={12} valueFormat={(v) => `${v}%`}
        theme={{ text: { fontFamily: font, fontSize: 16, fill: INK }, axis: { ticks: { text: { fontSize: 15, fill: INK } } }, labels: { text: { fontSize: 17, fontWeight: 600 } } }}
        tooltip={({ indexValue, formattedValue }) => <span className="tip">{indexValue}: {formattedValue}</span>}
      />
    </div>
  );
}
