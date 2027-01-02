// The same steps as find() in ../../src/finder.py. A dataset is suggested only after NASA confirms its files.
// One step more than in Python: if none of the first ten with files has the visitor's words in its name, the next ten are the
// best ranked ones that have them. A match is shown first.
import { checkTogether, type Check } from "./nasa.ts";
import { matcher } from "./match.ts";
import { plain } from "./plain.ts";
import type { Search } from "./search.ts";

const WANTED = 5, ROUND = 10, MAX_ROUNDS = 3;
export type Item = { id: string; name: string; title: string; check: Check };
export type Found = { suggestions: Item[]; blocked: Item[]; rounds: number; known: boolean };

export async function find(search: Search, question: string, box: number[], month: string, signal: AbortSignal): Promise<Found> {
  const coded = search.byCode(question);
  let waiting = [...coded, ...search.top(question, search.names.length).filter((i) => !coded.includes(i))];
  const known = waiting.length > 0;
  const suggestions: Item[] = [], blocked: Item[] = [];
  const fits = matcher(question), named = (name: string, title: string) => fits(`${title} ${name}`) || fits(plain(title));
  const close = (d: Item) => named(d.name, d.title);
  let rounds = 0;
  while (waiting.length && (suggestions.length < WANTED || !suggestions.some(close)) && rounds < MAX_ROUNDS) {
    if (rounds && !suggestions.some(close)) {
      const same = new Set(waiting.filter((i) => named(search.names[i][1], search.names[i][2])));
      waiting = [...same, ...waiting.filter((i) => !same.has(i))];
    }
    const part = waiting.slice(0, ROUND).map((i) => search.names[i]);
    waiting = waiting.slice(ROUND);
    rounds++;
    const checks = await checkTogether(part.map((d) => d[0]), box, month, signal);
    part.forEach(([id, name, title], i) => (checks[i].status === "files" ? suggestions : blocked).push({ id, name, title, check: checks[i] }));
    if (checks.every((c) => c.status === "could not check")) break;     // NASA is not answering, so stop asking
  }
  return { suggestions: [...suggestions.filter(close), ...suggestions.filter((d) => !close(d))].slice(0, WANTED), blocked, rounds, known };
}
