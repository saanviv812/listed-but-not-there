import hero from "../../results/hero.json";
import earth from "./earth.json";

type Version = (typeof hero.versions)[number];

function Earth({ full, label }: { full: boolean; label: string }) {
  return (
    <svg className={full ? "earth full" : "earth"} viewBox="0 0 400 400" role="img" aria-label={label}>
      <circle className="sphere" cx="200" cy="200" r="196" />
      {full && <path className="grid" d={earth.grid} />}
      {full && <path className="land" d={earth.land} />}
    </svg>
  );
}

function Years({ version }: { version: Version }) {
  const last = version.claims_to ? Number(version.claims_to.slice(0, 4)) : Infinity;
  const withFiles = version.files.filter(Boolean).length;
  return (
    <figure className="years">
      <div className="strip" role="img" aria-label={`Kerala has files in ${withFiles} of ${hero.years.length} years`}>
        {hero.years.map((year, i) => (
          <i key={year} className={version.files[i] ? "has" : year <= last ? "claimed" : ""} title={`${year}: ${version.files[i]} files`} />
        ))}
      </div>
      <figcaption><span>{hero.years[0]}</span><span>Kerala, year by year</span><span>{hero.years.at(-1)}</span></figcaption>
    </figure>
  );
}

export function Earths() {
  const order = [...hero.versions].sort((a, b) => b.files_anywhere - a.files_anywhere);
  return (
    <div className="earths">
      {order.map((v) => {
        const full = v.files_anywhere > 0;
        return (
          <section key={v.version} className="version">
            <Earth full={full} label={full ? "A full Earth: files exist" : "Only the outline of an Earth: no files"} />
            <h2><strong>{v.files_anywhere.toLocaleString("en-US")}</strong> files</h2>
            <p>Version {v.version}. Listed as covering the whole world.</p>
            <Years version={v} />
          </section>
        );
      })}
    </div>
  );
}
