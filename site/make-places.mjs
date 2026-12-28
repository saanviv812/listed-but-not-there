// Saves a west, south, east, north box for every country, so the visitor can choose any of them. Borders: Natural Earth, public domain.
import { readFileSync, writeFileSync } from "node:fs";
import { geoBounds } from "d3-geo";
import { feature } from "topojson-client";

const world = JSON.parse(readFileSync("node_modules/world-atlas/countries-50m.json", "utf8"));
const full = (n) => n.replace("Is.", "Islands").replace("Rep.", "Republic").replace(/^W\. /, "Western ").replace(/^S\. /, "South ").replace(/^N\. /, "Northern ")
  .replace("Eq. ", "Equatorial ").replace("Dem.", "Democratic").replace("Herz.", "Herzegovina").replace("Fr. ", "French ").replace("St. ", "Saint ").replace("Vin. and Gren.", "Vincent and the Grenadines").replace("Barb.", "Barbuda").replace("South Geo.", "South Georgia").replace("Heard I.", "Heard Island").replace("S. Antarctic", "Southern Antarctic").replace(/^St-/, "Saint ").replace("Ter.", "Territory").replace("Br. ", "British ");
// Fiji touches the date line on both sides, so its box would go around the whole Earth. France is without its far islands.
const FIXED = { Fiji: [176.8, -21.7, -178.2, -12.5], France: [-5.1, 41.4, 9.6, 51.1] };
const countries = feature(world, world.objects.countries).features
  .map((c) => ({ name: full(c.properties.name), box: geoBounds(c).flat().map((n) => +n.toFixed(1)) }))
  .map((c) => ({ ...c, box: FIXED[c.name] ?? c.box }))
  .filter((c) => c.name !== "Antarctica").sort((a, b) => a.name.localeCompare(b.name));
writeFileSync("src/countries.json", JSON.stringify(countries));
console.log(countries.length, countries.find((c) => c.name === "India"), countries.find((c) => c.name === "Fiji"));
