// The same check as src/nasa.py, asked from the visitor's browser. A failed call is never read as "no files".
export type Check =
  | { status: "files" | "no files"; files: number }
  | { status: "not listed for this" }
  | { status: "could not check" };

const COLLECTIONS = "https://cmr.earthdata.nasa.gov/search/collections.json";

export async function checkTogether(ids: string[], box: number[], month: string, signal: AbortSignal): Promise<Check[]> {
  const [year, m] = month.split("-").map(Number);
  const last = new Date(Date.UTC(year, m, 0)).getUTCDate();
  const ask = new URLSearchParams({
    include_granule_counts: "true", page_size: "100", bounding_box: box.join(","),
    temporal: `${month}-01T00:00:00Z,${month}-${last}T23:59:59Z`,
  });
  ids.forEach((id) => ask.append("concept_id[]", id));
  try {
    const reply = await fetch(`${COLLECTIONS}?${ask}`, { signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]) });
    if (!reply.ok) throw new Error(String(reply.status));
    const found: { id: string; granule_count: number }[] = (await reply.json()).feed.entry;
    const counts = new Map(found.map((e) => [e.id, Number(e.granule_count)]));
    return ids.map((id) => {
      const files = counts.get(id);
      if (files === undefined) return { status: "not listed for this" };
      return { status: files ? "files" : "no files", files };
    });
  } catch (error) {
    if (signal.aborted) throw error;
    return ids.map(() => ({ status: "could not check" }));
  }
}
