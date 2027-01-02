import { useEffect, useRef, useState } from "react";
import { Icon } from "./Icon";

export const CODE = "https://github.com/saanviv812/listed-but-not-there";
const PARTS = [
  ["top", "search", "Search the data"],
  ["versions", "public", "Two versions"],
  ["first", "bar_chart", "How it searches"],
  ["check", "shield", "The file check"],
  ["agent", "smart_toy", "The AI agent"],
  ["results", "trending_up", "Results"],
  ["use", "code", "Use it"],
];

/** The menu on the left, with the part being read marked. On a small screen a button opens it. */
export function Side() {
  const [open, setOpen] = useState(false);
  const [now, setNow] = useState("top");
  const button = useRef<HTMLButtonElement>(null);
  const pressed = useRef("");           // the last parts are short, so a pressed one stays marked until the reader scrolls

  useEffect(() => {
    let frame = 0;
    const look = () => {
      let at = "top";
      for (const [id] of PARTS) if (document.getElementById(id)!.getBoundingClientRect().top < innerHeight * 0.35) at = id;
      if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) at = PARTS.at(-1)![0];
      setNow(pressed.current || at);
    };
    const later = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(look); };
    const key = (e: KeyboardEvent) => { pressed.current = ""; if (e.key !== "Escape") return; setOpen(false); if (document.activeElement?.closest(".side")) button.current?.focus(); };
    const free = () => { pressed.current = ""; };
    const moves = ["wheel", "touchmove", "pointerdown"] as const;
    moves.forEach((m) => addEventListener(m, free, { passive: true }));
    const outside = (e: MouseEvent) => !(e.target as Element).closest(".side,.bar") && setOpen(false);
    addEventListener("scroll", later, { passive: true });
    addEventListener("keydown", key);
    document.addEventListener("click", outside);
    return () => { cancelAnimationFrame(frame); moves.forEach((m) => removeEventListener(m, free)); removeEventListener("scroll", later); removeEventListener("keydown", key); document.removeEventListener("click", outside); };
  }, []);

  const name = <><svg className="mark" viewBox="0 0 32 32" aria-hidden="true"><path d="M3 3h12v12H3zM17 3h12v12H17zM3 17h12v12H3z" fill="var(--accent)" stroke="var(--ink)" strokeWidth="1.5" /><path d="M17 17h12v12H17z" fill="none" stroke="var(--ink)" strokeWidth="1.5" strokeDasharray="3 2.4" /></svg>Listed but not there</>;
  return (
    <>
      <div className="bar"><a className="name" href="#top">{name}</a><button ref={button} type="button" className="round" aria-label="Menu" aria-expanded={open} aria-controls="side" onClick={() => setOpen(!open)}><Icon name="menu" /></button></div>
      <div className={open ? "side open" : "side"} id="side" onBlur={(e) => e.relatedTarget && !(e.relatedTarget as Element).closest(".side,.bar") && setOpen(false)}>
        <a className="name" href="#top">{name}</a>
        <nav aria-label="On this page">
          {PARTS.map(([id, icon, words]) => <a key={id} href={`#${id}`} aria-current={now === id ? "true" : undefined} onClick={() => { pressed.current = id; setNow(id); setOpen(false); }}><Icon name={icon} />{words}</a>)}
          <hr />
          <a href={CODE}><Icon name="open_in_new" />Code on GitHub</a>
        </nav>
      </div>
    </>
  );
}
