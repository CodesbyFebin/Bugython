import { useState } from "react";
import { api, type Me } from "./api";
import { useLoad, fmtTime } from "./hooks";

type Job = {
  id: number; task_id: string; challenge_id: string; module: string; state: string; commit_ref: string;
  repository: string; capabilities: string[]; budget_seconds: number; outcome: string | null;
  verified: boolean; created: number; manifest_digest: string | null; osrp_receipt: any;
};

export function ExecutionCenter({ me }: { me: Me }) {
  const rt = useLoad<any>(() => api("/exec/runtime"), []);
  const jobs = useLoad<{ jobs: Job[] }>(() => api("/exec/jobs"), []);
  const challenges = useLoad<any[]>(() => api("/challenges"), []);
  const [form, setForm] = useState({ challenge_id: "", repository: "", commit: "", module: "security",
    capabilities: ["read", "test"], budgetSeconds: 120 });
  const [msg, setMsg] = useState<string | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const staff = me.role !== "hunter";

  async function run(fn: () => Promise<any>, ok: string) {
    setBusy(true); setMsg(null); setBad(null);
    try { await fn(); setMsg(ok); jobs.reload(); rt.reload(); }
    catch (e: any) { setBad(e?.message || "failed"); }
    finally { setBusy(false); }
  }

  function toggle(cap: string) {
    setForm((f) => ({ ...f, capabilities: f.capabilities.includes(cap)
      ? f.capabilities.filter((c) => c !== cap) : [...f.capabilities, cap] }));
  }

  const r = rt.data;

  return (
    <section>
      <h2>Execution center</h2>
      <p className="muted">
        Isolated execution runs on <b>HackaSandbox Sovereign OS</b> (schema hackasandbox.sovereign.v1). Bugython keeps
        the authorization and the policy; HackaSandbox runs the job and signs the evidence; Bugython verifies it and
        issues the OSRP receipt.
      </p>
      {msg && <p className="notice" role="status">{msg}</p>}
      {bad && <p className="error" role="alert">{bad}</p>}

      <article className="item">
        <div className="item-head">
          <h3>Runtime</h3>
          <span className={`pill ${r?.reachable ? "ok" : "warn"}`}>
            {r?.reachable ? "reachable" : r?.configured ? "unreachable" : "not configured"}
          </span>
        </div>
        {r?.runtime && (
          <>
            <p className="small">{r.runtime.name} · schema <code>{r.runtime.schema}</code></p>
            <p className="muted small">execution: {r.runtime.execution}</p>
            <p className="muted small mono">runtime key sha256 {String(r.runtime.public_key_sha256).slice(0, 32)}…</p>
            <p className="muted small">tasks held by the runtime: {r.runtime.tasks}</p>
          </>
        )}
        {r && !r.configured && <p className="muted small">{r.error}</p>}
        {r?.identity_error && <p className="error" role="alert">{r.identity_error}</p>}
        {r?.pinned && <p className="muted small">pinned identity since {fmtTime(r.pinned.seen)} · {r.pinned.name}</p>}
      </article>

      {staff && (
        <div className="item">
          <h3>New execution job</h3>
          <p className="muted small">Needs a challenge with a valid authorization receipt; the network is always denied.</p>
          <div className="row">
            <select aria-label="challenge" value={form.challenge_id}
              onChange={(e) => setForm({ ...form, challenge_id: e.target.value })}>
              <option value="">challenge…</option>
              {(challenges.data || []).filter((c: any) => c.authorized).map((c: any) =>
                <option key={c.id} value={c.id}>{c.id} · {c.title}</option>)}
            </select>
            <input aria-label="repository" placeholder="owner/repository" value={form.repository}
              onChange={(e) => setForm({ ...form, repository: e.target.value })} />
            <input aria-label="commit" placeholder="40-char git commit" value={form.commit}
              onChange={(e) => setForm({ ...form, commit: e.target.value })} />
            <select aria-label="module" value={form.module} onChange={(e) => setForm({ ...form, module: e.target.value })}>
              <option value="security">security</option><option value="coding">coding</option><option value="business">business</option>
            </select>
            <input aria-label="budget seconds" type="number" min={1} max={3600} value={form.budgetSeconds}
              onChange={(e) => setForm({ ...form, budgetSeconds: Number(e.target.value) })} />
          </div>
          <div className="row">
            {["read", "edit", "test", "local-security-check"].map((c) => (
              <label key={c} className="small">
                <input type="checkbox" checked={form.capabilities.includes(c)} onChange={() => toggle(c)} /> {c}
              </label>
            ))}
            <button className="primary" disabled={busy || !form.challenge_id}
              onClick={() => run(() => api("/exec/jobs", form), "Execution job created on HackaSandbox")}>Create job</button>
          </div>
        </div>
      )}

      {jobs.data && (
        <table className="table">
          <thead><tr><th>Job</th><th>Challenge</th><th>Module</th><th>State</th><th>Commit</th><th>Evidence</th><th></th></tr></thead>
          <tbody>
            {jobs.data.jobs.map((j) => (
              <tr key={j.id}>
                <td>#{j.id}</td><td>{j.challenge_id}</td><td>{j.module}</td>
                <td><span className={`pill ${j.state === "completed" ? "ok" : ""}`}>{j.state}</span></td>
                <td className="mono">{j.commit_ref.slice(0, 8)}</td>
                <td>{j.verified ? "verified" : j.osrp_receipt ? "unverified" : "—"}</td>
                <td>
                  <div className="row">
                    <button onClick={() => run(() => api(`/exec/jobs/${j.id}`), "State refreshed")}>Sync</button>
                    {(me.role === "judge" || me.role === "admin") && j.state === "awaiting_approval" && (
                      <>
                        <button onClick={() => run(() => api(`/exec/jobs/${j.id}/approve`, { decision: "approve" }), "Approved")}>Approve</button>
                        <button onClick={() => run(() => api(`/exec/jobs/${j.id}/approve`, { decision: "reject" }), "Rejected")}>Reject</button>
                      </>
                    )}
                    {j.state === "approved" && (me.role === "judge" || me.role === "admin") && (
                      <button onClick={() => run(() => api(`/exec/jobs/${j.id}/export`, {}), "Evidence exported and verified")}>Export evidence</button>
                    )}
                    {j.osrp_receipt && (
                      <button onClick={() => run(async () => {
                        const v = await api<any>(`/exec/jobs/${j.id}/verify`, {});
                        if (!v.verified) throw new Error(v.problems.join("; "));
                      }, "Evidence re-verified")}>Verify</button>
                    )}
                    {["queued", "running", "awaiting_approval"].includes(j.state) && (
                      <button onClick={() => run(() => api(`/exec/jobs/${j.id}/cancel`, {}), "Job cancelled")}>Cancel</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {jobs.data && jobs.data.jobs.length === 0 && <p className="muted small">No execution jobs yet.</p>}
      <p className="muted small">
        Evidence is signed by the HackaSandbox runtime key, then bound into an OSRP execution receipt (tenant, scope,
        policy digest, runtime identity, artifacts, commit, outcome) signed by this server.
      </p>
    </section>
  );
}
