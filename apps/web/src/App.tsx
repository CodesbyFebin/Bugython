import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  api, setToken, hasToken,
  type Me, type Challenge, type Submission, type Stats, type LedgerRow, type EventLog, type LeaderRow,
} from "./api";
import { isSessionIdentity, sameSessionIdentity, sessionDeadline } from "./session";
import { MODULES, SUITES, SUITE_SUBTITLE, PILLARS, byRoute, type ModuleDef } from "./modules";
import { useLoad, fmtTime, fmtMoney } from "./hooks";
import { TeamSpace, ComplianceCenter, DisclosureCenter, DisputeCourt, ProofVault, ReplayLab, TrustGraph, Hackbot, Arena2, ModelBench } from "./PagesExt";
import { AgentGovernance, CyberAcademy, CyberLab, CampusLeague, TalentHub, SponsorHub, ProgramMarketplace, ResearcherContracts, FundingCenter, DevSecOps } from "./PagesExt2";
import { ScopeGuard, AdminControl, DuplicateIQ, RegressionGuard, SecurityPanel } from "./PagesExt4";
import { ExecutionCenter } from "./ExecutionCenter";
import { Notebook } from "./Notebook";
import { Unified, UnifiedModuleWorkspace, UNIFIED_VIEWS, type UnifiedView } from "./Unified";
import { KnowledgeGraph, ThreatIntel, BenchmarkHub, FederationHub } from "./PagesExt3";
import "./styles.css";

/* ------------------------------------------------------------------ helpers */

