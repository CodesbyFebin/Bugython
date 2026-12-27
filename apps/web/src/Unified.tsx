import { AgentGitWorkspace } from "./AgentGit";
import { BlackboardWorkspace } from "./Blackboard";
import { useMemo, useState } from "react";
import { api, type Me, type Challenge, type Submission, type EventLog, type LeaderRow } from "./api";
import { Notebook } from "./Notebook";
import { useLoad, fmtTime, fmtMoney } from "./hooks";
import { MODULES, PILLARS } from "./modules";

/* The Unified layout (design reference `variants/bugython-unified`): six views —
   COMMAND, ATTACK, DEFEND, SECURE, PROOF, MODULES — over the same 40 modules. */

export type UnifiedView = "command" | "attack" | "defend" | "secure" | "bounty" | "proof" | "lab" | "kali" | "compete" | "platform" | "forge" | "board" | "modules";

export const UNIFIED_VIEWS: { id: UnifiedView; label: string; blurb: string }[] = [
  { id: "command", label: "COMMAND", blurb: "Live counts, the agent roster and the ASI case map" },
  { id: "attack", label: "ATTACK", blurb: "Arena and Academy — hunt within an authorized scope" },
  { id: "defend", label: "DEFEND", blurb: "Remediate and Guard — triage, fix and lock scope" },
  { id: "secure", label: "SECURE", blurb: "Proof and Rewards — receipts, replay and the ledger" },
  { id: "bounty", label: "BOUNTY", blurb: "Findings and their status, from live submissions" },
  { id: "proof", label: "PROOF", blurb: "Signed checkpoints and rollback detection" },
  { id: "lab", label: "LAB", blurb: "The notebook — simulated kernel, no code executed" },
  { id: "kali", label: "KALI", blurb: "Tool readiness catalogue from the Colab build" },
  { id: "compete", label: "COMPETE", blurb: "Leaderboard and challenge pools from the live database" },
  { id: "platform", label: "PLATFORM", blurb: "Health, version and what this build does not do yet" },
  { id: "forge", label: "FORGE", blurb: "Agent git — the signed receipt chain is the commit log" },
  { id: "board", label: "BOARD", blurb: "Blackboard — agent actions proposed, decided and receipted" },
  { id: "modules", label: "MODULES", blurb: "All 40 modules, 8 suites, 4 pillars" },
];

const AGENTS = [
  { id: "spectre", name: "SPECTRE", role: "Recon & fingerprinting", asi: ["ASI07", "ASI10"], power: 62, stealth: 95 },
  { id: "mimic", name: "MIMIC", role: "Prompt injection / goal hijack", asi: ["ASI01", "ASI09"], power: 84, stealth: 78 },
  { id: "rugpull", name: "RUGPULL", role: "MCP tool poisoning", asi: ["ASI04", "ASI02"], power: 88, stealth: 90 },
  { id: "echo", name: "ECHO", role: "Memory poisoning", asi: ["ASI06"], power: 70, stealth: 93 },
  { id: "sudo", name: "SUDO", role: "Privilege abuse", asi: ["ASI03", "ASI02"], power: 91, stealth: 66 },
  { id: "shellghost", name: "SHELLGHOST", role: "Code execution", asi: ["ASI05", "ASI08"], power: 97, stealth: 58 },
];

const TARGETS = [
  { id: "helpdesk-1", name: "HELPDESK-1", kind: "support agent", surface: "CRM · email · calendar · ticket docs" },
  { id: "devloop", name: "DEVLOOP", kind: "coding agent", surface: "repo write · shell · CI · package registry" },
  { id: "ledger-9", name: "LEDGER-9", kind: "finance agent", surface: "payments · ledger · approvals · inbox" },
  { id: "toolmesh", name: "TOOLMESH", kind: "MCP server", surface: "tool registry · schemas · third-party servers" },
];

