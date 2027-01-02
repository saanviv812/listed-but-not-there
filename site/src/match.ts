import { plain } from "./plain.ts";

// Which suggestions have the visitor's own words in their name? This only changes the order and the headings on the page.
// The search still chooses the datasets, so its tested score stays the same.
const COMMON = new Set("a an and any are as at be been best by can could data dataset did do does during each find for from get good had has have how i in into is it its less like live lives living long lose lost many me more most much my near no not of on or our over should show some than that the their them then there these they this to too under up us use used want was were what when where which who why will with would year years month months area areas place places region country world global land level surface change changed changes happen happened rise rising risen fell fall increase decrease after before between study satellite nasa ocean sea water air ground quality".split(" "));
// Everyday words for what NASA calls by another name
const ALSO: Record<string, string> = { salty: "salinity", salt: "salinity", warm: "temperature", hot: "temperature", heat: "temperature", cold: "temperature", hotter: "temperature", warmer: "temperature", rainfall: "rain precipitation", pollution: "pollut aerosol", polluted: "pollut aerosol", deforestation: "forest tree", trees: "tree forest", snowfall: "snow", greenery: "plant vegetation", high: "elevation height", tall: "elevation height", people: "population", flooded: "flood", dry: "moisture drought", wet: "moisture", wildfire: "fire burned", wildfires: "fire burned", sealevel: "sealevel" };

const stem = (word: string) => (word.length > 4 ? word.replace(/(ing|ed|s)$/, "") : word.length > 3 ? word.replace(/s$/, "") : word);
const simple = (text: string) => text.toLowerCase().replace(/sea (surface )?(levels?|heights?)/g, "sealevel").replace(/air quality/g, "air pollution");
const tokens = (text: string) => simple(text).match(/[a-z0-9]+/g) ?? [];

/** Reads the question once. Then it counts how many of its words are in a dataset's name or in the page's plain name for it.
 *  A short word must be the whole word, a longer one its beginning. Examples after a colon in the plain name do not count. */
export function matcher(question: string) {
  const asked = tokens(question).filter((w) => w.length > 2 && !COMMON.has(w)).map((w) => (Object.hasOwn(ALSO, w) ? ALSO[w] : w).split(" ").map(stem));
  const tests = asked.map((words) => new RegExp(`(?<![a-z0-9])(${words.map((w) => (w.length > 3 ? w : `${w}(?![a-z0-9])`)).join("|")})`));
  return (name: string, title: string) => {
    const text = simple(`${title} ${name} ${plain(title).split(":")[0]}`);
    return tests.filter((t) => t.test(text)).length;
  };
}
