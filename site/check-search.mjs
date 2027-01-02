// Does the browser search give the same answers as the Python one? 40 saved questions: npm run check-search
// All 200, and save the result: npm run check-search -- ../data/browser_check.json
import { readFileSync, writeFileSync } from "node:fs";
import { Search } from "./src/search.ts";

const search = new Search(JSON.parse(readFileSync("public/search/words.json", "utf8")), new Uint8Array(readFileSync("public/search/counts.bin")));
const check = JSON.parse(readFileSync(process.argv[2] ?? "search-check.json", "utf8"));
const times = [];
let first = 0, shared = 0, order = 0;
for (const { question, top } of check) {
  const start = performance.now();
  const mine = search.top(question, 10);
  times.push(performance.now() - start);
  first += mine[0] === top[0];
  order += mine.join() === top.join();
  shared += mine.filter((i) => top.includes(i)).length;
}
times.sort((a, b) => a - b);
const result = { questions: check.length, same_first: first, same_ten_in_order: order, shared_of_ten: +(shared / check.length).toFixed(3),
  average_ms: +(times.reduce((a, b) => a + b) / times.length).toFixed(1), p95_ms: +times[Math.floor(times.length * 0.95)].toFixed(1) };
if (process.argv[2]) writeFileSync("../results/browser_search.json", JSON.stringify(result, null, 1));
console.log(result);
// Product codes: every version of the dataset, also in small letters, and nothing for a made-up code
const codes = (text) => search.byCode(text).map((i) => search.names[i][1]);
const good = codes("Is there mod13q1, for India?");
if (order < check.length || good.length < 2 || good.some((n) => n !== "MOD13Q1") || codes("XYZ99Q7 for India").length) process.exit(1);