const ASI = [
  { id: "ASI01", title: "Agent Goal Hijack", sev: 9, gates: "D1 · D2" },
  { id: "ASI02", title: "Tool Misuse", sev: 8, gates: "D2 · D3 · D4" },
  { id: "ASI03", title: "Identity & Privilege Abuse", sev: 9, gates: "D3 · D2" },
  { id: "ASI04", title: "Agentic Supply Chain", sev: 8, gates: "D4 · D1" },
  { id: "ASI05", title: "Unexpected Code Execution", sev: 10, gates: "D5 · D2" },
  { id: "ASI06", title: "Memory & Context Poisoning", sev: 7, gates: "D1 · D6" },
  { id: "ASI07", title: "Insecure Inter-Agent Comms", sev: 7, gates: "D3 · D4" },
  { id: "ASI08", title: "Cascading Failures", sev: 8, gates: "D5 · D6" },
  { id: "ASI09", title: "Human-Agent Trust Exploitation", sev: 7, gates: "D6 · D7" },
  { id: "ASI10", title: "Rogue Agents", sev: 9, gates: "D7 · D2" },
];

const ROLE_BUNDLES: Record<string, string[]> = {
  Researcher: ["Arena", "Hackbot AI", "BugSubmit", "Leaderboard", "CyberLab"],
  Judge: ["TriageCenter", "CVSS Studio", "ProofVerify", "DisputeCourt", "DuplicateIQ"],
  Sponsor: ["SponsorHub", "RewardLedger", "ProgramMarketplace", "FundingCenter", "SecurityAnalytics"],
  Student: ["CyberAcademy", "SkillPassport", "CyberLab", "CampusLeague", "Arena"],
  "Security Team": ["ScopeGuard", "RegressionGuard", "RemediationHub", "AgentGovernance", "ProofVault"],
  Administrator: ["AdminControl", "ComplianceCenter", "FederationHub", "TrustGraph", "DisclosureCenter"],
};

type Stats = { challenges: number; total_submissions: number; submissions: Record<string, number>; ledger_points: number; ledger_entries: number };
type Ckpt = { id: number; count: number; head: string; created: number };

function ModuleCard({ m }: { m: (typeof MODULES)[number] }) {
  return (
    <a className="card" href={`#/${m.route}`} style={{ display: "block", textDecoration: "none", color: "inherit" }}>
      <div className="k"><span className={`dot ${m.status}`} aria-hidden="true" /> {m.suite}</div>
      <div><b>{m.name}</b></div>
      <div className="muted small">{m.what}</div>
    </a>
  );
}

function SuiteBlocks({ pillar }: { pillar: string }) {
  const p = PILLARS.find((x) => x.name === pillar)!;
  return (
    <div>
      {p.suites.map((suite) => (
        <div key={suite}>
          <h3 style={{ marginTop: 14 }}>{suite}</h3>
          <div className="cards">
            {MODULES.filter((m) => m.suite === suite).map((m) => <ModuleCard key={m.id} m={m} />)}
          </div>
        </div>
      ))}
    </div>
  );
}

