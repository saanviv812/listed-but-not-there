import type { ReactNode } from "react";
import { ResponsiveBar } from "@nivo/bar";
import final from "../../results/final_search.json";
import guardrail from "../../results/guardrail.json";
import { DEEP, INK, KEPT, OFF, OTHER } from "./colours";

type Card = { title: string; note: string; source: string; head: string[]; rows: (string | number)[][]; colours?: [string, string][]; children: ReactNode };
function Chart({ title, note, source, head, rows, colours, children }: Card) {
  return (
    <figure className="chart">
      <figcaption><h3>{title}</h3><p>{note}</p></figcaption>
      {colours && <div className="key">{colours.map(([name, c]) => <span key={name}><i style={{ "--c": c } as React.CSSProperties} />{name}</span>)}</div>}
      <div className="plot">{children}</div>
      <p className="source">{source}</p>
      <details><summary>See the numbers as a table</summary><div><table>
        <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r) => <tr key={r[0]}>{r.map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody>
      </table></div></details>
    </figure>
  );
}

const before = guardrail.without_guardrail, after = guardrail.with_guardrail;
const PARTS = [
  { id: "a", label: "Files are there", value: before.files, color: DEEP },
  { id: "b", label: "Listed, but no files", value: before.no_files, color: OTHER },
  { id: "d", label: "Kept at a data centre, not counted", value: before.kept_elsewhere, color: KEPT },
  { id: "c", label: "Does not cover this place or month", value: before.not_listed_for_this, color: OFF },
];
// Filled column by column, ten in each. Own SVG: the chart library took seconds on a slow phone for these 382 squares.
const Squares = ({ parts, label }: { parts: typeof PARTS; label: string }) => (
  <svg className="squares" viewBox="0 0 200 100" role="img" aria-label={label}>
    {parts.flatMap((p) => Array<string>(p.value).fill(p.color)).map((color, i) => (
      <rect key={i} x={Math.floor(i / 10) * 10 + 0.7} y={(i % 10) * 10 + 0.7} width="8.6" height="8.6" rx="1.4" fill={color} />
    ))}
  </svg>
);

export const Suggestions = () => (
  <Chart title={`Without the check, ${before.files} of ${before.suggestions} suggestions had files`}
    note="Each small square is one suggested dataset, for one place and one month. The right side is not 200, because some questions had fewer than five datasets with files." colours={PARTS.map((p) => [`${p.label}: ${p.value}`, p.color])}
    source="40 practice questions, first five suggestions each. A script chose the place and month. NASA's catalogue, 30 December 2026."
    head={["Suggestions", "Without the check", "With the check"]}
    rows={[[PARTS[0].label, before.files, after.recounted_with_files], [PARTS[1].label, before.no_files, after.recounted_no_files], [PARTS[2].label, before.kept_elsewhere, 0], [PARTS[3].label, before.not_listed_for_this, 0], ["All", before.suggestions, after.suggestions]]}>
    <div className="pair">
      <div><p><b className="title">{before.files} of {before.suggestions}</b>without the check</p>
        <Squares parts={PARTS} label={`${before.files} had files, ${before.no_files} had none, ${before.kept_elsewhere} were kept at a data centre, ${before.not_listed_for_this} did not cover the place or month`} /></div>
      <div><p><b className="title">{after.recounted_with_files} of {after.suggestions}</b>with the check</p>
        <Squares parts={[{ ...PARTS[0], value: after.recounted_with_files }]} label={`${after.suggestions} suggestions, all with files`} /></div>
    </div>
  </Chart>
);

const share = (x: number) => Math.round(x * 1000) / 10;
const WAYS = ([["Learning from old questions", "live page, no embeddings"], ["Same ten for everyone", "ten popular datasets"], ["Matching words", "keywords"]] as const)
  .map(([way, key]) => ({ way, found: share(final.methods[key].recall_at_10), range: final.methods[key].range.map(share).join(" to ") }));

export function Found() {
  const phone = matchMedia("(max-width: 640px)").matches;
  return (
    <Chart title="Learning from old questions worked best" note="Share of the right datasets found in the first ten suggestions, before the file check."
      source="4,234 test questions from NASA-EO-Bench. Right means used in the research paper behind the question." head={["Way of searching", "Found", "95% range"]}
      rows={WAYS.map((w) => [w.way, `${w.found.toFixed(1)}%`, `${w.range}%`])}>
      <div className="ways" role="img" aria-label={WAYS.map((w) => `${w.way}: ${w.found.toFixed(1)}%`).join(", ")}>
        <ResponsiveBar data={[...WAYS].reverse()} keys={["found"]} indexBy="way" layout="horizontal" margin={{ left: phone ? 118 : 204, right: 56, top: 0, bottom: 0 }} padding={0.6}
          valueScale={{ type: "linear", min: 0, max: 50 }} colors={({ indexValue }) => (indexValue === WAYS[0].way ? DEEP : OTHER)} borderRadius={0} animate={false}
          enableGridX={false} enableGridY={false} axisBottom={null} enableLabel={false} enableTotals totalsOffset={10} valueFormat={(v) => `${v.toFixed(1)}%`}
          axisLeft={{ tickSize: 0, tickPadding: 14, renderTick: (t) => <text x={phone ? t.x - 118 : t.x - 204} y={t.y} dy="0.32em" style={{ fontSize: phone ? 13 : 14, fill: INK }}>{phone ? String(t.value).replace("Learning from old", "Old").replace("Same ten for everyone", "Same ten for all") : t.value}</text> }}
          theme={{ text: { fontFamily: '"Google Sans Flex Variable", sans-serif', fontSize: 14, fill: INK }, labels: { text: { fontSize: 14, fontWeight: 500, fill: INK } } }}
          tooltip={() => null} />
      </div>
    </Chart>
  );
}
