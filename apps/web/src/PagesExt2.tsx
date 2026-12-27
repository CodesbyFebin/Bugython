import { useState } from "react";
import { api, type Me } from "./api";
import { useLoad, fmtTime, fmtMoney } from "./hooks";

type Sub = { id: number; title: string; status: string; score: number };

/* ------------------------------------------------------------------ AgentGovernance */

export function AgentGovernance({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/agents"), []);
  const [form, setForm] = useState({ agent: "triage-bot", action: "", subject: "", note: "" });
  const [msg, setMsg] = useState<string | null>(null);
  const canDecide = me.role === "judge" || me.role === "admin";

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>AgentGovernance</h2>
      <p className="muted">An approval ledger for agent actions. A judge or admin approves or rejects; the decision is signed with Ed25519.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={(e) => { e.preventDefault(); act("/agents/request", form, "Action requested"); setForm({ ...form, action: "", subject: "", note: "" }); }}>
        <h3>Request an action approval</h3>
        <div className="grid2">
          <label className="field"><span>Agent</span><input value={form.agent} onChange={(e) => setForm({ ...form, agent: e.target.value })} /></label>
          <label className="field"><span>Action</span><input value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value })} required /></label>
          <label className="field"><span>Subject</span><input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} /></label>
          <label className="field"><span>Note</span><input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} /></label>
        </div>
        <button className="primary">Request approval</button>
      </form>

      <div className="list">
        {data?.map((a: any) => (
          <article key={a.id} className="item">
            <div className="item-head">
              <h3>#{a.id} {a.agent} · {a.action}</h3>
              <span className={`pill ${a.state === "pending" ? "warn" : "ok"}`}>{a.state}</span>
            </div>
            <p className="muted small">{a.subject} · {fmtTime(a.created)}</p>
            {canDecide && a.state === "pending" && (
              <div className="row">
                <button className="primary" onClick={() => act("/agents/decide", { id: a.id, decision: "approved" }, "Approved")}>Approve</button>
                <button className="ghost" onClick={() => act("/agents/decide", { id: a.id, decision: "rejected" }, "Rejected")}>Reject</button>
              </div>
            )}
            {a.receipt && <details><summary>Signed decision</summary><pre>{JSON.stringify(JSON.parse(a.receipt).payload, null, 2)}</pre></details>}
          </article>
        ))}
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ CyberAcademy */

