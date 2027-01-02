// The same steps as find() in ../../src/finder.py. A dataset is suggested only after NASA confirms its files.
// One step more than in Python: if no name has the visitor's words, the next ten are checked too, and a match is shown first.
import { checkTogether, type Check } from "./nasa.ts";
import { matches } from "./match.ts";
import { plain } from "./plain.ts";
import type { Search } from "./search.ts";

const WANTED = 5, ROUND = 10, MAX_ROUNDS = 3;
export type Item = { id: string; name: string; title: string; check: Check };
export type Found = { suggestions: Item[]; blocked: Item[]; rounds: number; known: boolean };

export async function find(search: Search, question: string, box: number[], month: string, signal: AbortSignal): Promise<Found> {
  const coded = search.byCode(question);
  const ranked = [...coded, ...search.top(question, ROUND * MAX_ROUNDS).filter((i) => !coded.includes(i))].slice(0, ROUND * MAX_ROUNDS);
  const suggestions: Item[] = [], blocked: Item[] = [];
  const close = (d: Item) => matches(question, `${plain(d.title)} ${d.title} ${d.name}`);
  let rounds = 0;
  while (ranked.length && (suggestions.length < WANTED || !suggestions.some(close)) && rounds < MAX_ROUNDS) {
    const part = ranked.slice(rounds * ROUND, ++rounds * ROUND).map((i) => search.names[i]);
    const checks = await checkTogether(part.map((d) => d[0]), box, month, signal);
    part.forEach(([id, name, title], i) => (checks[i].status === "files" ? suggestions : blocked).push({ id, name, title, check: checks[i] }));
    if (checks.every((c) => c.status === "could not check")) break;     // NASA is not answering, so stop asking
  }
  return { suggestions: [...suggestions.filter(close), ...suggestions.filter((d) => !close(d))].slice(0, WANTED), blocked, rounds, known: ranked.length > 0 };
}
