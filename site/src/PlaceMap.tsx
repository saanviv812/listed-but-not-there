import { useState } from "react";
import type { Outline } from "./nasa";

const PICTURES = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:4326&FORMAT=image/jpeg&STYLES=&LAYERS=BlueMarble_NextGeneration";

/** The part of the world to show: the place with space around it, in the shape of the map. x can pass 180 for places on the date line. */
function view([west, south, east, north]: number[], shape: number) {
  const right = east < west ? east + 360 : east;
  const high = Math.min(180, Math.max(9, (north - south) * 1.7, ((right - west) * 1.7) / shape)), wide = Math.min(360, high * shape);
  const x = (west + right) / 2 - wide / 2, top = Math.min(90, Math.max(-90 + high, (north + south) / 2 + high / 2));
  return { x, top, wide, high, right };
}

const width = (points: number[][]) => Math.max(...points.map((p) => p[0])) - Math.min(...points.map((p) => p[0]));

/** True if one file reaches around the world and over the whole place. Then green everywhere would show no edge. */
export const aroundTheWorld = (outlines: Outline[], box: number[]) => outlines.some(({ kind, points }) =>
  kind === "area" && width(points) > 350 && Math.min(...points.map((p) => p[1])) <= box[1] && Math.max(...points.map((p) => p[1])) >= box[3]);

/** Outlines that cross the date line are drawn in one piece, near the place. */
function near(points: number[][], middle: number) {
  let last = middle;
  const joined = points.map(([x, y]) => { while (x - last > 180) x -= 360; while (last - x > 180) x += 360; last = x; return [x, y]; });
  return width(points) > 350 && width(joined) < 5 ? points : joined;      // an outline of the whole world stays as it is
}

/** A satellite picture of the place, with the outline of every file on it. Without files the picture loses its colour. */
export function PlaceMap({ box, outlines, empty, label }: { box: number[]; outlines: Outline[]; empty: boolean; label: string }) {
  const [shape] = useState(() => (matchMedia("(max-width: 800px)").matches ? 1.6 : 1.36));
  const v = view(box, shape), middle = v.x + v.wide / 2;
  const pixels = shape > 1.5 ? 800 : 1080, height = Math.round(pixels / shape);
  const parts = [-360, 0, 360].map((k) => [Math.max(v.x, k - 180), Math.min(v.x + v.wide, k + 180), k]).filter(([a, b]) => b - a > 0.01);
  // The map can pass the date line, so each outline is also drawn one turn to the left and to the right
  const all = aroundTheWorld(outlines, box);
  const drawn = all ? [] : outlines.flatMap((o) => { const points = near(o.points, middle); return [-360, 0, 360].map((k) => ({ kind: o.kind, at: points.map(([x, y]) => `${x + k},${-y}`) })); });
  const few = outlines.length <= 12;            // with many files the lines would hide the map
  // A very small place still gets a box that can be seen
  const wide = Math.max(v.right - box[0], v.wide * 0.04), high = Math.max(box[3] - box[1], v.high * 0.05);
  const place = { x: (box[0] + v.right - wide) / 2, y: -(box[1] + box[3] + high) / 2, width: wide, height: high };
  return (
    <svg className={empty ? "place empty" : "place"} viewBox={`${v.x} ${-v.top} ${v.wide} ${v.high}`} style={{ aspectRatio: shape }} role="img" aria-label={label}>
      <g className="ground">
        {parts.map(([a, b, k]) => (
          <image key={`${a} ${b} ${v.top}`} x={a} y={-v.top} width={b - a + (b < v.x + v.wide ? v.wide / 300 : 0)} height={v.high} preserveAspectRatio="none"
            href={`${PICTURES}&WIDTH=${Math.max(1, Math.round((pixels * (b - a)) / v.wide))}&HEIGHT=${height}&BBOX=${[a - k, v.top - v.high, b - k, v.top].map((n) => n.toFixed(3)).join(",")}`} />
        ))}
      </g>
      <g className="files">
        <g className="fill">{all && <rect {...place} />}{drawn.map((o, i) => o.kind === "area" && <polygon key={i} points={o.at.join(" ")} />)}</g>
        {drawn.map((o, i) => {
          if (o.kind === "area") return few && <polygon key={i} points={o.at.join(" ")} />;
          if (o.kind === "line") return <polyline key={i} points={o.at.join(" ")} />;
          return <path key={i} d={`M${o.at[0]}h0`} />;
        })}
      </g>
      {["asked under", "asked"].map((name) => <rect key={name} className={name} {...place} />)}
    </svg>
  );
}
