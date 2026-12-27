import { useState } from "react";
import { api, type Me } from "./api";
import { useLoad, fmtTime } from "./hooks";

type Sub = { id: number; title: string; status: string; score: number; vector: string };

/* ------------------------------------------------------------------ TeamSpace */

export function TeamSpace({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/teams"), []);
  const [name, setName] = useState("");
  const [inv, setInv] = useState({ team_id: 0, email: "" });
  const [code, setCode] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  const owned = (data?.teams || []).filter((t: any) => t.role === "owner");

  return (
    <section>
      <h2>TeamSpace</h2>
      <p className="muted">Teams, invitations and membership. The team owner invites; the invitee accepts with the code.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={(e) => { e.preventDefault(); act("/teams", { name }, "Team created"); setName(""); }}>
        <h3>New team</h3>
        <div className="row">
          <input placeholder="team name" aria-label="team name" value={name} onChange={(e) => setName(e.target.value)} required />
          <button className="primary">Create team</button>
        </div>
      </form>

      {data?.invites?.length > 0 && (
        <article className="item">
          <h3>Your invites</h3>
          {data.invites.map((i: any) => (
            <div key={i.code} className="row">
              <span>{i.name} · code <code>{i.code}</code></span>
              <button className="primary" onClick={() => act("/teams/accept", { code: i.code }, "Joined " + i.name)}>Accept invite</button>
            </div>
          ))}
        </article>
      )}

      {owned.length > 0 && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); act("/teams/invite", { team_id: Number(inv.team_id), email: inv.email }, "Invite created"); }}>
          <h3>Invite someone</h3>
          <div className="row">
            <select value={inv.team_id} onChange={(e) => setInv({ ...inv, team_id: Number(e.target.value) })} aria-label="team">
              <option value={0}>Select team…</option>
              {owned.map((t: any) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
            <input placeholder="email" aria-label="invite email" value={inv.email} onChange={(e) => setInv({ ...inv, email: e.target.value })} required />
            <button className="primary">Create invite</button>
          </div>
        </form>
      )}

      <div className="row">
        <input placeholder="invite code" aria-label="invite code" value={code} onChange={(e) => setCode(e.target.value)} />
        <button onClick={() => act("/teams/accept", { code }, "Joined team")}>Accept code</button>
      </div>

      <div className="list">
        {data?.teams?.map((t: any) => (
          <article key={t.id} className="item">
            <div className="item-head"><h3>{t.name}</h3><span className="pill ok">{t.role}</span></div>
            <p className="muted small">{t.members.length} member(s) · {t.members.map((m: any) => `#${m.user_id} (${m.role})`).join(", ")}</p>
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.email}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ComplianceCenter */

export function ComplianceCenter({ me }: { me: Me }) {
  const { data, err, loading } = useLoad<any>(() => api("/compliance"), []);
  return (
    <section>
      <h2>ComplianceCenter</h2>
      <p className="muted">Controls computed from the live database and keyring — not a static checklist.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <>
          <div className="cards">
            <div className="card"><div className="k">Controls passing</div><div className="v">{data.passed}/{data.total}</div></div>
          </div>
          <table className="table">
            <thead><tr><th>ID</th><th>Control</th><th>State</th><th>Evidence</th></tr></thead>
            <tbody>
              {data.controls.map((c: any) => (
                <tr key={c.id}>
                  <td className="mono">{c.id}</td>
                  <td>{c.name}</td>
                  <td><span className={`pill ${c.ok ? "ok" : "warn"}`}>{c.ok ? "pass" : "fail"}</span></td>
                  <td className="muted small">{c.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      {me.role === "hunter" && <p className="muted small">Compliance controls are visible to sponsor, judge and admin accounts.</p>}
    </section>
  );
}

/* ------------------------------------------------------------------ DisclosureCenter */

export function DisclosureCenter({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/disclosures"), []);
  const subs = useLoad<Sub[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState(0);
  const [advisory, setAdvisory] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const staff = me.role !== "hunter";
  const validated = (subs.data || []).filter((s) => s.status === "validated");

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>DisclosureCenter</h2>
      <p className="muted">Coordinated disclosure for a validated report: draft → sponsor notified → embargoed → published.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      {staff && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); act("/disclosures", { submission_id: Number(sid), advisory }, "Disclosure created"); }}>
          <h3>Start a disclosure</h3>
          <div className="grid2">
            <label className="field"><span>Validated report</span>
              <select value={sid} onChange={(e) => setSid(Number(e.target.value))} required>
                <option value={0}>Select…</option>
                {validated.map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title}</option>)}
              </select>
            </label>
            <label className="field"><span>Advisory text</span>
              <input value={advisory} onChange={(e) => setAdvisory(e.target.value)} placeholder="short advisory" />
            </label>
          </div>
          <button className="primary">Create disclosure</button>
        </form>
      )}

      <div className="list">
        {data?.map((d: any) => (
          <article key={d.id} className="item">
            <div className="item-head">
              <h3>#{d.id} · report #{d.submission_id} {d.title}</h3>
              <span className={`pill ${d.state === "published" ? "ok" : "warn"}`}>{d.state}</span>
            </div>
            {d.advisory && <p className="small">{d.advisory}</p>}
            {staff && d.state !== "published" && (
              <button className="primary" onClick={() => act("/disclosures/advance", { id: d.id }, "State advanced")}>Advance state</button>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ DisputeCourt */

export function DisputeCourt({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/disputes"), []);
  const subs = useLoad<Sub[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState(0);
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const decided = (subs.data || []).filter((s) => s.status !== "pending");

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>DisputeCourt</h2>
      <p className="muted">A hunter appeals a decided report; a judge who did not make the original decision rules on it.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      {me.role === "hunter" && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); act("/disputes", { submission_id: Number(sid), reason }, "Appeal filed"); }}>
          <h3>File an appeal</h3>
          <div className="grid2">
            <label className="field"><span>Decided report</span>
              <select value={sid} onChange={(e) => setSid(Number(e.target.value))} required>
                <option value={0}>Select…</option>
                {decided.map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title} ({s.status})</option>)}
              </select>
            </label>
            <label className="field"><span>Reason</span>
              <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="why the decision is wrong" required />
            </label>
          </div>
          <button className="primary">File appeal</button>
        </form>
      )}

      <div className="list">
        {data?.map((d: any) => (
          <article key={d.id} className="item">
            <div className="item-head">
              <h3>#{d.id} · report #{d.submission_id} {d.title}</h3>
              <span className={`pill ${d.state === "decided" ? "ok" : "warn"}`}>{d.state}{d.outcome ? " · " + d.outcome : ""}</span>
            </div>
            <p className="small">{d.reason}</p>
            {me.role === "judge" && d.state === "open" && (
              <div className="row">
                <button className="primary" onClick={() => act("/disputes/decide", { id: d.id, outcome: "upheld" }, "Appeal upheld")}>Upheld</button>
                <button className="ghost" onClick={() => act("/disputes/decide", { id: d.id, outcome: "overturned" }, "Appeal overturned")}>Overturned</button>
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ ProofVault */

export function ProofVault({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/vault"), []);
  const subs = useLoad<Sub[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState(0);
  const [name, setName] = useState("poc.txt");
  const [content, setContent] = useState("");
  const [revealed, setRevealed] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  async function store(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try {
      const out = await api<{ id: number; sha256: string }>("/vault", { submission_id: Number(sid), name, content });
      setMsg(`Stored (encrypted) · sha256 ${out.sha256.slice(0, 16)}…`);
      setContent(""); reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  async function reveal(id: number) {
    setMsg(null);
    try { setRevealed(await api("/vault/reveal", { id })); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ProofVault</h2>
      <p className="muted">Evidence is encrypted at rest with AES-GCM (key derived from the server passphrase) and stored with its SHA-256.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={store}>
        <h3>Store evidence</h3>
        <div className="grid2">
          <label className="field"><span>Report</span>
            <select value={sid} onChange={(e) => setSid(Number(e.target.value))} required>
              <option value={0}>Select…</option>
              {(subs.data || []).map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title}</option>)}
            </select>
          </label>
          <label className="field"><span>Name</span>
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </label>
        </div>
        <label className="field"><span>Evidence text</span>
          <textarea rows={4} value={content} onChange={(e) => setContent(e.target.value)} required />
        </label>
        <button className="primary">Encrypt and store</button>
      </form>

      <div className="list">
        {data?.map((v: any) => (
          <article key={v.id} className="item">
            <div className="item-head">
              <h3>#{v.id} {v.name}</h3>
              <span className="pill">report #{v.submission_id}</span>
            </div>
            <p className="muted small mono">{v.sha256}</p>
            <p className="muted small">{v.size} bytes ciphertext · {fmtTime(v.created)}</p>
            <button onClick={() => reveal(v.id)}>Reveal</button>
          </article>
        ))}
      </div>

      {revealed && (
        <article className="item">
          <h3>Decrypted evidence · {revealed.name}</h3>
          <pre>{revealed.content}</pre>
        </article>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ReplayLab */

export function ReplayLab({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/replay"), []);
  const subs = useLoad<Sub[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState(0);
  const [pkg, setPkg] = useState<any>(null);
  const [verified, setVerified] = useState<boolean | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  async function build() {
    setMsg(null); setPkg(null); setVerified(null);
    try {
      const out = await api<any>("/replay/package", { submission_id: Number(sid) });
      setPkg(out.package); setMsg("Replay package signed."); reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  async function verify() {
    try { setVerified((await api<any>("/replay/verify", { package: pkg })).verified); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ReplayLab</h2>
      <p className="muted">
        A replay package binds the submission, decision, remediation and regression receipts with the evidence hashes into one
        signed record. It records the chain — no code is executed.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <div className="row">
        <select value={sid} onChange={(e) => setSid(Number(e.target.value))} aria-label="report">
          <option value={0}>Select report…</option>
          {(subs.data || []).map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title}</option>)}
        </select>
        <button className="primary" onClick={build} disabled={!sid}>Build replay package</button>
      </div>

      {pkg && (
        <article className="item">
          <h3>Package sha256 <code>{pkg.sha256}</code></h3>
          <pre>{JSON.stringify(pkg.payload, null, 2)}</pre>
          <div className="row">
            <button onClick={verify}>Verify package</button>
            {verified !== null && <span className={verified ? "notice" : "error"}>{verified ? "signature valid" : "signature invalid"}</span>}
          </div>
        </article>
      )}

      <div className="list">
        {data?.map((r: any) => (
          <article key={r.id} className="item">
            <div className="item-head"><h3>#{r.id} · report #{r.submission_id}</h3><span className="mono small muted">{String(r.sha256).slice(0, 16)}…</span></div>
            <p className="muted small">{fmtTime(r.created)}</p>
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ TrustGraph */

export function TrustGraph({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/trust"), []);
  const [msg, setMsg] = useState<string | null>(null);

  async function revoke(kid: string) {
    setMsg(null);
    try { await api("/trust/revoke", { kid }); setMsg("Key revoked: " + kid); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>TrustGraph</h2>
      <p className="muted">Issuer keys in the keyring, how many receipts each signed, and revocation state.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <table className="table">
          <thead><tr><th>Key id</th><th>Public key</th><th>Receipts</th><th>State</th><th /></tr></thead>
          <tbody>
            {data.keys.map((k: any) => (
              <tr key={k.kid}>
                <td className="mono">{k.kid}{k.kid === data.active ? " · active" : ""}</td>
                <td className="mono small">{String(k.pub).slice(0, 24)}…</td>
                <td>{k.receipts}</td>
                <td><span className={`pill ${k.revoked ? "warn" : "ok"}`}>{k.revoked ? "revoked" : "trusted"}</span></td>
                <td>
                  {me.role === "admin" && !k.revoked && k.kid !== data.active && (
                    <button onClick={() => revoke(k.kid)}>Revoke</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ Hackbot AI */

export function Hackbot({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/hackbot"), []);
  const subs = useLoad<Sub[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState(0);
  const [result, setResult] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  async function assess() {
    setMsg(null); setResult(null);
    try { setResult(await api("/hackbot/assess", { submission_id: Number(sid) })); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>Hackbot AI</h2>
      <p className="muted">
        This build ships the <b>non-LLM rule baseline</b> only: a deterministic report-quality scorer. No model inference is
        connected, and the response says so (<code>llm: false</code>).
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <div className="row">
        <select value={sid} onChange={(e) => setSid(Number(e.target.value))} aria-label="report">
          <option value={0}>Select report…</option>
          {(subs.data || []).map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title}</option>)}
        </select>
        <button className="primary" onClick={assess} disabled={!sid}>Assess report</button>
      </div>

      {result && (
        <article className="item">
          <div className="item-head"><h3>Report #{result.submission_id}</h3><span className="pill">{result.recommendation}</span></div>
          <p className="small">Quality <b>{result.quality}</b>/100 · engine <code>{result.engine}</code> · llm <code>{String(result.llm)}</code></p>
          <ul className="checks">
            {result.checks.map((c: any) => (
              <li key={c.name}><span className={c.ok ? "notice" : "error"}>{c.ok ? "✓" : "✗"}</span> {c.name}</li>
            ))}
          </ul>
        </article>
      )}

      <div className="list">
        {data?.map((a: any) => (
          <article key={a.id} className="item">
            <div className="item-head"><h3>Report #{a.submission_id}</h3><span className="pill">{a.recommendation}</span></div>
            <p className="muted small">quality {a.quality} · {a.engine} · {fmtTime(a.created)}</p>
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ AI Security Arena */

export function Arena2({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/arena"), []);
  const [msg, setMsg] = useState<string | null>(null);

  async function run() {
    setMsg(null);
    try {
      const out = await api<any>("/arena/run", {});
      setMsg(out.n === 0 ? out.note : `Evaluated ${out.n} human decisions · agreement ${out.agreement}`);
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>AI Security Arena</h2>
      <p className="muted">
        Runs the deterministic rule baseline against the judge decisions in your tenant and reports the agreement.
        The target is the rule baseline, not an LLM.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      <div className="row"><button className="primary" onClick={run}>Run evaluation</button></div>
      <table className="table">
        <thead><tr><th>Run</th><th>Reports</th><th>Agreement</th><th>Engine</th><th>When</th></tr></thead>
        <tbody>
          {data?.map((r: any) => (
            <tr key={r.id}>
              <td>#{r.id}</td><td>{r.n}</td><td>{r.agreement}</td>
              <td className="mono small">{r.engine}</td><td>{fmtTime(r.created)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ModelBench */

export function ModelBench({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/bench"), []);
  const [msg, setMsg] = useState<string | null>(null);

  async function run() {
    setMsg(null);
    try {
      const out = await api<any>("/bench/run", {});
      setMsg(`Benchmark run: accuracy ${out.accuracy} · precision ${out.precision} · recall ${out.recall}`);
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ModelBench</h2>
      <p className="muted">
        Reproducible evaluation of the rule baseline over a frozen 20-case dataset. The dataset is synthetic and small;
        the numbers describe this baseline only.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <>
          <div className="cards">
            <div className="card"><div className="k">Dataset cases</div><div className="v">{data.dataset_size}</div></div>
            <div className="card wide"><div className="k">Dataset digest (sha256)</div><div className="v mono small">{data.dataset_digest}</div></div>
          </div>
          <div className="row"><button className="primary" onClick={run}>Run benchmark</button></div>
          <table className="table">
            <thead><tr><th>Run</th><th>N</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>When</th></tr></thead>
            <tbody>
              {data.runs.map((r: any) => (
                <tr key={r.id}>
                  <td>#{r.id}</td><td>{r.n}</td><td>{r.accuracy}</td><td>{r.precision}</td><td>{r.recall}</td>
                  <td>{fmtTime(r.created)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}