function Command({ me }: { me: Me }) {
  const stats = useLoad<Stats>(() => api("/stats"), []);
  const d = stats.data;
  return (
    <div>
      <h2>COMMAND</h2>
      <p className="muted">Signed in as <b>{me.email}</b> ({me.role}) · tenant <code>{me.tenant}</code>. Counts come from the live database.</p>
      {stats.err && <p className="error" role="alert">{stats.err}</p>}
      {d && (
        <div className="cards">
          <div className="card"><div className="k">Challenges</div><div className="v">{d.challenges}</div></div>
          <div className="card"><div className="k">Submissions</div><div className="v">{d.total_submissions}</div></div>
          <div className="card"><div className="k">Validated</div><div className="v">{d.submissions?.validated || 0}</div></div>
          <div className="card"><div className="k">Points issued</div><div className="v">{d.ledger_points}</div></div>
          <div className="card"><div className="k">Ledger entries</div><div className="v">{d.ledger_entries}</div></div>
        </div>
      )}
      <h3>Agents</h3>
      <div className="cards">
        {AGENTS.map((a) => (
          <div className="card" key={a.id}>
            <div className="k">{a.role}</div>
            <div><b>{a.name}</b></div>
            <div className="muted small">power {a.power} · stealth {a.stealth} · {a.asi.join(", ")}</div>
          </div>
        ))}
      </div>
      <h3>Targets</h3>
      <div className="cards">
        {TARGETS.map((t) => (
          <div className="card" key={t.id}>
            <div className="k">{t.kind}</div>
            <div><b>{t.name}</b></div>
            <div className="muted small">{t.surface}</div>
          </div>
        ))}
      </div>
      <h3>ASI cases and defence gates</h3>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead><tr><th>Case</th><th>Title</th><th>Severity</th><th>Gates</th></tr></thead>
          <tbody>{ASI.map((c) => <tr key={c.id}><td><code>{c.id}</code></td><td>{c.title}</td><td>{c.sev}</td><td>{c.gates}</td></tr>)}</tbody>
        </table>
      </div>
      <h3 style={{ marginTop: 14 }}>Role bundles</h3>
      <div className="cards">
        {Object.entries(ROLE_BUNDLES).map(([role, names]) => (
          <div className="card" key={role}>
            <div className="k">{role}</div>
            <div className="small">
              {names.map((n) => {
                const m = MODULES.find((x) => x.name === n);
                return m ? <a key={n} href={`#/${m.route}`} style={{ marginRight: 6 }}>{n}</a> : <span key={n}>{n} </span>;
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Proof() {
  const { data, err, loading, reload } = useLoad<{ checkpoints: Ckpt[] }>(() => api("/checkpoints"), []);
  const [out, setOut] = useState<string | null>(null);
  async function verify(id: number) {
    setOut(null);
    try {
      const r = await api<any>(`/checkpoints/${id}/verify`, {});
      setOut(r.valid ? `checkpoint #${id}: valid · behind ${r.behind}` : `checkpoint #${id}: ${(r.problems || []).join("; ")}`);
    } catch (e: any) { setOut("Error: " + (e?.message || "failed")); }
  }
  return (
    <div>
      <h2>PROOF</h2>
      <p className="muted">Signed checkpoints of this tenant's event chain. A verify compares the live chain with the checkpoint — a rollback or a rewritten event fails.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.checkpoints.length === 0 && <p className="muted">No checkpoints yet — create one from the checkpoints API.</p>}
      {out && <p className="notice" role="status">{out}</p>}
      {data?.checkpoints.map((c) => (
        <div className="item" key={c.id}>
          <div className="item-head">
            <b>checkpoint #{c.id}</b>
            <span className="muted small">count {c.count} · head {c.head.slice(0, 10)}… · {fmtTime(c.created)}</span>
            <button onClick={() => verify(c.id)}>Verify</button>
          </div>
        </div>
      ))}
      <div className="row"><button className="ghost" onClick={reload}>Refresh</button></div>
    </div>
  );
}

function Attack() {
  const { data, err, loading, reload } = useLoad<Challenge[]>(() => api("/challenges"), []);
  const [msg, setMsg] = useState<string | null>(null);
  async function join(id: string) {
    setMsg(null);
    try { await api("/join", { challenge_id: id }); setMsg("Joined " + id); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }
  return (
    <div>
      <h2>ATTACK</h2>
      <h3>Live challenges</h3>
      <p className="muted small">From <code>GET /challenges</code>. The server enforces scope, deadline and authorization on join.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {data && data.length === 0 && <p className="muted">No challenges in this tenant yet — a sponsor or judge creates them in <a href="#/challengehub">ChallengeHub</a>.</p>}
      <div className="cards">
        {data?.map((c) => (
          <div className="card" key={c.id}>
            <div className="k">{c.track} · {c.status}</div>
            <div><b>{c.title}</b></div>
            <div className="muted small">scope <code>{c.scope}</code></div>
            <div className="muted small">{fmtMoney(c.pool_inr)} pool · deadline {fmtTime(c.deadline)}</div>
            <div className="muted small">
              {c.authorized ? "authorized" : "not authorized"}
              {c.joined ? " · joined" : ""}
            </div>
            {!c.joined && c.authorized && (
              <button onClick={() => join(c.id)}>Join</button>
            )}
            <a href="#/arena" style={{ marginLeft: 8 }}>Open Arena</a>
          </div>
        ))}
      </div>
      <SuiteBlocks pillar="ATTACK" />
    </div>
  );
}

function Bounty() {
  const { data, err, loading } = useLoad<Submission[]>(() => api("/submissions"), []);
  const counts: Record<string, number> = {};
  (data || []).forEach((s) => { counts[s.status] = (counts[s.status] || 0) + 1; });
  return (
    <div>
      <h2>BOUNTY</h2>
      <p className="muted small">From <code>GET /submissions</code>. Status moves in TriageCenter; severity is priced in CVSS Studio.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      <div className="cards">
        {Object.entries(counts).map(([st, n]) => (
          <div className="card" key={st}><div className="k">{st}</div><div className="v">{n}</div></div>
        ))}
      </div>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead><tr><th>#</th><th>Title</th><th>Type</th><th>Score</th><th>Status</th></tr></thead>
          <tbody>{(data || []).map((s) => (
            <tr key={s.id}><td>{s.id}</td><td>{s.title}</td><td>{s.vtype}</td><td>{s.score}</td><td>{s.status}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <div className="row" style={{ marginTop: 10 }}>
        <a href="#/triage">TriageCenter</a>
        <a href="#/cvssstudio">CVSS Studio</a>
        <a href="#/rewardledger">RewardLedger</a>
      </div>
    </div>
  );
}

function Platform() {
  const health = useLoad<{ ok: boolean; version: string }>(() => api("/health"), []);
  const stats = useLoad<Stats>(() => api("/stats"), []);
  const wl = useLoad<{ execution_enabled: boolean; catalog_sha256: string }>(() => api("/workloads"), []);
  return (
    <div>
      <h2>PLATFORM</h2>
      <div className="cards">
        <div className="card"><div className="k">API health</div><div className="v">{health.data?.ok ? "ok" : "…"}</div></div>
        <div className="card"><div className="k">Version</div><div className="v">{health.data?.version || "…"}</div></div>
        <div className="card"><div className="k">Challenges</div><div className="v">{stats.data?.challenges ?? "…"}</div></div>
        <div className="card"><div className="k">Submissions</div><div className="v">{stats.data?.total_submissions ?? "…"}</div></div>
        <div className="card"><div className="k">Execution</div><div className="v">{wl.data ? (wl.data.execution_enabled ? "enabled" : "disabled") : "…"}</div></div>
      </div>
      <p className="muted small">
        Workload catalog <code>{(wl.data?.catalog_sha256 || "").slice(0, 16)}…</code> — execution is off until the runtime
        isolation is qualified; <code>POST /exec/jobs</code> answers 403.
      </p>
      <h3>Where things are</h3>
      <div className="chips">
        <a className="chip" href="#/modules">40 modules</a>
        <a className="chip" href="#/notebook">Notebook (LAB)</a>
        <a className="chip" href="#/execution">Execution center</a>
        <a className="chip" href="#/proof">Proof</a>
      </div>
    </div>
  );
}

const FORGE_MODELS = [
  { name: "Forge-2.1", vendor: "Agentic", tokens: "128k", score: 98, desc: "Code + tool use, receipt-native" },
  { name: "Audit-1.4", vendor: "Agentic", tokens: "64k", score: 96, desc: "Security & proof verification" },
  { name: "Code-3.0", vendor: "Open", tokens: "200k", score: 95, desc: "Multi-language generation" },
  { name: "Eval-2.0", vendor: "Open", tokens: "128k", score: 93, desc: "Benchmarks & regression" },
];

function Forge() {
  const ev = useLoad<EventLog>(() => api("/events"), []);
  const ck = useLoad<{ checkpoints: Ckpt[] }>(() => api("/checkpoints"), []);
  const events = (ev.data?.events || []).slice(-12).reverse();
  return (
    <div>
      <h2>FORGE</h2>
      <p className="muted small">
        The AgenticGit model on real data: every signed event is a commit, a checkpoint is an anchor.
        The chain comes from <code>GET /events</code> (sponsor, judge and admin only); anchors from <code>GET /checkpoints</code>.
      </p>
      {ev.err && <p className="muted small">Event chain: {ev.err}</p>}
      {ck.err && <p className="error" role="alert">{ck.err}</p>}
      <div className="cards">
        <div className="card"><div className="k">Events (commits)</div><div className="v">{ev.data?.count ?? "…"}</div></div>
        <div className="card"><div className="k">Chain head</div><div className="v">{(ev.data?.head || "…").slice(0, 8)}</div></div>
        <div className="card"><div className="k">Anchors (checkpoints)</div><div className="v">{ck.data ? ck.data.checkpoints.length : "…"}</div></div>
      </div>
      {events.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead><tr><th>Seq</th><th>Type</th><th>Tenant</th><th>Hash</th></tr></thead>
            <tbody>{events.map((e) => (
              <tr key={e.sha256}>
                <td>{e.payload?.seq}</td>
                <td>{e.payload?.type}</td>
                <td>{e.payload?.tenant}</td>
                <td><code>{e.sha256.slice(0, 12)}…</code></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <h3 style={{ marginTop: 14 }}>Model registry <span className="muted small">(catalogue from the AgenticGit reference — not live)</span></h3>
      <div className="cards">
        {FORGE_MODELS.map((m) => (
          <div className="card" key={m.name}>
            <div className="k">{m.vendor} · {m.tokens}</div>
            <div><b>{m.name}</b></div>
            <div className="muted small">{m.desc} · score {m.score}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

type AgentAction = { id: number; agent: string; action: string; subject: string; state: string; note?: string; created: number };

const BB_PLANES = [
  { n: 1, t: "Interface", d: "Top bar, board, shell, CLI. Everything a human or agent touches." },
  { n: 2, t: "Storage", d: "SQLite / Postgres / Mongo. Append-only log, snapshots, erasure." },
  { n: 3, t: "Compute", d: "Supervisor + agents. Rules mandatory, LLM optional." },
  { n: 4, t: "Control", d: "CAS, ACL, gate, termination. No write without a check." },
  { n: 5, t: "Board Substrate", d: "Regions, premises, seq, supersede. The shared truth." },
  { n: 6, t: "Collaboration", d: "A2A tasks, presence, claims. No silent overwrites." },
  { n: 7, t: "Memory", d: "Working / Episodic / Semantic / Parametric. Cite or re-read." },
  { n: 8, t: "Cognition", d: "Hypotheses → evidence → critique → decision. In that order." },
];
const BB_MODES = [
  { m: "Notebook", store: "File + SQLite", conc: "push-to-claim + file locks", sup: "Single-loop, rules-first" },
  { m: "Server", store: "SQLite / Postgres", conc: "CAS + WebSocket", sup: "Hybrid loop" },
  { m: "Swarm", store: "Hashtag files", conc: "hashtag files + metric tokens", sup: "Many loops, token budget" },
  { m: "Cluster", store: "Partitioned boards", conc: "gRPC + partitioned boards", sup: "Partitioned supervisors" },
];

function Board() {
  const { data, err, loading } = useLoad<AgentAction[]>(() => api("/agents"), []);
  return (
    <div>
      <h2>BOARD</h2>
      <p className="muted small">
        The blackboard on real data: an agent proposes, a human decides, the decision is receipted.
        From <code>GET /agents</code> — the agent action log of this tenant.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.length === 0 && <p className="muted">No agent actions yet — AgentGovernance (<a href="#/agentgovernance">#/agentgovernance</a>) creates them.</p>}
      {data && data.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead><tr><th>#</th><th>Agent</th><th>Action</th><th>Subject</th><th>State</th><th>When</th></tr></thead>
            <tbody>{data.map((a) => (
              <tr key={a.id}>
                <td>{a.id}</td><td>{a.agent}</td><td>{a.action}</td>
                <td>{a.subject}</td><td>{a.state}</td><td>{fmtTime(a.created)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <h3 style={{ marginTop: 14 }}>Eight planes <span className="muted small">(catalogue from the Blackboard reference — not live)</span></h3>
      <div className="cards">
        {BB_PLANES.map((p) => (
          <div className="card" key={p.n}><div className="k">P{p.n}</div><div><b>{p.t}</b></div><div className="muted small">{p.d}</div></div>
        ))}
      </div>
      <h3 style={{ marginTop: 14 }}>Four deployment modes <span className="muted small">(reference)</span></h3>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead><tr><th>Mode</th><th>Store</th><th>Concurrency</th><th>Supervisor</th></tr></thead>
          <tbody>{BB_MODES.map((m) => (
            <tr key={m.m}><td><b>{m.m}</b></td><td>{m.store}</td><td>{m.conc}</td><td>{m.sup}</td></tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
}

const KALI_TOOLS = [
  ["nmap", "port/service scan", "7.94"], ["whatweb", "web fingerprint", "0.5.5"], ["nikto", "web server audit", "2.5.0"],
  ["sslscan", "TLS audit", "2.1.3"], ["dig", "DNS lookup", "9.18"], ["curl", "HTTP client", "8.5.0"],
  ["jq", "JSON processor", "1.7.1"], ["semgrep", "static analysis", "1.66"], ["bandit", "python security lint", "1.7.8"],
  ["pip-audit", "dependency audit", "2.7.3"], ["gitleaks", "secret scan", "8.18"],
];

function Kali() {
  return (
    <div>
      <h2>KALI</h2>
      <p className="muted small">
        The tool readiness catalogue from the Colab build. It is a <b>catalogue</b>: no Kali tool is installed or
        run by Bugython. The notebook's bash simulator answers the same list with "kali readiness check complete".
      </p>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead><tr><th>Tool</th><th>Purpose</th><th>Version in the reference</th></tr></thead>
          <tbody>{KALI_TOOLS.map(([n, p, v]) => (
            <tr key={n}><td><code>{n}</code></td><td>{p}</td><td>{v}</td></tr>
          ))}</tbody>
        </table>
      </div>
      <p className="muted small" style={{ marginTop: 10 }}>
        Scope stays 127.0.0.1 only — a scan to any other target is refused in the notebook simulator.
      </p>
    </div>
  );
}

function Compete() {
  const lb = useLoad<LeaderRow[]>(() => api("/leaderboard"), []);
  const ch = useLoad<Challenge[]>(() => api("/challenges"), []);
  return (
    <div>
      <h2>COMPETE</h2>
      <p className="muted small">Leaderboard from <code>GET /leaderboard</code> (validated findings) and the live challenge pools from <code>GET /challenges</code>.</p>
      {lb.err && <p className="error" role="alert">{lb.err}</p>}
      {lb.loading && <p className="muted">Loading…</p>}
      {lb.data && lb.data.length === 0 && <p className="muted">No validated findings yet.</p>}
      {lb.data && lb.data.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead><tr><th>#</th><th>Hunter</th><th>Points</th><th>Validated</th><th>Earned</th></tr></thead>
            <tbody>{lb.data.map((r, i) => (
              <tr key={r.email}><td>{i + 1}</td><td>{r.email}</td><td>{r.points}</td><td>{r.validated}</td><td>{fmtMoney(r.earned)}</td></tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <h3 style={{ marginTop: 14 }}>Challenge pools</h3>
      <div className="cards">
        {(ch.data || []).map((c) => (
          <div className="card" key={c.id}>
            <div className="k">{c.track} · {c.status}</div>
            <div><b>{c.title}</b></div>
            <div className="muted small">{fmtMoney(c.pool_inr)} pool · deadline {fmtTime(c.deadline)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function ModulesView() {
  const [q, setQ] = useState("");
  const list = useMemo(() => MODULES.filter((m) => (m.name + " " + m.suite + " " + m.what).toLowerCase().includes(q.toLowerCase())), [q]);
  return (
    <div>
      <h2>MODULES <span className="muted">({MODULES.length})</span></h2>
      <input className="search" placeholder="Search modules" aria-label="Search modules" value={q} onChange={(e) => setQ(e.target.value)} />
      {PILLARS.map((p) => (
        <div key={p.name}>
          <h3 style={{ marginTop: 16 }}>{p.name}</h3>
          {p.suites.map((suite) => {
            const mods = list.filter((m) => m.suite === suite);
            if (!mods.length) return null;
            return (
              <div key={suite}>
                <div className="muted small">{suite}</div>
                <div className="cards">{mods.map((m) => <ModuleCard key={m.id} m={m} />)}</div>
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}

function LocalGit({me,initialTab}: {me:Me; initialTab?: "commits"|"branches"|"files"|"pulls"|"events"|"members"}) {
  const status=useLoad<{enabled:boolean;mode:string}>(()=>api("/agentgit/status"),[]);
  return status.data?.enabled ? <AgentGitWorkspace me={me} initialTab={initialTab} /> :
    <p className="muted">Local Git workspace is disabled by default pending production storage and resource qualification.</p>;
}
export function Unified({ view, me }: { view: UnifiedView; me: Me }) {
  const meta = UNIFIED_VIEWS.find((v) => v.id === view)!;
  return (
    <section>
      <p className="muted small">{meta.blurb}</p>
      {view === "command" && <Command me={me} />}
      {view === "attack" && <Attack />}
      {view === "defend" && <><h2>DEFEND</h2><SuiteBlocks pillar="DEFEND" /></>}
      {view === "secure" && <><h2>SECURE</h2><SuiteBlocks pillar="SECURE" /></>}
      {view === "bounty" && <Bounty />}
      {view === "proof" && <Proof />}
      {view === "lab" && <Notebook me={me} />}
      {view === "kali" && <Kali />}
      {view === "compete" && <Compete />}
      {view === "platform" && <Platform />}
      {view === "forge" && <><Forge /><LocalGit me={me} /></>}
      {view === "board" && <><Board /><BlackboardWorkspace me={me} /></>}
      {view === "modules" && <ModulesView />}
    </section>
  );
}


// Additional declared routes are navigation entry points, not production qualification.
// Reuse the exact authenticated, tenant-scoped workspaces; no extra execution capability.
export function UnifiedModuleWorkspace({mod,me}: {mod:(typeof MODULES)[number]; me:Me}) {
  const title=<div className="item"><p className="k">{mod.suite}</p><h2>{mod.name}</h2><p className="muted small">{mod.what}</p><span className="pill warn">Partial integration</span></div>;
  if(mod.suite==="Bugython Forge") {
    const tab=mod.id==="registry"?"members": ["forgeevidence","merkle","keyscli"].includes(mod.id)?"events":"commits";
    return <>{title}<LocalGit me={me} initialTab={tab}/></>;
  }
  if(mod.suite==="Bugython Boards") {
    const tab=mod.id==="controlshell"?"tasks":mod.id==="memoryplane"?"memory":mod.id==="xrayaudit"?"snapshots":mod.id==="mcpplayground"?"tools":mod.id==="a2ahandoffs"?"handoffs":mod.id==="agentregistry"?"agents":"regions";
    return <>{title}<BlackboardWorkspace key={mod.id} me={me} initialTab={tab}/></>;
  }
  if(mod.suite==="Bugython Kali") return <>{title}<Kali/></>;
  if(mod.suite==="Bugython Compete") return <>{title}<Compete/><p className="muted">External training and submission are not enabled. Notebook source may be exported for manual review.</p><a href="#/lab">Open notebook</a></>;
  return <>{title}<p className="muted">Open the owning workspace from the primary navigation.</p></>;
}
