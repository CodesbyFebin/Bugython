import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity, Bot, Bug, Check, Crosshair, LayoutDashboard, Library, Lock,
  ReceiptText, RotateCcw, Settings, Shield, ShieldCheck, SquareKanban,
} from 'lucide-react';

/* ============================== boot data ============================== */

const BOOT_MS = 20000;

const MODULES = [
  'kernel', 'receipt-chain', 'sha256-seal', 'proof-ledger', 'blackboard',
  'hunt-engine', 'recon', 'scanner', 'sandbox', 'scope-guard',
  'defend', 'waf-shield', 'secure-vault', 'agent-swarm', 'attack-agent',
  'defend-agent', 'secure-agent', 'catalog', 'router', 'tenant',
  'rbac', 'regions', 'evidence', 'mcp-bridge', 'network',
  'identity', 'audit', 'reports', 'leaderboard', 'bounties',
  'targets', 'rate-limit', 'secrets', 'telemetry', 'alerts',
  'integrations', 'api', 'websocket', 'sessions', 'dashboard',
];

/** Module i starts loading inside the 6s–14s module phase. */
const moduleStart = (i: number) => 6 + (i * 7.6) / MODULES.length;
const moduleDone = (i: number) => moduleStart(i) + 0.35;

type Tag = 'OK' | 'LOAD' | 'VERIFY' | 'WARN' | 'SYS';
interface LogLine { t: number; tag: Tag; msg: string }

const LOG: LogLine[] = [
  { t: 0.05, tag: 'SYS', msg: 'BUGYTHON BIOS v4.2.1 — POST start' },
  { t: 0.28, tag: 'OK', msg: 'cpu: 16 cores, virtualization extensions present' },
  { t: 0.55, tag: 'OK', msg: 'memory check: 65536 MB ... pass (ecc scrub clean)' },
  { t: 0.85, tag: 'OK', msg: 'entropy pool seeded from hardware rng' },
  { t: 1.12, tag: 'LOAD', msg: 'kernel image bzImage-6.9-bugython ... decompressed' },
  { t: 1.45, tag: 'OK', msg: 'kernel ring-0 guard: syscall table locked' },
  { t: 1.75, tag: 'OK', msg: 'clock sync: monotonic + wall drift 0.4ms' },
  { t: 2.05, tag: 'VERIFY', msg: 'boot image signature ... sha256 match' },
  { t: 2.45, tag: 'VERIFY', msg: 'verifying receipt chain ... 1,248 seals OK' },
  { t: 2.95, tag: 'VERIFY', msg: 'proof ledger head anchored, no gaps in sequence' },
  { t: 3.4, tag: 'OK', msg: 'tenant isolation: enforced (row-level + keyspace)' },
  { t: 3.85, tag: 'VERIFY', msg: 'seal keys rotated 6d ago, next rotation in 24d' },
  { t: 4.3, tag: 'OK', msg: 'scope guard: armed — out-of-scope targets refused' },
  { t: 4.75, tag: 'OK', msg: 'sandbox harness: isolated (no egress by default)' },
  { t: 5.2, tag: 'VERIFY', msg: 'evidence store: 3,912 artifacts, hashes re-checked' },
  { t: 5.65, tag: 'OK', msg: 'integrity baseline matches signed manifest' },
  { t: 6.05, tag: 'LOAD', msg: 'loading 40 modules ...' },
  { t: 6.6, tag: 'LOAD', msg: 'kernel + receipt-chain online' },
  { t: 7.3, tag: 'LOAD', msg: 'sha256-seal + proof-ledger online' },
  { t: 8.0, tag: 'LOAD', msg: 'blackboard + hunt-engine online' },
  { t: 8.7, tag: 'LOAD', msg: 'recon + scanner signatures current (2026.07.14)' },
  { t: 9.4, tag: 'LOAD', msg: 'sandbox + scope-guard online' },
  { t: 10.1, tag: 'LOAD', msg: 'defend + waf-shield ruleset 1,104 rules' },
  { t: 10.8, tag: 'LOAD', msg: 'secure-vault unsealed for operator session' },
  { t: 11.5, tag: 'LOAD', msg: 'agent-swarm bus connected, 3 agent classes' },
  { t: 12.2, tag: 'LOAD', msg: 'catalog + router: route table building' },
  { t: 12.9, tag: 'LOAD', msg: 'tenant + rbac policies compiled, 0 conflicts' },
  { t: 13.5, tag: 'LOAD', msg: 'telemetry + alerts pipelines flowing' },
  { t: 14.05, tag: 'OK', msg: 'all 40 modules loaded, 0 failures' },
  { t: 14.4, tag: 'LOAD', msg: 'spawning attack / hunt agent ...' },
  { t: 14.95, tag: 'OK', msg: 'attack-agent ready — scope-bound, receipt-emitting' },
  { t: 15.45, tag: 'LOAD', msg: 'spawning defend agent ...' },
  { t: 15.95, tag: 'OK', msg: 'defend-agent ready — waf + rate-limit linked' },
  { t: 16.4, tag: 'LOAD', msg: 'spawning secure agent ...' },
  { t: 16.85, tag: 'OK', msg: 'secure-agent ready — vault + secrets watch armed' },
  { t: 17.15, tag: 'LOAD', msg: 'mounting dashboard routes ...' },
  { t: 17.5, tag: 'OK', msg: 'catalog: 60 entries, 60 routes resolved' },
  { t: 17.85, tag: 'OK', msg: '40 module routes mounted, 0 dangling links' },
  { t: 18.2, tag: 'OK', msg: 'Blackboard: boards + regions restored' },
  { t: 18.55, tag: 'VERIFY', msg: 'persistent collections intact — nothing reset' },
  { t: 18.85, tag: 'VERIFY', msg: 'receipts collection: 1,248 records, chain valid' },
  { t: 19.15, tag: 'SYS', msg: 'operator session established' },
  { t: 19.45, tag: 'SYS', msg: 'ACCESS GRANTED — WELCOME, OPERATOR' },
  { t: 19.8, tag: 'OK', msg: 'boot complete in 20.00s — proof over promises' },
];

