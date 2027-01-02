// The same check as src/nasa.py, asked from the visitor's browser. A failed call is never read as "no files".
export type Check =
  | { status: "files" | "no files"; files: number }
  | { status: "kept elsewhere"; data_link: string }          // its files are at a data centre and not in the catalogue
  | { status: "not listed for this" }
  | { status: "could not check" };

const COLLECTIONS = "https://cmr.earthdata.nasa.gov/search/collections.json";

type Listing = { id: string; granule_count?: number | null; has_granules?: boolean; links?: { rel?: string; href?: string }[] | null };
/** The listing's own download link, if none of its files are in the catalogue. NASA's search pages do not count as one. */
const dataLink = (e: Listing) => (e.has_granules ? undefined : e.links?.find((l) => l.rel?.endsWith("/data#") && /^https?:\/\/(?!search\.earthdata|appeears)/.test(l.href ?? ""))?.href);

export async function checkTogether(ids: string[], box: number[], month: string, signal: AbortSignal, tries = 2): Promise<Check[]> {
  const [year, m] = month.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  const ask = new URLSearchParams({
    include_granule_counts: "true", include_has_granules: "true", page_size: "100", bounding_box: box.join(","),
    temporal: `${month}-01T00:00:00Z,${month}-${last}T23:59:59Z`,
  });
  ids.forEach((id) => ask.append("concept_id[]", id));
  try {
    const reply = await fetch(`${COLLECTIONS}?${ask}`, { signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]) });
    if (!reply.ok) throw new Error(String(reply.status));
    const listings = new Map(((await reply.json()).feed.entry as Listing[]).map((e) => [e.id, e]));
    return ids.map((id) => {
      const listing = listings.get(id);
      if (!listing) return { status: "not listed for this" };
      if (typeof listing.granule_count !== "number") return { status: "could not check" };      // a missing count is not zero
      const files = listing.granule_count, link = files ? undefined : dataLink(listing);
      return link ? { status: "kept elsewhere", data_link: link } : { status: files ? "files" : "no files", files };
    });
  } catch (error) {
    if (signal.aborted) throw error;
    if (tries > 1) {
      await new Promise((done) => setTimeout(done, 700));
      return checkTogether(ids, box, month, signal, tries - 1);
    }
    return ids.map(() => ({ status: "could not check" }));
  }
}

export type Outline = { kind: "area" | "line" | "point"; points: number[][] };          // points are [longitude, latitude]
export type Files = { outlines: Outline[]; read: number; days: number };
const READ = 60;            // enough to draw, and still a small reply
const pairs = (text: string) => { const n = text.split(" ").map(Number), out = []; for (let i = 0; i < n.length; i += 2) out.push([n[i + 1], n[i]]); return out; };

/** The outlines of the files of one dataset, for the map. Files with the same outline are drawn once. */
export async function outlines(id: string, box: number[], month: string, signal: AbortSignal): Promise<Files> {
  const [year, m] = month.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  const ask = new URLSearchParams({ collection_concept_id: id, page_size: String(READ), bounding_box: box.join(","), temporal: `${month}-01T00:00:00Z,${month}-${last}T23:59:59Z` });
  const reply = await fetch(`https://cmr.earthdata.nasa.gov/search/granules.json?${ask}`, { signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]) });
  if (!reply.ok) throw new Error(String(reply.status));
  const entries: { time_start?: string; polygons?: string[][]; boxes?: string[]; lines?: string[]; points?: string[] }[] = (await reply.json()).feed.entry;
  const seen = new Map<string, Outline>();
  for (const e of entries) {
    e.polygons?.forEach((p) => seen.set(rough(p[0]), { kind: "area", points: pairs(p[0]) }));
    e.boxes?.forEach((b) => { const [s, w, n, e2] = b.split(" ").map(Number), east = e2 < w ? e2 + 360 : e2; seen.set(rough(b), { kind: "area", points: [[w, s], [east, s], [east, n], [w, n]] }); });
    e.lines?.forEach((l) => seen.set(rough(l), { kind: "line", points: pairs(l) }));
    e.points?.forEach((p) => seen.set(rough(p), { kind: "point", points: pairs(p) }));
  }
  return { outlines: [...seen.values()], read: entries.length, days: new Set(entries.map((e) => e.time_start?.slice(0, 10))).size };
}
const rough = (text: string) => text.split(" ").map((n) => Number(n).toFixed(1)).join(" ");
