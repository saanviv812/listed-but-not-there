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

/** Outlines that cross the date line are drawn in one piece, near the place. */
function near(points: number[][], middle: number) {
  let last = middle;
  const joined = points.map(([x, y]) => { while (x - last > 180) x -= 360; while (last - x > 180) x += 360; last = x; return [x, y]; });
  if (width(points) > 350 && width(joined) < 5) return points;            // an outline of the whole world stays as it is
  const first = joined[0][0];
  if (Math.abs(last - first) < 350) return joined;
  const pole = joined[0][1] > 0 ? 90 : -90;                               // a ring around a pole also covers the pole
  return [...joined, [last, pole], [first, pole]];
}

/** True if the files reach around the world, or around a pole, and over the whole place. Then green everywhere would show no edge. */
export function aroundTheWorld(outlines: Outline[], box: number[]) {
  const wide = outlines.filter((o) => o.kind === "area").map((o) => near(o.points, 0)).filter((points) => {
    const heights = points.map((p) => p[1]), low = Math.min(...heights), high = Math.max(...heights);
    const pole = high === 90 || low === -90, flat = heights.every((y) => y === low || y === high);      // flat: a box, for example half of the world
    const ring = heights.slice(0, -2);
    if (pole && !flat) return high === 90 ? Math.max(...ring) <= box[1] : Math.min(...ring) >= box[3];
    return flat && width(points) >= 90 && low <= box[1] && high >= box[3];
  });
  return wide.reduce((sum, points) => sum + width(points), 0) > 350;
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
