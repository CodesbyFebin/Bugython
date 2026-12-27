import { useState } from "react";
import { api, type Me } from "./api";
import { useLoad, fmtTime } from "./hooks";

type Out = { kind: string; text?: string; columns?: string[]; rows?: string[][]; caption?: string;
  title?: string; labels?: string[]; values?: number[]; unit?: string;
  items?: { label: string; value: string }[]; loss?: number[]; note?: string };
type Cell = { id: number; pos: number; kind: string; source: string; lang?: string; output: { output: Out; vars: { name: string; type: string; value: string }[]; simulated: boolean } | null; runs: number };
type Notebook = { id: number; title: string; cells: Cell[]; simulated_kernel: boolean };

function Output({ out }: { out: Out }) {
  if (out.kind === "table") return (
    <div>
      <div className="muted small">{out.caption}</div>
      <div style={{ overflowX: "auto" }}>
        <table><thead><tr>{(out.columns || []).map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{(out.rows || []).map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>)}</tbody></table>
      </div>
    </div>
  );
  if (out.kind === "bars") return (
    <div>
      <div className="muted small">{out.title}</div>
      {(out.labels || []).map((l, i) => {
        const max = Math.max(...(out.values || [1]));
        return <div key={l} style={{ display: "flex", gap: 8, alignItems: "center", margin: "2px 0" }}>
          <span className="small" style={{ width: 90 }}>{l}</span>
          <span style={{ height: 8, width: Math.max(2, (out.values || [])[i] / max * 180), background: "var(--emerald)", borderRadius: 4 }} />
          <span className="small muted">{(out.values || [])[i]}{out.unit || ""}</span>
        </div>;
      })}
    </div>
  );
  if (out.kind === "metrics") return (
    <div>
      <div className="muted small">{out.title}</div>
      <div className="cards">{(out.items || []).map((it) => (
        <div className="card" key={it.label}><div className="k">{it.label}</div><div className="v">{it.value}</div></div>))}</div>
      {out.note && <p className="muted small">{out.note}</p>}
    </div>
  );
  return <pre>{out.text || ""}</pre>;
}