export function CyberAcademy({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/academy"), []);
  const [msg, setMsg] = useState<string | null>(null);

  async function complete(lesson_id: number) {
    setMsg(null);
    try { await api("/academy/complete", { lesson_id }); setMsg("Lesson completed"); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>CyberAcademy</h2>
      <p className="muted">Short lessons on defensive security. Progress is stored per account.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <div className="cards">
          <div className="card"><div className="k">Progress</div><div className="v">{data.completed}/{data.total}</div></div>
        </div>
      )}
      <div className="list">
        {data?.courses?.map((c: any) => (
          <article key={c.id} className="item">
            <div className="item-head">
              <h3>{c.title}</h3>
              <span className="pill">{c.domain} · {c.level}</span>
            </div>
            <p className="muted small">{c.summary}</p>
            {c.lessons.map((l: any) => (
              <div key={l.id} className="lesson">
                <div className="item-head">
                  <b>{l.ord}. {l.title}</b>
                  {l.done
                    ? <span className="pill ok">done</span>
                    : <button onClick={() => complete(l.id)}>Mark complete</button>}
                </div>
                <p className="small">{l.body}</p>
              </div>
            ))}
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ CyberLab */

export function CyberLab({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/labs"), []);
  const chs = useLoad<any[]>(() => api("/challenges"), []);
  const [lab, setLab] = useState(0);
  const [cid, setCid] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const joined = (chs.data || []).filter((c) => c.joined);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>CyberLab</h2>
      <p className="muted">
        Educational lab catalog. A session can only start against a live, authorized challenge you joined — and
        <b> execution is disabled</b> in this build: the session is a record, no sandbox runs.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      {data?.runtime && <article className="item">
        <div className="item-head">
          <h3>{data.runtime.name}</h3>
          <span className="pill">{data.runtime.source_status === "verified" ? "Pinned source verified" : "Source unavailable"}</span>
        </div>
        <p className="muted small">Commit <code>{data.runtime.commit.slice(0, 12)}</code> · {data.runtime.verified_files} source files checked.</p>
        <p>Sandbox execution is disabled. The imported control plane is not connected to this tenant or authorized to execute lab sessions.</p>
        <a href="https://github.com/CodesbyFebin/HackAsandboX/tree/5719add7fd01942e26dbe3ed96f03a20bec5f5fe" target="_blank" rel="noopener noreferrer">View pinned HackaSandbox source</a>
      </article>}

      <div className="row">
        <select value={lab} onChange={(e) => setLab(Number(e.target.value))} aria-label="lab">
          <option value={0}>Select lab…</option>
          {data?.labs?.map((l: any) => <option key={l.id} value={l.id}>{l.title} ({l.difficulty})</option>)}
        </select>
        <select value={cid} onChange={(e) => setCid(e.target.value)} aria-label="challenge">
          <option value="">Select joined challenge…</option>
          {joined.map((c: any) => <option key={c.id} value={c.id}>{c.title} ({c.id})</option>)}
        </select>
        <button className="primary" disabled={!lab || !cid} onClick={() => act("/labs/start", { lab_id: lab, challenge_id: cid }, "Lab session authorized")}>
          Start session
        </button>
      </div>

      <div className="list">
        {data?.labs?.map((l: any) => (
          <article key={l.id} className="item">
            <div className="item-head"><h3>{l.title}</h3><span className="pill">{l.domain} · {l.difficulty}</span></div>
            <p className="muted small">{l.objectives}</p>
          </article>
        ))}
      </div>

      <h3>My sessions</h3>
      <table className="table">
        <thead><tr><th>#</th><th>Lab</th><th>Challenge</th><th>State</th><th>Started</th><th /></tr></thead>
        <tbody>
          {data?.sessions?.map((s: any) => (
            <tr key={s.id}>
              <td>{s.id}</td><td>{s.title}</td><td>{s.challenge_id}</td>
              <td><span className={`pill ${s.state === "closed" ? "" : "ok"}`}>{s.state}</span></td>
              <td>{fmtTime(s.created)}</td>
              <td>{s.state !== "closed" && <button onClick={() => act("/labs/end", { session_id: s.id }, "Session closed")}>End</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ CampusLeague */

export function CampusLeague({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/campus"), []);
  const [inst, setInst] = useState({ name: "", code: "" });
  const [code, setCode] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>CampusLeague</h2>
      <p className="muted">Institutions, membership and standings. Points come from the real reward ledger of the members.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={(e) => { e.preventDefault(); act("/campus/institution", inst, "Institution created"); setInst({ name: "", code: "" }); }}>
        <h3>Create an institution</h3>
        <div className="row">
          <input placeholder="institution name" aria-label="institution name" value={inst.name} onChange={(e) => setInst({ ...inst, name: e.target.value })} required />
          <input placeholder="code" aria-label="institution code" value={inst.code} onChange={(e) => setInst({ ...inst, code: e.target.value })} required />
          <button className="primary">Create</button>
        </div>
      </form>

      <div className="row">
        <input placeholder="join code" aria-label="join code" value={code} onChange={(e) => setCode(e.target.value)} />
        <button onClick={() => act("/campus/join", { code }, "Joined institution")}>Join with code</button>
      </div>

      <table className="table">
        <thead><tr><th>#</th><th>Institution</th><th>Members</th><th>Points</th><th>Validated</th><th /></tr></thead>
        <tbody>
          {data?.institutions?.map((i: any, idx: number) => (
            <tr key={i.id}>
              <td>{idx + 1}</td><td>{i.name} <span className="muted mono small">{i.code}</span></td>
              <td>{i.members}</td><td>{i.points}</td><td>{i.validated}</td>
              <td>{i.mine && <span className="pill ok">member</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ TalentHub */

export function TalentHub({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/talent"), []);
  const [form, setForm] = useState({ headline: "", skills: "", consent: false });
  const [msg, setMsg] = useState<string | null>(null);

  async function save(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try { await api("/talent/profile", form); setMsg(form.consent ? "Profile saved and shared" : "Profile saved (not shared)"); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>TalentHub</h2>
      <p className="muted">A researcher profile is only listed when you consent. Other users see your alias, never your email.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={save}>
        <h3>My profile</h3>
        <div className="grid2">
          <label className="field"><span>Headline</span>
            <input value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} placeholder="API hunter" />
          </label>
          <label className="field"><span>Skills</span>
            <input value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} placeholder="API, crypto" />
          </label>
        </div>
        <label className="row">
          <input type="checkbox" checked={form.consent} onChange={(e) => setForm({ ...form, consent: e.target.checked })} />
          <span>Share my profile in TalentHub</span>
        </label>
        <button className="primary">Save profile</button>
      </form>

      <h3>Shared profiles</h3>
      <div className="list">
        {data?.profiles?.map((p: any) => (
          <article key={p.alias} className="item">
            <div className="item-head"><h3 className="mono">{p.alias}</h3><span className="pill ok">{p.validated} validated</span></div>
            <p className="small">{p.headline}</p>
            <p className="muted small">{p.skills}</p>
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ SponsorHub */

export function SponsorHub({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/sponsorhub"), []);
  const [form, setForm] = useState({ org_name: "", contact: "" });
  const [verifyTenant, setVerifyTenant] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>SponsorHub</h2>
      <p className="muted">Sponsor organisation profile. Verification is done by an admin, never by the sponsor itself.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <div className="cards">
          <div className="card"><div className="k">Organisation</div><div className="v small">{data.profile?.org_name || "not set"}</div></div>
          <div className="card"><div className="k">Verification</div><div className="v small">{data.verified ? "verified" : "unverified"}</div></div>
        </div>
      )}
      {(me.role === "sponsor" || me.role === "admin") && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); act("/sponsorhub/profile", form, "Organisation saved"); }}>
          <h3>Organisation profile</h3>
          <div className="grid2">
            <label className="field"><span>Organisation name</span>
              <input value={form.org_name} onChange={(e) => setForm({ ...form, org_name: e.target.value })} required />
            </label>
            <label className="field"><span>Contact</span>
              <input value={form.contact} onChange={(e) => setForm({ ...form, contact: e.target.value })} />
            </label>
          </div>
          <button className="primary">Save</button>
        </form>
      )}
      {me.role === "admin" && (
        <div className="row">
          <input placeholder="tenant email to verify" aria-label="tenant to verify"
            value={verifyTenant} onChange={(e) => setVerifyTenant(e.target.value)} />
          <button className="primary" onClick={() => act("/sponsorhub/verify", { tenant: verifyTenant }, "Organisation verified")}>
            Verify organisation
          </button>
        </div>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ProgramMarketplace */

export function ProgramMarketplace({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/marketplace"), []);
  const [msg, setMsg] = useState<string | null>(null);

  async function join(id: string) {
    setMsg(null);
    try { await api("/join", { challenge_id: id }); setMsg("Joined " + id); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ProgramMarketplace</h2>
      <p className="muted">Live, authorized programs you can join. Only programs with a valid authorization receipt are listed.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.length === 0 && <p className="muted">No authorized programs are live right now.</p>}
      <div className="list">
        {data?.map((p: any) => (
          <article key={p.id} className="item">
            <div className="item-head">
              <h3>{p.title} <span className="muted mono small">({p.id})</span></h3>
              <span className="pill">{p.track}</span>
            </div>
            <p className="muted small">
              {p.sponsor} · scope <code>{p.scope}</code> · pool {fmtMoney(p.pool_inr)} · closes {fmtTime(p.deadline)}
            </p>
            {!p.joined
              ? <button className="primary" onClick={() => join(p.id)}>Join</button>
              : <span className="pill ok">joined</span>}
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ ResearcherContracts */

export function ResearcherContracts({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/contracts"), []);
  const [form, setForm] = useState({ title: "", body: "" });
  const [msg, setMsg] = useState<string | null>(null);
  const staff = me.role !== "hunter";

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ResearcherContracts</h2>
      <p className="muted">Versioned agreements. Accepting records your user id and the SHA-256 of the text you accepted.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      {staff && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); act("/contracts", form, "Contract version created"); setForm({ title: "", body: "" }); }}>
          <h3>New contract version</h3>
          <div className="grid2">
            <label className="field"><span>Title</span><input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></label>
          </div>
          <label className="field"><span>Body</span><textarea rows={3} value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} required /></label>
          <button className="primary">Publish version</button>
        </form>
      )}

      <div className="list">
        {data?.map((c: any) => (
          <article key={c.id} className="item">
            <div className="item-head">
              <h3>{c.title} <span className="muted">v{c.version}</span></h3>
              {c.accepted ? <span className="pill ok">accepted</span> : <span className="pill warn">not accepted</span>}
            </div>
            <p className="small">{c.body}</p>
            {!c.accepted && <button className="primary" onClick={() => act("/contracts/accept", { contract_id: c.id }, "Contract accepted")}>Accept</button>}
          </article>
        ))}
      </div>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ FundingCenter */

export function FundingCenter({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/funding"), []);
  const [form, setForm] = useState({ challenge_id: "", amount_inr: 0, note: "" });
  const [msg, setMsg] = useState<string | null>(null);

  async function allocate(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try { await api("/funding/allocate", { ...form, amount_inr: Number(form.amount_inr) }); setMsg("Allocation recorded"); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>FundingCenter</h2>
      <p className="muted">Budget and allocation records per challenge. Records only — no money moves.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <table className="table">
        <thead><tr><th>Challenge</th><th>Pool</th><th>Spent</th><th>Remaining</th></tr></thead>
        <tbody>
          {data?.challenges?.map((c: any) => (
            <tr key={c.challenge_id}>
              <td>{c.challenge_id} {c.title}</td><td>{fmtMoney(c.pool_inr)}</td>
              <td>{fmtMoney(c.spent)}</td><td>{fmtMoney(c.remaining)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <form className="form" onSubmit={allocate}>
        <h3>Record an allocation</h3>
        <div className="row">
          <select value={form.challenge_id} onChange={(e) => setForm({ ...form, challenge_id: e.target.value })} aria-label="challenge" required>
            <option value="">Challenge…</option>
            {data?.challenges?.map((c: any) => <option key={c.challenge_id} value={c.challenge_id}>{c.challenge_id} {c.title}</option>)}
          </select>
          <input type="number" min={1} aria-label="amount" value={form.amount_inr} onChange={(e) => setForm({ ...form, amount_inr: Number(e.target.value) })} />
          <input placeholder="note" aria-label="note" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
          <button className="primary">Allocate</button>
        </div>
      </form>

      <h3>Allocations</h3>
      <table className="table">
        <thead><tr><th>#</th><th>Challenge</th><th>Amount</th><th>Note</th><th>When</th></tr></thead>
        <tbody>
          {data?.allocations?.map((a: any) => (
            <tr key={a.id}><td>{a.id}</td><td>{a.challenge_id}</td><td>{fmtMoney(a.amount_inr)}</td><td>{a.note}</td><td>{fmtTime(a.created)}</td></tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ DevSecOps Connect */

export function DevSecOps({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/devsecops"), []);
  const chs = useLoad<any[]>(() => api("/challenges"), []);
  const [form, setForm] = useState({ challenge_id: "", repo: "", branch: "main" });
  const [msg, setMsg] = useState<string | null>(null);

  async function link(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try { await api("/devsecops/link", form); setMsg("Repository linked (no repository contacted)"); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>DevSecOps Connect</h2>
      <p className="muted">
        Binds a repository reference to a challenge so remediation commits have somewhere to point. This build contacts no
        repository and performs no API call.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}

      <form className="form" onSubmit={link}>
        <h3>Link a repository</h3>
        <div className="row">
          <select value={form.challenge_id} onChange={(e) => setForm({ ...form, challenge_id: e.target.value })} aria-label="challenge" required>
            <option value="">Challenge…</option>
            {(chs.data || []).map((c: any) => <option key={c.id} value={c.id}>{c.id} {c.title}</option>)}
          </select>
          <input placeholder="owner/repo" aria-label="repo" value={form.repo} onChange={(e) => setForm({ ...form, repo: e.target.value })} required />
          <input placeholder="branch" aria-label="branch" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} />
          <button className="primary">Link</button>
        </div>
      </form>

      <table className="table">
        <thead><tr><th>#</th><th>Challenge</th><th>Repo</th><th>Branch</th><th>When</th></tr></thead>
        <tbody>
          {data?.map((r: any) => (
            <tr key={r.id}><td>{r.id}</td><td>{r.challenge_id}</td><td className="mono">{r.repo}</td><td>{r.branch}</td><td>{fmtTime(r.created)}</td></tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}
