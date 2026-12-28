// Draws Earth once, seen from above the Indian Ocean, and saves it as paths. Coastlines: Natural Earth, public domain.
import { readFileSync, writeFileSync } from "node:fs";
import { geoGraticule, geoOrthographic, geoPath } from "d3-geo";
import { feature } from "topojson-client";

const land = JSON.parse(readFileSync("node_modules/world-atlas/land-110m.json", "utf8"));
const view = geoOrthographic().rotate([-76, -12]).scale(196).translate([200, 200]).clipAngle(90);
const path = geoPath(view).digits(1);
const box = [[74.8, 8.2], [77.5, 12.8]];
const middle = view([(box[0][0] + box[1][0]) / 2, (box[0][1] + box[1][1]) / 2]).map((n) => +n.toFixed(1));
writeFileSync("src/earth.json", JSON.stringify({
  land: path(feature(land, land.objects.land)),
  grid: path(geoGraticule().step([30, 30])()),
  kerala: middle,
}));
console.log("saved", middle);
