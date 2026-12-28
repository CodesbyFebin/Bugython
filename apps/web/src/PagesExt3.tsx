import { useState } from "react";
import { api, type Me } from "./api";
import { useLoad, fmtTime } from "./hooks";

/* ------------------------------------------------------------------ SecurityKnowledgeGraph */

export function KnowledgeGraph({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/graph"), []);
  const [q, setQ] = useState("");
  const [found, setFound] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  async function search(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try { setFound(await api("/graph/query", { q })); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  const g = found || data;
  const byKind: Record<string, any[]> = {};
  (g?.nodes || []).forEach((n: any) => { (byKind[n.kind] ||= []).push(n); });

  return (
    <section>
      <h2>SecurityKnowledgeGraph</h2>
      <p className="muted">
        A graph derived from the real rows: challenges, submissions, vulnerability types and researcher aliases,
        linked by the relationships in the database.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="row" onSubmit={search}>
        <input placeholder="search nodes" aria-label="search nodes" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="primary">Search</button>
        {found && <button type="button" className="ghost" onClick={() => { setFound(null); setQ(""); }}>Clear</button>}
      </form>

      {g && (
        <div className="cards">
          <div className="card"><div className="k">Nodes</div><div className="v">{g.counts.nodes}</div></div>
          <div className="card"><div className="k">Edges</div><div className="v">{g.counts.edges}</div></div>
        </div>
      )}

      <div className="list">
        {Object.entries(byKind).map(([kind, nodes]) => (
          <article key={kind} className="item">
            <h3>{kind} <span className="muted small">({nodes.length})</span></h3>
            <p className="muted small mono">{nodes.map((n: any) => n.label).join(" · ")}</p>
          </article>
        ))}
      </div>

      {g?.edges?.length > 0 && (
        <table className="table">
          <thead><tr><th>From</th><th>Relation</th><th>To</th></tr></thead>
          <tbody>
            {g.edges.slice(0, 50).map((e: any, i: number) => (
              <tr key={i}><td className="mono small">{e.from}</td><td>{e.rel}</td><td className="mono small">{e.to}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ThreatIntelligence */

export function ThreatIntel({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/threatintel"), []);
  const [form, setForm] = useState({ kind: "domain", value: "", confidence: 50, source: "", license: "" });
  const [msg, setMsg] = useState<string | null>(null);

  async function add(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try {
      await api("/threatintel", { ...form, confidence: Number(form.confidence) });
      setMsg("Indicator recorded"); setForm({ ...form, value: "" }); reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ThreatIntelligence</h2>
      <p className="muted">
        A local indicator store. No licensed feed is connected — you record indicators you are licensed to use, and the
        server checks them against challenge scopes and submission targets.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={add}>
        <h3>Record an indicator</h3>
        <div className="grid2">
          <label className="field"><span>Kind</span>
            <select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              {["domain", "ip", "hash", "url", "cve"].map((k) => <option key={k}>{k}</option>)}
            </select>
          </label>
          <label className="field"><span>Value</span>
            <input value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} required />
          </label>
          <label className="field"><span>Confidence (0-100)</span>
            <input type="number" min={0} max={100} value={form.confidence}
              onChange={(e) => setForm({ ...form, confidence: Number(e.target.value) })} />
          </label>
          <label className="field"><span>Source</span>
            <input value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} />
          </label>
          <label className="field"><span>License</span>
            <input value={form.license} onChange={(e) => setForm({ ...form, license: e.target.value })} />
          </label>
        </div>
        <button className="primary">Record indicator</button>
      </form>

      {data?.matches?.length > 0 && (
        <article className="item">
          <h3>Matches ({data.matches.length})</h3>
          {data.matches.map((m: any) => (
            <p key={m.indicator_id} className="small">
              <code>{m.value}</code> → {m.matches.map((h: any) => `${h.type} ${h.id}`).join(", ")}
            </p>
          ))}
        </article>
      )}

      <table className="table">
        <thead><tr><th>Kind</th><th>Value</th><th>Conf.</th><th>Source</th><th>License</th></tr></thead>
        <tbody>
          {data?.indicators?.map((i: any) => (
            <tr key={i.id}>
              <td>{i.kind}</td><td className="mono small">{i.value}</td><td>{i.confidence}</td>
              <td>{i.source}</td><td>{i.license}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ BenchmarkHub */

export function BenchmarkHub({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/benchmarkhub"), []);
  const lab = useLoad<any>(() => api("/benchmarklab"), []);
  const [title, setTitle] = useState("");
  const [runId, setRunId] = useState(0);
  const [msg, setMsg] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>BenchmarkHub</h2>
      <p className="muted">
        Reproducible evaluation reports. A report pins one ModelBench run; "reproduce" re-runs the frozen set and
        compares the numbers and the dataset digest.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={(e) => { e.preventDefault(); act("/benchmarkhub", { title, run_id: Number(runId) }, "Report published"); }}>
        <h3>Publish a report from a run</h3>
        <div className="row">
          <input placeholder="report title" aria-label="report title" value={title} onChange={(e) => setTitle(e.target.value)} required />
          <select value={runId} onChange={(e) => setRunId(Number(e.target.value))} aria-label="run" required>
            <option value={0}>Select run…</option>
            {data?.runs?.map((r: any) => (
              <option key={r.id} value={r.id}>#{r.id} {r.dataset} · n={r.metrics.n}</option>
            ))}
          </select>
          <button className="primary">Publish report</button>
        </div>
      </form>

      <div className="list">
        {data?.reports?.map((r: any) => (
          <article key={r.id} className="item">
            <div className="item-head">
              <h3>#{r.id} {r.title}</h3>
              <span className="pill">{r.dataset}</span>
            </div>
            <p className="small">accuracy {r.metrics.accuracy} · precision {r.metrics.precision} · recall {r.metrics.recall} · n={r.metrics.n}</p>
            <p className="muted small mono">digest {String(r.digest).slice(0, 24)}…</p>
            <div className="row">
              <button onClick={() => act("/benchmarkhub/verify", { id: r.id }, "Reproduction checked")}>Reproduce</button>
              <button onClick={() => act("/benchmarklab/publish", { report_id: r.id }, "Published to BenchmarkLab")}>Publish to BenchmarkLab</button>
              <span className="muted small">{fmtTime(r.created)}</span>
            </div>
          </article>
        ))}
      </div>
      <h3>BenchmarkLab — public page</h3>
      <p className="muted small">
        Published reports are readable without an account. Every figure traces to the report digest and its
        publication receipt.
      </p>
      {lab.err && <p className="error" role="alert">{lab.err}</p>}
      {lab.data?.reports?.length ? (
        <div className="list">
          {lab.data.reports.map((r: any) => (
            <article key={r.id} className="item">
              <div className="item-head"><h3>{r.title}</h3><span className="pill">{r.dataset}</span></div>
              <p className="small">
                validated findings {r.validated_findings} · false-positive rate {r.false_positive_rate ?? "n/a"} ·
                accuracy {r.accuracy} · n={r.n}
              </p>
              <p className="muted small mono">digest {String(r.digest).slice(0, 24)}… · receipt {String(r.receipt_sha).slice(0, 16)}…</p>
            </article>
          ))}
        </div>
      ) : <p className="muted small">Nothing published to the BenchmarkLab yet.</p>}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ FederationHub */

export function FederationHub({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/federation"), []);
  const [peer, setPeer] = useState({ name: "", endpoint: "", pubkey: "" });
  const [verify, setVerify] = useState({ peer_id: 0, receipt: "" });
  const [exported, setExported] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  async function verifyReceipt() {
    setMsg(null);
    let receipt: any;
    try { receipt = JSON.parse(verify.receipt); } catch { setMsg("Error: not valid JSON"); return; }
    try {
      const out = await api<any>("/federation/verify", { peer_id: Number(verify.peer_id), receipt });
      setMsg(out.verified ? "Verified against the peer's pinned key" : "Signature invalid for this peer's key");
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  async function doExport() {
    setMsg(null);
    try { setExported(await api("/federation/export", {})); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>FederationHub</h2>
      <p className="muted">
        Peers you pinned a public key for. An imported receipt is verified against that pinned key — never against a key
        embedded in the receipt itself. No network call is made.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={(e) => { e.preventDefault(); act("/federation/peer", peer, "Peer added"); setPeer({ name: "", endpoint: "", pubkey: "" }); }}>
        <h3>Add a federation peer</h3>
        <div className="grid2">
          <label className="field"><span>Name</span><input value={peer.name} onChange={(e) => setPeer({ ...peer, name: e.target.value })} required /></label>
          <label className="field"><span>Endpoint</span><input value={peer.endpoint} onChange={(e) => setPeer({ ...peer, endpoint: e.target.value })} placeholder="https://peer.example" required /></label>
          <label className="field"><span>Pinned public key (hex)</span><input className="mono" value={peer.pubkey} onChange={(e) => setPeer({ ...peer, pubkey: e.target.value })} required /></label>
        </div>
        <button className="primary">Add peer</button>
      </form>

      <table className="table">
        <thead><tr><th>#</th><th>Name</th><th>Endpoint</th><th>Pinned key</th></tr></thead>
        <tbody>
          {data?.peers?.map((p: any) => (
            <tr key={p.id}>
              <td>{p.id}</td><td>{p.name}</td><td className="small">{p.endpoint}</td>
              <td className="mono small">{String(p.pubkey).slice(0, 16)}…</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="form">
        <h3>Verify an imported receipt</h3>
        <div className="row">
          <select value={verify.peer_id} onChange={(e) => setVerify({ ...verify, peer_id: Number(e.target.value) })} aria-label="peer">
            <option value={0}>Peer…</option>
            {data?.peers?.map((p: any) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
        <textarea rows={4} className="mono" placeholder='{"payload":{…},"sha256":"…","signature":"…"}'
          aria-label="receipt JSON" value={verify.receipt} onChange={(e) => setVerify({ ...verify, receipt: e.target.value })} />
        <div className="row"><button className="primary" onClick={verifyReceipt}>Verify against pinned key</button></div>
      </div>

      <h3>Imports</h3>
      <table className="table">
        <thead><tr><th>#</th><th>Peer</th><th>Kind</th><th>Verified</th><th>When</th></tr></thead>
        <tbody>
          {data?.imports?.map((i: any) => (
            <tr key={i.id}>
              <td>{i.id}</td><td>{i.peer_id}</td><td>{i.kind}</td>
              <td><span className={`pill ${i.verified ? "ok" : "warn"}`}>{i.verified ? "verified" : "rejected"}</span></td>
              <td>{fmtTime(i.created)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="row"><button onClick={doExport}>Export my tenant bundle</button></div>
      {exported && (
        <article className="item">
          <h3>Portable bundle · {exported.count} events</h3>
          <p className="mono small">head {exported.head}</p>
          <details><summary>bundle JSON</summary><pre>{JSON.stringify(exported.events.slice(-2), null, 2)}</pre></details>
        </article>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}
