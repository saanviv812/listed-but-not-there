// Saves the answer of the first example, so that the page opens with it. Run: npm run first-answer
import { readFileSync, writeFileSync } from "node:fs";
import { find } from "./src/find.ts";
import { outlines } from "./src/nasa.ts";
import { Search } from "./src/search.ts";

const box = [74.8, 8.2, 77.5, 12.8], month = "2018-09", question = "How green were the plants after the Kerala floods?";
const search = new Search(JSON.parse(readFileSync("public/search/words.json", "utf8")), new Uint8Array(readFileSync("public/search/counts.bin")));
const stop = new AbortController().signal;
const found = await find(search, question, box, month, stop);
if (!found.suggestions.length || found.blocked.some((b) => b.check.status === "could not check")) throw new Error("NASA did not answer, nothing was saved");
const files = Object.fromEntries(await Promise.all(found.suggestions.map(async (s) => [s.id, await outlines(s.id, box, month, stop)])));
writeFileSync("../results/first_answer.json", JSON.stringify({ checked: new Date().toISOString().slice(0, 10), question, month, found, files }));
console.log(found.suggestions.map((s) => [s.title, s.check, files[s.id].outlines.length, files[s.id].days]), found.blocked.length);