function phaseFor(s: number): string {
  if (s < 2) return 'POST // KERNEL + MEMORY CHECK';
  if (s < 6) return 'INTEGRITY // RECEIPT CHAIN + PROOF LEDGER';
  if (s < 14) return 'LOADING MODULES';
  if (s < 17) return 'AGENT SWARM SPIN-UP';
  if (s < 19) return 'MOUNTING ROUTES // CHECKING COLLECTIONS';
  return 'ACCESS GRANTED — WELCOME, OPERATOR';
}

const tagColor: Record<Tag, string> = {
  OK: 'var(--phos)',
  LOAD: 'var(--cyan)',
  VERIFY: 'var(--amber)',
  WARN: 'var(--red)',
  SYS: 'var(--text)',
};

/* ============================== boot overlay ============================== */

function BootOverlay({ onDone }: { onDone: () => void }) {
  const [elapsed, setElapsed] = useState(0); // seconds, 0..20
  const [fading, setFading] = useState(false);
  const startRef = useRef<number | null>(null);
  const finishedRef = useRef(false);
  const logRef = useRef<HTMLDivElement>(null);
  const skipRef = useRef<HTMLButtonElement>(null);

  const finish = useCallback((fadeMs: number) => {
    if (finishedRef.current) return;
    finishedRef.current = true;
    setFading(true);
    window.setTimeout(onDone, fadeMs);
  }, [onDone]);

  const skip = useCallback(() => finish(260), [finish]);

  useEffect(() => {
    let raf = 0;
    const tick = (now: number) => {
      if (startRef.current === null) startRef.current = now;
      const s = Math.min((now - startRef.current) / 1000, BOOT_MS / 1000);
      setElapsed(s);
      if (s >= BOOT_MS / 1000) {
        finish(700);
        return;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [finish]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        skip();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [skip]);

  useEffect(() => { skipRef.current?.focus({ preventScroll: true }); }, []);

  const visibleLog = useMemo(() => LOG.filter((l) => l.t <= elapsed), [elapsed]);

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [visibleLog.length]);

  const pct = Math.floor((elapsed / 20) * 100);
  const cells = 40;
  const filled = Math.round((elapsed / 20) * cells);
  const loadedCount = MODULES.filter((_, i) => elapsed >= moduleDone(i)).length;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Bugython boot sequence"
      className="fixed inset-0 z-50 overflow-y-auto bg-black pt-[max(1rem,var(--safe-area-inset-top))]"
      style={{ opacity: fading ? 0 : 1, transition: `opacity ${fading ? 700 : 0}ms ease` }}
    >
      <div className="scanlines fixed inset-0 z-20" aria-hidden="true" />
      <div className="vignette fixed inset-0 z-20" aria-hidden="true" />
      <div className="fixed inset-0 z-20 overflow-hidden" aria-hidden="true">
        <div className="scanline-moving" />
      </div>

      <div className="crt-flicker relative z-10 mx-auto flex min-h-full w-full max-w-[1440px] flex-col px-4 pb-5 sm:px-8">
        {/* wordmark */}
        <header className="pt-2 text-center sm:pt-4">
          <div
            className="glitch text-glow font-extrabold leading-none tracking-[0.08em] text-[var(--phos)]"
            data-text="BUGYTHON"
            style={{ fontSize: 'clamp(2.4rem, 9vw, 5.5rem)' }}
          >
            BUGYTHON
          </div>
          <p className="mt-2 text-[10px] tracking-[0.32em] text-[var(--phos-dim)] sm:text-xs">
            VERIFIABLE CYBERSECURITY OS // PROOF OVER PROMISES
          </p>
        </header>

        {/* log + modules */}
        <div className="mt-5 grid min-h-0 flex-1 gap-4 lg:grid-cols-[1.25fr_1fr]">
          <section aria-label="Boot log" className="flex min-h-0 flex-col border border-[var(--line)] bg-[var(--surface)]">
            <div className="flex items-center justify-between border-b border-[var(--line)] px-3 py-2 text-[10px] tracking-[0.25em] text-[var(--phos-faint)]">
              <span>POST // SYSTEM LOG</span>
              <span aria-hidden="true">tty0</span>
            </div>
            <div
              ref={logRef}
              className="log-scroll h-44 overflow-y-auto px-3 py-2 text-[11px] leading-[1.55] sm:h-56 sm:text-xs lg:h-auto lg:min-h-0 lg:flex-1"
            >
              {visibleLog.map((line, i) => {
                const age = visibleLog.length - 1 - i;
                const isAccess = line.msg.startsWith('ACCESS GRANTED');
                return (
                  <div
                    key={`${line.t}-${line.msg}`}
                    className="flex gap-2 [overflow-wrap:anywhere]"
                    style={{ opacity: isAccess ? 1 : Math.max(0.32, 1 - age * 0.07) }}
                  >
                    <span className="shrink-0 text-[var(--phos-faint)]">[{line.t.toFixed(2).padStart(5, '0')}]</span>
                    <span className="shrink-0 font-bold" style={{ color: tagColor[line.tag] }}>
                      [{line.tag.padEnd(6, ' ')}]
                    </span>
                    <span className={isAccess ? 'font-extrabold tracking-wider text-[var(--phos)] text-glow' : 'text-[var(--text)]'}>
                      {line.msg}
                    </span>
                  </div>
                );
              })}
              <div className="mt-1 flex gap-2" aria-hidden="true">
                <span className="text-[var(--phos-dim)]">operator@bugython:~$</span>
                <span className="blink inline-block h-[1em] w-[0.6em] translate-y-[0.15em] bg-[var(--phos)]" />
              </div>
            </div>
          </section>

          <section aria-label="Module loading" className="flex min-h-0 flex-col border border-[var(--line)] bg-[var(--surface)]">
            <div className="flex items-center justify-between border-b border-[var(--line)] px-3 py-2 text-[10px] tracking-[0.25em] text-[var(--phos-faint)]">
              <span>MODULES</span>
              <span>{loadedCount}/40 LOADED</span>
            </div>
            <ul className="thin-scroll grid max-h-44 grid-cols-2 content-start gap-x-3 gap-y-1 overflow-y-auto px-3 py-2 sm:max-h-56 lg:max-h-none lg:min-h-0 lg:flex-1">
              {MODULES.map((m, i) => {
                const done = elapsed >= moduleDone(i);
                const loading = !done && elapsed >= moduleStart(i);
                return (
                  <li
                    key={m}
                    className="flex items-center gap-1.5 text-[11px] leading-5 sm:text-xs"
                    style={{ color: done ? 'var(--phos)' : loading ? 'var(--cyan)' : 'var(--phos-faint)', opacity: done || loading ? 1 : 0.55 }}
                  >
                    <span className="flex h-3.5 w-3.5 shrink-0 items-center justify-center border" style={{ borderColor: done ? 'var(--phos-dim)' : 'var(--line)' }}>
                      {done && <Check size={11} strokeWidth={3.5} aria-hidden="true" />}
                      {loading && <span className="blink block h-1.5 w-1.5 bg-[var(--cyan)]" aria-hidden="true" />}
                    </span>
                    <span className="[overflow-wrap:anywhere]">{m}</span>
                    {loading && <span className="text-[9px] tracking-widest">LOAD</span>}
                  </li>
                );
              })}
            </ul>
          </section>
        </div>

        {/* progress */}
        <footer className="mt-5">
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
            <div className="min-w-0">
              <div
                className="font-extrabold leading-none text-[var(--phos)] text-glow"
                style={{ fontSize: 'clamp(2rem, 6vw, 3.4rem)' }}
                aria-hidden="true"
              >
                {pct}<span className="text-[0.55em]">%</span>
              </div>
              <p className={`mt-1 text-[11px] tracking-[0.22em] sm:text-xs ${elapsed >= 19 ? 'font-bold text-[var(--phos)]' : 'text-[var(--phos-dim)]'}`}>
                {phaseFor(elapsed)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-[var(--text)]" aria-hidden="true">
                {elapsed.toFixed(1).padStart(4, '0')}s <span className="text-[var(--phos-faint)]">/ 20.0s</span>
              </p>
              <p className="mt-1 text-[10px] tracking-[0.25em] text-[var(--phos-faint)]">PRESS ESC TO SKIP</p>
              <button
                ref={skipRef}
                type="button"
                onClick={skip}
                className="mt-2 border border-[var(--line-bright)] bg-[var(--surface-2)] px-4 py-2 text-xs font-bold tracking-[0.2em] text-[var(--phos)] outline-none transition-colors hover:bg-[var(--phos)] hover:text-black focus-visible:ring-2 focus-visible:ring-[var(--phos)] focus-visible:ring-offset-2 focus-visible:ring-offset-black"
              >
                SKIP [ESC]
              </button>
            </div>
          </div>
          <div
            role="progressbar"
            aria-label="Boot progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pct}
            aria-valuetext={`${pct} percent, ${phaseFor(elapsed).toLowerCase()}`}
            className="mt-3 flex gap-[3px]"
          >
            {Array.from({ length: cells }, (_, i) => (
              <span
                key={i}
                aria-hidden="true"
                className="h-4 flex-1 sm:h-5"
                style={{
                  background: i < filled ? 'var(--phos)' : 'transparent',
                  border: `1px solid ${i < filled ? 'var(--phos)' : 'var(--line)'}`,
                  boxShadow: i < filled ? '0 0 6px rgba(51,255,122,0.45)' : 'none',
                }}
              />
            ))}
          </div>
        </footer>
      </div>
    </div>
  );
}

/* ============================== dashboard ============================== */

const ROUTES = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'hunt', label: 'Hunt', icon: Crosshair },
  { id: 'defend', label: 'Defend', icon: Shield },
  { id: 'secure', label: 'Secure', icon: Lock },
  { id: 'blackboard', label: 'Blackboard', icon: SquareKanban },
  { id: 'catalog', label: 'Catalog', icon: Library },
  { id: 'receipts', label: 'Receipts', icon: ReceiptText },
  { id: 'agents', label: 'Agents', icon: Bot },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const;

type RouteId = (typeof ROUTES)[number]['id'];

const RECEIPTS = [
  { hash: '9f2c…a41b', action: 'hunt.scan.completed', target: 'api.acme.example', agent: 'attack-agent', time: '14:02:11' },
  { hash: '77d0…c903', action: 'waf.rule.deployed', target: 'edge-eu-west', agent: 'defend-agent', time: '13:58:47' },
  { hash: 'b81e…5f22', action: 'vault.secret.rotated', target: 'prod/db-primary', agent: 'secure-agent', time: '13:41:03' },
  { hash: '04aa…9d6e', action: 'scope.check.passed', target: 'staging.acme.example', agent: 'scope-guard', time: '13:37:29' },
  { hash: 'e5c7…18b0', action: 'evidence.sealed', target: 'hunt #4821', agent: 'sha256-seal', time: '13:22:54' },
];

const AGENTS = [
  { name: 'ATTACK / HUNT', icon: Crosshair, status: 'HUNTING', detail: '3 hunts in flight · scope-bound', metric: '4821', metricLabel: 'last hunt id' },
  { name: 'DEFEND', icon: Shield, status: 'SHIELDING', detail: 'WAF ruleset 1,104 rules · edge-eu-west', metric: '1,937', metricLabel: 'threats blocked today' },
  { name: 'SECURE', icon: Lock, status: 'WATCHING', detail: 'Vault unsealed · secrets watch armed', metric: '0', metricLabel: 'exposed secrets' },
];

const ROUTE_PANELS: Partial<Record<RouteId, { blurb: string; rows: [string, string][] }>> = {
  hunt: {
    blurb: 'Attack / Hunt agents probe in-scope targets and seal every finding as a receipt.',
    rows: [['Active hunts', '3'], ['Queued targets', '12'], ['Findings awaiting triage', '7'], ['Scope guard', 'ARMED']],
  },
  defend: {
    blurb: 'Defend agent keeps the WAF, rate limits, and edge rules ahead of live traffic.',
    rows: [['Threats blocked today', '1,937'], ['WAF rules active', '1,104'], ['Rate-limit trips (1h)', '58'], ['Edge regions', '4']],
  },
  secure: {
    blurb: 'Secure agent watches the vault, secret rotation, and identity posture.',
    rows: [['Exposed secrets', '0'], ['Secrets due for rotation', '2'], ['Vault state', 'UNSEALED (operator)'], ['RBAC conflicts', '0']],
  },
  receipts: {
    blurb: 'Every agent action lands in the SHA-256 receipt chain. Verify, don’t trust.',
    rows: [['Receipts sealed', '1,248'], ['Chain head', '9f2c…a41b'], ['Verification', 'PASS — no gaps'], ['Last seal', '14:02:11']],
  },
  agents: {
    blurb: 'Three agent classes share one swarm bus; each emits proof for what it does.',
    rows: [['Agents online', '3 / 3'], ['Attack / Hunt', 'HUNTING'], ['Defend', 'SHIELDING'], ['Secure', 'WATCHING']],
  },
  settings: {
    blurb: 'Operator configuration for this tenant. Boot runs once per session; replay it any time from the top bar.',
    rows: [['Tenant isolation', 'ENFORCED'], ['Boot overlay', 'FIRST LOAD ONLY'], ['Receipt chain', 'SHA-256'], ['Sandbox egress', 'DENIED BY DEFAULT']],
  },
};

const BOARDS: { title: string; cards: string[] }[] = [
  { title: 'RECON', cards: ['api.acme.example — surface mapped', 'staging.acme.example — scope confirmed'] },
  { title: 'FINDINGS', cards: ['Hunt #4821 — evidence sealed', 'Rate-limit gap on /login — triaged'] },
  { title: 'DEFENSE', cards: ['WAF rule 1104 deployed to edge-eu-west', 'Secret rotation scheduled: prod/db-primary'] },
];

function StatCard({ label, value, sub }: { label: string; value: string; sub: string }) {
  return (
    <div className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3">
      <p className="text-[10px] tracking-[0.25em] text-[var(--phos-faint)]">{label}</p>
      <p className="mt-1 text-3xl font-extrabold text-[var(--phos)]">{value}</p>
      <p className="mt-0.5 text-[11px] text-[var(--phos-dim)]">{sub}</p>
    </div>
  );
}

function ReceiptsTable() {
  return (
    <div className="thin-scroll overflow-x-auto border border-[var(--line)] bg-[var(--surface)]">
      <table className="w-full min-w-[560px] text-left text-xs">
        <thead>
          <tr className="border-b border-[var(--line)] text-[10px] tracking-[0.22em] text-[var(--phos-faint)]">
            <th className="px-3 py-2 font-medium">HASH</th>
            <th className="px-3 py-2 font-medium">ACTION</th>
            <th className="px-3 py-2 font-medium">TARGET</th>
            <th className="px-3 py-2 font-medium">AGENT</th>
            <th className="px-3 py-2 font-medium">TIME</th>
            <th className="px-3 py-2 font-medium">STATUS</th>
          </tr>
        </thead>
        <tbody>
          {RECEIPTS.map((r) => (
            <tr key={r.hash} className="border-b border-[var(--line)]/50 last:border-0">
              <td className="px-3 py-2 text-[var(--cyan)]">{r.hash}</td>
              <td className="px-3 py-2 text-[var(--text)]">{r.action}</td>
              <td className="px-3 py-2 text-[var(--phos-dim)]">{r.target}</td>
              <td className="px-3 py-2 text-[var(--phos-dim)]">{r.agent}</td>
              <td className="px-3 py-2 text-[var(--phos-dim)]">{r.time}</td>
              <td className="px-3 py-2">
                <span className="inline-flex items-center gap-1 border border-[var(--line-bright)] px-1.5 py-0.5 text-[10px] font-bold tracking-widest text-[var(--phos)]">
                  <ShieldCheck size={11} aria-hidden="true" /> VERIFIED
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DashboardHome() {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <StatCard label="ACTIVE HUNTS" value="3" sub="12 targets queued" />
        <StatCard label="THREATS BLOCKED" value="1,937" sub="today, all edge regions" />
        <StatCard label="RECEIPTS SEALED" value="1,248" sub="chain verified, no gaps" />
        <StatCard label="AGENTS ONLINE" value="3/3" sub="attack · defend · secure" />
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        {AGENTS.map((a) => (
          <section key={a.name} className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3" aria-label={`${a.name} agent`}>
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-xs font-bold tracking-[0.2em] text-[var(--text)]">
                <a.icon size={15} className="text-[var(--phos)]" aria-hidden="true" /> {a.name}
              </h2>
              <span className="flex items-center gap-1.5 text-[10px] font-bold tracking-widest text-[var(--phos)]">
                <span className="blink block h-1.5 w-1.5 bg-[var(--phos)]" aria-hidden="true" /> {a.status}
              </span>
            </div>
            <p className="mt-2 text-[11px] leading-relaxed text-[var(--phos-dim)]">{a.detail}</p>
            <p className="mt-3 text-xl font-extrabold text-[var(--phos)]">
              {a.metric} <span className="text-[10px] font-medium tracking-widest text-[var(--phos-faint)]">{a.metricLabel.toUpperCase()}</span>
            </p>
          </section>
        ))}
      </div>

      <section aria-label="Recent proof receipts">
        <h2 className="mb-2 flex items-center gap-2 text-xs font-bold tracking-[0.22em] text-[var(--text)]">
          <ReceiptText size={15} className="text-[var(--phos)]" aria-hidden="true" /> RECENT PROOF RECEIPTS
        </h2>
        <ReceiptsTable />
      </section>

      <p className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3 text-xs text-[var(--phos-dim)]">
        <span className="font-bold text-[var(--phos)]">CATALOG</span> — 60 entries · 40 module routes resolved · Blackboard boards + regions restored
      </p>
    </div>
  );
}

function BlackboardView() {
  return (
    <div className="space-y-4">
      <p className="text-xs leading-relaxed text-[var(--phos-dim)]">
        Shared operator board. Boards and regions are restored from persistent collections at boot — never reset by it.
      </p>
      <div className="grid gap-3 md:grid-cols-3">
        {BOARDS.map((b) => (
          <section key={b.title} className="border border-[var(--line)] bg-[var(--surface)]" aria-label={`${b.title} board`}>
            <h2 className="border-b border-[var(--line)] px-3 py-2 text-[11px] font-bold tracking-[0.25em] text-[var(--phos)]">{b.title}</h2>
            <ul className="space-y-2 p-3">
              {b.cards.map((c) => (
                <li key={c} className="border border-[var(--line)] bg-[var(--surface-2)] px-3 py-2 text-[11px] leading-relaxed text-[var(--text)] [overflow-wrap:anywhere]">{c}</li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <p className="text-xs text-[var(--phos-dim)]">
        REGIONS — <span className="text-[var(--text)]">edge-eu-west · edge-us-east · edge-ap-south · core</span>
      </p>
    </div>
  );
}

function CatalogView() {
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <div className="space-y-4">
      <p className="text-xs leading-relaxed text-[var(--phos-dim)]">
        60 catalog entries · 40 module routes. Select a module to inspect its route.
      </p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
        {MODULES.map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setSelected(m)}
            aria-pressed={selected === m}
            className={`border px-3 py-2 text-left text-xs outline-none transition-colors focus-visible:ring-2 focus-visible:ring-[var(--phos)] ${
              selected === m
                ? 'border-[var(--phos)] bg-[var(--surface-2)] text-[var(--phos)]'
                : 'border-[var(--line)] bg-[var(--surface)] text-[var(--text)] hover:border-[var(--line-bright)]'
            }`}
          >
            <span className="[overflow-wrap:anywhere]">{m}</span>
            <span className="mt-0.5 block text-[10px] text-[var(--phos-faint)]">/{m}</span>
          </button>
        ))}
      </div>
      <p className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3 text-xs text-[var(--phos-dim)]" role="status">
        {selected
          ? <>MODULE <span className="font-bold text-[var(--phos)]">{selected}</span> — route /{selected} resolved · status LOADED · receipts emitted to proof ledger</>
          : 'No module selected.'}
      </p>
    </div>
  );
}

function SimplePanel({ route }: { route: RouteId }) {
  const panel = ROUTE_PANELS[route];
  if (!panel) return null;
  return (
    <div className="space-y-4">
      <p className="max-w-2xl text-xs leading-relaxed text-[var(--phos-dim)]">{panel.blurb}</p>
      <dl className="grid gap-3 sm:grid-cols-2">
        {panel.rows.map(([k, v]) => (
          <div key={k} className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3">
            <dt className="text-[10px] tracking-[0.25em] text-[var(--phos-faint)]">{k.toUpperCase()}</dt>
            <dd className="mt-1 text-lg font-bold text-[var(--phos)] [overflow-wrap:anywhere]">{v}</dd>
          </div>
        ))}
      </dl>
      {route === 'receipts' && <ReceiptsTable />}
      {route === 'agents' && (
        <div className="grid gap-3 md:grid-cols-3">
          {AGENTS.map((a) => (
            <section key={a.name} className="border border-[var(--line)] bg-[var(--surface)] px-4 py-3" aria-label={`${a.name} agent`}>
              <h2 className="flex items-center gap-2 text-xs font-bold tracking-[0.2em] text-[var(--text)]">
                <a.icon size={15} className="text-[var(--phos)]" aria-hidden="true" /> {a.name}
              </h2>
              <p className="mt-2 text-[11px] text-[var(--phos-dim)]">{a.detail}</p>
              <p className="mt-2 text-[10px] font-bold tracking-widest text-[var(--phos)]">{a.status}</p>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}

/* ============================== app shell ============================== */

export default function App() {
  // Boot shows once on initial load (in-memory session state); route changes
  // never retrigger it, and REPLAY BOOT re-runs it on demand via a fresh key.
  const [bootKey, setBootKey] = useState(0);
  const [booting, setBooting] = useState(true);
  const [route, setRoute] = useState<RouteId>('dashboard');
  const active = ROUTES.find((r) => r.id === route) ?? ROUTES[0];

  const navButton = (r: (typeof ROUTES)[number], horizontal: boolean) => (
    <button
      key={r.id}
      type="button"
      onClick={() => setRoute(r.id)}
      aria-current={route === r.id ? 'page' : undefined}
      className={`flex shrink-0 items-center gap-2.5 px-3 py-2.5 text-left text-xs tracking-wider outline-none transition-colors focus-visible:ring-2 focus-visible:ring-[var(--phos)] ${
        horizontal ? 'border border-[var(--line)]' : 'w-full border-l-2'
      } ${
        route === r.id
          ? 'border-[var(--phos)] bg-[var(--surface-2)] font-bold text-[var(--phos)]'
          : 'border-transparent text-[var(--phos-dim)] hover:bg-[var(--surface)] hover:text-[var(--text)]'
      }`}
    >
      <r.icon size={15} aria-hidden="true" />
      {r.label}
    </button>
  );

  return (
    <div
      data-safe-area-inset-root
      className="min-h-screen overflow-x-clip bg-[var(--bg)]"
      style={{ boxSizing: 'border-box', paddingTop: 'var(--safe-area-inset-top)' }}
    >
      <div className="scanlines pointer-events-none fixed inset-0 z-40 opacity-60" aria-hidden="true" />

      <header
        data-safe-area-sticky-top
        className="sticky z-30 border-b border-[var(--line)] bg-[var(--bg)]/95"
        style={{ top: 'var(--safe-area-inset-top)' }}
      >
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
          <span className="flex items-center gap-2 text-base font-extrabold tracking-[0.14em] text-[var(--phos)] text-glow">
            <Bug size={19} aria-hidden="true" /> BUGYTHON
          </span>
          <span className="hidden text-[10px] tracking-[0.25em] text-[var(--phos-faint)] md:inline">
            PROOF OVER PROMISES
          </span>
          <span className="ml-auto flex items-center gap-2 text-[11px] text-[var(--phos-dim)]">
            <Activity size={14} className="text-[var(--phos)]" aria-hidden="true" />
            OPERATOR <span className="font-bold text-[var(--phos)]">ONLINE</span>
          </span>
          <button
            type="button"
            onClick={() => { setBootKey((k) => k + 1); setBooting(true); }}
            className="flex items-center gap-1.5 border border-[var(--line-bright)] bg-[var(--surface-2)] px-3 py-1.5 text-[11px] font-bold tracking-[0.18em] text-[var(--phos)] outline-none transition-colors hover:bg-[var(--phos)] hover:text-black focus-visible:ring-2 focus-visible:ring-[var(--phos)]"
          >
            <RotateCcw size={13} aria-hidden="true" /> REPLAY BOOT
          </button>
        </div>
        <nav aria-label="Routes" className="thin-scroll flex gap-2 overflow-x-auto px-4 pb-3 md:hidden">
          {ROUTES.map((r) => navButton(r, true))}
        </nav>
      </header>

      <div className="mx-auto flex w-full max-w-[1440px] items-stretch">
        <aside className="sticky hidden w-52 shrink-0 self-start border-r border-[var(--line)] px-2 py-4 md:block" style={{ top: 'calc(var(--safe-area-inset-top) + 57px)' }}>
          <nav aria-label="Routes" className="space-y-0.5">
            {ROUTES.map((r) => navButton(r, false))}
          </nav>
          <p className="mt-6 px-3 text-[10px] leading-relaxed tracking-widest text-[var(--phos-faint)]">
            RECEIPT CHAIN<br />
            <span className="text-[var(--phos-dim)]">1,248 SEALS · VERIFIED</span>
          </p>
        </aside>

        <main className="min-w-0 flex-1 px-4 py-5 sm:px-6">
          <h1 className="mb-4 flex items-center gap-2.5 text-xl font-extrabold tracking-[0.14em] text-[var(--text)] sm:text-2xl">
            <active.icon size={22} className="text-[var(--phos)]" aria-hidden="true" />
            {active.label.toUpperCase()}
            <span className="blink inline-block h-[0.85em] w-[0.5em] bg-[var(--phos)]" aria-hidden="true" />
          </h1>
          {route === 'dashboard' && <DashboardHome />}
          {route === 'blackboard' && <BlackboardView />}
          {route === 'catalog' && <CatalogView />}
          {route !== 'dashboard' && route !== 'blackboard' && route !== 'catalog' && <SimplePanel route={route} />}
        </main>
      </div>

      {booting && <BootOverlay key={bootKey} onDone={() => setBooting(false)} />}
    </div>
  );
}
