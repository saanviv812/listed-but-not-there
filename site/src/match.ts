// Which suggestions have the visitor's own words in their name? This only changes the order and the headings on the page.
// The search still chooses the datasets, so its tested score stays the same.
const COMMON = new Set("a an and any are as at be been best by can could data dataset did do does during each find for from get good had has have how i in into is it its less like long lose lost many me more most much my near no not of on or our over should show some than that the their them then there these they this to too under up us use used want was were what when where which who why will with would year years month months area place world global land level surface change changed changes happen happened fell fall increase decrease after before between study satellite nasa ocean sea water air ground".split(" "));
// Everyday words for what NASA calls by another name
const ALSO: Record<string, string> = { salty: "salinity", salt: "salinity", warm: "temperature", hot: "temperature", heat: "temperature", cold: "temperature", hotter: "temperature", warmer: "temperature", rainfall: "rain precipitation", pollution: "pollut aerosol", polluted: "pollut aerosol", deforestation: "forest tree", trees: "tree forest", snowfall: "snow", greenery: "plant vegetation" };

const stem = (word: string) => (word.length > 4 ? word.replace(/(ing|ed|s)$/, "") : word.length > 3 ? word.replace(/s$/, "") : word);
const tokens = (text: string) => text.toLowerCase().match(/[a-z0-9]+/g) ?? [];

export function matches(question: string, name: string) {
  const have = tokens(name);
  const ask = tokens(question).filter((w) => w.length > 2 && !COMMON.has(w)).flatMap((w) => (ALSO[w] ?? w).split(" ").map(stem));
  return ask.some((w) => have.some((h) => (w.length > 3 ? h.startsWith(w) : h === w)));
}
