// The same search as src/finder.py, in the visitor's browser. The files are made by src/browser_index.py.
const K1 = 1.5, B = 0.75;
type Texts = { words: string; lengths: number[] };
type Info = { neighbours: number; power: number; share: number; datasets: Texts; questions: Texts; names: [string, string, string][] };
type Index = { places: Map<string, number>; lengths: number[]; average: number };

export class Search {
  names: Info["names"];
  private info: Info;
  private bytes: Uint8Array;
  private at = 0;
  private datasets: Index;
  private questions: Index;
  private cited: number[][];

  constructor(info: Info, bytes: Uint8Array) {
    this.info = info;
    this.bytes = bytes;
    this.names = info.names;
    this.datasets = this.index(info.datasets);
    this.questions = this.index(info.questions);
    this.cited = info.questions.lengths.map(() => Array.from({ length: this.number() }, () => this.number()));
  }

  private number() {
    let n = 0, shift = 0, byte;
    do { byte = this.bytes[this.at++]; n |= (byte & 127) << shift; shift += 7; } while (byte > 127);
    return n;
  }

  // Remembers where each word's list starts. A list is read only when a question uses that word.
  private index({ words, lengths }: Texts): Index {
    const places = new Map<string, number>();
    for (const word of words.split(" ")) {
      places.set(word, this.at);
      for (let left = this.number() * 2; left > 0; left--) this.number();
    }
    return { places, lengths, average: lengths.reduce((a, b) => a + b, 0) / lengths.length };
  }

  // BM25: a word counts more when it is rare, and less when the text is long
  private scores(question: string, { places, lengths, average }: Index) {
    const out = new Float64Array(lengths.length);
    for (const word of question.toLowerCase().match(/[a-z0-9]+/g) ?? []) {
      const start = places.get(word);
      if (start === undefined) continue;
      this.at = start;
      const have = this.number();
      const rarity = Math.log(1 + (lengths.length - have + 0.5) / (have + 0.5));
      for (let k = 0, i = 0; k < have; k++) {
        i += this.number();
        const times = this.number();
        out[i] += (rarity * times * (K1 + 1)) / (times + K1 * (1 - B + (B * lengths[i]) / average));
      }
    }
    return out;
  }

  // Datasets whose exact product code, such as MOD13Q1, is written in the question. The same as by_code() in finder.py.
  byCode(question: string): number[] {
    const said = new Set(question.split(/\s+/).map((w) => w.replace(/^[?!.,;:()"']+|[?!.,;:()"']+$/g, "").toUpperCase()).filter((w) => /[\d_]/.test(w)));
    return said.size ? [...this.names.keys()].filter((i) => said.has(this.names[i][1].toUpperCase())).slice(0, 10) : [];
  }

  // Votes from the most similar old questions, mixed with the keyword score. Empty if no word is known.
  top(question: string, k: number): number[] {
    const { neighbours, power, share } = this.info;
    const words = this.scores(question, this.datasets), near = this.scores(question, this.questions);
    if (!words.some(Boolean)) return [];
    const best = order(near).slice(0, neighbours), most = Math.max(near[best[0]], 1e-9);
    const votes = new Float64Array(words.length);
    for (const q of best) for (const d of this.cited[q]) votes[d] += (near[q] / most) ** power;
    const a = spread(votes), b = spread(words);
    return order(a.map((v, i) => share * v + (1 - share) * b[i])).slice(0, k);
  }
}

function order(scores: Float64Array) {
  return Array.from(scores.keys()).sort((a, b) => scores[b] - scores[a] || a - b);
}

function spread(scores: Float64Array) {
  let low = Infinity, high = -Infinity;
  for (const s of scores) { if (s < low) low = s; if (s > high) high = s; }
  return scores.map((s) => (s - low) / Math.max(high - low, 1e-9));
}

let ready: Promise<Search> | undefined;
export function loadSearch() {
  ready ??= Promise.all([fetch("./search/words.json"), fetch("./search/counts.bin")]).then(async ([info, counts]) => {
    if (!info.ok || !counts.ok) throw new Error("search files did not load");
    return new Search(await info.json(), new Uint8Array(await counts.arrayBuffer()));
  }).catch((error) => { ready = undefined; throw error; });
  return ready;
}