function useHashRoute(): string {
  const [route, setRoute] = useState(() => location.hash.replace(/^#\/?/, "") || "dashboard");
  useEffect(() => {
    const on = () => setRoute(location.hash.replace(/^#\/?/, "") || "dashboard");
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

/* ------------------------------------------------------------------ CVSS 3.1 */

type Metrics = { av: string; ac: string; pr: string; ui: string; s: string; c: string; i: string; a: string };

const METRIC_OPTS: [keyof Metrics, string, [string, string][]][] = [
  ["av", "Attack Vector", [["N", "Network"], ["A", "Adjacent"], ["L", "Local"], ["P", "Physical"]]],
  ["ac", "Attack Complexity", [["L", "Low"], ["H", "High"]]],
  ["pr", "Privileges Required", [["N", "None"], ["L", "Low"], ["H", "High"]]],
  ["ui", "User Interaction", [["N", "None"], ["R", "Required"]]],
  ["s", "Scope", [["U", "Unchanged"], ["C", "Changed"]]],
  ["c", "Confidentiality", [["H", "High"], ["L", "Low"], ["N", "None"]]],
  ["i", "Integrity", [["H", "High"], ["L", "Low"], ["N", "None"]]],
  ["a", "Availability", [["H", "High"], ["L", "Low"], ["N", "None"]]],
];

const DEFAULT_METRICS: Metrics = { av: "N", ac: "L", pr: "N", ui: "N", s: "U", c: "H", i: "H", a: "H" };

/** Client-side preview of the CVSS 3.1 base score. The server recomputes the authoritative score. */
function cvssPreview(m: Metrics): number {
  const AV: Record<string, number> = { N: 0.85, A: 0.62, L: 0.55, P: 0.2 };
  const AC: Record<string, number> = { L: 0.77, H: 0.44 };
  const PR = m.s === "U" ? { N: 0.85, L: 0.62, H: 0.27 } : { N: 0.85, L: 0.68, H: 0.5 };
  const UI: Record<string, number> = { N: 0.85, R: 0.62 };
  const CIA: Record<string, number> = { N: 0, L: 0.22, H: 0.56 };
  const iss = 1 - (1 - CIA[m.c]) * (1 - CIA[m.i]) * (1 - CIA[m.a]);
  const impact = m.s === "U" ? 6.42 * iss : 7.52 * (iss - 0.029) - 3.25 * Math.pow(iss - 0.02, 15);
  if (impact <= 0) return 0;
  const exploit = 8.22 * AV[m.av] * AC[m.ac] * PR[m.pr as "N" | "L" | "H"] * UI[m.ui];
  const raw = m.s === "U" ? Math.min(impact + exploit, 10) : Math.min(1.08 * (impact + exploit), 10);
  const n = Math.round(raw * 100000);
  return n % 10000 === 0 ? n / 100000 : (Math.floor(n / 10000) + 1) / 10;
}

const vectorOf = (m: Metrics) => `CVSS:3.1/AV:${m.av}/AC:${m.ac}/PR:${m.pr}/UI:${m.ui}/S:${m.s}/C:${m.c}/I:${m.i}/A:${m.a}`;

function CvssBuilder({ value, onChange }: { value: Metrics; onChange: (m: Metrics) => void }) {
  return (
    <div className="cvss-grid">
      {METRIC_OPTS.map(([key, label, opts]) => (
        <label key={key} className="field">
          <span>{label}</span>
          <select value={value[key]} onChange={(e) => onChange({ ...value, [key]: e.target.value })}>
            {opts.map(([v, t]) => (
              <option key={v} value={v}>{t}</option>
            ))}
          </select>
        </label>
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ login */

function Login({ onLogin }: { onLogin: (m: Me) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mode, setMode] = useState<"signin" | "register" | "reset" | "reset-confirm">("signin");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [resetToken, setResetToken] = useState("");
  const [sso, setSso] = useState(false);
  const [mfaToken, setMfaToken] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [recovery, setRecovery] = useState(false);
  type LoginResult = { token?: string; mfa_required?: boolean; mfa_token?: string };
  async function finishLogin(r: LoginResult) {
    if (r.mfa_required && r.mfa_token) {
      setToken(null); setMfaToken(r.mfa_token); setPassword(""); setMfaCode(""); return;
    }
    if (!r.token) throw new Error("No authenticated session was returned");
    setToken(r.token);
    const deadline = sessionDeadline();
    try {
      const session = await api<unknown>("/me", undefined, deadline.signal);
      if (!isSessionIdentity(session)) throw new Error("Invalid authenticated session");
      onLogin(session);
    } catch (error) {
      setToken(null);
      throw error;
    } finally { deadline.dispose(); }
  }
  async function submitMfa(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await finishLogin(await api<LoginResult>(recovery ? "/mfa/recovery" : "/login/mfa",
      {mfa_token: mfaToken, code: mfaCode.trim()})); }
    catch(e: any) {setErr(e?.message || "Second factor rejected");}
    finally {setBusy(false);}
  }

  useEffect(() => {
    api<{ configured: boolean }>("/oidc/status").then((r) => setSso(r.configured)).catch(() => setSso(false));
    const q = new URLSearchParams(window.location.search);
    const code = q.get("code"), state = q.get("state");
    if (code && state) {                                   // back from the OIDC provider
      window.history.replaceState({}, "", window.location.pathname);
      api<LoginResult>("/oidc/callback", { code, state })
        .then(finishLogin)
        .catch((e) => setErr(e?.message || "SSO sign-in failed"));
    }
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setErr(null); setMsg(null);
    try {
      if (mode === "register") await api("/register", { email, password, role: "hunter" });
      await finishLogin(await api<LoginResult>("/login", { email, password }));
    } catch (e: any) {
      setErr(e?.message || "Request failed");
    } finally {
      setBusy(false);
    }
  }

  async function requestReset() {
    setBusy(true); setErr(null); setMsg(null);
    try {
      await api("/password-reset/request", { email });
      setMsg("If that account exists, a reset token was sent to its email (valid one hour).");
      setMode("reset-confirm");
    } catch (e: any) { setErr(e?.message || "Request failed"); } finally { setBusy(false); }
  }

  async function confirmReset(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setErr(null); setMsg(null);
    try {
      await api("/password-reset/confirm", { token: resetToken, password });
      setMsg("Password changed. Every old session was signed out — sign in with the new password.");
      setMode("signin"); setPassword(""); setResetToken("");
    } catch (e: any) { setErr(e?.message || "Request failed"); } finally { setBusy(false); }
  }

  return (
    <main className="login">
      <div className="login-card">
        <h1>Bugython <span>Ultimate 4.0 MAX PRO</span></h1>
        <p className="muted">The Verifiable Agentic Cybersecurity OS · AGENT · ATTACK · DEFEND · SECURE</p>
        <p className="muted small">Powered by <b>HackaSandbox</b> Sovereign Execution Infrastructure</p>
        {mfaToken ? (
          <form onSubmit={submitMfa}>
            <h2>Two-factor verification</h2>
            <label className="field"><span>{recovery ? "Recovery code" : "Authenticator code"}</span>
              <input autoComplete="one-time-code" inputMode={recovery ? "text" : "numeric"}
                value={mfaCode} onChange={e=>setMfaCode(e.target.value)} required />
            </label>
            {err && <p className="error" role="alert">{err}</p>}
            <div className="row">
              <button className="primary" disabled={busy}>Verify second factor</button>
              <button type="button" className="ghost" onClick={()=>{setRecovery(!recovery);setMfaCode("");}}>Use {recovery ? "authenticator" : "recovery code"}</button>
              <button type="button" className="ghost" onClick={()=>{setMfaToken("");setMfaCode("");setErr(null);}}>Back to sign in</button>
            </div>
          </form>
        ) : mode === "reset-confirm" ? (
          <form onSubmit={confirmReset}>
            <label className="field"><span>Reset token</span>
              <input value={resetToken} onChange={(e) => setResetToken(e.target.value)} required />
            </label>
            <label className="field"><span>New password</span>
              <input type="password" autoComplete="new-password" value={password}
                onChange={(e) => setPassword(e.target.value)} required minLength={8} />
            </label>
            {msg && <p className="notice" role="status">{msg}</p>}
            {err && <p className="error" role="alert">{err}</p>}
            <div className="row">
              <button className="primary" disabled={busy}>Set new password</button>
              <button type="button" className="ghost" onClick={() => setMode("signin")}>Back to sign in</button>
            </div>
          </form>
        ) : (
          <form onSubmit={submit}>
            <label className="field"><span>Email</span>
              <input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </label>
            <label className="field"><span>Password</span>
              <input type="password" autoComplete={mode === "register" ? "new-password" : "current-password"}
                value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
            </label>
            {msg && <p className="notice" role="status">{msg}</p>}
            {err && <p className="error" role="alert">{err}</p>}
            <div className="row">
              <button className="primary" disabled={busy}>{mode === "register" ? "Create hunter account" : "Sign in"}</button>
              <button type="button" className="ghost" onClick={() => setMode(mode === "signin" ? "register" : "signin")}>
                {mode === "signin" ? "Need an account?" : "Have an account?"}
              </button>
              {mode === "signin" && (
                <button type="button" className="ghost" onClick={requestReset} disabled={busy || !email}>Forgot password?</button>
              )}
            </div>
          </form>
        )}
        {sso && !mfaToken && (
          <button type="button" className="ghost sso" onClick={async () => {
            try { const r = await api<{ authorize_url: string }>("/oidc/login"); window.location.href = r.authorize_url; }
            catch (e: any) { setErr(e?.message || "SSO is not available"); }
          }}>Sign in with SSO (OIDC)</button>
        )}
        <p className="muted small">Sponsor, judge and admin accounts are provisioned by the operator on the server CLI.</p>
      </div>
    </main>
  );
}

/* ------------------------------------------------------------------ shell */

function Shell({ me, route, onLogout }: { me: Me; route: string; onLogout: () => void }) {
  const [open, setOpen] = useState(() => !window.matchMedia("(max-width: 760px)").matches);
  const [q, setQ] = useState("");
  const [replaying, setReplaying] = useState(false);
  const [bootNotice, setBootNotice] = useState<string | null>(null);
  const replayRequest = useRef<ReturnType<typeof sessionDeadline> | null>(null);
  const navToggle = useRef<HTMLButtonElement>(null);

  // A selected mobile route must not leave focus in a closed menu. Preserve
  // normal desktop navigation and modified/middle-click link behavior.
  function closeMobileNavigation(e: React.MouseEvent<HTMLElement>) {
    const link = e.target instanceof Element ? e.target.closest('a[href^="#/"]') : null;
    if (!link || e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey
        || !window.matchMedia("(max-width: 760px)").matches) return;
    setOpen(false);
    requestAnimationFrame(() => document.getElementById("main-content")?.focus());
  }

  function dismissMobileNavigation(e: React.KeyboardEvent<HTMLElement>) {
    if (e.key !== "Escape" || !window.matchMedia("(max-width: 760px)").matches) return;
    e.preventDefault();
    setOpen(false);
    navToggle.current?.focus();
  }
  useEffect(() => () => {
    replayRequest.current?.cancel();
    replayRequest.current = null;
  }, []);

  function signOut() {
    replayRequest.current?.cancel();
    replayRequest.current = null;
    onLogout();
  }

  async function replayBoot() {
    if (replayRequest.current) return;
    const deadline = sessionDeadline();
    replayRequest.current = deadline;
    setReplaying(true);
    setBootNotice(null);
    try {
      const session = await api<unknown>("/me", undefined, deadline.signal);
      if (replayRequest.current !== deadline) return;
      if (deadline.signal.aborted || !sameSessionIdentity(me, session)) {
        signOut();
        return;
      }
      setBootNotice("Session verified · workspace ready");
    } catch {
      if (replayRequest.current === deadline) signOut();
    } finally {
      deadline.dispose();
      if (replayRequest.current === deadline) {
        replayRequest.current = null;
        setReplaying(false);
      }
    }
  }
  const mod = byRoute(route);

  const filtered = useMemo(
    () => MODULES.filter((m) => (m.name + " " + m.suite).toLowerCase().includes(q.toLowerCase())),
    [q],
  );

  let page: React.ReactNode;
  const unified = UNIFIED_VIEWS.find((v) => v.id === route);
  switch (route) {
    case "dashboard": page = <Dashboard me={me} />; break;
    case "command": case "attack": case "defend": case "secure": case "bounty":
    case "proof": case "lab": case "kali": case "compete":
    case "platform": case "forge": case "board": case "modules":
      page = <Unified view={route as UnifiedView} me={me} />; break;
    case "execution": page = <ExecutionCenter me={me} />; break;
    case "notebook": page = <Notebook me={me} />; break;
    case "arena": page = <Arena me={me} />; break;
    case "challengehub": page = <ChallengeHub me={me} />; break;
    case "bugsubmit": page = <BugSubmit me={me} />; break;
    case "leaderboard": page = <Leaderboard />; break;
    case "scopeguard": page = <ScopeGuard me={me} />; break;
    case "duplicateiq": page = <DuplicateIQ me={me} />; break;
    case "regressionguard": page = <RegressionGuard me={me} />; break;
    case "proofverify": page = <ProofVerify />; break;
    case "receipts": page = <Receipts me={me} />; break;
    case "triage": page = <Triage me={me} />; break;
    case "remediation": page = <Remediation me={me} />; break;
    case "passport": page = <Passport me={me} />; break;
    case "analytics": page = <Analytics me={me} />; break;
    case "admincontrol": page = <AdminControl me={me} />; break;
    case "rewardledger": page = <RewardLedger me={me} />; break;
    case "cvssstudio": page = <CvssStudio />; break;
    case "teamspace": page = <TeamSpace me={me} />; break;
    case "compliancecenter": page = <ComplianceCenter me={me} />; break;
    case "disclosurecenter": page = <DisclosureCenter me={me} />; break;
    case "disputecourt": page = <DisputeCourt me={me} />; break;
    case "proofvault": page = <ProofVault me={me} />; break;
    case "replaylab": page = <ReplayLab me={me} />; break;
    case "trustgraph": page = <TrustGraph me={me} />; break;
    case "hackbot": page = <Hackbot me={me} />; break;
    case "aisecurityarena": page = <Arena2 me={me} />; break;
    case "modelbench": page = <ModelBench me={me} />; break;
    case "agentgovernance": page = <AgentGovernance me={me} />; break;
    case "cyberacademy": page = <CyberAcademy me={me} />; break;
    case "cyberlab": page = <CyberLab me={me} />; break;
    case "campusleague": page = <CampusLeague me={me} />; break;
    case "talenthub": page = <TalentHub me={me} />; break;
    case "sponsorhub": page = <SponsorHub me={me} />; break;
    case "programmarketplace": page = <ProgramMarketplace me={me} />; break;
    case "researchercontracts": page = <ResearcherContracts me={me} />; break;
    case "fundingcenter": page = <FundingCenter me={me} />; break;
    case "devsecopsconnect": page = <DevSecOps me={me} />; break;
    case "knowledgegraph": page = <KnowledgeGraph me={me} />; break;
    case "threatintelligence": page = <ThreatIntel me={me} />; break;
    case "benchmarkhub": page = <BenchmarkHub me={me} />; break;
    case "federationhub": page = <FederationHub me={me} />; break;
    default: page = mod ? <UnifiedModuleWorkspace mod={mod} me={me} /> : <NotFound route={route} />;
  }

  const workspaces = [
    { route: "dashboard", name: "Dashboard", mark: "▦" },
    { route: "attack", name: "Hunt", mark: "◎" },
    { route: "defend", name: "Defend", mark: "◇" },
    { route: "secure", name: "Secure", mark: "◈" },
    { route: "board", name: "Blackboard", mark: "▤" },
    { route: "modules", name: "Catalog", mark: "▥" },
    { route: "receipts", name: "Receipts", mark: "▧" },
    { route: "agentgovernance", name: "Agents", mark: "◉" },
  ];
  const primaryRoutes = new Set(workspaces.map(w => w.route));

  return (
    <div className={`app ${open ? "" : "nav-closed"}`}>
      <a className="skip-link" href="#main-content" onClick={(e) => {
        e.preventDefault();
        const main = document.getElementById("main-content");
        main?.focus();
        main?.scrollIntoView({ block: "start" });
      }}>Skip to content</a>
      <header className="topbar">
        <div className="brand">
          <button ref={navToggle} className="icon" onClick={() => setOpen(!open)} aria-label={open ? "Collapse sidebar" : "Expand sidebar"} aria-expanded={open} aria-controls="workspace-navigation">☰</button>
          <a className="brand-name" href="#/dashboard"><span aria-hidden="true">✳</span> BUGYTHON</a>
          <span className="brand-tag">PROOF OVER PROMISES</span>
        </div>
        <div className="operator-bar">
          <span className="operator-state"><span className="operator-pulse" aria-hidden="true" /> OPERATOR <strong>{replaying ? "VERIFYING" : "ONLINE"}</strong></span>
          <button className="replay-boot" onClick={replayBoot} disabled={replaying} aria-label="Replay boot and verify current session">
            <span aria-hidden="true">↻</span> {replaying ? "VERIFYING…" : "REPLAY BOOT"}
          </button>
          <span className="who">
            <span className="pill ok">{me.role} · signed in</span>
            <span className="muted">{me.email}</span>
            <button className="ghost" onClick={signOut}>Sign out</button>
          </span>
        </div>
      </header>
      <aside className="sidebar" aria-label="Workspace navigation" id="workspace-navigation" hidden={!open}>
        <nav aria-label="Module navigation" onClick={closeMobileNavigation} onKeyDown={dismissMobileNavigation}>
          <div className="primary-views" aria-label="Primary workspaces">
            {[{ label: "Operate", items: workspaces.slice(0, 4) }, { label: "Prove", items: workspaces.slice(4) }].map(group => (
              <div className="workspace-group" key={group.label} role="group" aria-label={group.label}>
                <div className="suite-name">{group.label}</div>
                {group.items.map(w => <a key={w.route} className={`nav-link ${route === w.route ? "active" : ""}`} href={`#/${w.route}`} aria-current={route === w.route ? "page" : undefined}><span className="nav-mark" aria-hidden="true">{w.mark}</span>{w.name}</a>)}
              </div>
            ))}
          </div>
          <div className="suite-name">More workspaces</div>
          <div className="unified-views" aria-label="Unified views">
            {UNIFIED_VIEWS.filter(v => !primaryRoutes.has(v.id)).map((v) => (
              <a key={v.id} className={`nav-link ${route === v.id ? "active" : ""}`} href={`#/${v.id}`} aria-current={route === v.id ? "page" : undefined}>{v.label}</a>
            ))}
          </div>
          <a className={`nav-link ${route === "execution" ? "active" : ""}`} href="#/execution" aria-current={route === "execution" ? "page" : undefined}>Execution (HackaSandbox)</a>
          <a className={`nav-link ${route === "notebook" ? "active" : ""}`} href="#/notebook" aria-current={route === "notebook" ? "page" : undefined}>Notebook (simulated)</a>
          <div className="suite-name module-directory-label">Module directory</div>
          <input className="search" placeholder="Search modules" aria-label="Search modules"
            value={q} onChange={(e) => setQ(e.target.value)} />
          {PILLARS.map((pillar) => {
            const blocks = pillar.suites.map((suite) => {
              const list = filtered.filter((m) => m.suite === suite);
              if (!list.length) return null;
              return (
                <div key={suite} className="suite">
                  <div className="suite-name" title={SUITE_SUBTITLE[suite]}>{suite}</div>
                  {list.map((m) => (
                    <a key={m.id} className={`nav-link ${route === m.route ? "active" : ""}`} href={`#/${m.route}`} aria-current={route === m.route && !primaryRoutes.has(m.route) ? "page" : undefined}>
                      <span className={`dot ${m.status}`} aria-hidden="true" />
                      {m.name}
                    </a>
                  ))}
                </div>
              );
            });
            if (!blocks.some(Boolean)) return null;
            return (
              <div key={pillar.name} className="pillar">
                <div className="pillar-name">{pillar.name}</div>
                {blocks}
              </div>
            );
          })}
        </nav>
      </aside>

      <div className="main">
        <div className="boot-notice" role="status">{bootNotice}</div>
        <div className="crumb route-crumb">{mod ? `${mod.suite} · ${mod.name}` : unified ? `Unified · ${unified.label}` : route === "dashboard" ? "Workspace" : route === "execution" ? "Execution center · HackaSandbox" : route === "notebook" ? "Notebook · simulated kernel" : "Module"}</div>
        <main id="main-content" className="content" tabIndex={-1}>{page}</main>
        <footer className="stamp">Bugython Ultimate 4.0 MAX PRO · powered by HackaSandbox · build 4.0.0-maxpro-dev · 2026-12-26</footer>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ pages */

function Dashboard({ me }: { me: Me }) {
  const { data, err, loading } = useLoad<Stats>(() => api("/stats"), []);
  const canReadEvents = ["sponsor", "judge", "admin"].includes(me.role);
  const recent = useLoad<EventLog | null>(() => canReadEvents ? api<EventLog>("/events?limit=5") : Promise.resolve(null), [canReadEvents]);
  return (
    <section className="dashboard">
      <h2>Dashboard</h2>
      <p className="muted">Signed in as <b>{me.email}</b> ({me.role}). Live database records.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted" role="status">Loading workspace records…</p>}
      {data && (
        <div className="dashboard-metrics">
          <div className="card"><div className="k">Challenges</div><div className="v">{data.challenges}</div><div className="small muted">Challenge records</div></div>
          <div className="card"><div className="k">Submissions</div><div className="v">{data.total_submissions}</div><div className="small muted">Reports recorded</div></div>
          <div className="card"><div className="k">Validated</div><div className="v">{data.submissions.validated || 0}</div><div className="small muted">Judge decisions</div></div>
          <div className="card"><div className="k">Points issued</div><div className="v">{data.ledger_points}</div><div className="small muted">Ledger records only</div></div>
        </div>
      )}
      <div className="dashboard-workspaces">
        <a className="card workspace-card" href="#/attack"><h3>Attack / Hunt</h3><p className="muted small">Authorized challenges and educational labs.</p><div className="small">Execution disabled</div></a>
        <a className="card workspace-card" href="#/defend"><h3>Defend</h3><p className="muted small">Scope, triage, remediation and regression.</p><div className="small">Review controls</div></a>
        <a className="card workspace-card" href="#/secure"><h3>Secure</h3><p className="muted small">Receipts, evidence and recorded rewards.</p><div className="small">{data ? `${data.ledger_entries} ledger entries · ${fmtMoney(data.ledger_total_inr)} recorded` : "Ledger unavailable"}</div></a>
      </div>
      <section className="dashboard-receipts" aria-label="Recent proof receipts">
        <div className="item-head"><h3>Recent proof receipts</h3>{canReadEvents && <a href="#/receipts">Receipt registry</a>}</div>
        {!canReadEvents ? <p className="muted small">Tenant receipt access is restricted to sponsor, judge and admin accounts.</p> :
         recent.err ? <p role="alert" className="error">Could not load receipts: {recent.err}</p> :
         recent.loading ? <p role="status" className="muted">Loading receipt records…</p> :
         recent.data && <>
            <p className="muted small">{recent.data.count} recorded events · independent verification required</p>
            {recent.data.events.length === 0 ? <p className="muted">No receipt records yet.</p> :
             <table className="table receipt-table"><thead><tr><th scope="col">Hash (SHA-256)</th><th scope="col">Action</th><th scope="col">Sequence</th><th scope="col">Status</th></tr></thead><tbody>
              {recent.data.events.slice().reverse().map(e => <tr key={e.sha256}><td className="mono" title={e.sha256}>{e.sha256.slice(0,12)}…{e.sha256.slice(-6)}</td><td>{String(e.payload.type)}</td><td>{String(e.payload.seq)}</td><td><span className="pill">Recorded</span></td></tr>)}
             </tbody></table>}
          </>}
      </section>
      <div className="catalog-strip"><a href="#/modules">Catalog</a> · {MODULES.length} declared product modules · {SUITES.length} suites · {PILLARS.length} pillars · execution disabled</div>
      <SecurityPanel me={me} />
      <h3>What works in this build</h3>
      <p className="muted small">Wired modules have real server-side workflows; functional and release qualification are tracked separately.</p>
      <div className="chips">
        {MODULES.filter((m) => m.status === "wired").map((m) => (
          <a key={m.id} className="chip wired" href={`#/${m.route}`}>{m.name}</a>
        ))}
      </div>
    </section>
  );
}

function Arena({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<Challenge[]>(() => api("/challenges"), []);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  async function join(id: string) {
    setBusy(id); setMsg(null);
    try {
      await api("/join", { challenge_id: id });
      setMsg("Joined " + id);
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
    finally { setBusy(null); }
  }

  return (
    <section>
      <h2>Arena</h2>
      <p className="muted">Live, authorized challenges. The server enforces scope, deadline and authorization on join and submit.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.length === 0 && <p className="muted">No challenges in your scope yet.</p>}
      <div className="list">
        {data?.map((c) => (
          <article key={c.id} className="item">
            <div className="item-head">
              <h3>{c.title} <span className="muted mono">({c.id})</span></h3>
              <span className={`pill ${c.authorized ? "ok" : "warn"}`}>{c.authorized ? "authorized" : "not authorized"}</span>
            </div>
            <p className="muted small">
              {c.track} · scope <code>{c.scope}</code> · pool {fmtMoney(c.pool_inr)} · closes {fmtTime(c.deadline)} · status {c.status}
            </p>
            {me.role === "hunter" && c.authorized && !c.joined && (
              <button className="primary" disabled={busy === c.id} onClick={() => join(c.id)}>
                {busy === c.id ? "Joining…" : "Join challenge"}
              </button>
            )}
            {me.role === "hunter" && c.joined && <span className="pill ok">joined</span>}
          </article>
        ))}
      </div>
    </section>
  );
}

function ChallengeHub({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<Challenge[]>(() => api("/challenges"), []);
  const [form, setForm] = useState({ cid: "", title: "", track: "Web", scope: "", pool_inr: 100000, hours: 48 });
  const [msg, setMsg] = useState<string | null>(null);
  const canCreate = me.role === "sponsor" || me.role === "admin";

  async function create(e: React.FormEvent) {
    e.preventDefault(); setMsg(null);
    try {
      const out = await api<{ id: string }>("/challenges", { ...form, pool_inr: Number(form.pool_inr), hours: Number(form.hours) });
      setMsg(`Challenge ${out.id} created in status pending. Operator must run: python3 server.py approve ${out.id}`);
      setForm({ ...form, cid: "", title: "", scope: "" });
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>ChallengeHub</h2>
      {!canCreate && <p className="muted">Only a sponsor or admin can create challenges. You are signed in as {me.role}.</p>}
      {canCreate && (
        <form className="form" onSubmit={create}>
          <h3>New challenge</h3>
          <div className="grid2">
            <label className="field"><span>Challenge id</span><input value={form.cid} onChange={(e) => setForm({ ...form, cid: e.target.value })} required /></label>
            <label className="field"><span>Title</span><input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></label>
            <label className="field"><span>Track</span>
              <select value={form.track} onChange={(e) => setForm({ ...form, track: e.target.value })}>
                {["Web", "API", "Mobile", "Cloud", "AI/LLM", "Crypto"].map((t) => <option key={t}>{t}</option>)}
              </select>
            </label>
            <label className="field"><span>Scope (domain suffix)</span><input value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })} placeholder="sandbox.example" required /></label>
            <label className="field"><span>Pool (INR)</span><input type="number" min={0} value={form.pool_inr} onChange={(e) => setForm({ ...form, pool_inr: Number(e.target.value) })} required /></label>
            <label className="field"><span>Duration (hours)</span><input type="number" min={1} value={form.hours} onChange={(e) => setForm({ ...form, hours: Number(e.target.value) })} required /></label>
          </div>
          <button className="primary">Publish challenge (pending approval)</button>
        </form>
      )}
      {msg && <p className="notice" role="status">{msg}</p>}
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      <div className="list">
        {data?.map((c) => (
          <article key={c.id} className="item">
            <div className="item-head">
              <h3>{c.title} <span className="muted mono">({c.id})</span></h3>
              <span className={`pill ${c.authorized ? "ok" : "warn"}`}>{c.authorized ? "authorized" : c.status}</span>
            </div>
            <p className="muted small">scope <code>{c.scope}</code> · {c.track} · pool {fmtMoney(c.pool_inr)} · closes {fmtTime(c.deadline)}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

function BugSubmit({ me }: { me: Me }) {
  const { data: challenges, err } = useLoad<Challenge[]>(() => api("/challenges"), []);
  const [cid, setCid] = useState("");
  const [form, setForm] = useState({ title: "", vtype: "XSS", endpoint: "", target: "" });
  const [metrics, setMetrics] = useState<Metrics>(DEFAULT_METRICS);
  const [result, setResult] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const joined = (challenges || []).filter((c) => c.joined);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setMsg(null); setResult(null);
    try {
      const out = await api("/submit", { cid, ...form, metrics });
      setResult(out);
      setMsg("Report submitted and signed.");
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  if (me.role !== "hunter") {
    return (
      <section>
        <h2>BugSubmit</h2>
        <p className="muted">Only a hunter can submit a report. You are signed in as {me.role}.</p>
      </section>
    );
  }

  return (
    <section>
      <h2>BugSubmit</h2>
      <p className="muted">Submit a report for a challenge you joined. The server validates scope, computes the CVSS 3.1 score and signs a receipt.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {joined.length === 0 && <p className="muted">Join a live challenge in Arena first.</p>}
      {joined.length > 0 && (
        <form className="form" onSubmit={submit}>
          <label className="field"><span>Challenge</span>
            <select value={cid} onChange={(e) => setCid(e.target.value)} required>
              <option value="">Select…</option>
              {joined.map((c) => <option key={c.id} value={c.id}>{c.title} ({c.id}) — scope {c.scope}</option>)}
            </select>
          </label>
          <div className="grid2">
            <label className="field"><span>Title</span><input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></label>
            <label className="field"><span>Vulnerability type</span><input value={form.vtype} onChange={(e) => setForm({ ...form, vtype: e.target.value })} required /></label>
            <label className="field"><span>Endpoint</span><input value={form.endpoint} onChange={(e) => setForm({ ...form, endpoint: e.target.value })} placeholder="/api/orders/{id}" required /></label>
            <label className="field"><span>Target (inside scope)</span><input value={form.target} onChange={(e) => setForm({ ...form, target: e.target.value })} placeholder="api.sandbox.example" required /></label>
          </div>
          <h3>CVSS 3.1</h3>
          <CvssBuilder value={metrics} onChange={setMetrics} />
          <p className="muted small">Preview vector <code>{vectorOf(metrics)}</code> · preview score <b>{cvssPreview(metrics).toFixed(1)}</b> (the server recomputes the authoritative score)</p>
          <button className="primary">Submit report</button>
        </form>
      )}
      {msg && <p className="notice" role="status">{msg}</p>}
      {result && (
        <article className="item">
          <h3>Report #{result.id} submitted</h3>
          <p className="small">Server score <b>{result.score}</b> · <code>{result.vector}</code></p>
          <p className="small">Receipt SHA-256 <code>{result.receipt?.sha256}</code></p>
          <details><summary>Signed receipt JSON</summary><pre>{JSON.stringify(result.receipt, null, 2)}</pre></details>
        </article>
      )}
    </section>
  );
}

function Leaderboard() {
  const { data, err, loading } = useLoad<LeaderRow[]>(() => api("/leaderboard"), []);
  return (
    <section>
      <h2>Leaderboard</h2>
      <p className="muted">Persistent verified rankings. Researcher identities are aliased.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.length === 0 && <p className="muted">No validated reports yet.</p>}
      <table className="table">
        {data && data.length > 0 && (
          <thead><tr><th>#</th><th>Researcher</th><th>Points</th><th>Validated</th><th>Recorded</th></tr></thead>
        )}
        <tbody>
          {data?.map((r, i) => (
            <tr key={r.email}><td>{i + 1}</td><td className="mono">{r.email}</td><td>{r.points}</td><td>{r.validated}</td><td>{fmtMoney(r.earned)}</td></tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function ProofVerify() {
  const [text, setText] = useState("");
  const [out, setOut] = useState<{ ok: boolean; msg: string } | null>(null);

  async function verify() {
    let receipt: any;
    try { receipt = JSON.parse(text); } catch { setOut({ ok: false, msg: "That is not valid JSON." }); return; }
    try {
      const r = await api<{ verified: boolean }>("/verify", { receipt });
      setOut({ ok: r.verified, msg: r.verified ? "Signature valid — receipt verified against the server trust store." : "Signature invalid or untrusted." });
    } catch (e: any) { setOut({ ok: false, msg: e?.message || "failed" }); }
  }

  return (
    <section>
      <h2>ProofVerify</h2>
      <p className="muted">
        Paste a signed receipt. The server verifies the Ed25519 signature and canonical hash. The offline verifier is
        <code> apps/verifier</code> (OSRP Verifier v1.2).
      </p>
      <textarea className="mono" rows={8} value={text} onChange={(e) => setText(e.target.value)}
        placeholder='{"payload":{…},"sha256":"…","signature":"…"}' aria-label="Receipt JSON" />
      <div className="row"><button className="primary" onClick={verify}>Verify receipt</button></div>
      {out && <p className={out.ok ? "notice" : "error"} role="status">{out.msg}</p>}
    </section>
  );
}

function Receipts({ me }: { me: Me }) {
  const { data, err, loading } = useLoad<EventLog>(() => api("/events"), []);
  return (
    <section>
      <h2>ReceiptRegistry</h2>
      <p className="muted">The tenant event log. Record the count and head separately to verify the chain independently.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <>
          <div className="cards">
            <div className="card"><div className="k">Events</div><div className="v">{data.count}</div></div>
            <div className="card wide"><div className="k">Head SHA-256</div><div className="v mono small">{data.head}</div></div>
          </div>
          <ol className="events">
            {data.events.slice().reverse().map((e) => (
              <li key={e.sha256} className="item">
                <div className="item-head">
                  <span className="mono small">seq {e.payload.seq} · {e.payload.type}</span>
                  <span className="mono small muted">{e.sha256.slice(0, 16)}…</span>
                </div>
                <details><summary>payload</summary><pre>{JSON.stringify(e.payload, null, 2)}</pre></details>
              </li>
            ))}
          </ol>
        </>
      )}
      {me.role === "hunter" && <p className="muted small">The tenant event log is available to sponsor, judge and admin accounts.</p>}
    </section>
  );
}

function Triage({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<Submission[]>(() => api("/submissions"), []);
  const [msg, setMsg] = useState<string | null>(null);
  const [form, setForm] = useState<Record<number, { decision: string; amount: number }>>({});
  const canDecide = me.role === "judge" || me.role === "admin";

  async function decide(id: number) {
    const f = form[id] || { decision: "validated", amount: 0 };
    setMsg(null);
    try {
      await api("/triage", { submission_id: id, decision: f.decision, amount_inr: Number(f.amount) });
      setMsg(`Decision recorded for #${id}`);
      reload();
    } catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>TriageCenter</h2>
      {!canDecide && <p className="muted">Only a judge or admin can adjudicate. You are signed in as {me.role}.</p>}
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      <div className="list">
        {data?.map((s) => (
          <article key={s.id} className="item">
            <div className="item-head">
              <h3>#{s.id} {s.title}</h3>
              <span className={`pill ${s.status === "pending" ? "warn" : "ok"}`}>{s.status}</span>
            </div>
            <p className="muted small">
              {s.vtype} · {s.target}{s.endpoint} · CVSS {s.score} · <code>{s.vector}</code>
            </p>
            {s.duplicates && s.duplicates.length > 0 && (
              <p className="small">Possible duplicates: {s.duplicates.map((d) => "#" + d).join(", ")}</p>
            )}
            {canDecide && s.status === "pending" && (
              <div className="row">
                <select value={(form[s.id]?.decision) || "validated"}
                  onChange={(e) => setForm({ ...form, [s.id]: { ...(form[s.id] || { amount: 0 }), decision: e.target.value } })}>
                  {["validated", "duplicate", "rejected", "informative"].map((d) => <option key={d}>{d}</option>)}
                </select>
                <input type="number" min={0} aria-label="Reward in rupees" placeholder="reward ₹"
                  value={form[s.id]?.amount ?? 0}
                  onChange={(e) => setForm({ ...form, [s.id]: { ...(form[s.id] || { decision: "validated" }), amount: Number(e.target.value) } })} />
                <button className="primary" onClick={() => decide(s.id)}>Record decision</button>
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

function Remediation({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<Submission[]>(() => api("/submissions"), []);
  const [msg, setMsg] = useState<string | null>(null);
  const [commit, setCommit] = useState<Record<number, string>>({});

  async function act(path: string, body: any, ok: string) {
    setMsg(null);
    try { await api(path, body); setMsg(ok); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  const validated = (data || []).filter((s) => s.status === "validated");

  return (
    <section>
      <h2>RemediationHub</h2>
      <p className="muted">
        Sponsor records the fix commit; a judge attests the retest. The retest is a human attestation — no code is executed
        and the commit is not checked against a repository.
      </p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {validated.length === 0 && <p className="muted">No validated reports yet.</p>}
      <div className="list">
        {validated.map((s) => (
          <article key={s.id} className="item">
            <div className="item-head">
              <h3>#{s.id} {s.title}</h3>
              <span className={`pill ${s.fix === "passed" ? "ok" : "warn"}`}>{s.fix || "no fix"}</span>
            </div>
            {me.role === "sponsor" && (!s.fix || s.fix === "failed") && (
              <div className="row">
                <input placeholder="fix commit (hex)" aria-label="fix commit"
                  value={commit[s.id] || ""} onChange={(e) => setCommit({ ...commit, [s.id]: e.target.value })} />
                <button className="primary" onClick={() => act("/fix", { submission_id: s.id, commit: commit[s.id] || "" }, "Fix recorded")}>Record fix</button>
              </div>
            )}
            {me.role === "judge" && s.fix === "awaiting retest" && (
              <div className="row">
                <button className="primary" onClick={() => act("/retest", { submission_id: s.id, passed: true }, "Retest recorded: passed")}>Retest passed</button>
                <button className="ghost" onClick={() => act("/retest", { submission_id: s.id, passed: false }, "Retest recorded: failed")}>Retest failed</button>
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

function Passport({ me }: { me: Me }) {
  const { data, err, loading, reload } = useLoad<Submission[]>(() => api("/submissions"), []);
  const [cred, setCred] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const validated = (data || []).filter((s) => s.status === "validated");

  async function issue(id: number) {
    setMsg(null);
    try { setCred(await api("/credential", { submission_id: id })); setMsg("Credential issued."); reload(); }
    catch (e: any) { setMsg("Error: " + (e?.message || "failed")); }
  }

  return (
    <section>
      <h2>SkillPassport</h2>
      <p className="muted">A signed achievement credential is issued for a validated report. The holder is an alias, not the email.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {msg && <p className="notice" role="status">{msg}</p>}
      {loading && <p className="muted">Loading…</p>}
      {me.role === "hunter" && validated.length === 0 && <p className="muted">No validated reports yet.</p>}
      <div className="list">
        {validated.map((s) => (
          <article key={s.id} className="item">
            <div className="item-head">
              <h3>#{s.id} {s.title}</h3>
              <span className="pill ok">validated · CVSS {s.score}</span>
            </div>
            {me.role === "hunter" && <button className="primary" onClick={() => issue(s.id)}>Get credential</button>}
          </article>
        ))}
      </div>
      {cred && (
        <article className="item">
          <h3>Credential</h3>
          <p className="small">sha256 <code>{cred.sha256}</code></p>
          <pre>{JSON.stringify(cred, null, 2)}</pre>
        </article>
      )}
    </section>
  );
}

function Analytics({ me }: { me: Me }) {
  const { data, err, loading } = useLoad<Stats>(() => api("/stats"), []);
  return (
    <section>
      <h2>SecurityAnalytics</h2>
      <p className="muted">Real counts from the database for your scope ({me.role}).</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && (
        <>
          <div className="cards">
            <div className="card"><div className="k">Total submissions</div><div className="v">{data.total_submissions}</div></div>
            <div className="card"><div className="k">Challenges</div><div className="v">{data.challenges}</div></div>
            <div className="card"><div className="k">Ledger total</div><div className="v">{fmtMoney(data.ledger_total_inr)}</div></div>
          </div>
          <h3>By status</h3>
          <table className="table">
            <thead><tr><th>Status</th><th>Count</th></tr></thead>
            <tbody>
              {Object.entries(data.submissions).map(([k, v]) => (
                <tr key={k}><td>{k}</td><td>{v}</td></tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}

function RewardLedger({ me }: { me: Me }) {
  const { data, err, loading } = useLoad<LedgerRow[]>(() => api("/ledger"), []);
  return (
    <section>
      <h2>RewardLedger</h2>
      <p className="muted">Transactional reward ledger. Records only — no money moves.</p>
      {err && <p className="error" role="alert">{err}</p>}
      {loading && <p className="muted">Loading…</p>}
      {data && data.length === 0 && <p className="muted">No ledger entries yet.</p>}
      {data && data.length > 0 && (
        <table className="table">
          <thead><tr><th>ID</th><th>Report</th><th>Points</th><th>Amount</th><th>When</th></tr></thead>
          <tbody>
            {data.map((r) => (
              <tr key={r.id}><td>{r.id}</td><td>#{r.submission_id} {r.title}</td><td>{r.points}</td><td>{fmtMoney(r.amount_inr)}</td><td>{fmtTime(r.created)}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted small">Signed in as {me.role}.</p>
    </section>
  );
}

function CvssStudio() {
  const [m, setM] = useState<Metrics>(DEFAULT_METRICS);
  return (
    <section>
      <h2>CVSS Studio</h2>
      <p className="muted">CVSS 3.1 base score builder. The score shown is a client preview; the server recomputes the authoritative score on submit.</p>
      <CvssBuilder value={m} onChange={setM} />
      <p className="small">Vector <code>{vectorOf(m)}</code></p>
      <p className="big">{cvssPreview(m).toFixed(1)}</p>
    </section>
  );
}

function NotImplemented({ mod }: { mod: ModuleDef }) {
  return (
    <section>
      <h2>{mod.name}</h2>
      <p className="pill warn">not implemented</p>
      <p className="muted">{mod.what}</p>
      <p className="muted small">
        This route exists so the module list is complete, but it has no working server-side workflow in this build.
        Nothing is simulated here.
      </p>
    </section>
  );
}

function NotFound({ route }: { route: string }) {
  return (
    <section>
      <h2>Unknown route</h2>
      <p className="muted">No module at <code>#/{route}</code>.</p>
    </section>
  );
}

/* ------------------------------------------------------------------ app */

export default function App() {
  const [me, setMe] = useState<Me | null>(null);
  const [ready, setReady] = useState(false);
  const route = useHashRoute();

  useEffect(() => {
    if (!hasToken()) { setReady(true); return; }
    const deadline = sessionDeadline();
    let active = true;
    api<unknown>("/me", undefined, deadline.signal).then(session => {
      if (!isSessionIdentity(session) || deadline.signal.aborted) throw new Error("Invalid session");
      if (active) setMe(session);
    }).catch(() => { if (active) setToken(null); }).finally(() => {
      deadline.dispose();
      if (active) setReady(true);
    });
    return () => { active = false; deadline.cancel(); };
  }, []);

  function logout() {
    const deadline = sessionDeadline();
    // api() captures the current Authorization header before its first await.
    // Clear local authentication immediately even if remote revocation hangs.
    const revoke = api("/logout", {}, deadline.signal);
    setToken(null); setMe(null); location.hash = "#/dashboard";
    void revoke.catch(() => { /* server revocation is best-effort when offline */ })
      .finally(deadline.dispose);
  }

  if (!ready) return <main className="boot"><section className="boot-panel">
    <h1>Bugython</h1><p className="muted">Ultimate 4.0 MAX PRO</p>
    <p role="status">Loading workspace · checking your session…</p>
  </section></main>;
  if (!me) return <Login onLogin={setMe} />;
  return <Shell me={me} route={route} onLogout={logout} />;
}
