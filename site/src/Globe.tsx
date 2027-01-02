import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { geoArea } from "d3-geo";
import type { GlobeMethods } from "react-globe.gl";
import earth from "./earth.json";
import { ACCENT } from "./colours";

const ThreeGlobe = lazy(() => import("react-globe.gl"));
type Shape = { type: "Polygon"; coordinates: number[][][] };

function shapes(tiles: number[][][]) {
  return tiles.map((ring) => {
    const shape: Shape = { type: "Polygon", coordinates: [ring] };
    // A ring drawn the other way round would mean "all of Earth except this tile"
    return { geometry: geoArea(shape) > 2 * Math.PI ? { ...shape, coordinates: [[...ring].reverse()] } : shape };
  });
}

const can3d = () => { try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; } };

/** Shown while the globe loads, and instead of it when the browser has no 3D drawing. */
function Flat({ empty }: { empty: boolean }) {
  return (
    <svg className={empty ? "flat empty" : "flat"} viewBox="0 0 400 400" aria-hidden="true">
      <circle cx="200" cy="200" r="196" />
      {empty ? <path className="grid" d={earth.grid} /> : <path className="land" d={earth.land} />}
    </svg>
  );
}

/** Earth with one green tile for every file. With no tiles it is only a wire frame. */
export function Globe({ tiles, label }: { tiles: number[][][]; label: string }) {
  const box = useRef<HTMLDivElement>(null);
  const globe = useRef<GlobeMethods>(undefined);
  const [size, setSize] = useState(0);
  const [show3d, setShow3d] = useState(false);     // the 3D part is 2 MB, so it is tried and loaded only when the reader comes near
  const data = useMemo(() => shapes(tiles), [tiles]);
  const empty = tiles.length === 0;               // no files, so only the outline is drawn

  useEffect(() => {
    const resize = new ResizeObserver(([e]) => setSize(Math.round(e.contentRect.width)));
    const seen = new IntersectionObserver(([e]) => (e.isIntersecting ? globe.current?.resumeAnimation() : globe.current?.pauseAnimation()));
    const coming = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setShow3d(!empty && can3d()); coming.disconnect(); } }, { rootMargin: "500px" });
    resize.observe(box.current!);
    coming.observe(box.current!);
    seen.observe(box.current!);
    return () => { resize.disconnect(); seen.disconnect(); coming.disconnect(); };
  }, [empty]);

  function ready() {
    const g = globe.current;
    if (!g) return void requestAnimationFrame(ready);      // the globe can be drawn a moment before React hands it over
    g.pointOfView({ lat: 14, lng: 76, altitude: 1.75 });
    const c = g.controls();
    c.enableZoom = c.enablePan = false;
    c.autoRotate = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    c.autoRotateSpeed = 0.7;
  }

  return (
    <div className="globe" ref={box} role="img" aria-label={label}>
      {(!show3d || !size) && <Flat empty={empty} />}
      {show3d && size > 0 && (
        <Suspense fallback={<Flat empty={false} />}>
          <ThreeGlobe
            ref={globe} width={size} height={size} backgroundColor="rgba(0,0,0,0)" onGlobeReady={ready}
            globeImageUrl="./img/earth.jpg" showAtmosphere={false}
            polygonsData={data} polygonCapColor={() => "rgba(168, 214, 114, 0.42)"} polygonSideColor={() => "rgba(0,0,0,0)"}
            polygonStrokeColor={() => ACCENT} polygonAltitude={0.006} polygonsTransitionDuration={0}
          />
        </Suspense>
      )}
    </div>
  );
}
