import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Me } from "./api";

/* The boot overlay from the Bugython Boot template (Boot_2_), with one deliberate change:
   every line is a real check against the API. The template's fixed 20-second timeline and
   its invented numbers ("1,248 seals OK", "40 modules loaded") are gone — a line is OK only
   when the call succeeded, and WARN when it failed. Skippable, once per browser session. */

export const BOOT_KEY = "bb.boot.seen";

type Tag = "OK" | "WARN" | "SYS";
type Line = { t: number; tag: Tag; msg: string };

type Check = { label: string; run: () => Promise<string> };

const CHECKS: Check[] = [
  { label: "api", run: async () => {
      const h = await api<{ ok: boolean; version: string }>("/health");
      return `api health ${h.ok ? "ok" : "down"} · version ${h.version}`;
    } },
  { label: "session", run: async () => {
      const me = await api<Me>("/me");
      return `session ${me.email} · ${me.role} · tenant ${me.tenant}`;
    } },
  { label: "tenant", run: async () => {
      const s = await api<{ challenges: number; total_submissions: number }>("/stats");
      return `tenant: ${s.challenges} challenges · ${s.total_submissions} submissions`;
    } },
  { label: "checkpoints", run: async () => {
      const c = await api<{ checkpoints: { id: number }[] }>("/checkpoints");
      return `checkpoints: ${c.checkpoints.length} anchor${c.checkpoints.length === 1 ? "" : "s"}`;
    } },
  { label: "workloads", run: async () => {
      const w = await api<{ catalog_sha256: string; execution_enabled: boolean }>("/workloads");
      return `workload catalog ${String(w.catalog_sha256 || "").slice(0, 12)}… · execution ${w.execution_enabled ? "enabled" : "disabled"}`;
    } },
  { label: "notebooks", run: async () => {
      const n = await api<{ notebooks: unknown[] }>("/notebooks");
      return `notebooks: ${n.notebooks.length}`;
    } },
];

export function BootOverlay({ onDone }: { onDone: () => void }) {
  const [lines, setLines] = useState<Line[]>([]);
  const [finished, setFinished] = useState(false);
  const startRef = useRef<number>(Date.now());
  const doneRef = useRef(false);

  const finish = useCallback(() => {
    if (doneRef.current) return;
    doneRef.current = true;
    setFinished(true);
    try { sessionStorage.setItem(BOOT_KEY, "1"); } catch { /* private mode */ }
    window.setTimeout(onDone, 180);
  }, [onDone]);

  useEffect(() => {
    let alive = true;
    startRef.current = Date.now();
    const add = (tag: Tag, msg: string) =>
      setLines((l) => [...l, { t: (Date.now() - startRef.current) / 1000, tag, msg }]);
    (async () => {
      add("SYS", "Bugython boot — real checks against the API, no timed simulation");
      for (const c of CHECKS) {
        if (!alive) return;
        try {
          const msg = await c.run();
          if (!alive) return;
          add("OK", msg);
        } catch (e: any) {
          if (!alive) return;
          add("WARN", `${c.label}: ${e?.message || "failed"}`);
        }
      }
      if (!alive) return;
      add("SYS", `boot complete in ${((Date.now() - startRef.current) / 1000).toFixed(2)}s`);
      finish();
    })();
    return () => { alive = false; };
  }, [finish]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" || e.key === "Enter") { e.preventDefault(); finish(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [finish]);

  return (
    <div className="bootx" role="dialog" aria-modal="true" aria-label="Bugython boot checks">
      <div className="bootx-panel">
        <div className="bootx-head">
          <span className="bootx-word">BUGYTHON</span>
          <span className="muted small">boot checks · real API state</span>
        </div>
        <div className="bootx-log" aria-live="polite">
          {lines.map((l, i) => (
            <div className="bootx-line" key={i}>
              <span className="bootx-t">[{l.t.toFixed(2).padStart(5, "0")}]</span>
              <span className={`bootx-tag ${l.tag.toLowerCase()}`}>[{l.tag}]</span>
              <span>{l.msg}</span>
            </div>
          ))}
        </div>
        <div className="bootx-foot">
          <button type="button" className="ghost" onClick={finish}>
            {finished ? "Opening…" : "Skip boot"}
          </button>
        </div>
      </div>
    </div>
  );
}
