import { useState } from "react";
import { api, setToken, type Me } from "./api";
import { useLoad, fmtTime } from "./hooks";

/* ------------------------------------------------------------------ ScopeGuard */

export function ScopeGuard({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/scopeguard"), []);
  const [form, setForm] = useState({ challenge_id: "", scope: "", note: "" });
  const [msg, setMsg] = useState<string | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const list: any[] = data?.challenges || [];
  const staff = me.role !== "hunter";

  async function act(path: string, body: any, ok: string) {
    setMsg(null); setBad(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setBad(e.message || "failed"); }
  }

  return (
    <section>
      <h2>ScopeGuard</h2>
      <p className="muted">
        Scope policies: a sponsor proposes the allowed target suffix, an admin approves it (which signs the
        authorization receipt) or revokes it. Changing a scope puts the challenge back to pending.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}
      {me.role !== "hunter" && (
        <div className="row">
          <select aria-label="challenge" value={form.challenge_id} onChange={(e) => setForm({ ...form, challenge_id: e.target.value })}>
            <option value="">choose a challenge…</option>
            {list.filter((c) => c.status !== "live" || c.policy).map((c) => <option key={c.id} value={c.id}>{c.id} · {c.title}</option>)}
          </select>
          <input aria-label="scope suffix" placeholder="app.example.com" value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })} />
          <input aria-label="note" placeholder="note" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
          <button className="primary" onClick={() => act("/scopeguard/policy", form, "Scope policy proposed")}>Propose policy</button>
        </div>
      )}
      <div className="list">
        {list.map((c) => (
          <article key={c.id} className="item">
            <div className="item-head">
              <h3>{c.title} <span className="muted mono">({c.id})</span></h3>
              <span className={`pill ${c.authorized ? "ok" : "warn"}`}>{c.authorized ? "authorization receipt valid" : "no valid authorization"}</span>
            </div>
            <p className="small">Scope suffix: <code>{c.scope}</code> · status {c.status} · deadline {fmtTime(c.deadline)}</p>
            <p className="muted small">
              {c.policy ? `policy ${c.policy.state} · proposed ${fmtTime(c.policy.proposed_at)}` : "no scope policy yet"}
            </p>
            {me.role === "admin" && (
              <div className="row">
                <button onClick={() => act("/scopeguard/approve", { challenge_id: c.id }, "Scope policy approved — authorization signed")}>Approve</button>
                <button onClick={() => act("/scopeguard/revoke", { challenge_id: c.id }, "Scope policy revoked")}>Revoke</button>
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ AdminControl */

export function AdminControl({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/admin/users"), []);
  const audit = useLoad<any[]>(() => api("/audit"), []);
  const [msg, setMsg] = useState<string | null>(null);
  const [bad, setBad] = useState<string | null>(null);

  async function act(path: string, body: any, ok: string) {
    setMsg(null); setBad(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setBad(e.message || "failed"); }
  }

  return (
    <section>
      <h2>AdminControl</h2>
      <p className="muted">Users (aliases only), role changes, disable/enable, and the audit log. Admin only.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}
      {data?.users && (
        <table className="table">
          <thead><tr><th>Alias</th><th>Role</th><th>Tenant</th><th>State</th><th></th></tr></thead>
          <tbody>
            {data.users.map((u: any) => (
              <tr key={u.id}>
                <td>{u.alias}{u.self ? " (you)" : ""}</td>
                <td>
                  <select aria-label={"role for " + u.alias} value={u.role}
                    onChange={(e) => act("/admin/role", { user_id: u.id, role: e.target.value }, "Role updated")}>
                    {["hunter", "judge", "sponsor", "admin"].map((r) => <option key={r} value={r}>{r}</option>)}
                  </select>
                </td>
                <td>{u.tenant}</td>
                <td>{u.disabled ? "disabled" : "active"}</td>
                <td>
                  {!u.self && (
                    <button onClick={() => act("/admin/disable", { user_id: u.id, disabled: !u.disabled },
                      u.disabled ? "User enabled" : "User disabled")}>{u.disabled ? "Enable" : "Disable"}</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <h3>Audit log</h3>
      {audit.data && (
        <table className="table">
          <thead><tr><th>ID</th><th>Actor</th><th>Action</th><th>Detail</th><th>When</th></tr></thead>
          <tbody>
            {audit.data.slice(0, 100).map((r: any) => (
              <tr key={r.id}><td>{r.id}</td><td>{r.actor}</td><td>{r.action}</td><td>{r.detail}</td><td>{fmtTime(r.created)}</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ DuplicateIQ */

export function DuplicateIQ({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/duplicateiq"), []);
  const subs = useLoad<any[]>(() => api("/submissions"), []);
  const [sid, setSid] = useState("");
  const [out, setOut] = useState<any>(null);
  const [bad, setBad] = useState<string | null>(null);

  async function assess() {
    setBad(null); setOut(null);
    try { setOut(await api("/duplicateiq/assess", { submission_id: Number(sid) })); reload(); }
    catch (e: any) { setBad(e.message || "failed"); }
  }

  return (
    <section>
      <h2>DuplicateIQ</h2>
      <p className="muted">Duplicate assessment for a report: token overlap plus type/endpoint match. Reporters appear as aliases only — a judge decides.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}
      <div className="row">
        <select aria-label="report" value={sid} onChange={(e) => setSid(e.target.value)}>
          <option value="">choose a report…</option>
          {(subs.data || []).map((s: any) => <option key={s.id} value={s.id}>#{s.id} · {s.title}</option>)}
        </select>
        <button className="primary" disabled={!sid} onClick={assess}>Assess duplicates</button>
      </div>
      {out && (
        <article className="item">
          <div className="item-head"><h3>Report #{out.submission_id}</h3>
            <span className="pill">{out.candidates.length} candidate(s)</span></div>
          <p className="muted small">{out.note}</p>
          {out.candidates.map((c: any) => (
            <p key={c.submission_id} className="small">
              #{c.submission_id} · score {c.score} · similarity {c.similarity} · {c.title} · {c.reporter} · {c.state}
            </p>
          ))}
        </article>
      )}
      {loading && <p className="muted">Loading…</p>}
      {data?.assessments?.length > 0 && (
        <table className="table">
          <thead><tr><th>ID</th><th>Report</th><th>Candidates</th><th>When</th></tr></thead>
          <tbody>
            {data.assessments.map((a: any) => (
              <tr key={a.id}><td>{a.id}</td><td>#{a.submission_id}</td><td>{a.candidates.length}</td><td>{fmtTime(a.created)}</td></tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ RegressionGuard */

export function RegressionGuard({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<any>(() => api("/regressionguard"), []);
  const subs = useLoad<any[]>(() => api("/submissions"), []);
  const [form, setForm] = useState({ submission_id: "", commit: "", test_id: "", result: "passed" });
  const [msg, setMsg] = useState<string | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const canRecord = me.role === "judge" || me.role === "admin";

  async function record() {
    setMsg(null); setBad(null);
    try {
      await api("/regressionguard/record", { ...form, submission_id: Number(form.submission_id) });
      setMsg("Regression evidence recorded (human-attested)");
      reload();
    } catch (e: any) { setBad(e.message || "failed"); }
  }

  return (
    <section>
      <h2>RegressionGuard</h2>
      <p className="muted">
        Regression evidence bound to the remediation commit and a test id. It is <b>human-attested</b> — the platform
        does not execute code, so every record carries verified: false.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}
      {canRecord && (
        <div className="row">
          <select aria-label="submission" value={form.submission_id} onChange={(e) => setForm({ ...form, submission_id: e.target.value })}>
            <option value="">choose a report…</option>
            {(subs.data || []).filter((s: any) => s.status !== "pending").map((s: any) => <option key={s.id} value={s.id}>#{s.id} · {s.title}</option>)}
          </select>
          <input aria-label="commit" placeholder="abc1234" value={form.commit} onChange={(e) => setForm({ ...form, commit: e.target.value })} />
          <input aria-label="test id" placeholder="tests/xss_test.py::test_search" value={form.test_id} onChange={(e) => setForm({ ...form, test_id: e.target.value })} />
          <select aria-label="result" value={form.result} onChange={(e) => setForm({ ...form, result: e.target.value })}>
            <option value="passed">passed</option><option value="failed">failed</option>
          </select>
          <button className="primary" onClick={record}>Record evidence</button>
        </div>
      )}
      {loading && <p className="muted">Loading…</p>}
      {data?.records && (
        <table className="table">
          <thead><tr><th>Report</th><th>Commit</th><th>Test</th><th>Result</th><th>Kind</th><th>When</th></tr></thead>
          <tbody>
            {data.records.map((r: any) => (
              <tr key={r.id}>
                <td>#{r.submission_id}</td><td className="mono">{r.commit}</td><td className="mono">{r.test_id}</td>
                <td>{r.result}</td><td>{r.kind} · verified {String(r.verified)}</td><td>{fmtTime(r.created)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ MFA + sessions panel (dashboard) */

export function SecurityPanel({ me }: { me: Me }) {
  const mfa = useLoad<any>(() => api("/mfa"), []);
  const sessions = useLoad<any>(() => api("/sessions"), []);
  const [enrol, setEnrol] = useState<any>(null);
  const [codes, setCodes] = useState<string[] | null>(null);
  const [code, setCode] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [bad, setBad] = useState<string | null>(null);

  async function run(fn: () => Promise<void>) {
    setMsg(null); setBad(null);
    try { await fn(); mfa.reload(); sessions.reload(); } catch (e: any) { setBad(e.message || "failed"); }
  }

  return (
    <section>
      <h2>Security</h2>
      <p className="muted">
        MFA (TOTP, 6 digits, 30 s, one use per time step), 8 recovery codes, sessions with a 30-minute idle timeout,
        a 10-session cap, rotate and revoke-all.
      </p>
      {msg && <p className="notice" role="status">{msg}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}
      {mfa.data && (
        <p className="small">
          MFA: <b>{mfa.data.active ? "active" : "not active"}</b>
          {mfa.data.active && ` · recovery codes left: ${mfa.data.recovery_codes_left}`}
        </p>
      )}
      {mfa.data && !mfa.data.active && !enrol && (
        <button className="primary" onClick={() => run(async () => {
          const r = await api<any>("/mfa/enroll", {});
          setEnrol(r); setMsg("Scan the otpauth URL in your authenticator, then enter the code.");
        })}>Set up MFA</button>
      )}
      {enrol && (
        <div className="item">
          <p className="small">Secret: <code>{enrol.secret}</code></p>
          <p className="small mono">{enrol.otpauth_url}</p>
          <div className="row">
            <input aria-label="mfa code" placeholder="123456" value={code} onChange={(e) => setCode(e.target.value)} />
            <button className="primary" onClick={() => run(async () => {
              const r = await api<any>("/mfa/activate", { code });
              setCodes(r.recovery_codes); setEnrol(null); setCode("");
              setMsg("MFA is active. Save these recovery codes — they are shown once.");
            })}>Activate MFA</button>
          </div>
        </div>
      )}
      {codes && (
        <article className="item">
          <h3>Recovery codes</h3>
          <p className="mono small">{codes.join(" · ")}</p>
        </article>
      )}
      {mfa.data?.active && (
        <div className="row">
          <input aria-label="mfa code to disable" placeholder="123456" value={code} onChange={(e) => setCode(e.target.value)} />
          <button onClick={() => run(async () => { await api("/mfa/disable", { code }); setCode(""); setMsg("MFA disabled"); })}>Disable MFA</button>
        </div>
      )}
      <h3>Sessions</h3>
      {sessions.data && (
        <>
          <table className="table">
            <thead><tr><th>Session</th><th>Created</th><th>Last used</th><th>Expires</th></tr></thead>
            <tbody>
              {sessions.data.sessions.map((s: any) => (
                <tr key={s.id}><td className="mono">{s.id}</td><td>{s.created ? fmtTime(s.created) : "—"}</td>
                  <td>{s.last_used ? fmtTime(s.last_used) : "—"}</td><td>{fmtTime(s.expires)}</td></tr>
              ))}
            </tbody>
          </table>
          <div className="row">
            <button onClick={() => run(async () => { await api("/sessions/revoke-all", {}); setMsg("All sessions revoked — sign in again."); })}>Revoke all sessions</button>
            <button onClick={() => run(async () => {
              const r = await api<any>("/sessions/rotate", {});
              setToken(r.token); setMsg("Session rotated — new token issued, old sessions dead.");
            })}>Rotate session token</button>
          </div>
        </>
      )}
    </section>
  );
}
