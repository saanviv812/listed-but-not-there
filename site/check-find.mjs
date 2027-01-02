// The page's own steps with a stand-in for NASA: a failure in the second round must be visible. Run: npm run check-find
import assert from "node:assert/strict";
import { find } from "./src/find.ts";
import { matcher } from "./src/match.ts";

const search = { byCode: () => [], top: () => [...Array(30).keys()], names: [...Array(30).keys()].map((i) => [`C${i}-TEST`, `RAIN${i}`, "Rain"]) };
let calls = 0, answer;
globalThis.fetch = async (url) => { calls++; return answer(new URL(url).searchParams.getAll("concept_id[]")); };
const reply = (entry) => ({ ok: true, json: async () => ({ feed: { entry } }) });
const ask = () => { calls = 0; return find(search, "rain", [0, 0, 1, 1], "2020-06", new AbortController().signal); };

answer = (ids) => (ids[0] === "C0-TEST" ? reply(ids.map((id, i) => ({ id, granule_count: i < 2 ? 5 : 0 }))) : { ok: false, status: 503 });
let found = await ask();
assert.equal(found.suggestions.length, 2);
assert.equal(found.blocked.filter((b) => b.check.status === "could not check").length, 10);
assert.equal(calls, 3);                       // the failed round is tried twice

const link = [{ rel: "http://esipfed.org/ns/fedsearch/1.1/data#", href: "https://daacdata.apps.nsidc.org/pub/" }];
answer = (ids) => reply(ids.map((id) => ({ id, granule_count: 0, has_granules: id === "C1-TEST", links: link })));
found = await ask();
assert.equal(found.suggestions.length, 0);
assert.equal(found.blocked[0].check.status, "kept elsewhere");
assert.equal(found.blocked[1].check.status, "no files");

answer = (ids) => reply(ids.map((id, i) => ({ id, granule_count: i ? 3 : null, links: null })));
found = await ask();
assert.equal(found.blocked[0].check.status, "could not check");       // a missing count is not zero

// The ranking puts a dataset with the visitor's word far down, and the second round must reach it
search.names = search.names.map(([id], i) => [id, `X${i}`, i === 25 ? "Precipitation" : "Roads"]);
answer = (ids) => reply(ids.map((id) => ({ id, granule_count: 1 })));
found = await find(search, "rainfall", [0, 0, 1, 1], "2020-06", new AbortController().signal);
assert.equal(found.suggestions[0].id, "C25-TEST");
assert.equal(found.rounds, 2);

const has = (question, title) => matcher(question)("", title);
assert(has("air pollution over the city", "Nitrogen Dioxide (NO2) Total Column") && has("air quality in the city", "Ozone Air Quality") && !has("air quality", "Specific Quality Control") && has("rainfall", "GPM Precipitation") && !has("best biryani", "Clouds"));
assert(has("where were wildfires", "Burned Area Monthly") && has("is the sea level rising", "Sea Surface Height Anomalies") && !has("is the sea level rising", "Level 3 Ozone"));
assert(!has("how hot was the city", "MODIS Land Cover Type Yearly") && !has("constructor ( C++ ???", "Clouds"));
console.log("all as expected");
