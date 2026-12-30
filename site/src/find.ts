// The same steps as find() in ../../src/finder.py. A dataset is suggested only after NASA confirms its files.
import { checkTogether, type Check } from "./nasa.ts";
import type { Search } from "./search.ts";

const WANTED = 5, ROUND = 10, MAX_ROUNDS = 3;
export type Item = { id: string; name: string; title: string; check: Check };
export type Found = { suggestions: Item[]; blocked: Item[]; rounds: number; known: boolean };

export async function find(search: Search, question: string, box: number[], month: string, signal: AbortSignal): Promise<Found> {
  const ranked = search.top(question, ROUND * MAX_ROUNDS);
  const suggestions: Item[] = [], blocked: Item[] = [];
  let rounds = 0;
  while (ranked.length && suggestions.length < WANTED && rounds < MAX_ROUNDS) {
    const part = ranked.slice(rounds * ROUND, ++rounds * ROUND).map((i) => search.names[i]);
    const checks = await checkTogether(part.map((d) => d[0]), box, month, signal);
    part.forEach(([id, name, title], i) => (checks[i].status === "files" ? suggestions : blocked).push({ id, name, title, check: checks[i] }));
    if (checks.every((c) => c.status === "could not check")) break;     // NASA is not answering, so stop asking
  }
  return { suggestions: suggestions.slice(0, WANTED), blocked, rounds, known: ranked.length > 0 };
}