export function Notebook({ me }: { me: Me }) {
  const list = useLoad<{ notebooks: { id: number; title: string; cells: number; updated: number }[] }>(() => api("/notebooks"), []);
  const [openId, setOpenId] = useState<number | null>(null);
  const nb = useLoad<Notebook>(() => (openId ? api<Notebook>("/notebooks/" + openId) : Promise.resolve(null as any)), [openId]);
  const receipts = useLoad<{ receipts: { seq: number; hash: string; prev: string; actor: string; action: string; detail: string; ts: number }[] }>(
    () => (openId ? api("/notebooks/" + openId + "/receipts") : Promise.resolve(null as any)), [openId]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [drafts, setDrafts] = useState<Record<number, string>>({});
  const [vars, setVars] = useState<{ name: string; type: string; value: string }[]>([]);

  async function act(fn: () => Promise<any>) {
    setBusy(true); setErr(null);
    try { await fn(); nb.reload(); list.reload(); }
    catch (e: any) { setErr(e?.message || "failed"); }
    finally { setBusy(false); }
  }

  async function create() {
    const n = await api<Notebook>("/notebooks", { title: newTitle || "Untitled notebook" });
    setNewTitle(""); setOpenId(n.id);
  }

  const cur = nb.data;

  async function downloadIpynb(id: number, title: string) {
    setErr(null);
    try {
      const doc = await api<any>("/notebooks/" + id + "/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(doc, null, 1)], { type: "application/x-ipynb+json" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = (title || "notebook").toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".ipynb";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) { setErr(e?.message || "export failed"); }
  }

  async function downloadSource(id: number, provider: "kaggle" | "colab") {
    setBusy(true); setErr(null);
    try {
      const data = await api<{filename:string;base64:string;execution_status:string}>("/notebooks/" + id + "/external-export", {provider});
      if (data.execution_status !== "not_executed") throw new Error("Invalid export status");
      const bytes = Uint8Array.from(atob(data.base64), c => c.charCodeAt(0));
      const url = URL.createObjectURL(new Blob([bytes], {type:"application/zip"}));
      const a = document.createElement("a"); a.href = url; a.download = data.filename; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e: any) { setErr(e?.message || "Source export failed"); }
    finally { setBusy(false); }
  }

  return (
    <section>
      <h2>Notebook</h2>
      <p className="muted">
        Educational notebooks. The kernel is <b>simulated</b> — a rule table answers canned outputs and nothing is
        executed. Every result is labelled <code>simulated</code>.
      </p>
      {err && <p className="error" role="alert">{err}</p>}

      <div className="cards">
        {list.data?.notebooks.map((n) => (
          <div className="card" key={n.id}>
            <div className="k">{n.cells} cells · {fmtTime(n.updated)}</div>
            <div><b>{n.title}</b></div>
            <button onClick={() => { setOpenId(n.id); setVars([]); }}>Open</button>
          </div>
        ))}
      </div>

      <div className="item">
        <label className="field"><span>New notebook</span>
          <input value={newTitle} onChange={(e) => setNewTitle(e.target.value)} placeholder="Lab 1 — triage notes" /></label>
        <button disabled={busy} onClick={() => act(create)}>Create</button>
      </div>

      {cur && (
        <div>
          <h3 style={{ marginTop: 14 }}>{cur.title} <span className="pill">simulated kernel</span></h3>
          <div className="item">
            <p className="muted">Source-only package. Review source and receipts for sensitive data before manual upload. No external execution is performed and simulated outputs are omitted.</p>
            <button disabled={busy} onClick={() => downloadSource(cur.id, "kaggle")}>Export Kaggle source ZIP</button>
            <button disabled={busy} onClick={() => downloadSource(cur.id, "colab")}>Export Colab source ZIP</button>
          </div>
          {cur.cells.map((c) => (
            <div className="item" key={c.id}>
              <div className="item-head">
                <span className="pill">{c.kind}{c.runs ? " · ran " + c.runs + "×" : ""}</span>
                {c.kind === "code" && (
                  <select aria-label="Cell language" value={c.lang || "python"}
                    onChange={(e) => act(() => api("/notebooks/" + cur.id + "/cells/" + c.id, { source: c.source, lang: e.target.value }))}>
                    <option value="python">python</option>
                    <option value="javascript">javascript</option>
                    <option value="bash">bash</option>
                  </select>
                )}
                {c.kind === "code" && (
                  <button disabled={busy} onClick={() => act(async () => {
                    const r = await api<any>("/notebooks/" + cur.id + "/cells/" + c.id + "/run", {});
                    setVars(r.vars || []);
                  })}>Run</button>
                )}
                <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/cells/" + c.id + "/delete", {}))}>Delete</button>
              </div>
              <textarea
                aria-label={c.kind + " cell"}
                value={drafts[c.id] ?? c.source}
                onChange={(e) => setDrafts({ ...drafts, [c.id]: e.target.value })}
                onBlur={() => {
                  const v = drafts[c.id];
                  if (v !== undefined && v !== c.source) act(() => api("/notebooks/" + cur.id + "/cells/" + c.id, { source: v }));
                }}
                rows={c.kind === "markdown" ? 3 : 6}
                style={{ width: "100%", fontFamily: "ui-monospace, monospace", background: "var(--surface)", color: "var(--text)", border: "1px solid var(--line)", borderRadius: 8, padding: 8 }}
              />
              {c.output && (
                <div style={{ marginTop: 8 }}>
                  <Output out={c.output.output} />
                  {c.output.simulated && <span className="pill">simulated</span>}
                </div>
              )}
            </div>
          ))}
          <div className="item">
            <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/cells", { kind: "code", source: "" }))}>+ code cell</button>{" "}
            <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/cells", { kind: "markdown", source: "" }))}>+ markdown cell</button>{" "}
            <button disabled={busy} onClick={() => act(async () => { await api("/notebooks/" + cur.id + "/run", {}); })}>Run all</button>{" "}
            <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/restart", {}))}>Restart kernel</button>{" "}
            <button disabled={busy} onClick={() => downloadIpynb(cur.id, cur.title)}>Download .ipynb</button>
          </div>
          {receipts.data?.receipts && receipts.data.receipts.length > 0 && (
            <div className="item">
              <h3>Receipts <span className="muted small">(hash-chained, newest first)</span></h3>
              <table><thead><tr><th>Seq</th><th>Action</th><th>Detail</th><th>Hash</th></tr></thead>
                <tbody>{receipts.data.receipts.slice(0, 12).map((r) => (
                  <tr key={r.seq}><td>{r.seq}</td><td>{r.action}</td><td>{r.detail}</td><td><code>{r.hash.slice(0, 12)}…</code></td></tr>
                ))}</tbody></table>
            </div>
          )}
          {vars.length > 0 && (
            <div className="item">
              <h3>Variables</h3>
              <table><thead><tr><th>Name</th><th>Type</th><th>Value</th></tr></thead>
                <tbody>{vars.map((v) => <tr key={v.name}><td><code>{v.name}</code></td><td>{v.type}</td><td>{v.value}</td></tr>)}</tbody></table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
