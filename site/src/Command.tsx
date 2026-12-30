import { useState } from "react";

export function Command({ children }: { children: string }) {
  const [said, setSaid] = useState("");
  async function copy() {
    try { await navigator.clipboard.writeText(children); setSaid("Command copied."); } catch { setSaid("Could not copy. Select the text instead."); }
    setTimeout(() => setSaid(""), 2500);
  }
  return <><div className="code"><code tabIndex={0}>{children}</code><button className="button" onClick={copy}>Copy</button></div><div className={said ? "toast show" : "toast"} role="status">{said}</div></>;
}
