import { useEffect, useMemo, useRef, useState } from "react";
import heroUrl from "container:///mnt/data/src/assets/4522cee79b0e20ef-image_949bb35688ea.webp";
import hackbotUrl from "container:///mnt/data/src/assets/357d5425a26f29ad-image_15568719ca94.webp";
import {
  Bug, Trophy, Terminal, ShieldCheck, Zap, Users, Clock, Search, Crosshair,
  Flame, IndianRupee, ChevronRight, Check, X, Bot, Lock, FileCheck2, Swords,
  Timer, Target, Sparkles, AlertTriangle, Send, Play, Copy,
  Building2, Download, Landmark, Pause, Wallet, Monitor, Laptop, Receipt,
  Fingerprint, Calculator, BookOpen, Award, Wrench, ScrollText, RefreshCw, Eye,
  Scale, FlaskConical, Network, Repeat, FileJson, KeyRound, Link2, Gavel, GitBranch, Layers, Globe
} from "lucide-react";

/* ---------- records API ---------- */
async function api(action: string, args: any) {
  const r = await fetch("actions", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action, args }) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) throw new Error(j.error || `Request failed (${r.status})`);
  return j.data;
}
function randomCode(len = 5) {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const buf = new Uint32Array(len);
  crypto.getRandomValues(buf); // A16: cryptographically secure, never Math.random
  return [...buf].map(n => chars[n % chars.length]).join("");
}
async function sha256(text: string) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
const GENESIS_HASH = "0".repeat(64);
function canonical(v: any): string {
  if (v === null || typeof v !== "object") return JSON.stringify(v);
  if (Array.isArray(v)) return "[" + v.map(canonical).join(",") + "]";
  return "{" + Object.keys(v).sort().map(k => JSON.stringify(k) + ":" + canonical(v[k])).join(",") + "}";
}

/* ---------- official CVSS 3.1 base score (A11) ---------- */
type CvssMetrics = { AV: string; AC: string; PR: string; UI: string; S: string; C: string; I: string; A: string };
const CVSS_DEFAULT: CvssMetrics = { AV: "N", AC: "L", PR: "N", UI: "N", S: "U", C: "H", I: "H", A: "H" };
const CVSS_OPTS: [keyof CvssMetrics, string, [string, string][]][] = [
  ["AV", "Attack Vector", [["N", "Network"], ["A", "Adjacent"], ["L", "Local"], ["P", "Physical"]]],
  ["AC", "Attack Complexity", [["L", "Low"], ["H", "High"]]],
  ["PR", "Privileges Required", [["N", "None"], ["L", "Low"], ["H", "High"]]],
  ["UI", "User Interaction", [["N", "None"], ["R", "Required"]]],
  ["S", "Scope", [["U", "Unchanged"], ["C", "Changed"]]],
  ["C", "Confidentiality", [["N", "None"], ["L", "Low"], ["H", "High"]]],
  ["I", "Integrity", [["N", "None"], ["L", "Low"], ["H", "High"]]],
  ["A", "Availability", [["N", "None"], ["L", "Low"], ["H", "High"]]],
];
function cvssRoundUp(input: number) {
  const intInput = Math.round(input * 100000);
  if (intInput % 10000 === 0) return intInput / 100000;
  return (Math.floor(intInput / 10000) + 1) / 10;
}
function cvss31(m: CvssMetrics) {
  const AV: any = { N: 0.85, A: 0.62, L: 0.55, P: 0.2 };
  const AC: any = { L: 0.77, H: 0.44 };
  const PR_U: any = { N: 0.85, L: 0.62, H: 0.27 };
  const PR_C: any = { N: 0.85, L: 0.68, H: 0.5 };
  const UI: any = { N: 0.85, R: 0.62 };
  const CIA: any = { N: 0, L: 0.22, H: 0.56 };
  const iss = 1 - (1 - CIA[m.C]) * (1 - CIA[m.I]) * (1 - CIA[m.A]);
  const impact = m.S === "U" ? 6.42 * iss : 7.52 * (iss - 0.029) - 3.25 * Math.pow(iss - 0.02, 15);
  const exploit = 8.22 * AV[m.AV] * AC[m.AC] * (m.S === "U" ? PR_U[m.PR] : PR_C[m.PR]) * UI[m.UI];
  let score = 0;
  if (impact > 0) score = m.S === "U" ? cvssRoundUp(Math.min(impact + exploit, 10)) : cvssRoundUp(Math.min(1.08 * (impact + exploit), 10));
  const vector = `CVSS:3.1/AV:${m.AV}/AC:${m.AC}/PR:${m.PR}/UI:${m.UI}/S:${m.S}/C:${m.C}/I:${m.I}/A:${m.A}`;
  const severity = score === 0 ? "None" : score < 4 ? "Low" : score < 7 ? "Medium" : score < 9 ? "High" : "Critical";
  return { score, vector, severity };
}
function CvssPicker({ metrics, setMetrics }: { metrics: CvssMetrics; setMetrics: (m: CvssMetrics) => void }) {
  const { score, vector, severity } = cvss31(metrics);
  return (
    <div>
      <div className="flex flex-wrap items-end gap-3">
        <span className="mono text-6xl font-extrabold leading-none tabular-nums">{score.toFixed(1)}</span>
        <span className={`mono mb-1 rounded-full border px-2.5 py-1 text-xs font-bold ${sevColor(severity)}`}>{severity.toUpperCase()}</span>
        <span className="mono mb-1 text-[11px] text-[var(--muted)]">official CVSS 3.1 base score</span>
      </div>
      <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-white/10">
        <div className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-amber-400 to-rose-500 transition-all" style={{ width: score * 10 + "%" }} />
      </div>
      <p className="mono mt-3 break-all rounded-lg bg-black/50 px-3 py-2 text-xs text-emerald-200">{vector} = {score.toFixed(1)}</p>
      <div className="mt-4 space-y-3.5">
        {CVSS_OPTS.map(([key, label, opts]) => (
          <div key={key}>
            <p className="text-sm font-semibold">{label} <span className="mono text-xs text-[var(--muted)]">{key}</span></p>
            <div className="mt-1.5 flex flex-wrap gap-1.5" role="group" aria-label={label}>
              {opts.map(([val, name]) => (
                <button type="button" key={val} aria-pressed={metrics[key] === val}
                  onClick={() => setMetrics({ ...metrics, [key]: val })}
                  className={`rounded-lg px-3 py-1.5 text-[13px] font-semibold transition ${metrics[key] === val ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
                  {name} <span className="mono text-[11px] opacity-70">{val}</span>
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- data ---------- */
type Track = "Web" | "API" | "Mobile" | "Cloud" | "AI/LLM" | "Smart Contract";
type Challenge = { id: string; name: string; org: string; track: Track; scope: string; bountyInr: [number, number]; bountyUsd: [number, number]; difficulty: string; endsHrs: number; hunters: number; bugs: number; cap: number; mult: string; sprint: string; maxHunters?: number; sponsor?: string };
const CHALLENGES: Challenge[] = [
  { id: "paynest", name: "PayNest Checkout API", org: "PayNest (sandbox)", track: "API", scope: "*.sandbox.paynest.test · /v2/checkout, /v2/refunds", bountyInr: [8000, 400000], bountyUsd: [100, 4800], difficulty: "Hard", endsHrs: 37, hunters: 412, bugs: 31, cap: 60, mult: "2× Critical", sprint: "48h Bugython" },
  { id: "mediloop", name: "MediLoop Patient Portal", org: "MediLoop Health (simulated)", track: "Web", scope: "portal.sandbox.mediloop.test · auth + records UI", bountyInr: [5000, 250000], bountyUsd: [60, 3000], difficulty: "Medium", endsHrs: 37, hunters: 388, bugs: 44, cap: 70, mult: "1.5× IDOR", sprint: "48h Bugython" },
  { id: "chatforge", name: "ChatForge LLM Copilot", org: "ChatForge AI (sandbox)", track: "AI/LLM", scope: "copilot.sandbox.chatforge.test · chat + tool calls", bountyInr: [10000, 500000], bountyUsd: [120, 6000], difficulty: "Hard", endsHrs: 19, hunters: 529, bugs: 27, cap: 50, mult: "3× Prompt Injection", sprint: "Flash 4h" },
  { id: "vaultx", name: "VaultX Staking Contracts", org: "VaultX Protocol (testnet)", track: "Smart Contract", scope: "VaultX testnet contracts · staking + rewards", bountyInr: [25000, 1200000], bountyUsd: [300, 14500], difficulty: "Expert", endsHrs: 142, hunters: 196, bugs: 9, cap: 25, mult: "2× Reentrancy", sprint: "7-day Hunt" },
  { id: "ridekart", name: "RideKart Driver App", org: "RideKart (sandbox build)", track: "Mobile", scope: "Android sandbox build 4.2 · deep links + storage", bountyInr: [4000, 180000], bountyUsd: [50, 2200], difficulty: "Medium", endsHrs: 91, hunters: 264, bugs: 38, cap: 65, mult: "1.5× Auth Bypass", sprint: "7-day Hunt" },
  { id: "cloudnest", name: "CloudNest Storage Buckets", org: "CloudNest (simulated tenant)", track: "Cloud", scope: "tenant-07.sandbox.cloudnest.test · IAM + storage", bountyInr: [12000, 600000], bountyUsd: [150, 7200], difficulty: "Hard", endsHrs: 37, hunters: 301, bugs: 18, cap: 40, mult: "2× Priv-Esc", sprint: "48h Bugython" },
  { id: "shopstack", name: "ShopStack Storefront", org: "ShopStack (sandbox)", track: "Web", scope: "shop.sandbox.shopstack.test · cart, coupons, search", bountyInr: [3000, 150000], bountyUsd: [40, 1800], difficulty: "Easy", endsHrs: 37, hunters: 617, bugs: 72, cap: 90, mult: "1.5× XSS", sprint: "48h Bugython" },
  { id: "finapi", name: "FinBridge Open Banking", org: "FinBridge (simulated)", track: "API", scope: "api.sandbox.finbridge.test · OAuth + account APIs", bountyInr: [15000, 750000], bountyUsd: [180, 9000], difficulty: "Expert", endsHrs: 142, hunters: 233, bugs: 14, cap: 35, mult: "2.5× Auth Bypass", sprint: "7-day Hunt" },
  { id: "agentdesk", name: "AgentDesk RAG Support", org: "AgentDesk (sandbox)", track: "AI/LLM", scope: "support.sandbox.agentdesk.test · RAG + file ingest", bountyInr: [6000, 300000], bountyUsd: [75, 3600], difficulty: "Medium", endsHrs: 19, hunters: 341, bugs: 29, cap: 55, mult: "2× Data Leak", sprint: "Flash 4h" },
  { id: "iotgrid", name: "GridSense Cloud Console", org: "GridSense (simulated)", track: "Cloud", scope: "console.sandbox.gridsense.test · device fleet API", bountyInr: [8000, 350000], bountyUsd: [100, 4200], difficulty: "Hard", endsHrs: 91, hunters: 178, bugs: 16, cap: 40, mult: "1.5× SSRF", sprint: "7-day Hunt" },
];
const TRACKS = ["All", "Web", "API", "Mobile", "Cloud", "AI/LLM", "Smart Contract"] as const;
const VULN_TYPES = ["IDOR", "XSS", "SSRF", "RCE", "Auth Bypass", "Prompt Injection", "SQL Injection", "Privilege Escalation", "Information Disclosure", "Reentrancy", "CSRF", "Race Condition"];
const FEED_POOL = [
  ["@nullbyte_nila", "IDOR on MediLoop records", "High", "₹85,000"],
  ["Team KernelPanic", "SSRF in CloudNest metadata path", "Critical", "₹4,20,000"],
  ["@arjunsec", "Stored XSS in ShopStack reviews", "Medium", "₹22,500"],
  ["@priya_hunts", "Prompt injection → tool misuse in ChatForge", "Critical", "₹5,00,000"],
  ["Team 0xKochi", "Coupon race condition in ShopStack", "High", "₹67,500"],
  ["@dmitri.v", "OAuth scope escalation in FinBridge", "High", "₹1,90,000"],
  ["@sana0day", "Broken access control in RideKart trips", "Medium", "₹31,000"],
  ["Team ByteBandits", "RAG data leak in AgentDesk", "High", "₹1,45,000"],
  ["@kenji_hax", "Reentrancy guard bypass on VaultX testnet", "Critical", "₹9,80,000"],
  ["@meera.codes", "JWT alg confusion in PayNest sandbox", "Critical", "₹3,60,000"],
];
const TEAMS = [
  { name: "KernelPanic", place: "Bengaluru · IN", points: 18420, bugs: 96, crits: 14, earnings: 2840000, streak: 12 },
  { name: "0xKochi", place: "Kochi · IN", points: 16905, bugs: 88, crits: 11, earnings: 2415000, streak: 9 },
  { name: "ByteBandits", place: "Remote · Global", points: 15230, bugs: 81, crits: 10, earnings: 2108000, streak: 7 },
  { name: "NullPointerClub", place: "Berlin · DE", points: 13840, bugs: 74, crits: 8, earnings: 1760000, streak: 6 },
  { name: "SegFault Society", place: "Hyderabad · IN", points: 12115, bugs: 69, crits: 7, earnings: 1495000, streak: 5 },
  { name: "PromptPirates", place: "Singapore · SG", points: 10980, bugs: 61, crits: 9, earnings: 1382000, streak: 8 },
];
const SOLO = [
  { name: "@nullbyte_nila", place: "Chennai · IN", points: 9240, bugs: 47, crits: 8, earnings: 1320000, streak: 14 },
  { name: "@priya_hunts", place: "Pune · IN", points: 8875, bugs: 44, crits: 7, earnings: 1215000, streak: 11 },
  { name: "@kenji_hax", place: "Osaka · JP", points: 8410, bugs: 39, crits: 9, earnings: 1188000, streak: 6 },
  { name: "@arjunsec", place: "Kochi · IN", points: 7620, bugs: 42, crits: 5, earnings: 940000, streak: 9 },
  { name: "@dmitri.v", place: "Warsaw · PL", points: 7185, bugs: 36, crits: 6, earnings: 905000, streak: 4 },
  { name: "@sana0day", place: "Dubai · AE", points: 6930, bugs: 38, crits: 4, earnings: 812000, streak: 7 },
];
type Submission = { id?: string; challengeId: string; challengeName: string; title: string; vuln: string; endpoint: string; steps: string; poc: string; impact: string; score: number; severity: string; vector?: string; estBounty: number; hash: string; payload?: string; ts: string; status: string; hunter: string; pendingSave?: boolean };
type TriageItem = { id: string; title: string; hunter: string; challenge: string; severity: string; score: number; status: string; bounty: number; note: string; mine?: boolean; receiptHash?: string };
const SEED_TRIAGE: TriageItem[] = [
  { id: "t1", title: "IDOR: any patient record via sequential ID", hunter: "@nullbyte_nila", challenge: "MediLoop Patient Portal", severity: "High", score: 8.1, status: "Validated", bounty: 85000, note: "Clean PoC, sealed first. Full multiplier applied." },
  { id: "t2", title: "SSRF to cloud metadata via image import", hunter: "Team KernelPanic", challenge: "CloudNest Storage Buckets", severity: "Critical", score: 9.4, status: "Critical", bounty: 420000, note: "Escalated to sponsor. Payout queued at freeze." },
  { id: "t3", title: "Reflected XSS in search (self-XSS only)", hunter: "@rohit_rce", challenge: "ShopStack Storefront", severity: "Low", score: 3.2, status: "Informative", bounty: 0, note: "No victim interaction path. Good write-up, no bounty." },
  { id: "t4", title: "Coupon double-spend race condition", hunter: "Team 0xKochi", challenge: "ShopStack Storefront", severity: "High", score: 7.5, status: "Pending", bounty: 0, note: "Awaiting judge replay in sandbox." },
  { id: "t5", title: "Prompt injection exfiltrates system prompt", hunter: "@priya_hunts", challenge: "ChatForge LLM Copilot", severity: "Critical", score: 9.1, status: "Validated", bounty: 500000, note: "Tool-call chain reproduced twice. 3× multiplier." },
  { id: "t6", title: "Stored XSS in review titles", hunter: "@arjunsec", challenge: "ShopStack Storefront", severity: "Medium", score: 6.1, status: "Duplicate", bounty: 0, note: "Sealed 41 min after first valid receipt." },
  { id: "t7", title: "Broken trip access control in driver app", hunter: "@sana0day", challenge: "RideKart Driver App", severity: "Medium", score: 6.5, status: "Pending", bounty: 0, note: "Needs second judge for mobile scope call." },
];
type SponsorSprint = { sid: string; _rid?: string; sponsor: string; title: string; target: string; track: Track; duration: string; pool: number; fee: number; totalLock: number; maxHunters: number; visibility: string; allocation: Record<string, number>; status: string; submissions: number; validated: number; criticals: number; escrowLocked: number; paidOut: number; escrowRemaining: number; releasable: number; escrowId: string; hash: string; ts: string; launched?: boolean; avgFirstCriticalHrs?: number };
type PayoutItem = { pid: string; sid: string; sprintTitle: string; hunter: string; title: string; severity: string; amount: number };
const SEED_SPONSORS: SponsorSprint[] = [
  { sid: "seed-paynest", sponsor: "PayNest", title: "Checkout API — Season 2", target: "*.sandbox.paynest.test · /v2/checkout, /v2/refunds", track: "API", duration: "48h Sprint", pool: 1800000, fee: 144000, totalLock: 1944000, maxHunters: 500, visibility: "Public", allocation: { Critical: 50, High: 30, Medium: 15, Low: 5 }, status: "Live", submissions: 64, validated: 31, criticals: 4, escrowLocked: 1944000, paidOut: 620000, escrowRemaining: 1180000, releasable: 185000, escrowId: "ESC-PN-7K2QX", hash: "9f2ac41bd807e6a15c3f90d24b78e1a6c05d3f7291b84e60a2c5d917f3e8b40a1", ts: "2026-01-12T09:00:00.000Z", avgFirstCriticalHrs: 6.5 },
  { sid: "seed-mediloop", sponsor: "MediLoop Health", title: "Patient Portal Hardening", target: "portal.sandbox.mediloop.test · auth + records UI", track: "Web", duration: "7-Day Hunt", pool: 950000, fee: 76000, totalLock: 1026000, maxHunters: 350, visibility: "Invite-only", allocation: { Critical: 45, High: 30, Medium: 18, Low: 7 }, status: "Triage", submissions: 88, validated: 44, criticals: 2, escrowLocked: 1026000, paidOut: 410000, escrowRemaining: 540000, releasable: 120000, escrowId: "ESC-ML-3D8RT", hash: "41bd807e6a15c3f90d24b78e1a6c05d3f7291b84e60a2c5d917f3e8b40a19f2a", ts: "2026-01-05T09:00:00.000Z", avgFirstCriticalHrs: 11 },
  { sid: "seed-chatforge", sponsor: "ChatForge AI", title: "LLM Red-Team Flash", target: "copilot.sandbox.chatforge.test · chat + tool calls", track: "AI/LLM", duration: "Flash 4h", pool: 1200000, fee: 96000, totalLock: 1296000, maxHunters: 600, visibility: "Public", allocation: { Critical: 55, High: 28, Medium: 12, Low: 5 }, status: "Live", submissions: 37, validated: 19, criticals: 5, escrowLocked: 1296000, paidOut: 385000, escrowRemaining: 815000, releasable: 240000, escrowId: "ESC-CF-9M4ZP", hash: "c3f90d24b78e1a6c05d3f7291b84e60a2c5d917f3e8b40a19f2ac41bd807e6a", ts: "2026-01-14T09:00:00.000Z", avgFirstCriticalHrs: 3.2 },
];
const SEED_PAYOUTS: PayoutItem[] = [
  { pid: "pay-1", sid: "seed-paynest", sprintTitle: "Checkout API — Season 2", hunter: "@meera.codes", title: "JWT alg confusion in PayNest sandbox", severity: "Critical", amount: 125000 },
  { pid: "pay-2", sid: "seed-chatforge", sprintTitle: "LLM Red-Team Flash", hunter: "@priya_hunts", title: "Prompt injection → tool misuse in ChatForge", severity: "Critical", amount: 180000 },
  { pid: "pay-3", sid: "seed-mediloop", sprintTitle: "Patient Portal Hardening", hunter: "@nullbyte_nila", title: "IDOR on MediLoop patient records", severity: "High", amount: 85000 },
  { pid: "pay-4", sid: "seed-paynest", sprintTitle: "Checkout API — Season 2", hunter: "Team 0xKochi", title: "Refund amount tampering via negative quantity", severity: "High", amount: 60000 },
];
function sprintToChallenge(s: SponsorSprint): Challenge {
  const low = Math.max(3000, Math.round((s.pool * 0.005) / 500) * 500);
  const high = Math.max(low * 2, Math.round(s.pool * ((s.allocation?.Critical || 40) / 100)));
  const endsHrs = s.duration === "Flash 4h" ? 4 : s.duration === "7-Day Hunt" ? 168 : 48;
  return { id: s.sid, name: s.title, org: `${s.sponsor} (sponsor · ${s.visibility.toLowerCase()})`, track: s.track, scope: s.target,
    bountyInr: [low, high], bountyUsd: [Math.round(low / 83), Math.round(high / 83)],
    difficulty: s.pool >= 2500000 ? "Expert" : s.pool >= 1000000 ? "Hard" : "Medium", endsHrs,
    hunters: 0, bugs: s.validated, cap: Math.max(10, Math.round(s.pool / 50000)), mult: "Escrow-backed", sprint: s.duration,
    maxHunters: s.maxHunters, sponsor: s.sponsor };
}
const inr = (n: number) => "₹" + n.toLocaleString("en-IN");
const sevColor = (s: string) => s === "Critical" ? "text-rose-300 border-rose-400/50 bg-rose-500/10" : s === "High" ? "text-orange-300 border-orange-400/50 bg-orange-500/10" : s === "Medium" ? "text-amber-300 border-amber-400/50 bg-amber-500/10" : "text-emerald-300 border-emerald-400/40 bg-emerald-500/10";
const statusColor = (s: string) => s === "Validated" || s === "Closed" ? "bg-emerald-500/15 text-emerald-300 border-emerald-400/40" : s === "Critical" ? "bg-rose-500/15 text-rose-300 border-rose-400/40" : s === "Pending" || s === "Pending Triage" || s === "Pending Save" || s === "Retest" ? "bg-amber-500/15 text-amber-300 border-amber-400/40" : s === "Duplicate" || s === "Fix Submitted" ? "bg-violet-500/15 text-violet-300 border-violet-400/40" : "bg-white/5 text-[var(--muted)] border-white/15";
const DemoBadge = ({ children = "Demo · seeded data" }: any) => (
  <span className="mono rounded-full border border-amber-400/50 bg-amber-500/10 px-2.5 py-1 text-[11px] font-bold text-amber-300">{children}</span>
);

/* ScopeGuard (A08): endpoint must stay inside the authorized sandbox scope */
function scopeCheck(c: Challenge, endpoint: string): { ok: boolean; msg: string } {
  const ep = endpoint.trim();
  if (!ep) return { ok: false, msg: "Enter the affected endpoint inside the authorized scope above." };
  const low = ep.toLowerCase();
  if (/\b(prod|production)\b/.test(low)) return { ok: false, msg: "Out of scope: production targets are never authorized. Use the sandbox scope only." };
  const host = c.scope.split(" ")[0].replace("*.", "").toLowerCase();
  const hostLike = low.match(/(?:https?:\/\/)?([a-z0-9-]+\.[a-z0-9-]+(?:\.[a-z0-9-]+)+)/);
  if (hostLike) {
    const h = hostLike[1];
    if (h === host || h.endsWith("." + host) || host.endsWith(h)) return { ok: true, msg: `In scope: ${h} matches the authorized sandbox scope.` };
    return { ok: false, msg: `Out of scope: “${h}” is not the authorized target (${c.scope}). ScopeGuard blocks this submission.` };
  }
  if (/(^|\s)\/[a-z0-9]/i.test(ep) || ep.startsWith("/")) return { ok: true, msg: "In scope: relative sandbox path on the authorized target." };
  return { ok: false, msg: `Cannot verify scope. Give a path like /api/v2/… or the sandbox host (${host}).` };
}
/* DuplicateIQ (A12): similarity vs persisted submissions */
function similarity(a: string, b: string) {
  const tok = (s: string) => new Set(s.toLowerCase().replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter(w => w.length > 2));
  const A = tok(a), B = tok(b);
  if (!A.size || !B.size) return 0;
  const inter = [...A].filter(w => B.has(w)).length;
  return inter / new Set([...A, ...B]).size;
}
/* Evidence Quality Gate (G03/G04): evidence-first submission scoring */
function evidenceGate(form: any, scopeOk: boolean, vector: string) {
  const steps = String(form.steps || "").split(/\n|;/).map((s: string) => s.trim()).filter((s: string) => s.length > 3);
  const items: [string, boolean][] = [
    ["Clear title (12+ characters)", String(form.title || "").trim().length >= 12],
    ["In-scope target (ScopeGuard)", !!scopeOk && !!String(form.endpoint || "").trim()],
    ["At least 2 reproduction steps", steps.length >= 2],
    ["Expected behaviour stated", String(form.expected || "").trim().length >= 8],
    ["Actual behaviour stated", String(form.actual || "").trim().length >= 8],
    ["Evidence SHA-256 hash", /^[0-9a-f]{64}$/i.test(String(form.evidenceHash || "").trim())],
    ["Environment stated", String(form.environment || "").trim().length >= 4],
    ["Impact stated", String(form.impact || "").trim().length >= 12],
    ["CVSS 3.1 vector", /^CVSS:3\.1\//.test(vector || "")],
    ["Human verified (not AI-only)", !!form.humanVerified],
  ];
  const passed = items.filter(([, ok]) => ok).length;
  const score = Math.round((passed / items.length) * 100);
  const missing = items.filter(([, ok]) => !ok).map(([label]) => label);
  const hasEvidenceHash = items[5][1];
  return { items, score, missing, hasEvidenceHash, pass: score >= 80 && hasEvidenceHash && !!form.humanVerified };
}
function duplicateCandidates(form: any, submissions: Submission[]) {
  if (form.title.trim().length < 6) return [];
  return submissions.map(s => {
    let pct = similarity(form.title + " " + form.endpoint, s.title + " " + s.endpoint) * 100;
    if (s.vuln === form.vuln) pct += 10;
    if (s.challengeId === form.challengeId) pct += 10;
    return { s, pct: Math.min(99, Math.round(pct)) };
  }).filter(x => x.pct >= 30).sort((a, b) => b.pct - a.pct).slice(0, 4);
}

function useCountdown(deadline: number) {
  const [left, setLeft] = useState(deadline - Date.now());
  useEffect(() => {
    setLeft(Math.max(0, deadline - Date.now()));
    const t = setInterval(() => setLeft(Math.max(0, deadline - Date.now())), 1000);
    return () => clearInterval(t);
  }, [deadline]);
  const s = Math.floor(left / 1000);
  return { h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60), sec: s % 60 };
}

type TabId = "arena" | "challenges" | "submit" | "hackbot" | "leaderboard" | "triage" | "sponsor" | "client" | "verify" | "cvss" | "ledger" | "remediation" | "academy" | "audit" | "osrp" | "scopeguard" | "dispute" | "replay" | "market" | "blueprint";
type Role = "Hunter" | "Judge" | "Sponsor";

export default function App() {
  const [tab, setTab] = useState<TabId>("arena");
  const [role, setRole] = useState<Role>("Hunter");
  const [deadline, setDeadline] = useState(() => Date.now() + (37 * 3600 + 14 * 60 + 9) * 1000);
  const cd = useCountdown(deadline);
  const [feed, setFeed] = useState(FEED_POOL.slice(0, 5).map((f, i) => ({ f, key: i, mins: [2, 6, 11, 18, 24][i] })));
  const feedIdx = useRef(5);
  useEffect(() => {
    const t = setInterval(() => {
      setFeed(prev => [{ f: FEED_POOL[feedIdx.current % FEED_POOL.length], key: Date.now(), mins: 0 }, ...prev].slice(0, 6));
      feedIdx.current++;
    }, 4500);
    return () => clearInterval(t);
  }, []);

  const [joined, setJoined] = useState<Record<string, boolean>>({});
  const [joinBonus, setJoinBonus] = useState<Record<string, number>>({});
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [team, setTeam] = useState<{ name: string; code: string } | null>(null);
  const [teamName, setTeamName] = useState("");
  const [notice, setNotice] = useState("");
  const [sprints, setSprints] = useState<SponsorSprint[]>(SEED_SPONSORS);
  const [payoutQueue, setPayoutQueue] = useState<PayoutItem[]>(SEED_PAYOUTS);
  const [decisions, setDecisions] = useState<Record<string, any>>({});
  const [ledger, setLedger] = useState<any[]>([]);
  const [remediation, setRemediation] = useState<Record<string, { status: string; _rid?: string }>>({});
  const [academy, setAcademy] = useState<Record<string, { done: boolean; _rid?: string }>>({});
  const [policies, setPolicies] = useState<any[]>([]);
  const [disputes, setDisputes] = useState<any[]>([]);
  const [remReceipts, setRemReceipts] = useState<any[]>([]);
  const [replayPkgs, setReplayPkgs] = useState<any[]>([]);
  const [aiDecisions, setAiDecisions] = useState<any[]>([]);
  const allChallenges = useMemo<Challenge[]>(() => [...sprints.filter(s => s.launched).map(sprintToChallenge), ...CHALLENGES], [sprints]);
  const bonusPoints = ledger.reduce((a, e) => a + (e.points || 0), 0);

  useEffect(() => {
    (async () => {
      try {
        const [j, s, t, sp, pq, td, lg, rm, ac, dl, pol, dis, rr, rp, aid] = await Promise.all([
          api("records.list", { collection: "joins" }),
          api("records.list", { collection: "submissions" }),
          api("records.list", { collection: "teams" }),
          api("records.list", { collection: "sponsor_sprints" }),
          api("records.list", { collection: "payout_queue" }),
          api("records.list", { collection: "triage_decisions" }),
          api("records.list", { collection: "reward_ledger" }),
          api("records.list", { collection: "remediation" }),
          api("records.list", { collection: "academy_progress" }),
          api("records.list", { collection: "sprint_deadline" }),
          api("records.list", { collection: "scope_policies" }),
          api("records.list", { collection: "disputes" }),
          api("records.list", { collection: "remediation_receipts" }),
          api("records.list", { collection: "replay_packages" }),
          api("records.list", { collection: "ai_decisions" }),
        ]);
        const merged: SponsorSprint[] = [...SEED_SPONSORS];
        (sp.records || []).forEach((r: any) => {
          if (!r.value?.sid) return;
          const rec = { ...r.value, _rid: r.id };
          const i = merged.findIndex(x => x.sid === rec.sid);
          if (i >= 0) merged[i] = rec; else merged.unshift(rec);
        });
        setSprints(merged);
        const released = new Set((pq.records || []).filter((r: any) => r.value?.released).map((r: any) => r.value.payoutId));
        setPayoutQueue(SEED_PAYOUTS.filter(p => !released.has(p.pid)));
        const jm: Record<string, boolean> = {}; const jb: Record<string, number> = {};
        (j.records || []).forEach((r: any) => { if (r.value?.challengeId) { jm[r.value.challengeId] = true; jb[r.value.challengeId] = (jb[r.value.challengeId] || 0) + 1; } });
        setJoined(jm); setJoinBonus(jb);
        setSubmissions((s.records || []).map((r: any) => ({ ...r.value, id: r.id })).reverse());
        const last = (t.records || []).slice(-1)[0];
        if (last?.value?.name) setTeam(last.value);
        const dm: Record<string, any> = {};
        (td.records || []).forEach((r: any) => { if (r.value?.itemId) dm[r.value.itemId] = r.value; });
        setDecisions(dm);
        setLedger((lg.records || []).map((r: any) => ({ ...r.value, _rid: r.id })).reverse());
        const rmm: Record<string, any> = {};
        (rm.records || []).forEach((r: any) => { if (r.value?.itemId) rmm[r.value.itemId] = { status: r.value.status, _rid: r.id }; });
        setRemediation(rmm);
        const acm: Record<string, any> = {};
        (ac.records || []).forEach((r: any) => { if (r.value?.lessonId) acm[r.value.lessonId] = { done: !!r.value.done, _rid: r.id }; });
        setAcademy(acm);
        setPolicies((pol.records || []).map((r: any) => ({ ...r.value, _rid: r.id })).reverse());
        setDisputes((dis.records || []).map((r: any) => ({ ...r.value, _rid: r.id })));
        setRemReceipts((rr.records || []).map((r: any) => ({ ...r.value, _rid: r.id })).reverse());
        setReplayPkgs((rp.records || []).map((r: any) => ({ ...r.value, _rid: r.id })).reverse());
        setAiDecisions((aid.records || []).map((r: any) => ({ ...r.value, _rid: r.id })).reverse());
        /* A15: persisted sprint deadline — set once, survives reload */
        const saved = (dl.records || []).find((r: any) => r.value?.deadline);
        if (saved) setDeadline(saved.value.deadline);
        else {
          const d = Date.now() + (37 * 3600 + 14 * 60) * 1000;
          setDeadline(d);
          try { await api("records.create", { collection: "sprint_deadline", value: { deadline: d, sprint: "Kochi Night Hunt #07" } }); } catch { /* session */ }
        }
      } catch { /* preview without backend: stay usable in-session */ }
    })();
  }, []);

  async function joinChallenge(c: Challenge) {
    if (joined[c.id]) return;
    setJoined(p => ({ ...p, [c.id]: true }));
    setJoinBonus(p => ({ ...p, [c.id]: (p[c.id] || 0) + 1 }));
    setNotice(`You're in — ${c.name} is now in your authorized scope. Hackbot and submissions are unlocked for this target.`);
    try { await api("records.create", { collection: "joins", value: { challengeId: c.id, challengeName: c.name, ts: new Date().toISOString() } }); }
    catch { setNotice(`Joined ${c.name} for this session. Saving is unavailable in preview, so it may not persist yet.`); }
  }
  async function createTeam() {
    const name = teamName.trim(); if (!name) return;
    const code = "BBT-" + randomCode(6);
    const t = { name, code };
    setTeam(t); setTeamName("");
    setNotice(`Team "${name}" created. Invite code ${code} (crypto-generated) — share it with your squad.`);
    try { await api("records.create", { collection: "teams", value: t }); } catch { /* session only */ }
  }

  /* ---------- RewardLedger (A14): idempotent per source ---------- */
  async function addLedger(entry: any) {
    if (ledger.some(e => e.sourceId === entry.sourceId)) return false;
    const full = { ...entry, ts: new Date().toISOString() };
    setLedger(p => [full, ...p]);
    try {
      const rec = await api("records.create", { collection: "reward_ledger", value: full });
      setLedger(p => p.map(e => e.sourceId === full.sourceId ? { ...e, _rid: rec.id } : e));
    } catch { /* shown as session entry; notice set by caller */ }
    return true;
  }
  /* ---------- Triage decision (A13/A04): persisted, cannot re-decide ---------- */
  async function decideTriage(item: TriageItem, ok: boolean) {
    if (decisions[item.id] || item.status !== "Pending") return;
    const decision = ok
      ? { itemId: item.id, status: item.severity === "Critical" ? "Critical" : "Validated", bounty: Math.round(15000 * item.score), note: "Validated by judge replay in sandbox. RewardLedger entry created; bounty queued for payout at freeze.", hunter: item.hunter, title: item.title, severity: item.severity, score: item.score, challenge: item.challenge, ts: new Date().toISOString() }
      : { itemId: item.id, status: "Informative", bounty: 0, note: "Closed as informative — no exploitable impact confirmed in replay.", hunter: item.hunter, title: item.title, severity: item.severity, score: item.score, challenge: item.challenge, ts: new Date().toISOString() };
    setDecisions(p => ({ ...p, [item.id]: decision }));
    let saved = true;
    try { await api("records.create", { collection: "triage_decisions", value: decision }); } catch { saved = false; }
    if (ok) await addLedger({ sourceId: "triage-" + item.id, kind: "Validated triage", hunter: item.hunter, title: item.title, amount: decision.bounty, points: 250 });
    setNotice(ok
      ? `Validated “${item.title}” — ${inr(decision.bounty)} + 250 pts written to the RewardLedger.${saved ? "" : " (session only — saving unavailable in preview)"}`
      : `Closed “${item.title}” as informative.${saved ? "" : " (session only — saving unavailable in preview)"}`);
  }
  async function advanceRemediation(item: TriageItem, next: string) {
    const prev = remediation[item.id];
    setRemediation(p => ({ ...p, [item.id]: { status: next, _rid: prev?._rid } }));
    const value = { itemId: item.id, title: item.title, status: next, ts: new Date().toISOString() };
    try {
      if (prev?._rid) await api("records.replace", { collection: "remediation", id: prev._rid, value });
      else {
        const rec = await api("records.create", { collection: "remediation", value });
        setRemediation(p => ({ ...p, [item.id]: { status: next, _rid: rec.id } }));
      }
      setNotice(`Remediation: “${item.title}” → ${next}.`);
    } catch { setNotice(`Remediation: “${item.title}” → ${next} (session only — saving unavailable in preview).`); }
  }
  async function toggleLesson(lessonId: string) {
    const prev = academy[lessonId];
    const done = !prev?.done;
    setAcademy(p => ({ ...p, [lessonId]: { done, _rid: prev?._rid } }));
    const value = { lessonId, done, ts: new Date().toISOString() };
    try {
      if (prev?._rid) await api("records.replace", { collection: "academy_progress", id: prev._rid, value });
      else {
        const rec = await api("records.create", { collection: "academy_progress", value });
        setAcademy(p => ({ ...p, [lessonId]: { done, _rid: rec.id } }));
      }
    } catch { /* session progress */ }
  }

  /* ---------- 3.0 MAX generic persisted records ---------- */
  async function saveGeneric(collection: string, value: any, setter: any, label: string) {
    let saved = true; let recId: string | undefined;
    try {
      const rec = await api("records.create", { collection, value });
      recId = rec.id;
    } catch { saved = false; }
    setter((p: any[]) => [{ ...value, _rid: recId, pendingSave: !saved }, ...p]);
    setNotice(saved ? `${label} saved to app records.` : `${label} kept for this session only — saving is unavailable in preview (Pending Save).`);
    return saved;
  }
  /* ---------- sponsor actions (persisted) ---------- */
  async function persistSprint(sprint: SponsorSprint): Promise<boolean> {
    try {
      const { _rid, ...value } = sprint;
      if (_rid) await api("records.replace", { collection: "sponsor_sprints", id: _rid, value });
      else {
        const rec = await api("records.create", { collection: "sponsor_sprints", value });
        setSprints(p => p.map(x => x.sid === sprint.sid ? { ...x, _rid: rec.id } : x));
      }
      return true;
    } catch { return false; }
  }
  async function mutateSprint(s: SponsorSprint, patch: Partial<SponsorSprint>, msg: string) {
    const next = { ...s, ...patch };
    setSprints(p => p.map(x => x.sid === s.sid ? next : x));
    const ok = await persistSprint(next);
    setNotice(ok ? msg : `${msg} (session only — saving is unavailable in preview)`);
  }
  function togglePauseSprint(s: SponsorSprint) {
    const paused = s.status !== "Paused";
    mutateSprint(s, { status: paused ? "Paused" : "Live" }, paused ? `"${s.title}" paused — hunters can no longer submit.` : `"${s.title}" resumed and live again.`);
  }
  async function releaseSprintPayout(s: SponsorSprint) {
    const amt = s.releasable; if (!amt) return;
    await addLedger({ sourceId: `release-${s.sid}-${s.paidOut}`, kind: "Sponsor escrow release", hunter: "Validated hunters", title: s.title, amount: amt, points: 0 });
    const remaining = Math.max(0, s.escrowRemaining - amt);
    mutateSprint(s, { paidOut: s.paidOut + amt, escrowRemaining: remaining, releasable: 0, status: remaining === 0 ? "Paid" : s.status },
      `Released ${inr(amt)} from escrow for "${s.title}" and wrote it to the RewardLedger. Paid out is now ${inr(s.paidOut + amt)}.`);
  }
  async function approvePayout(item: PayoutItem) {
    setPayoutQueue(p => p.filter(x => x.pid !== item.pid));
    await addLedger({ sourceId: "payout-" + item.pid, kind: "Sponsor payout release", hunter: item.hunter, title: item.title, amount: item.amount, points: 0 });
    const s = sprints.find(x => x.sid === item.sid);
    let ok = true;
    if (s) {
      const next = { ...s, paidOut: s.paidOut + item.amount, escrowRemaining: Math.max(0, s.escrowRemaining - item.amount), releasable: Math.max(0, s.releasable - item.amount) };
      setSprints(p => p.map(x => x.sid === s.sid ? next : x));
      ok = await persistSprint(next);
    }
    try { await api("records.create", { collection: "payout_queue", value: { payoutId: item.pid, released: true, amount: item.amount, hunter: item.hunter, ts: new Date().toISOString() } }); }
    catch { ok = false; }
    setNotice(`Approved & released ${inr(item.amount)} to ${item.hunter} from "${item.sprintTitle}" escrow — recorded in the RewardLedger.${ok ? "" : " (session only — saving is unavailable in preview)"}`);
  }
  async function launchSprint(sprint: SponsorSprint) {
    setSprints(p => [sprint, ...p]);
    const ok = await persistSprint(sprint);
    setNotice(ok
      ? `Escrow locked (${sprint.escrowId}). "${sprint.title}" is live on the Challenges board and joinable now.`
      : `Escrow locked for this session (${sprint.escrowId}). "${sprint.title}" is on the Challenges board; saving is unavailable in preview.`);
  }

  /* submit form state (lifted so Hackbot can prefill) */
  const [form, setForm] = useState({ challengeId: "paynest", title: "", vuln: "IDOR", endpoint: "", steps: "", poc: "", impact: "", expected: "", actual: "", evidenceHash: "", environment: "", humanVerified: false, aiAssisted: false });
  const [metrics, setMetrics] = useState<CvssMetrics>({ AV: "N", AC: "L", PR: "L", UI: "N", S: "U", C: "H", I: "N", A: "N" });
  const { score, vector, severity } = cvss31(metrics);
  const selChallenge = allChallenges.find(c => c.id === form.challengeId) || allChallenges[0];
  const estBounty = Math.round(selChallenge.bountyInr[0] + (selChallenge.bountyInr[1] - selChallenge.bountyInr[0]) * Math.pow(score / 10, 2));
  const [sealing, setSealing] = useState("");
  const [receipt, setReceipt] = useState<Submission | null>(null);
  const [formErr, setFormErr] = useState("");

  async function saveSubmission(sub: Submission): Promise<boolean> {
    try {
      const { pendingSave, id, ...value } = sub as any;
      const rec = await api("records.create", { collection: "submissions", value });
      setSubmissions(p => p.map(x => x.hash === sub.hash ? { ...x, id: rec.id, pendingSave: false, status: "Pending Triage" } : x));
      setReceipt(r => r && r.hash === sub.hash ? { ...r, id: rec.id, pendingSave: false, status: "Pending Triage" } : r);
      return true;
    } catch { return false; }
  }
  async function retrySubmission(sub: Submission) {
    setNotice(`Retrying save for “${sub.title}”…`);
    const ok = await saveSubmission(sub);
    setNotice(ok ? `Saved. “${sub.title}” is now in the triage queue.` : `Save still failing for “${sub.title}” — it stays in Pending Save. Check connection and retry; nothing was silently dropped.`);
  }
  async function submitBug() {
    if (!joined[form.challengeId]) { setFormErr(`Join “${selChallenge.name}” first — submissions are only accepted for challenges in your authorized scope (A17).`); return; }
    const scope = scopeCheck(selChallenge, form.endpoint);
    if (!form.title.trim() || !form.steps.trim()) { setFormErr("Add a title and steps to reproduce before sealing."); return; }
    if (!scope.ok) { setFormErr(scope.msg); return; }
    const gate = evidenceGate(form, scope.ok, vector);
    if (!gate.pass) { setFormErr(`Evidence Quality Gate: ${gate.score}/100 — triage-ready submission blocked below 80, without an evidence SHA-256, or without human verification. Missing: ${gate.missing.join("; ")}.`); return; }
    setFormErr(""); setReceipt(null);
    const dups = duplicateCandidates(form, submissions);
    setSealing(dups.length ? `DuplicateIQ: ${dups.length} candidate duplicate${dups.length > 1 ? "s" : ""} (top ${dups[0].pct}% similar) — sealing anyway, first valid receipt wins.` : "DuplicateIQ: no candidate duplicates among persisted submissions. Sealing your proof…");
    await new Promise(r => setTimeout(r, 1100));
    const ts = new Date().toISOString();
    const payload = JSON.stringify({ challengeId: form.challengeId, title: form.title.trim(), vuln: form.vuln, endpoint: form.endpoint.trim(), steps: form.steps, poc: form.poc, impact: form.impact, score, severity, vector, ts });
    let hash = "";
    try { hash = await sha256(payload); } catch { hash = "unavailable-in-this-browser"; }
    const sub: Submission = { challengeId: form.challengeId, challengeName: selChallenge.name, title: form.title.trim(), vuln: form.vuln, endpoint: form.endpoint.trim(), steps: form.steps, poc: form.poc, impact: form.impact, score, severity, vector, estBounty, hash, payload, ts, status: "Pending Triage", hunter: team ? `Team ${team.name}` : "You (solo)" };
    setSealing("");
    setSubmissions(p => [sub, ...p]);
    setReceipt(sub);
    const ok = await saveSubmission(sub);
    if (ok) setNotice("Sealed and saved. Your receipt is in the triage queue — verify it any time in ProofVerify.");
    else {
      /* A18: explicit pending/retry state, never silently session-only */
      setSubmissions(p => p.map(x => x.hash === sub.hash ? { ...x, pendingSave: true, status: "Pending Save" } : x));
      setReceipt(r => r ? { ...r, pendingSave: true, status: "Pending Save" } : r);
      setNotice("Sealed locally but the save failed — this report is in Pending Save below. Use Retry save; it is NOT in triage yet.");
    }
    setForm(f => ({ ...f, title: "", endpoint: "", steps: "", poc: "", impact: "", expected: "", actual: "", evidenceHash: "", environment: "", humanVerified: false, aiAssisted: false }));
  }

  const navGroups: [string, [TabId, string, any][]][] = [
    ["Compete", [["arena", "Arena", Swords], ["challenges", "Challenges", Target], ["submit", "Submit Bug", Bug], ["leaderboard", "Leaderboard", Trophy]]],
    ["Prove", [["osrp", "OSRP Receipts", FileJson], ["verify", "ProofVerify", Fingerprint], ["scopeguard", "ScopeGuard Policy", ShieldCheck], ["replay", "ReplayLab", Repeat], ["cvss", "CVSS Studio", Calculator]]],
    ["Govern", [["triage", "Triage", ShieldCheck], ["dispute", "DisputeCourt", Gavel], ["remediation", "Remediation", Wrench], ["ledger", "RewardLedger", Wallet]]],
    ["Grow", [["hackbot", "Hackbot", Bot], ["academy", "Academy", BookOpen], ["sponsor", "Sponsor", Building2], ["client", "Hunter Client", Download]]],
    ["Strategy", [["blueprint", "Blueprint", Layers], ["market", "Market & Moats", Network], ["audit", "Audit & Roadmap", ScrollText]]],
  ];

  return (
    <div data-safe-area-inset-root className="min-h-screen overflow-x-clip bg-[var(--bg)] text-[var(--ink)]" style={{ boxSizing: "border-box", paddingTop: "var(--safe-area-inset-top)" }}>
      <header data-safe-area-sticky-top className="sticky z-40 border-b border-[var(--line)] bg-[#050807]/95 backdrop-blur" style={{ top: "var(--safe-area-inset-top)" }}>
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
          <button onClick={() => setTab("arena")} className="flex items-center gap-2 text-left" aria-label="Bugython home">
            <span className="grid h-9 w-9 place-items-center rounded-lg bg-[var(--emerald)] text-black"><Bug size={20} strokeWidth={2.6} /></span>
            <span className="leading-none">
              <span className="block text-[17px] font-bold tracking-tight">BUG<span className="text-[var(--emerald)]">YTHON</span> <span className="text-[var(--violet)]">3.0 MAX</span></span>
              <span className="mono block text-[10px] uppercase tracking-[0.18em] text-[var(--muted)]">the verifiable cybersecurity os</span>
            </span>
          </button>
          <div className="order-2 ml-auto flex flex-wrap items-center gap-2 lg:order-3 lg:ml-0">
            <label className="flex items-center gap-2 text-xs text-[var(--muted)]">
              <span className="mono uppercase tracking-wider">Demo role</span>
              <select value={role} onChange={e => { setRole(e.target.value as Role); setNotice(`Demo role: ${e.target.value}. This only changes this prototype's UI — server-enforced RBAC lives in the standalone core (A01/A02).`); }}
                className="rounded-full border border-violet-400/50 bg-violet-500/10 px-3 py-1.5 text-xs font-bold text-violet-200" aria-label="Demo role (prototype only, not server RBAC)">
                {(["Hunter", "Judge", "Sponsor"] as Role[]).map(r => <option key={r}>{r}</option>)}
              </select>
            </label>
            <span className="mono hidden items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-300 sm:flex">
              <span className="live-dot h-2 w-2 rounded-full bg-[var(--emerald)]" /> LIVE SPRINT
            </span>
            <span className="mono rounded-full border border-[var(--line)] px-3 py-1.5 text-xs text-[var(--muted)]" title="Persisted sprint deadline (A15) — does not reset on reload">
              {String(cd.h).padStart(2, "0")}:{String(cd.m).padStart(2, "0")}:{String(cd.sec).padStart(2, "0")} left
            </span>
          </div>
          <nav className="order-3 flex w-full items-center gap-1 overflow-x-auto pb-1" aria-label="Main, grouped">
            {navGroups.map(([group, items]) => (
              <span key={group} className="flex shrink-0 items-center gap-1">
                <span className="mono px-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-violet-300/80" aria-hidden>{group}</span>
                {items.map(([id, label, Icon]) => (
                  <button key={id} onClick={() => setTab(id)} aria-current={tab === id ? "page" : undefined}
                    className={`flex shrink-0 items-center gap-1.5 rounded-full px-3 py-2 text-[13px] font-semibold transition sm:px-3.5 sm:text-sm ${tab === id ? "bg-[var(--emerald)] text-black" : "text-[var(--muted)] hover:bg-white/5 hover:text-white"}`}>
                    <Icon size={15} />{label}
                    {id === "submit" && submissions.length > 0 && <span className={`mono rounded-full px-1.5 text-[11px] ${tab === id ? "bg-black/20" : "bg-[var(--violet2)] text-white"}`}>{submissions.length}</span>}
                    {id === "ledger" && ledger.length > 0 && <span className={`mono rounded-full px-1.5 text-[11px] ${tab === id ? "bg-black/20" : "bg-emerald-500/25 text-emerald-200"}`}>{ledger.length}</span>}
                  </button>
                ))}
                <span className="mx-1 h-5 w-px shrink-0 bg-[var(--line)]" aria-hidden />
              </span>
            ))}
          </nav>
        </div>
      </header>

      {notice && (
        <div className="mx-auto max-w-7xl px-4 pt-4 sm:px-6" role="status">
          <div className="flex items-start justify-between gap-3 rounded-xl border border-emerald-400/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
            <span className="[overflow-wrap:anywhere]">{notice}</span>
            <button onClick={() => setNotice("")} aria-label="Dismiss notice" className="shrink-0 text-emerald-300 hover:text-white"><X size={16} /></button>
          </div>
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 pb-20 sm:px-6">
        {tab === "arena" && <Arena cd={cd} feed={feed} go={setTab} joinedCount={Object.keys(joined).length} team={team} teamName={teamName} setTeamName={setTeamName} createTeam={createTeam} />}
        {tab === "challenges" && <Challenges challenges={allChallenges} joined={joined} joinBonus={joinBonus} onJoin={joinChallenge} goSubmit={(id: string) => { setForm(f => ({ ...f, challengeId: id })); setTab("submit"); }} />}
        {tab === "submit" && (
          <Submit challenges={allChallenges} form={form} setForm={setForm} metrics={metrics} setMetrics={setMetrics} score={score} severity={severity} vector={vector}
            estBounty={estBounty} sealing={sealing} receipt={receipt} err={formErr} onSubmit={submitBug}
            submissions={submissions} joined={joined} goChallenges={() => setTab("challenges")} onRetry={retrySubmission} goVerify={() => setTab("verify")} />
        )}
        {tab === "hackbot" && <Hackbot challenges={allChallenges} joined={joined} onSend={(c: any) => { setForm(f => ({ ...f, challengeId: c.challengeId, title: c.title, vuln: c.vuln, endpoint: c.endpoint, steps: c.steps, poc: c.poc, impact: c.impact, aiAssisted: true, humanVerified: false })); setTab("submit"); setNotice("Hackbot candidate loaded as AI-assisted text — it requires human verification and a passing Evidence Quality Gate before sealing. Simulation output is not evidence."); }} goChallenges={() => setTab("challenges")} />}
        {tab === "osrp" && <OsrpView submissions={submissions} aiDecisions={aiDecisions} onSaveAi={(v: any) => saveGeneric("ai_decisions", v, setAiDecisions, "AI decision record")} />}
        {tab === "scopeguard" && <ScopeGuardBuilder policies={policies} onSave={(v: any) => saveGeneric("scope_policies", v, setPolicies, "ScopeGuard policy")} />}
        {tab === "dispute" && <DisputeCourt submissions={submissions} disputes={disputes} role={role} setRole={setRole} onSave={(v: any) => saveGeneric("disputes", v, setDisputes, "DisputeCourt record")} />}
        {tab === "replay" && <ReplayLab submissions={submissions} packages={replayPkgs} onSave={(v: any) => saveGeneric("replay_packages", v, setReplayPkgs, "Replay package")} />}
        {tab === "market" && <MarketMoat />}
        {tab === "blueprint" && <Blueprint go={setTab} />}
        {tab === "leaderboard" && <Leaderboard bonusPoints={bonusPoints} team={team} submissions={submissions} />}
        {tab === "triage" && <Triage submissions={submissions} decisions={decisions} onDecide={decideTriage} role={role} setRole={setRole} />}
        {tab === "sponsor" && <Sponsor sprints={sprints} payoutQueue={payoutQueue} onLaunch={launchSprint} onTogglePause={togglePauseSprint}
          onRelease={releaseSprintPayout} onApprovePayout={approvePayout} goTriage={() => setTab("triage")} goChallenges={() => setTab("challenges")} role={role} />}
        {tab === "client" && <HunterClient />}
        {tab === "verify" && <ProofVerify submissions={submissions} />}
        {tab === "cvss" && <CvssStudio />}
        {tab === "ledger" && <RewardLedger ledger={ledger} />}
        {tab === "remediation" && <RemediationHub submissions={submissions} decisions={decisions} remediation={remediation} onAdvance={advanceRemediation} remReceipts={remReceipts} onSaveReceipt={(v: any) => saveGeneric("remediation_receipts", v, setRemReceipts, "Remediation receipt")} />}
        {tab === "academy" && <Academy academy={academy} onToggle={toggleLesson} submissions={submissions} decisions={decisions} team={team} ledger={ledger} />}
        {tab === "audit" && <AuditRoadmap />}
      </main>

      <footer className="border-t border-[var(--line)]">
        <div className="mono mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 py-5 text-xs text-[var(--muted)] sm:px-6">
          <span>BUGYTHON ULTIMATE 3.0 MAX · THE VERIFIABLE CYBERSECURITY OS · prototype — not production-qualified · authorized testing only · in-scope sandbox targets</span>
          <span className="text-emerald-400">proof over promises_</span>
        </div>
      </footer>
    </div>
  );
}

/* ================= ARENA ================= */
function Arena({ cd, feed, go, joinedCount, team, teamName, setTeamName, createTeam }: any) {
  const timeline = [
    ["Kickoff", "Scopes unlock, Hackbot arms", true], ["Hunting", "48h of live bounty sprinting", true],
    ["Freeze", "Submissions seal, no new reports", false], ["Triage", "Judges replay every PoC", false], ["Payout", "Bounties + prizes released", false],
  ];
  return (
    <div>
      <section className="relative mt-4 overflow-hidden rounded-3xl border border-[var(--line)]">
        <img src={heroUrl} alt="Bugython arena — hunters at glowing terminals beneath a giant shield" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-r from-black/95 via-black/80 to-black/25" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-transparent to-transparent" />
        <div className="relative px-5 py-10 sm:px-10 sm:py-14">
          <p className="mono inline-flex flex-wrap items-center gap-2 rounded-full border border-emerald-400/50 bg-black/60 px-3 py-1.5 text-[11px] uppercase tracking-[0.16em] text-emerald-300">
            <span className="live-dot h-2 w-2 rounded-full bg-[var(--emerald)]" /> Kochi Night Hunt #07 · hybrid + remote · live now
          </p>
          <h1 className="mt-5 max-w-3xl text-[clamp(2.4rem,7vw,4.6rem)] font-bold leading-[0.98] tracking-tight">
            Hackathons,<br />but <span className="text-[var(--emerald)]">every bug</span> <span className="text-[var(--violet)]">pays.</span>
          </h1>
          <p className="mt-4 text-lg font-semibold text-white">Proof over Promises. <span className="text-emerald-300">Every finding backed by evidence. Every decision accountable. Every achievement verifiable.</span></p>
          <p className="mono mt-1 text-sm tracking-wide text-violet-300">Learn · Compete · Validate · Prove · Remediate · Earn</p>
          <p className="mt-3 max-w-xl text-base leading-relaxed text-emerald-50/85">
            Bugython Ultimate 3.0 MAX — The Verifiable Cybersecurity OS: timed bounty sprints against in-scope sandbox targets, plus OSRP receipts, machine-readable ScopeGuard policies, an Evidence Quality Gate, DisputeCourt, commit-bound remediation and ReplayLab manifests. Not a clone of any existing platform, and no market-superiority claim — competitor and gap analysis here is labelled hypothesis from supplied research. This web build is a prototype, not production-qualified.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            <button onClick={() => go("challenges")} className="flex items-center gap-2 rounded-full bg-[var(--emerald)] px-6 py-3.5 font-bold text-black transition hover:brightness-110">
              <Crosshair size={18} /> Enter a challenge
            </button>
            <button onClick={() => go("verify")} className="flex items-center gap-2 rounded-full border border-violet-400/60 bg-violet-500/15 px-6 py-3.5 font-bold text-violet-200 transition hover:bg-violet-500/25">
              <Fingerprint size={18} /> Verify a proof
            </button>
            <div className="mono rounded-2xl border border-white/20 bg-black/60 px-4 py-2.5 text-center" aria-label="Time left in sprint">
              <span className="block text-[10px] uppercase tracking-[0.2em] text-emerald-300">Sprint ends in · persisted deadline</span>
              <span className="text-xl font-bold tabular-nums text-white">{String(cd.h).padStart(2, "0")}:{String(cd.m).padStart(2, "0")}:{String(cd.sec).padStart(2, "0")}</span>
            </div>
          </div>
          <dl className="mt-9 grid max-w-2xl grid-cols-2 gap-3 sm:grid-cols-4">
            {[["₹48,50,000", "prize pool"], ["3,284", "hunters online"], ["214", "bugs validated today"], ["17", "criticals found"]].map(([v, l]) => (
              <div key={l} className="rounded-2xl border border-white/15 bg-black/55 px-4 py-3 backdrop-blur-sm">
                <dd className="mono text-lg font-bold text-white sm:text-xl">{v}</dd>
                <dt className="mt-0.5 block text-[11px] uppercase tracking-wider text-emerald-100/70">{l}</dt>
              </div>
            ))}
          </dl>
          <p className="mt-2"><DemoBadge>Arena stats · demo / seeded</DemoBadge></p>
        </div>
      </section>

      <section className="mt-6 grid gap-3 sm:grid-cols-3" aria-label="Sprint formats">
        {[
          [Zap, "Flash 4h", "One target, four hours, doubled multipliers. For hunters who like pressure.", "text-amber-300 border-amber-400/40"],
          [Timer, "48h Bugython", "The flagship weekend sprint. Teams of up to 4, full Hackbot access.", "text-emerald-300 border-emerald-400/40"],
          [Flame, "7-day Hunt", "Deep targets — contracts, cloud, open banking. Biggest pools, hardest bugs.", "text-violet-300 border-violet-400/40"],
        ].map(([Icon, t, d, cls]: any) => (
          <button key={t} onClick={() => go("challenges")} className="group rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5 text-left transition hover:border-emerald-400/50">
            <span className={`inline-grid h-10 w-10 place-items-center rounded-xl border bg-white/5 ${cls}`}><Icon size={19} /></span>
            <span className="mt-3 flex items-center gap-1 text-lg font-bold">{t} <ChevronRight size={16} className="text-[var(--muted)] transition group-hover:translate-x-0.5 group-hover:text-[var(--emerald)]" /></span>
            <span className="mt-1 block text-sm leading-relaxed text-[var(--muted)]">{d}</span>
          </button>
        ))}
      </section>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Live validated bugs feed">
          <h2 className="flex flex-wrap items-center gap-2 text-xl font-bold"><span className="live-dot h-2.5 w-2.5 rounded-full bg-[var(--emerald)]" /> Live validated bugs <DemoBadge>Demo feed · seeded events</DemoBadge></h2>
          <ul className="mt-4 divide-y divide-[var(--line)]">
            {feed.map(({ f, key, mins }: any) => (
              <li key={key} className="ticker-in flex flex-wrap items-center gap-x-3 gap-y-1 py-3">
                <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(f[2])}`}>{f[2].toUpperCase()}</span>
                <span className="min-w-0 flex-1 text-sm"><b className="[overflow-wrap:anywhere]">{f[0]}</b> <span className="text-[var(--muted)]">· {f[1]}</span></span>
                <span className="mono text-sm font-bold text-[var(--emerald)]">{f[3]}</span>
                <span className="mono w-14 text-right text-xs text-[var(--muted)]">{mins === 0 ? "just now" : `${mins}m ago`}</span>
              </li>
            ))}
          </ul>
          <h3 className="mt-6 text-sm font-bold uppercase tracking-wider text-[var(--muted)]">Sprint timeline</h3>
          <ol className="mt-3 grid grid-cols-5 gap-1">
            {timeline.map(([t, d, done]: any, i: number) => (
              <li key={t} className="min-w-0">
                <div className={`h-1.5 rounded-full ${done ? "bg-[var(--emerald)]" : "bg-white/10"}`} />
                <p className={`mt-2 text-[13px] font-bold sm:text-sm ${i === 1 ? "text-[var(--emerald)]" : ""}`}>{t}{i === 1 ? " ●" : ""}</p>
                <p className="hidden text-xs leading-snug text-[var(--muted)] sm:block">{d}</p>
              </li>
            ))}
          </ol>
        </section>

        <div className="flex flex-col gap-6 lg:col-span-2">
          <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6" aria-label="Create your team">
            <h2 className="flex items-center gap-2 text-xl font-bold"><Users size={20} className="text-[var(--violet)]" /> {team ? "Your team" : "Create a team"}</h2>
            {team ? (
              <div className="mt-3">
                <p className="text-2xl font-bold [overflow-wrap:anywhere]">{team.name}</p>
                <p className="mono mt-2 inline-block rounded-lg border border-violet-400/40 bg-black/40 px-3 py-1.5 text-sm text-violet-200">invite · {team.code}</p>
                <p className="mt-3 text-sm text-[var(--muted)]">Up to 4 hunters. Invite codes are crypto-generated. Bounties split by validated-bug share; points pool to the team board.</p>
              </div>
            ) : (
              <div className="mt-3">
                <p className="text-sm text-[var(--muted)]">Solo is fine. Teams split bounties and pool leaderboard points.</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <label className="sr-only" htmlFor="team-name">Team name</label>
                  <input id="team-name" value={teamName} onChange={e => setTeamName(e.target.value)} onKeyDown={e => e.key === "Enter" && createTeam()}
                    placeholder="e.g. KernelPanic" className="min-w-0 flex-1 rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm placeholder:text-[var(--muted)]" />
                  <button onClick={createTeam} disabled={!teamName.trim()} className="rounded-xl bg-[var(--violet2)] px-5 py-3 text-sm font-bold text-white transition enabled:hover:brightness-125 disabled:opacity-40">Create team</button>
                </div>
              </div>
            )}
            <p className="mono mt-4 text-xs text-[var(--muted)]">{joinedCount} challenge{joinedCount === 1 ? "" : "s"} in your authorized scope</p>
          </section>
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Rules">
            <h2 className="flex items-center gap-2 text-lg font-bold"><ShieldCheck size={19} className="text-[var(--emerald)]" /> Rules of the arena</h2>
            <ul className="mt-3 space-y-2 text-sm text-[var(--muted)]">
              {["In-scope sandbox targets only — authorized testing, always.", "No DoS, no social engineering, no touching real user data.", "First valid sealed receipt wins duplicates.", "PoC must replay in the sandbox for judges."].map(r => (
                <li key={r} className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-[var(--emerald)]" /><span>{r}</span></li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      <section className="mt-6 rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="How payout works">
        <h2 className="flex items-center gap-2 text-xl font-bold"><IndianRupee size={20} className="text-[var(--emerald)]" /> How payout works</h2>
        <p className="mt-1 max-w-2xl text-sm text-[var(--muted)]">Official CVSS 3.1 severity sets the band, the challenge sets the ceiling, multipliers stack on top. Triage validates → RewardLedger entry → payout releases at freeze. No real-money payouts run from this prototype.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[["Critical", "9.0 – 10.0", "₹2,50,000 – ₹12,00,000"], ["High", "7.0 – 8.9", "₹60,000 – ₹2,50,000"], ["Medium", "4.0 – 6.9", "₹15,000 – ₹60,000"], ["Low", "0.1 – 3.9", "₹3,000 – ₹15,000"]].map(([s, range, pay]) => (
            <div key={s} className="rounded-2xl border border-[var(--line)] bg-black/30 p-4">
              <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(s)}`}>{s.toUpperCase()}</span>
              <p className="mono mt-3 text-xs text-[var(--muted)]">CVSS 3.1 {range}</p>
              <p className="mono mt-1 font-bold text-[var(--emerald)]">{pay}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

/* ================= CHALLENGES ================= */
function Challenges({ challenges, joined, joinBonus, onJoin, goSubmit }: any) {
  const [track, setTrack] = useState<string>("All");
  const [q, setQ] = useState("");
  const list = challenges.filter((c: Challenge) => (track === "All" || c.track === track) && (c.name + c.org + c.scope).toLowerCase().includes(q.toLowerCase()));
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Challenges</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Every target is a fictional, in-scope sandbox built for authorized testing. Join one to unlock it for Hackbot and submissions — ScopeGuard enforces the authorized scope on every report.</p>
      <div className="mt-6 flex flex-wrap items-center gap-2">
        {TRACKS.map(t => (
          <button key={t} onClick={() => setTrack(t)} aria-pressed={track === t}
            className={`rounded-full px-4 py-2 text-sm font-semibold transition ${track === t ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{t}</button>
        ))}
        <label className="relative ml-auto w-full sm:w-64">
          <Search size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--muted)]" />
          <span className="sr-only">Search challenges</span>
          <input value={q} onChange={e => setQ(e.target.value)} placeholder="Search targets, scope…" className="w-full rounded-full border border-[var(--line)] bg-[var(--surface)] py-2.5 pl-10 pr-4 text-sm placeholder:text-[var(--muted)]" />
        </label>
      </div>
      {list.length === 0 && <p className="mt-10 text-[var(--muted)]">No challenges match that search.</p>}
      <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {list.map((c: Challenge) => {
          const isJoined = !!joined[c.id];
          const pct = Math.round((c.bugs / c.cap) * 100);
          return (
            <article key={c.id} className={`flex flex-col rounded-3xl border bg-[var(--surface)] p-5 transition ${isJoined ? "border-emerald-400/60" : "border-[var(--line)] hover:border-emerald-400/35"}`}>
              <div className="flex flex-wrap items-center gap-2">
                <span className="mono rounded-full bg-violet-500/15 px-2.5 py-1 text-[11px] font-bold text-violet-300">{c.track}</span>
                <span className="mono rounded-full bg-white/5 px-2.5 py-1 text-[11px] text-[var(--muted)]">{c.sprint}</span>
                <span className="mono ml-auto flex items-center gap-1 text-xs text-amber-300"><Clock size={13} />{c.endsHrs >= 48 ? `${Math.floor(c.endsHrs / 24)}d ${c.endsHrs % 24}h` : `${c.endsHrs}h`} left</span>
              </div>
              <h2 className="mt-3 text-xl font-bold leading-tight">{c.name}</h2>
              <p className="text-sm text-[var(--muted)]">{c.org}</p>
              <p className="mono mt-3 break-all rounded-lg bg-black/40 px-3 py-2 text-xs leading-relaxed text-emerald-200/90">
                <span className="text-[var(--muted)]">ScopeGuard · authorized scope: </span>{c.scope}
              </p>
              <p className="mono mt-4 text-lg font-bold text-[var(--emerald)]">{inr(c.bountyInr[0])} – {inr(c.bountyInr[1])}
                <span className="ml-2 text-xs font-medium text-[var(--muted)]">${c.bountyUsd[0].toLocaleString()} – ${c.bountyUsd[1].toLocaleString()}</span>
              </p>
              <div className="mono mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--muted)]">
                <span>Difficulty <b className="text-white">{c.difficulty}</b></span>
                <span><Users size={12} className="mr-1 inline" />{(c.hunters + (joinBonus[c.id] || 0)).toLocaleString()}{c.maxHunters ? ` / ${c.maxHunters.toLocaleString()}` : ""} hunters</span>
                {c.sponsor && <span className="text-emerald-300">sponsored · escrow-backed</span>}
                <span className="text-violet-300">{c.mult}</span>
              </div>
              <div className="mt-4">
                <div className="mono flex justify-between text-[11px] text-[var(--muted)]"><span>{c.bugs} bugs found</span><span>cap {c.cap}</span></div>
                <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={`${c.name} bug cap`}>
                  <div className="h-full rounded-full bg-gradient-to-r from-[var(--emerald)] to-[var(--violet)]" style={{ width: pct + "%" }} />
                </div>
              </div>
              <div className="mt-auto flex gap-2 pt-5">
                <button onClick={() => onJoin(c)} disabled={isJoined}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-bold transition ${isJoined ? "cursor-default bg-emerald-500/15 text-emerald-300" : "bg-[var(--emerald)] text-black hover:brightness-110"}`}>
                  {isJoined ? <><Check size={16} /> Joined — in scope</> : "Join challenge"}
                </button>
                {isJoined && <button onClick={() => goSubmit(c.id)} className="rounded-xl border border-violet-400/50 px-4 py-3 text-sm font-bold text-violet-200 hover:bg-violet-500/15">Submit bug</button>}
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}

/* ================= SUBMIT ================= */
function Submit({ challenges, form, setForm, metrics, setMetrics, score, severity, vector, estBounty, sealing, receipt, err, onSubmit, submissions, joined, goChallenges, onRetry, goVerify }: any) {
  const set = (k: string) => (e: any) => setForm((f: any) => ({ ...f, [k]: e.target.value }));
  const inputCls = "w-full rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm placeholder:text-[var(--muted)]";
  const challenge = challenges.find((c: Challenge) => c.id === form.challengeId) || challenges[0];
  const isJoined = !!joined[form.challengeId];
  const scope = scopeCheck(challenge, form.endpoint);
  const dups = duplicateCandidates(form, submissions);
  const gate = evidenceGate(form, scope.ok, vector);
  async function computeEvidenceHash() {
    const h = await sha256((form.poc || "") + "\n" + (form.steps || "") + "\n" + (form.actual || ""));
    setForm((f: any) => ({ ...f, evidenceHash: h }));
  }
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Submit a bug</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Your report is sealed with a SHA-256 receipt the moment you submit — that timestamp wins duplicates. Joined challenges only; ScopeGuard checks every endpoint.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <form className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" onSubmit={e => { e.preventDefault(); onSubmit(); }}>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-semibold">Challenge
              <select value={form.challengeId} onChange={set("challengeId")} className={`${inputCls} mt-1.5`}>
                {challenges.map((c: Challenge) => <option key={c.id} value={c.id}>{c.name}{joined[c.id] ? " ✓ joined" : " — not joined"}</option>)}
              </select>
            </label>
            <label className="block text-sm font-semibold">Vulnerability type
              <select value={form.vuln} onChange={set("vuln")} className={`${inputCls} mt-1.5`}>
                {VULN_TYPES.map(v => <option key={v}>{v}</option>)}
              </select>
            </label>
          </div>
          <div className="mono mt-4 rounded-xl border border-emerald-400/30 bg-emerald-500/5 px-4 py-3 text-xs leading-relaxed text-emerald-200/90">
            <ShieldCheck size={14} className="mr-1.5 inline text-[var(--emerald)]" />
            ScopeGuard · authorized scope for {challenge.name}: <b className="break-all">{challenge.scope}</b>. Anything outside this is blocked.
          </div>
          {!isJoined && (
            <div className="mt-4 rounded-xl border border-amber-400/50 bg-amber-500/10 px-4 py-3.5 text-sm text-amber-200" role="alert">
              <p className="flex gap-2"><AlertTriangle size={17} className="shrink-0" /><span><b>Join first.</b> You have not joined “{challenge.name}”, so it is outside your authorized scope and submissions are disabled for it (A17).</span></p>
              <button type="button" onClick={goChallenges} className="mt-3 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110">Go join this challenge</button>
            </div>
          )}
          <label className="mt-4 block text-sm font-semibold">Title
            <input value={form.title} onChange={set("title")} placeholder="e.g. IDOR lets any user read another patient's record" className={`${inputCls} mt-1.5`} />
          </label>
          {dups.length > 0 && (
            <div className="mt-3 rounded-xl border border-violet-400/40 bg-violet-500/10 px-4 py-3 text-sm" aria-live="polite">
              <p className="font-bold text-violet-200">DuplicateIQ — candidate duplicates among persisted submissions</p>
              <ul className="mt-2 space-y-1.5">
                {dups.map(({ s, pct }: any) => (
                  <li key={s.id || s.hash} className="flex flex-wrap items-center gap-2 text-[13px]">
                    <span className="mono rounded-full border border-violet-400/50 px-2 py-0.5 text-[11px] font-bold text-violet-200">{pct}% similar</span>
                    <span className="min-w-0 flex-1 [overflow-wrap:anywhere]">{s.title}</span>
                    <span className="mono text-xs text-[var(--muted)]">{s.challengeName} · {s.vuln}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-xs text-[var(--muted)]">Similarity is a heuristic over title/endpoint/type — judges adjudicate duplicates. First valid sealed receipt wins.</p>
            </div>
          )}
          <label className="mt-4 block text-sm font-semibold">Affected endpoint
            <input value={form.endpoint} onChange={set("endpoint")} placeholder="GET /api/v2/records/{id}  (sandbox host only)" className={`${inputCls} mono mt-1.5`} aria-describedby="scope-msg" />
          </label>
          {form.endpoint.trim() && (
            <p id="scope-msg" className={`mt-2 flex gap-2 rounded-lg px-3 py-2 text-[13px] ${scope.ok ? "bg-emerald-500/10 text-emerald-200" : "bg-rose-500/10 text-rose-200"}`} role={scope.ok ? undefined : "alert"}>
              {scope.ok ? <Check size={15} className="mt-0.5 shrink-0" /> : <X size={15} className="mt-0.5 shrink-0" />}<span className="[overflow-wrap:anywhere]">{scope.msg}</span>
            </p>
          )}
          <label className="mt-4 block text-sm font-semibold">Steps to reproduce
            <textarea value={form.steps} onChange={set("steps")} rows={4} placeholder={"1. Log in as hunter A in the sandbox…\n2. Change the record id…\n3. Observe…"} className={`${inputCls} mt-1.5`} />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="mt-4 block text-sm font-semibold">Proof of concept
              <textarea value={form.poc} onChange={set("poc")} rows={3} placeholder="Request / payload summary (sandbox only)" className={`${inputCls} mono mt-1.5`} />
            </label>
            <label className="mt-4 block text-sm font-semibold">Impact
              <textarea value={form.impact} onChange={set("impact")} rows={3} placeholder="What can an attacker do, and to whom?" className={`${inputCls} mt-1.5`} />
            </label>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="mt-4 block text-sm font-semibold">Expected behaviour
              <textarea value={form.expected || ""} onChange={set("expected")} rows={2} placeholder="Access should be denied for other users' records" className={`${inputCls} mt-1.5`} /></label>
            <label className="mt-4 block text-sm font-semibold">Actual behaviour
              <textarea value={form.actual || ""} onChange={set("actual")} rows={2} placeholder="Other user's record was returned in full" className={`${inputCls} mt-1.5`} /></label>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="mt-4 block text-sm font-semibold">Environment
              <input value={form.environment || ""} onChange={set("environment")} placeholder="Sandbox build / browser / OS" className={`${inputCls} mt-1.5`} /></label>
            <div className="mt-4">
              <label className="block text-sm font-semibold">Evidence SHA-256
                <input value={form.evidenceHash || ""} onChange={set("evidenceHash")} placeholder="64 hex characters" className={`${inputCls} mono mt-1.5`} /></label>
              <button type="button" onClick={computeEvidenceHash} className="mt-2 rounded-lg border border-violet-400/50 px-3.5 py-2 text-xs font-bold text-violet-200 hover:bg-violet-500/15">Compute from PoC + steps + actual</button>
            </div>
          </div>
          {form.aiAssisted && <p className="mt-4 flex gap-2 rounded-xl border border-amber-400/50 bg-amber-500/10 px-4 py-3 text-sm text-amber-200"><Bot size={16} className="shrink-0" /><span><b>AI-assisted text</b> — requires human verification. Replay it yourself in scope before ticking human verified (G04).</span></p>}
          <div className="mt-4 flex flex-wrap gap-4">
            <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={!!form.aiAssisted} onChange={e => setForm((f: any) => ({ ...f, aiAssisted: e.target.checked }))} className="h-4 w-4 accent-violet-400" /> AI-assisted draft</label>
            <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={!!form.humanVerified} onChange={e => setForm((f: any) => ({ ...f, humanVerified: e.target.checked }))} className="h-4 w-4 accent-emerald-400" /> I human-verified this in scope</label>
          </div>
          <section className={`mt-5 rounded-2xl border p-4 ${gate.pass ? "border-emerald-400/60 bg-emerald-500/5" : "border-amber-400/50 bg-amber-500/5"}`} aria-label="Evidence Quality Gate">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="font-bold">Evidence Quality Gate <span className="mono text-xs font-normal text-[var(--muted)]">G03 · G04</span></h2>
              <span className={`mono ml-auto text-2xl font-extrabold ${gate.pass ? "text-[var(--emerald)]" : "text-amber-300"}`}>{gate.score}/100</span>
            </div>
            <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={gate.score} aria-valuemin={0} aria-valuemax={100} aria-label="Evidence quality score">
              <div className="h-full rounded-full bg-gradient-to-r from-amber-400 to-[var(--emerald)] transition-all" style={{ width: gate.score + "%" }} />
            </div>
            <ul className="mt-3 grid gap-1.5 text-[13px] sm:grid-cols-2">
              {gate.items.map(([label, ok]) => (
                <li key={label} className={`flex gap-2 ${ok ? "text-emerald-200" : "text-[var(--muted)]"}`}>
                  {ok ? <Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" /> : <X size={15} className="mt-0.5 shrink-0 text-amber-300" />}{label}</li>
              ))}
            </ul>
            <p className="mt-3 text-sm text-[var(--muted)]">{gate.pass
              ? "Gate passed — triage-ready. Sealing is unlocked."
              : `Blocked: triage-ready submission needs ≥80, an evidence SHA-256, and human verification. Missing: ${gate.missing.join("; ")}.`}</p>
          </section>
          {err && <p className="mt-4 flex gap-2 rounded-xl border border-rose-400/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200" role="alert"><AlertTriangle size={16} className="shrink-0" /><span className="[overflow-wrap:anywhere]">{err}</span></p>}
          {sealing && <p className="mono mt-4 rounded-xl border border-amber-400/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200" role="status">{sealing}<span className="blink">▌</span></p>}
          <button type="submit" disabled={!!sealing || !isJoined || !gate.pass} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40">
            <Lock size={18} /> {sealing ? "Sealing…" : !isJoined ? "Join the challenge to submit" : !gate.pass ? `Evidence Gate ${gate.score}/100 — complete the checklist to seal` : "Seal & submit report"}
          </button>
          <p className="mono mt-3 text-center text-[11px] text-[var(--muted)]">authorized testing only · in-scope sandbox targets · no real user data</p>
        </form>

        <div className="flex flex-col gap-6 lg:col-span-2">
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Official CVSS 3.1 severity calculator">
            <h2 className="text-lg font-bold">Severity — official CVSS 3.1</h2>
            <div className="mt-4"><CvssPicker metrics={metrics} setMetrics={setMetrics} /></div>
            <p className="mono mt-4 text-sm">Estimated bounty <b className="text-[var(--emerald)]">{inr(estBounty)}</b> <span className="text-[var(--muted)]">before multipliers · {severity} · {score.toFixed(1)}</span></p>
          </section>
          {receipt && (
            <section className={`rounded-3xl border p-5 sm:p-6 ${receipt.pendingSave ? "border-amber-400/60 bg-amber-500/5" : "border-emerald-400/50 bg-emerald-500/5"}`} aria-label="Sealed receipt">
              <h2 className={`flex items-center gap-2 text-lg font-bold ${receipt.pendingSave ? "text-amber-300" : "text-emerald-300"}`}>
                <FileCheck2 size={20} /> {receipt.pendingSave ? "Sealed — Pending Save" : "Sealed receipt"}
              </h2>
              <p className="mt-2 font-semibold [overflow-wrap:anywhere]">{receipt.title}</p>
              <dl className="mono mt-3 space-y-1.5 text-xs text-[var(--muted)]">
                <div className="flex flex-wrap gap-x-2"><dt>challenge</dt><dd className="text-white">{receipt.challengeName}</dd></div>
                <div className="flex flex-wrap gap-x-2"><dt>severity</dt><dd className="text-white">{receipt.severity} · {receipt.score.toFixed(1)} · est. {inr(receipt.estBounty)}</dd></div>
                {receipt.vector && <div className="break-all"><dt>vector</dt><dd className="text-emerald-300">{receipt.vector}</dd></div>}
                <div className="flex flex-wrap gap-x-2"><dt>sealed</dt><dd className="text-white">{new Date(receipt.ts).toLocaleString()} (client clock — trusted server timestamps are RC4)</dd></div>
                <div><dt>sha-256</dt><dd className="mt-0.5 break-all text-emerald-300">{receipt.hash}</dd></div>
              </dl>
              <span className={`mono mt-4 inline-block rounded-full border px-3 py-1 text-xs font-bold ${statusColor(receipt.status)}`}>{receipt.status.toUpperCase()}</span>
              {receipt.pendingSave && (
                <div className="mt-3">
                  <p className="text-sm text-amber-200">The save failed, so this is not in triage yet. Retry — the sealed hash does not change.</p>
                  <button onClick={() => onRetry(receipt)} className="mt-2.5 flex items-center gap-1.5 rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-bold text-black hover:brightness-110"><RefreshCw size={14} /> Retry save</button>
                </div>
              )}
              <label className="mt-4 block text-xs font-semibold text-[var(--muted)]">Receipt JSON (paste into ProofVerify)
                <textarea readOnly rows={4} value={JSON.stringify({ hash: receipt.hash, payload: receipt.payload || "" })} onFocus={e => e.target.select()}
                  className="mono mt-1.5 w-full rounded-lg border border-[var(--line)] bg-black/50 px-3 py-2 text-[11px] text-emerald-200/90" />
              </label>
              <button onClick={goVerify} className="mt-3 flex items-center gap-1.5 rounded-xl border border-violet-400/50 px-4 py-2.5 text-sm font-bold text-violet-200 hover:bg-violet-500/15"><Fingerprint size={14} /> Open ProofVerify</button>
            </section>
          )}
        </div>
      </div>

      <section className="mt-8" aria-label="My submissions">
        <h2 className="text-2xl font-bold">My submissions</h2>
        {submissions.length === 0
          ? <p className="mt-3 text-[var(--muted)]">Nothing sealed yet — your first receipt will land here.</p>
          : <ul className="mt-4 grid gap-3 md:grid-cols-2">
              {submissions.map((s: Submission, i: number) => (
                <li key={s.id || s.hash + i} className={`rounded-2xl border bg-[var(--surface)] p-4 ${s.pendingSave ? "border-amber-400/60" : "border-[var(--line)]"}`}>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(s.severity)}`}>{s.severity.toUpperCase()} {Number(s.score).toFixed(1)}</span>
                    <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${statusColor(s.status)}`}>{s.status.toUpperCase()}</span>
                    <span className="mono ml-auto text-sm font-bold text-[var(--emerald)]">{inr(s.estBounty)}</span>
                  </div>
                  <p className="mt-2 font-semibold [overflow-wrap:anywhere]">{s.title}</p>
                  <p className="mono mt-1 text-xs text-[var(--muted)]">{s.challengeName} · {s.vuln} · {new Date(s.ts).toLocaleString()}</p>
                  {s.vector && <p className="mono mt-1 break-all text-[11px] text-violet-300/90">{s.vector}</p>}
                  <p className="mono mt-1 break-all text-[11px] text-emerald-300/80">sha256:{String(s.hash).slice(0, 32)}…</p>
                  {s.pendingSave && <button onClick={() => onRetry(s)} className="mt-3 flex items-center gap-1.5 rounded-xl bg-amber-400 px-4 py-2 text-sm font-bold text-black hover:brightness-110"><RefreshCw size={14} /> Retry save</button>}
                </li>
              ))}
            </ul>}
      </section>
    </div>
  );
}

/* ================= HACKBOT ================= */
const MODELS = [
  ["Recon", "Maps hosts, routes & tech stack"], ["Fuzzer", "Mutates inputs, watches for anomalies"],
  ["Exploit Planner", "Chains findings into impact"], ["Report Writer", "Drafts judge-ready reports"],
] as const;
function Hackbot({ challenges, joined, onSend, goChallenges }: any) {
  const joinedList = challenges.filter((c: Challenge) => joined[c.id]);
  const [targetId, setTargetId] = useState("");
  const target = challenges.find((c: Challenge) => c.id === (targetId || joinedList[0]?.id)) || null;
  const [models, setModels] = useState<Record<string, boolean>>({ Recon: true, Fuzzer: true, "Exploit Planner": true, "Report Writer": false });
  const [logs, setLogs] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const [findings, setFindings] = useState<any[]>([]);
  const timers = useRef<any[]>([]);
  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  function run() {
    if (!target || running) return;
    setLogs([]); setFindings([]); setProgress(0); setRunning(true);
    const host = target.scope.split(" ")[0];
    const lines = [
      `[simulation] no real scanning — scripted demo run, scope label: ${host}`,
      `[recon] resolving in-scope hosts for ${target.name} (simulated)`,
      `[recon] subdomain enum → api, portal, staging (all sandbox, simulated)`,
      `[recon] endpoint discovery → 47 routes mapped, 6 unauthenticated (simulated)`,
      models["Fuzzer"] ? `[fuzzer] mutating parameters on high-value routes… (simulated)` : `[fuzzer] disabled — skipping mutation pass`,
      `[fuzzer] anomaly: response size shifts when object id changes (simulated)`,
      models["Exploit Planner"] ? `[planner] chaining: broken access control → cross-account read` : `[planner] disabled — findings left unchained`,
      `[planner] candidate severity estimated: High (CVSS 3.1, verify yourself)`,
      models["Report Writer"] ? `[writer] drafting report skeleton with replay steps` : `[writer] disabled — you'll write the report`,
      `[simulation] run complete · 3 candidates · nothing was scanned, nothing left this page`,
    ];
    lines.forEach((line, i) => {
      timers.current.push(setTimeout(() => {
        setLogs(p => [...p, line]);
        setProgress(Math.round(((i + 1) / lines.length) * 100));
        if (i === lines.length - 1) {
          setRunning(false);
          setFindings([
            { challengeId: target.id, title: `Broken access control on ${target.name} object endpoint`, vuln: "IDOR", endpoint: `GET /api/v2/objects/{id}`, steps: "1. Log in as sandbox hunter A.\n2. Request your own object.\n3. Change the id to hunter B's object.\n4. Observe B's data returned.", poc: "Two sandbox accounts; swapped object id in request.", impact: "Any authenticated user can read other users' objects.", sev: "High", conf: "candidate" },
            { challengeId: target.id, title: `Reflected input not encoded in ${target.name} search`, vuln: "XSS", endpoint: `GET /search?q=`, steps: "1. Open sandbox search.\n2. Submit a markup probe.\n3. Observe it reflected unencoded in the page.", poc: "Benign markup probe reflected in sandbox response.", impact: "Script execution in a victim's browser session.", sev: "Medium", conf: "candidate" },
            { challengeId: target.id, title: `Verbose errors leak internal paths in ${target.name}`, vuln: "Information Disclosure", endpoint: `POST /api/v2/import`, steps: "1. Send a malformed import to the sandbox.\n2. Observe stack trace with internal paths.", poc: "Malformed JSON body; error response captured.", impact: "Aids further attacks; reveals internal structure.", sev: "Low", conf: "candidate" },
          ]);
        }
      }, 550 * (i + 1)));
    });
  }
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Hackbot harness <DemoBadge>Simulation only — no real scanning</DemoBadge></h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">A simulated multi-model hunting copilot, scope-labelled to challenges you've joined. There is no real Kali, zkVM, AI inference or network scanning behind this panel — output is scripted candidates you must verify yourself in scope. Real isolated labs are RC5–RC6 on the roadmap.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <div className="flex flex-col gap-6 lg:col-span-2">
          <figure className="overflow-hidden rounded-3xl border border-violet-400/30">
            <img src={hackbotUrl} alt="Hackbot — an AI hunting bot sealed inside a glowing sandbox cube" className="aspect-square w-full object-cover" />
            <figcaption className="mono bg-[var(--surface)] px-4 py-3 text-xs text-[var(--muted)]">hackbot · simulation only · scope-labelled to joined challenges</figcaption>
          </figure>
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5" aria-label="Hackbot models">
            <h2 className="font-bold">Models <span className="mono text-xs font-normal text-[var(--muted)]">(simulated roles)</span></h2>
            <div className="mt-3 space-y-2">
              {MODELS.map(([name, desc]) => (
                <button key={name} onClick={() => setModels(m => ({ ...m, [name]: !m[name] }))} aria-pressed={!!models[name]}
                  className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left transition ${models[name] ? "border-emerald-400/50 bg-emerald-500/5" : "border-[var(--line)] opacity-60 hover:opacity-90"}`}>
                  <span className={`grid h-6 w-11 shrink-0 items-center rounded-full px-1 ${models[name] ? "justify-end bg-[var(--emerald)]" : "justify-start bg-white/15"}`}>
                    <span className="h-4 w-4 rounded-full" style={{ background: models[name] ? "#04120a" : "#cbd5e1" }} />
                  </span>
                  <span><span className="block text-sm font-bold">{name}</span><span className="block text-xs text-[var(--muted)]">{desc}</span></span>
                </button>
              ))}
            </div>
            <label className="mt-4 block text-sm font-semibold">Target (joined challenges only)
              {joinedList.length ? (
                <select value={target?.id || ""} onChange={e => setTargetId(e.target.value)} className="mt-1.5 w-full rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm">
                  {joinedList.map((c: Challenge) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              ) : <span className="mt-1.5 block rounded-xl border border-amber-400/40 bg-amber-500/10 px-4 py-3 text-sm font-normal text-amber-200">No joined challenges yet — Hackbot has nothing in scope.</span>}
            </label>
            {joinedList.length
              ? <button onClick={run} disabled={running} className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--violet2)] px-6 py-4 font-bold text-white transition hover:brightness-125 disabled:opacity-50">
                  <Play size={18} /> {running ? "Running simulation…" : "Run simulation"}
                </button>
              : <button onClick={goChallenges} className="mt-4 w-full rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black hover:brightness-110">Join a challenge first</button>}
          </section>
        </div>
        <div className="lg:col-span-3">
          <section className="overflow-hidden rounded-3xl border border-[var(--line)] bg-black" aria-label="Hackbot terminal">
            <div className="flex items-center gap-2 border-b border-[var(--line)] px-4 py-3">
              <span className="h-3 w-3 rounded-full bg-rose-500/80" /><span className="h-3 w-3 rounded-full bg-amber-400/80" /><span className="h-3 w-3 rounded-full bg-emerald-400/80" />
              <span className="mono ml-2 flex items-center gap-1.5 text-xs text-[var(--muted)]"><Terminal size={13} /> hackbot@simulation: ~/arena</span>
              <span className="mono ml-auto text-xs text-[var(--emerald)]">{progress}%</span>
            </div>
            <div className="h-1.5 bg-white/10"><div className="h-full bg-gradient-to-r from-[var(--emerald)] to-[var(--violet)] transition-all duration-500" style={{ width: progress + "%" }} /></div>
            <div className="mono min-h-64 p-4 text-[13px] leading-relaxed text-emerald-200/90 sm:p-5" aria-live="polite">
              {logs.length === 0 && <p className="text-[var(--muted)]">$ awaiting run — pick a joined target and hit “Run simulation”<span className="blink">▌</span></p>}
              {logs.map((l, i) => <p key={i} className="ticker-in break-all">{l}</p>)}
              {running && <p><span className="blink">▌</span></p>}
            </div>
          </section>
          {findings.length > 0 && (
            <section className="mt-6" aria-label="Candidate findings">
              <h2 className="flex flex-wrap items-center gap-2 text-xl font-bold"><Sparkles size={19} className="text-[var(--violet)]" /> Candidate findings <DemoBadge>Simulated · unverified</DemoBadge></h2>
              <p className="mt-1 text-sm text-[var(--muted)]">Not evidence. Replay each one yourself inside the authorized scope before sealing a report.</p>
              <ul className="mt-4 space-y-3">
                {findings.map((f, i) => (
                  <li key={i} className="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
                    <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(f.sev)}`}>{f.sev.toUpperCase()}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-semibold [overflow-wrap:anywhere]">{f.title}</span>
                      <span className="mono block text-xs text-[var(--muted)]">{f.endpoint} · {f.conf} — verify in scope</span>
                    </span>
                    <button onClick={() => onSend(f)} className="flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110">
                      <Send size={14} /> Send to Submit
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

/* ================= PROOFVERIFY ================= */
function ProofVerify({ submissions }: any) {
  const [input, setInput] = useState("");
  const [hashInput, setHashInput] = useState("");
  const [result, setResult] = useState<any>(null);
  async function verify() {
    let payload = input.trim(); let expected = hashInput.trim().toLowerCase();
    try {
      const parsed = JSON.parse(payload);
      if (parsed && typeof parsed === "object" && (parsed.payload || parsed.hash)) {
        expected = (parsed.hash || expected || "").toLowerCase();
        payload = typeof parsed.payload === "string" ? parsed.payload : JSON.stringify(parsed.payload ?? "");
      }
    } catch { /* raw payload text */ }
    if (!payload || !expected) { setResult({ ok: false, msg: "Paste a receipt JSON (with hash + payload), or enter both the payload and its SHA-256 hash." }); return; }
    try {
      const computed = await sha256(payload);
      setResult(computed === expected
        ? { ok: true, computed, msg: "Verified — the payload hashes exactly to the sealed receipt. Any edit to the payload would change this hash." }
        : { ok: false, computed, msg: "Tampered / mismatch — the payload does not hash to the claimed receipt. Do not trust this copy." });
    } catch { setResult({ ok: false, msg: "SHA-256 is unavailable in this browser context." }); }
  }
  const inputCls = "w-full rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm placeholder:text-[var(--muted)]";
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">ProofVerify</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Independently recompute a sealed receipt's SHA-256 in your browser. Proof over promises: don't trust the claim, check the hash.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Verify a receipt">
          <label className="block text-sm font-semibold">Receipt JSON or raw payload
            <textarea value={input} onChange={e => setInput(e.target.value)} rows={7}
              placeholder={'{"hash":"9f2ac4…","payload":"{\\"title\\":…}"}  — or paste the raw payload text'}
              className={`${inputCls} mono mt-1.5 text-xs`} />
          </label>
          <label className="mt-4 block text-sm font-semibold">Expected SHA-256 hash <span className="font-normal text-[var(--muted)]">(optional if the JSON includes it)</span>
            <input value={hashInput} onChange={e => setHashInput(e.target.value)} placeholder="64 hex characters" className={`${inputCls} mono mt-1.5`} />
          </label>
          <button onClick={verify} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black hover:brightness-110">
            <Fingerprint size={18} /> Recompute &amp; verify
          </button>
          {result && (
            <div className={`mt-5 rounded-2xl border px-5 py-4 ${result.ok ? "border-emerald-400/60 bg-emerald-500/10" : "border-rose-400/60 bg-rose-500/10"}`} role="status">
              <p className={`flex items-center gap-2 text-xl font-extrabold ${result.ok ? "text-emerald-300" : "text-rose-300"}`}>
                {result.ok ? <><ShieldCheck size={22} /> Verified</> : <><AlertTriangle size={22} /> Tampered / mismatch</>}
              </p>
              <p className="mt-1.5 text-sm text-white/85">{result.msg}</p>
              {result.computed && <p className="mono mt-2 break-all text-xs text-[var(--muted)]">computed sha256: <span className="text-emerald-300">{result.computed}</span></p>}
            </div>
          )}
          {submissions.length > 0 && (
            <div className="mt-6">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--muted)]">Load one of my sealed receipts</h2>
              <ul className="mt-2.5 space-y-2">
                {submissions.slice(0, 5).map((s: Submission) => (
                  <li key={s.id || s.hash}>
                    <button onClick={() => { setInput(JSON.stringify({ hash: s.hash, payload: s.payload || "" })); setHashInput(s.hash); setResult(null); }}
                      className="flex w-full flex-wrap items-center gap-2 rounded-xl border border-[var(--line)] px-4 py-3 text-left text-sm hover:border-emerald-400/50">
                      <Eye size={15} className="shrink-0 text-[var(--emerald)]" />
                      <span className="min-w-0 flex-1 font-semibold [overflow-wrap:anywhere]">{s.title}</span>
                      <span className="mono text-xs text-[var(--muted)]">{String(s.hash).slice(0, 12)}…</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
        <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6 lg:col-span-2" aria-label="How proof works">
          <h2 className="text-lg font-bold">What this proves — and what it doesn't</h2>
          <ul className="mt-3 space-y-2.5 text-sm text-[var(--muted)]">
            <li className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-[var(--emerald)]" /><span><b className="text-white/90">Integrity:</b> the payload is byte-identical to what was sealed.</span></li>
            <li className="flex gap-2"><X size={16} className="mt-0.5 shrink-0 text-rose-300" /><span><b className="text-white/90">Not authorship or time:</b> a browser hash has no signature and the timestamp is the client clock (audit A06/A07).</span></li>
            <li className="flex gap-2"><ShieldCheck size={16} className="mt-0.5 shrink-0 text-[var(--violet)]" /><span><b className="text-white/90">Standalone core:</b> the server countersigns each receipt and links it into a hash chain, so ordering and tampering are independently checkable.</span></li>
            <li className="flex gap-2"><Timer size={16} className="mt-0.5 shrink-0 text-[var(--violet)]" /><span><b className="text-white/90">RC4 hardening:</b> Ed25519 signatures + RFC 3161 trusted timestamps are the roadmap step that makes receipts fully independently verifiable.</span></li>
          </ul>
        </section>
      </div>
    </div>
  );
}

/* ================= CVSS STUDIO ================= */
const CVSS_PRESETS: [string, string, CvssMetrics][] = [
  ["Remote Code Execution", "9.8 Critical", { AV: "N", AC: "L", PR: "N", UI: "N", S: "U", C: "H", I: "H", A: "H" }],
  ["Reflected XSS", "6.1 Medium", { AV: "N", AC: "L", PR: "N", UI: "R", S: "C", C: "L", I: "L", A: "N" }],
  ["IDOR (read others' data)", "6.5 Medium", { AV: "N", AC: "L", PR: "L", UI: "N", S: "U", C: "H", I: "N", A: "N" }],
  ["SSRF to metadata", "9.1 Critical", { AV: "N", AC: "L", PR: "N", UI: "N", S: "C", C: "H", I: "N", A: "N" }],
  ["Stored XSS", "5.4 Medium", { AV: "N", AC: "L", PR: "L", UI: "R", S: "U", C: "L", I: "L", A: "N" }],
];
function CvssStudio() {
  const [metrics, setMetrics] = useState<CvssMetrics>(CVSS_DEFAULT);
  const { score, vector, severity } = cvss31(metrics);
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">CVSS Studio</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Standalone official CVSS 3.1 base-score calculator — the same formula the Submit form uses (audit A11). Build a vector, copy it into your report.</p>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="CVSS presets">
        {CVSS_PRESETS.map(([name, label, m]) => (
          <button key={name} onClick={() => setMetrics(m)}
            className={`rounded-full px-4 py-2 text-sm font-semibold transition ${JSON.stringify(metrics) === JSON.stringify(m) ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
            {name} · <span className="mono">{label}</span>
          </button>
        ))}
      </div>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="CVSS vector builder">
          <CvssPicker metrics={metrics} setMetrics={setMetrics} />
        </section>
        <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6 lg:col-span-2" aria-label="Copyable vector">
          <h2 className="text-lg font-bold">Your vector</h2>
          <p className="mono mt-3 text-5xl font-extrabold">{score.toFixed(1)} <span className={`align-middle text-sm ${sevColor(severity)} mono rounded-full border px-2.5 py-1 font-bold`}>{severity.toUpperCase()}</span></p>
          <div className="mt-4"><CopyBlock label="Copyable CVSS 3.1 vector string" cmd={vector} /></div>
          <p className="mt-4 text-sm leading-relaxed text-[var(--muted)]">
            Base metrics only — temporal and environmental scoring, and CVSS 4.0, are roadmap items. Severity bands: None 0.0 · Low 0.1–3.9 · Medium 4.0–6.9 · High 7.0–8.9 · Critical 9.0–10.0.
          </p>
        </section>
      </div>
    </div>
  );
}

/* ================= REWARD LEDGER ================= */
function RewardLedger({ ledger }: any) {
  const totalAmount = ledger.reduce((a: number, e: any) => a + (e.amount || 0), 0);
  const totalPoints = ledger.reduce((a: number, e: any) => a + (e.points || 0), 0);
  const perHunter = useMemo(() => {
    const m: Record<string, { amount: number; points: number; entries: number }> = {};
    ledger.forEach((e: any) => {
      const h = e.hunter || "Unknown";
      m[h] = m[h] || { amount: 0, points: 0, entries: 0 };
      m[h].amount += e.amount || 0; m[h].points += e.points || 0; m[h].entries += 1;
    });
    return Object.entries(m).sort((a, b) => b[1].amount - a[1].amount);
  }, [ledger]);
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">RewardLedger</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Auditable reward accounting (A09/A14): every validated triage decision and sponsor payout release writes one idempotent entry here. Earnings below are derived from the ledger — not seeded. No real money moves in this prototype.</p>
      <dl className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4" aria-label="Ledger totals">
        {[["Ledger entries", String(ledger.length)], ["Total awarded", inr(totalAmount)], ["Total points", totalPoints.toLocaleString()], ["Hunters paid", String(perHunter.length)]].map(([l, v]) => (
          <div key={l} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
            <dt className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{l}</dt>
            <dd className="mono mt-1 break-words text-lg font-extrabold text-[var(--emerald)]">{v}</dd>
          </div>
        ))}
      </dl>
      {ledger.length === 0 ? (
        <p className="mt-8 rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-6 text-[var(--muted)]">No ledger entries yet — validate a pending report in Triage (Judge demo role) or release a sponsor payout, and the entry lands here.</p>
      ) : (
        <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
          <section className="lg:col-span-3" aria-label="Ledger entries">
            <h2 className="text-xl font-bold">Entries</h2>
            <ul className="mt-3 space-y-3">
              {ledger.map((e: any) => (
                <li key={e.sourceId} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="mono rounded-full bg-violet-500/15 px-2.5 py-1 text-[11px] font-bold text-violet-300">{e.kind}</span>
                    <span className="mono ml-auto font-extrabold text-[var(--emerald)]">{inr(e.amount || 0)}{e.points ? ` · +${e.points} pts` : ""}</span>
                  </div>
                  <p className="mt-2 font-semibold [overflow-wrap:anywhere]">{e.title}</p>
                  <p className="mono mt-1 text-xs text-[var(--muted)]">{e.hunter} · {e.ts ? new Date(e.ts).toLocaleString() : ""} · id {e.sourceId}</p>
                </li>
              ))}
            </ul>
          </section>
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 lg:col-span-2" aria-label="Per-hunter earnings from ledger">
            <h2 className="text-lg font-bold">Per-hunter earnings <span className="mono text-xs font-normal text-[var(--muted)]">(derived from ledger)</span></h2>
            <ul className="mt-3 divide-y divide-[var(--line)]">
              {perHunter.map(([h, v]) => (
                <li key={h} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                  <span className="min-w-0 flex-1 font-semibold [overflow-wrap:anywhere]">{h}</span>
                  <span className="mono text-xs text-[var(--muted)]">{v.entries} entr{v.entries === 1 ? "y" : "ies"} · {v.points} pts</span>
                  <span className="mono font-bold text-[var(--emerald)]">{inr(v.amount)}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}

/* ================= REMEDIATION ================= */
const FIX_STATES = ["Open", "Fix Submitted", "Retest", "Closed"];
function validatedItems(submissions: Submission[], decisions: Record<string, any>): TriageItem[] {
  const mine: TriageItem[] = submissions.filter(s => !s.pendingSave).map((s, i) => ({
    id: "mine-" + (s.id || s.hash || i), title: s.title, hunter: s.hunter || "You", challenge: s.challengeName,
    severity: s.severity, score: s.score, status: "Pending", bounty: 0, note: "", mine: true, receiptHash: s.hash,
  }));
  return [...mine, ...SEED_TRIAGE]
    .map(t => decisions[t.id] ? { ...t, status: decisions[t.id].status, bounty: decisions[t.id].bounty } : t)
    .filter(t => t.status === "Validated" || t.status === "Critical");
}
function RemediationHub({ submissions, decisions, remediation, onAdvance, remReceipts = [], onSaveReceipt }: any) {
  const items = validatedItems(submissions, decisions);
  const [commit, setCommit] = useState<Record<string, string>>({});
  const [regression, setRegression] = useState<Record<string, string>>({});
  const [remErr, setRemErr] = useState<Record<string, string>>({});
  async function makeReceipt(t: TriageItem) {
    const sha = (commit[t.id] || "").trim().toLowerCase();
    if (!/^[0-9a-f]{7,40}$/.test(sha)) { setRemErr(p => ({ ...p, [t.id]: "Fix commit SHA must be 7–40 hex characters (e.g. a1b2c3d or a full 40-char SHA)." })); return; }
    setRemErr(p => ({ ...p, [t.id]: "" }));
    const body: any = {
      itemId: t.id, title: t.title, original_receipt_hash: t.receiptHash || `seeded-demo-${t.id}`,
      fix_commit_sha: sha, regression_result: regression[t.id] || "not run",
      remediation_status: remediation[t.id]?.status || "Open", ts: new Date().toISOString(),
    };
    body.remediation_receipt_hash = await sha256(canonical(body));
    if (onSaveReceipt) await onSaveReceipt(body);
  }
  const counts = FIX_STATES.map(s => items.filter(t => (remediation[t.id]?.status || "Open") === s).length);
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">RemediationHub</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Fix tracking for validated bugs: Open → Fix Submitted → Retest → Closed. Status advances persist in app records. Regression evidence and sponsor sign-off are standalone-core features.</p>
      <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4" aria-label="Remediation counts">
        {FIX_STATES.map((s, i) => (
          <div key={s} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
            <p className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{s}</p>
            <p className="mono mt-1 text-2xl font-extrabold text-[var(--emerald)]">{counts[i]}</p>
          </div>
        ))}
      </div>
      {items.length === 0
        ? <p className="mt-8 text-[var(--muted)]">No validated bugs yet — validate one in Triage and it appears here for fix tracking.</p>
        : <ul className="mt-6 space-y-3">
            {items.map(t => {
              const status = remediation[t.id]?.status || "Open";
              const idx = FIX_STATES.indexOf(status);
              return (
                <li key={t.id} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${statusColor(status)}`}>{status.toUpperCase()}</span>
                    <span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${sevColor(t.severity)}`}>{t.severity.toUpperCase()} · {Number(t.score).toFixed(1)}</span>
                    {t.bounty > 0 && <span className="mono ml-auto text-sm font-bold text-[var(--emerald)]">{inr(t.bounty)}</span>}
                  </div>
                  <h2 className="mt-2.5 text-lg font-bold leading-snug [overflow-wrap:anywhere]">{t.title}</h2>
                  <p className="mono mt-1 text-xs text-[var(--muted)]">{t.hunter} · {t.challenge}</p>
                  <ol className="mt-4 grid grid-cols-4 gap-1" aria-label={`Fix progress: ${status}`}>
                    {FIX_STATES.map((s, i) => (
                      <li key={s} className="min-w-0">
                        <div className={`h-1.5 rounded-full ${i <= idx ? "bg-[var(--emerald)]" : "bg-white/10"}`} />
                        <p className={`mt-1.5 truncate text-[11px] font-semibold sm:text-xs ${i === idx ? "text-[var(--emerald)]" : "text-[var(--muted)]"}`}>{s}</p>
                      </li>
                    ))}
                  </ol>
                  {idx < FIX_STATES.length - 1 && (
                    <button onClick={() => onAdvance(t, FIX_STATES[idx + 1])}
                      className="mt-4 flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-5 py-2.5 text-sm font-bold text-black hover:brightness-110">
                      <Wrench size={15} /> Advance to {FIX_STATES[idx + 1]}
                    </button>
                  )}
                  <div className="mt-5 rounded-2xl border border-violet-400/30 bg-violet-500/5 p-4">
                    <h3 className="flex items-center gap-2 text-sm font-bold"><GitBranch size={15} className="text-[var(--violet)]" /> Commit-bound remediation receipt <span className="mono text-[11px] font-normal text-[var(--muted)]">G07</span></h3>
                    <p className="mono mt-1.5 break-all text-[11px] text-[var(--muted)]">original receipt: {t.receiptHash || `seeded-demo-${t.id} (seeded item, no real receipt hash)`}</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <label className="min-w-0 flex-1 text-xs font-semibold">Fix commit SHA
                        <input value={commit[t.id] || ""} onChange={e => setCommit(p => ({ ...p, [t.id]: e.target.value }))} placeholder="e.g. a1b2c3d4e5f6…"
                          className="mono mt-1 w-full rounded-xl border border-[var(--line)] bg-black/40 px-3.5 py-2.5 text-sm placeholder:text-[var(--muted)]" /></label>
                      <label className="text-xs font-semibold">Regression result
                        <select value={regression[t.id] || "not run"} onChange={e => setRegression(p => ({ ...p, [t.id]: e.target.value }))}
                          className="mt-1 block rounded-xl border border-[var(--line)] bg-black/40 px-3.5 py-2.5 text-sm">
                          {["passed", "failed", "not run"].map(r => <option key={r}>{r}</option>)}
                        </select></label>
                      <button onClick={() => makeReceipt(t)} className="mt-auto flex items-center gap-1.5 rounded-xl bg-[var(--violet2)] px-4 py-2.5 text-sm font-bold text-white hover:brightness-125">
                        <Link2 size={14} /> Generate remediation receipt</button>
                    </div>
                    {remErr[t.id] && <p className="mt-2 text-sm text-rose-300" role="alert">{remErr[t.id]}</p>}
                    {remReceipts.filter((r: any) => r.itemId === t.id).map((r: any) => (
                      <p key={r.remediation_receipt_hash} className="mono mt-3 break-all rounded-lg bg-black/40 px-3 py-2 text-[11px] leading-relaxed text-emerald-200/90">
                        commit {r.fix_commit_sha} · regression {r.regression_result}{r.pendingSave ? " · Pending Save" : ""}<br />remediation_receipt_hash {r.remediation_receipt_hash}</p>
                    ))}
                  </div>
                </li>
              );
            })}
          </ul>}
    </div>
  );
}

/* ================= ACADEMY + SKILL PASSPORT ================= */
const ACADEMY: { track: Track; lessons: string[] }[] = [
  { track: "Web", lessons: ["XSS contexts & output encoding", "IDOR and broken access control", "CSRF & SameSite cookies", "SSRF defence in depth"] },
  { track: "API", lessons: ["OAuth 2.0 grant pitfalls", "JWT validation done right", "Rate limiting & race conditions", "Mass assignment & BOLA"] },
  { track: "AI/LLM", lessons: ["Prompt injection taxonomy", "Tool-call authorization", "RAG data-leak patterns", "Agent sandboxing basics"] },
  { track: "Cloud", lessons: ["IAM least privilege", "Storage bucket exposure", "Metadata service hardening", "Privilege escalation paths"] },
  { track: "Mobile", lessons: ["Deep-link hijacking", "Insecure local storage", "Certificate pinning trade-offs", "IPC & exported components"] },
  { track: "Smart Contract", lessons: ["Reentrancy patterns", "Access control in contracts", "Oracle manipulation", "Upgradeability risks"] },
];
function Academy({ academy, onToggle, submissions, decisions, team, ledger }: any) {
  const total = ACADEMY.reduce((a, p) => a + p.lessons.length, 0);
  const done = ACADEMY.reduce((a, p) => a + p.lessons.filter(l => academy[`${p.track}:${l}`]?.done).length, 0);
  const pct = Math.round((done / total) * 100);
  const validatedCount = Object.values(decisions).filter((d: any) => d.status === "Validated" || d.status === "Critical").length;
  const criticals = submissions.filter((s: Submission) => s.severity === "Critical").length
    + Object.values(decisions).filter((d: any) => d.status === "Critical").length;
  const badges: [string, string, boolean][] = [
    ["First Seal", "Seal your first report", submissions.length >= 1],
    ["Validated Hunter", "A judge validates a bug", validatedCount >= 1 || ledger.some((e: any) => e.kind === "Validated triage")],
    ["Critical Eye", "Seal or validate a Critical", criticals >= 1],
    ["Academy Scholar", "50% of learning paths", pct >= 50],
    ["Track Specialist", "Finish one full track", ACADEMY.some(p => p.lessons.every(l => academy[`${p.track}:${l}`]?.done))],
    ["Proof Keeper", "3+ sealed receipts", submissions.length >= 3],
  ];
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">CyberAcademy</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Structured learning paths by track — defensive, authorized-testing focused. Progress checkboxes persist and feed your SkillPassport.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <div className="grid gap-4 sm:grid-cols-2 lg:col-span-3">
          {ACADEMY.map(p => {
            const pd = p.lessons.filter(l => academy[`${p.track}:${l}`]?.done).length;
            return (
              <section key={p.track} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5" aria-label={`${p.track} learning path`}>
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-bold">{p.track}</h2>
                  <span className="mono text-xs text-[var(--muted)]">{pd}/{p.lessons.length}</span>
                </div>
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/10">
                  <div className="h-full rounded-full bg-gradient-to-r from-[var(--emerald)] to-[var(--violet)] transition-all" style={{ width: (pd / p.lessons.length) * 100 + "%" }} />
                </div>
                <ul className="mt-3.5 space-y-2">
                  {p.lessons.map(l => {
                    const id = `${p.track}:${l}`;
                    const isDone = !!academy[id]?.done;
                    return (
                      <li key={l}>
                        <label className={`flex cursor-pointer items-start gap-2.5 rounded-xl border px-3.5 py-2.5 text-sm transition ${isDone ? "border-emerald-400/50 bg-emerald-500/5" : "border-[var(--line)] hover:border-emerald-400/35"}`}>
                          <input type="checkbox" checked={isDone} onChange={() => onToggle(id)} className="mt-0.5 h-4 w-4 shrink-0 accent-emerald-400" />
                          <span className={isDone ? "text-emerald-200" : ""}>{l}</span>
                        </label>
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}
        </div>
        <section className="overflow-hidden rounded-3xl border border-violet-400/40 lg:col-span-2" aria-label="SkillPassport credential preview">
          <div className="bg-gradient-to-br from-violet-600/35 via-[var(--surface)] to-emerald-500/15 p-5 sm:p-6">
            <p className="mono flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-violet-300"><Award size={14} /> SkillPassport · portable credential preview</p>
            <h2 className="mt-3 text-2xl font-extrabold [overflow-wrap:anywhere]">{team ? `Team ${team.name}` : "Solo Hunter"}</h2>
            <p className="mono mt-1 text-xs text-[var(--muted)]">Bugython Ultimate 3.0 MAX · prototype credential — signed issuance is standalone-core / RC8</p>
            <dl className="mono mt-5 grid grid-cols-3 gap-3 text-center">
              {[[String(submissions.length), "sealed"], [String(validatedCount), "validated"], [String(criticals), "criticals"]].map(([v, l]) => (
                <div key={l} className="rounded-xl bg-black/40 px-2 py-3"><dd className="text-xl font-extrabold text-[var(--emerald)]">{v}</dd><dt className="text-[10px] uppercase tracking-wider text-[var(--muted)]">{l}</dt></div>
              ))}
            </dl>
            <div className="mt-4">
              <div className="mono flex justify-between text-xs text-[var(--muted)]"><span>Academy progress</span><span className="text-emerald-300">{done}/{total} · {pct}%</span></div>
              <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-white/10">
                <div className="h-full rounded-full bg-gradient-to-r from-[var(--emerald)] to-[var(--violet)] transition-all" style={{ width: pct + "%" }} />
              </div>
            </div>
            <ul className="mt-5 grid grid-cols-2 gap-2">
              {badges.map(([name, desc, unlocked]) => (
                <li key={name} className={`rounded-xl border px-3.5 py-3 ${unlocked ? "border-amber-400/60 bg-amber-400/10" : "border-[var(--line)] bg-black/30 opacity-55"}`}>
                  <p className="flex items-center gap-1.5 text-sm font-bold">{unlocked ? "🏅" : "🔒"} {name}</p>
                  <p className="mt-0.5 text-xs text-[var(--muted)]">{desc}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>
    </div>
  );
}

/* ================= SPONSOR ================= */
const SEV_ALLOC: [string, number][] = [["Critical", 250000], ["High", 85000], ["Medium", 30000], ["Low", 8000]];
const sprintStatusColor = (s: string) => s === "Live" ? "bg-emerald-500/15 text-emerald-300 border-emerald-400/40" : s === "Paused" ? "bg-rose-500/15 text-rose-300 border-rose-400/40" : s === "Triage" ? "bg-amber-500/15 text-amber-300 border-amber-400/40" : s === "Paid" ? "bg-violet-500/15 text-violet-300 border-violet-400/40" : "bg-white/5 text-[var(--muted)] border-white/15";
function Sponsor({ sprints, payoutQueue, onLaunch, onTogglePause, onRelease, onApprovePayout, goTriage, goChallenges, role }: any) {
  const [f, setF] = useState({ sponsor: "", title: "", target: "", track: "Web", duration: "48h Sprint", pool: 1000000, maxHunters: 300, visibility: "Public" });
  const [alloc, setAlloc] = useState<Record<string, number>>({ Critical: 50, High: 30, Medium: 15, Low: 5 });
  const [err, setErr] = useState("");
  const [locking, setLocking] = useState("");
  const [receipt, setReceipt] = useState<SponsorSprint | null>(null);
  const set = (k: string) => (e: any) => setF(p => ({ ...p, [k]: e.target.value }));
  const pool = Math.min(5000000, Math.max(50000, Number(f.pool) || 50000));
  const fee = Math.round(pool * 0.08);
  const totalLock = pool + fee;
  const allocTotal = SEV_ALLOC.reduce((a, [s]) => a + (alloc[s] || 0), 0);
  const estBugs = SEV_ALLOC.map(([s, typical]) => Math.floor((pool * (alloc[s] || 0)) / 100 / typical));
  const escrowLocked = sprints.reduce((a: number, s: SponsorSprint) => a + s.escrowRemaining, 0);
  const paidOut = sprints.reduce((a: number, s: SponsorSprint) => a + s.paidOut, 0);
  const validated = sprints.reduce((a: number, s: SponsorSprint) => a + s.validated, 0);
  const crits = sprints.reduce((a: number, s: SponsorSprint) => a + s.criticals, 0);
  const avgFirst = crits ? sprints.reduce((a: number, s: SponsorSprint) => a + (s.avgFirstCriticalHrs || 0) * s.criticals, 0) / crits : 0;
  const stats: [string, string][] = [
    ["Escrow Locked", inr(escrowLocked)], ["Paid Out", inr(paidOut)],
    ["Active Sprints", String(sprints.filter((s: SponsorSprint) => s.status === "Live").length)],
    ["Validated Bugs", String(validated)], ["Avg Time to First Critical", avgFirst ? `${avgFirst.toFixed(1)}h` : "—"],
    ["Cost per Validated Bug", validated ? inr(Math.round(paidOut / validated)) : "—"],
  ];
  function normalize() {
    if (!allocTotal) { setAlloc({ Critical: 50, High: 30, Medium: 15, Low: 5 }); return; }
    const next: Record<string, number> = {};
    let used = 0;
    SEV_ALLOC.forEach(([s], i) => {
      if (i === SEV_ALLOC.length - 1) next[s] = 100 - used;
      else { next[s] = Math.round(((alloc[s] || 0) / allocTotal) * 100); used += next[s]; }
    });
    setAlloc(next);
  }
  async function launch(e: any) {
    e.preventDefault();
    if (!f.sponsor.trim() || !f.title.trim() || !f.target.trim()) { setErr("Add sponsor name, sprint title, and the in-scope sandbox target."); return; }
    if (allocTotal !== 100) { setErr(`Severity allocation is ${allocTotal}% — normalize it to 100% before locking escrow.`); return; }
    setErr(""); setReceipt(null);
    setLocking(`Locking ${inr(totalLock)} in escrow (simulated — no real funds move in this prototype)…`);
    await new Promise(r => setTimeout(r, 1000));
    const ts = new Date().toISOString();
    const escrowId = "ESC-" + randomCode(5);
    let hash = "";
    try { hash = await sha256(`${f.sponsor.trim()}|${f.title.trim()}|${pool}|${ts}`); } catch { hash = "unavailable-in-this-browser"; }
    const sprint: SponsorSprint = { sid: "sprint-" + Date.now().toString(36), sponsor: f.sponsor.trim(), title: f.title.trim(), target: f.target.trim(),
      track: f.track as Track, duration: f.duration, pool, fee, totalLock, maxHunters: Math.max(10, Number(f.maxHunters) || 300),
      visibility: f.visibility, allocation: { ...alloc }, status: "Live", submissions: 0, validated: 0, criticals: 0,
      escrowLocked: totalLock, paidOut: 0, escrowRemaining: pool, releasable: 0, escrowId, hash, ts, launched: true };
    setLocking("");
    await onLaunch(sprint);
    setReceipt(sprint);
    setF(p => ({ ...p, title: "", target: "" }));
  }
  const inputCls = "w-full rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm placeholder:text-[var(--muted)]";
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Sponsor Dashboard <DemoBadge>Demo escrow · no real payouts</DemoBadge></h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Launch a Bugython against your in-scope sandbox target. The prize pool locks in escrow up front and releases only on validated triage, writing a RewardLedger entry each time. {role !== "Sponsor" && <span className="text-violet-300">You are in {role} demo role — switch to Sponsor in the header to mirror the sponsor workflow.</span>}</p>
      <dl className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" aria-label="Sponsor stats">
        {stats.map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
            <dt className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{label}</dt>
            <dd className="mono mt-1 break-words text-lg font-extrabold text-[var(--emerald)]">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <form onSubmit={launch} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Launch a Bugython">
          <h2 className="flex items-center gap-2 text-xl font-bold"><Landmark size={20} className="text-[var(--emerald)]" /> Launch a Bugython</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-semibold">Sponsor / company name
              <input value={f.sponsor} onChange={set("sponsor")} placeholder="e.g. FinEdge" className={`${inputCls} mt-1.5`} /></label>
            <label className="block text-sm font-semibold">Sprint title
              <input value={f.title} onChange={set("title")} placeholder="e.g. Payments API Sprint" className={`${inputCls} mt-1.5`} /></label>
          </div>
          <label className="mt-4 block text-sm font-semibold">In-scope target (sandbox / simulated only)
            <input value={f.target} onChange={set("target")} placeholder="api.sandbox.yourco.test · /v1/payments, /v1/refunds" className={`${inputCls} mono mt-1.5`} />
            <span className="mt-1 block text-xs font-normal text-[var(--muted)]">Authorized testing only — point hunters at a sandbox or simulated tenant, never production or real user data.</span></label>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <label className="block text-sm font-semibold">Track
              <select value={f.track} onChange={set("track")} className={`${inputCls} mt-1.5`}>
                {TRACKS.slice(1).map(t => <option key={t}>{t}</option>)}
              </select></label>
            <label className="block text-sm font-semibold">Duration
              <select value={f.duration} onChange={set("duration")} className={`${inputCls} mt-1.5`}>
                {["Flash 4h", "48h Sprint", "7-Day Hunt"].map(d => <option key={d}>{d}</option>)}
              </select></label>
            <label className="block text-sm font-semibold">Max hunters
              <input type="number" min={10} max={5000} value={f.maxHunters} onChange={e => setF(p => ({ ...p, maxHunters: Number(e.target.value) }))} className={`${inputCls} mono mt-1.5`} /></label>
          </div>
          <div className="mt-5">
            <div className="flex flex-wrap items-end justify-between gap-2">
              <label htmlFor="pool-slider" className="text-sm font-semibold">Prize pool</label>
              <label className="mono flex items-center gap-1 text-sm">₹
                <input aria-label="Prize pool in rupees" type="number" min={50000} max={5000000} step={10000} value={f.pool}
                  onChange={e => setF(p => ({ ...p, pool: Number(e.target.value) }))}
                  className="w-32 rounded-lg border border-[var(--line)] bg-black/40 px-2.5 py-1.5 text-right font-bold text-[var(--emerald)]" /></label>
            </div>
            <input id="pool-slider" type="range" min={50000} max={5000000} step={10000} value={pool}
              onChange={e => setF(p => ({ ...p, pool: Number(e.target.value) }))} className="mt-2 w-full" />
            <div className="mono flex justify-between text-[11px] text-[var(--muted)]"><span>₹50,000</span><span>{inr(pool)}</span><span>₹50,00,000</span></div>
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <span className="text-sm font-semibold" id="visibility-label">Visibility</span>
            <div className="flex rounded-full border border-[var(--line)] p-1" role="group" aria-labelledby="visibility-label">
              {["Public", "Invite-only"].map(v => (
                <button type="button" key={v} onClick={() => setF(p => ({ ...p, visibility: v }))} aria-pressed={f.visibility === v}
                  className={`rounded-full px-4 py-1.5 text-sm font-bold transition ${f.visibility === v ? "bg-[var(--emerald)] text-black" : "text-[var(--muted)] hover:text-white"}`}>{v}</button>
              ))}
            </div>
            <span className="text-xs text-[var(--muted)]">{f.visibility === "Public" ? "Any hunter can join from the Challenges board." : "Only hunters with your invite code can join."}</span>
          </div>
          <fieldset className="mt-6">
            <legend className="flex flex-wrap items-center gap-3 text-sm font-semibold">Severity allocation
              <span className={`mono rounded-full border px-2.5 py-0.5 text-xs font-bold ${allocTotal === 100 ? "border-emerald-400/50 text-emerald-300" : "border-rose-400/50 text-rose-300"}`}>{allocTotal}%</span>
            </legend>
            <div className="mt-3 space-y-3">
              {SEV_ALLOC.map(([sev]) => (
                <div key={sev} className="grid grid-cols-[86px_1fr_auto] items-center gap-3">
                  <label htmlFor={`alloc-${sev}`}><span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(sev)}`}>{sev.toUpperCase()}</span></label>
                  <input id={`alloc-${sev}`} type="range" min={0} max={80} step={1} value={alloc[sev]}
                    onChange={e => setAlloc(a => ({ ...a, [sev]: Number(e.target.value) }))} className="w-full" />
                  <span className="mono w-36 text-right text-xs"><b className="text-white">{alloc[sev]}%</b> <span className="text-[var(--muted)]">· {inr(Math.round(pool * alloc[sev] / 100))}</span></span>
                </div>
              ))}
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <button type="button" onClick={normalize} className="rounded-xl border border-violet-400/50 px-4 py-2 text-sm font-bold text-violet-200 hover:bg-violet-500/15">Normalize to 100%</button>
              {allocTotal !== 100 && <span className="text-xs text-rose-300">Allocation must total 100% to launch.</span>}
            </div>
          </fieldset>
          {err && <p className="mt-4 flex gap-2 rounded-xl border border-rose-400/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200" role="alert"><AlertTriangle size={16} className="shrink-0" />{err}</p>}
          {locking && <p className="mono mt-4 rounded-xl border border-amber-400/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200" role="status">{locking}<span className="blink">▌</span></p>}
          <button type="submit" disabled={!!locking} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black transition hover:brightness-110 disabled:opacity-50">
            <Lock size={18} /> {locking ? "Locking escrow…" : `Lock ${inr(totalLock)} & launch sprint`}
          </button>
        </form>
        <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6 lg:col-span-2" aria-label="Escrow calculator">
          <h2 className="flex items-center gap-2 text-lg font-bold"><Wallet size={19} className="text-[var(--violet)]" /> Escrow calculator</h2>
          <dl className="mono mt-4 space-y-2.5 text-sm">
            <div className="flex justify-between gap-3"><dt className="text-[var(--muted)]">Prize pool</dt><dd className="font-bold">{inr(pool)}</dd></div>
            <div className="flex justify-between gap-3"><dt className="text-[var(--muted)]">Platform fee (8%)</dt><dd className="font-bold">{inr(fee)}</dd></div>
            <div className="flex justify-between gap-3 border-t border-[var(--line)] pt-2.5 text-base"><dt>Total to lock in escrow</dt><dd className="font-extrabold text-[var(--emerald)]">{inr(totalLock)}</dd></div>
          </dl>
          <h3 className="mt-5 text-sm font-bold">Allocation & estimated payable bugs</h3>
          <ul className="mt-2 space-y-2">
            {SEV_ALLOC.map(([sev, typical], i) => (
              <li key={sev} className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--line)] bg-black/30 px-3.5 py-2.5 text-sm">
                <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(sev)}`}>{sev.toUpperCase()}</span>
                <span className="mono font-bold">{inr(Math.round(pool * alloc[sev] / 100))}</span>
                <span className="mono ml-auto text-xs text-[var(--muted)]">≈ {estBugs[i]} bugs @ {inr(typical)}</span>
              </li>
            ))}
          </ul>
          <p className="mono mt-3 text-sm">Estimated payable bugs <b className="text-[var(--emerald)]">≈ {estBugs.reduce((a, b) => a + b, 0)}</b> <span className="text-[var(--muted)]">at typical bounties</span></p>
          <p className="mt-4 flex gap-2 text-sm text-[var(--muted)]"><ShieldCheck size={16} className="mt-0.5 shrink-0 text-[var(--emerald)]" />
            Funds stay locked in escrow and release only on validated triage — unspent pool returns to you at sprint close.</p>
          {receipt && (
            <div className="mt-5 rounded-2xl border border-emerald-400/50 bg-emerald-500/5 p-4" aria-label="Escrow receipt">
              <h3 className="flex items-center gap-2 font-bold text-emerald-300"><Receipt size={18} /> Escrow locked (demo)</h3>
              <p className="mt-1.5 font-semibold [overflow-wrap:anywhere]">{receipt.title} · {receipt.sponsor}</p>
              <dl className="mono mt-2.5 space-y-1.5 text-xs text-[var(--muted)]">
                <div className="flex flex-wrap gap-x-2"><dt>escrow lock id</dt><dd className="font-bold text-white">{receipt.escrowId}</dd></div>
                <div className="flex flex-wrap gap-x-2"><dt>locked</dt><dd className="text-white">{inr(receipt.totalLock)} (pool {inr(receipt.pool)} + fee {inr(receipt.fee)})</dd></div>
                <div className="flex flex-wrap gap-x-2"><dt>locked at</dt><dd className="text-white">{new Date(receipt.ts).toLocaleString()}</dd></div>
                <div><dt>sha-256 escrow receipt</dt><dd className="mt-0.5 break-all text-emerald-300">{receipt.hash}</dd></div>
              </dl>
              <button onClick={goChallenges} className="mt-3.5 flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110">
                <Crosshair size={15} /> View it on Challenges
              </button>
            </div>
          )}
        </section>
      </div>
      <section className="mt-8" aria-label="My sponsored sprints">
        <h2 className="text-2xl font-bold">My Sponsored Sprints</h2>
        <ul className="mt-4 grid gap-4 lg:grid-cols-2">
          {sprints.map((s: SponsorSprint) => {
            const pct = s.pool ? Math.round((s.escrowRemaining / s.pool) * 100) : 0;
            return (
              <li key={s.sid} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${sprintStatusColor(s.status)}`}>{s.status.toUpperCase()}</span>
                  <span className="mono rounded-full bg-violet-500/15 px-2.5 py-1 text-[11px] font-bold text-violet-300">{s.track}</span>
                  <span className="mono rounded-full bg-white/5 px-2.5 py-1 text-[11px] text-[var(--muted)]">{s.duration} · {s.visibility}</span>
                  <span className="mono ml-auto text-xs text-[var(--muted)]">{s.escrowId}</span>
                </div>
                <h3 className="mt-2.5 text-lg font-bold leading-snug [overflow-wrap:anywhere]">{s.title}</h3>
                <p className="text-sm text-[var(--muted)]">{s.sponsor} · <span className="mono break-all text-xs">{s.target}</span></p>
                <dl className="mono mt-4 grid grid-cols-3 gap-3 text-center text-sm">
                  {[["Submissions", s.submissions], ["Validated", s.validated], ["Criticals", s.criticals]].map(([l, v]) => (
                    <div key={l as string} className="rounded-xl bg-black/30 px-2 py-2.5"><dd className="font-extrabold">{v}</dd><dt className="text-[10px] uppercase tracking-wider text-[var(--muted)]">{l}</dt></div>
                  ))}
                </dl>
                <dl className="mono mt-4 space-y-1.5 text-xs text-[var(--muted)]">
                  <div className="flex justify-between gap-3"><dt>Escrow locked (incl. fee)</dt><dd className="text-white">{inr(s.escrowLocked)}</dd></div>
                  <div className="flex justify-between gap-3"><dt>Paid out</dt><dd className="text-[var(--emerald)]">{inr(s.paidOut)}</dd></div>
                  <div className="flex justify-between gap-3"><dt>Escrow remaining</dt><dd className="font-bold text-white">{inr(s.escrowRemaining)}</dd></div>
                </dl>
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={`${s.title} escrow remaining`}>
                  <div className="h-full rounded-full bg-gradient-to-r from-[var(--emerald)] to-[var(--violet)] transition-all" style={{ width: pct + "%" }} />
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  {(s.status === "Live" || s.status === "Paused") && (
                    <button onClick={() => onTogglePause(s)} className="flex items-center gap-1.5 rounded-xl border border-[var(--line)] px-4 py-2.5 text-sm font-bold hover:border-amber-400/60 hover:text-amber-300">
                      {s.status === "Paused" ? <><Play size={14} /> Resume</> : <><Pause size={14} /> Pause</>}
                    </button>
                  )}
                  <button onClick={() => onRelease(s)} disabled={!s.releasable}
                    className="flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black transition enabled:hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40">
                    <Wallet size={14} /> Release Payout{s.releasable ? ` · ${inr(s.releasable)}` : ""}
                  </button>
                  <button onClick={goTriage} className="flex items-center gap-1.5 rounded-xl border border-violet-400/50 px-4 py-2.5 text-sm font-bold text-violet-200 hover:bg-violet-500/15">
                    <ShieldCheck size={14} /> View Triage
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      </section>
      <section className="mt-8 rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Payout release queue">
        <h2 className="flex flex-wrap items-center gap-2 text-xl font-bold"><Wallet size={20} className="text-[var(--emerald)]" /> Payout release queue
          <span className="mono rounded-full bg-white/5 px-2.5 py-1 text-xs text-[var(--muted)]">{payoutQueue.length} awaiting · {inr(payoutQueue.reduce((a: number, p: PayoutItem) => a + p.amount, 0))}</span></h2>
        {payoutQueue.length === 0
          ? <p className="mt-3 text-sm text-[var(--muted)]">Queue clear — every validated bug has been paid (demo ledger).</p>
          : <ul className="mt-4 divide-y divide-[var(--line)]">
              {payoutQueue.map((p: PayoutItem) => (
                <li key={p.pid} className="flex flex-wrap items-center gap-3 py-3.5">
                  <span className={`mono rounded-full border px-2 py-0.5 text-[11px] font-bold ${sevColor(p.severity)}`}>{p.severity.toUpperCase()}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold [overflow-wrap:anywhere]">{p.title}</span>
                    <span className="mono block text-xs text-[var(--muted)]">{p.hunter} · {p.sprintTitle}</span>
                  </span>
                  <span className="mono font-extrabold text-[var(--emerald)]">{inr(p.amount)}</span>
                  <button onClick={() => onApprovePayout(p)} className="flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110">
                    <Check size={14} /> Approve &amp; Release
                  </button>
                </li>
              ))}
            </ul>}
      </section>
    </div>
  );
}

/* ================= HUNTER CLIENT ================= */
function CopyBlock({ cmd, label }: { cmd: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  const ref = useRef<HTMLInputElement>(null);
  function copy() {
    if (!ref.current) return;
    ref.current.select();
    ref.current.setSelectionRange(0, cmd.length);
    try { document.execCommand("copy"); } catch { /* selection stays for manual copy */ }
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }
  return (
    <div>
      {label && <p className="mb-1 text-xs text-[var(--muted)]">{label}</p>}
      <div className="flex items-stretch gap-2">
        <input ref={ref} readOnly value={cmd} aria-label={`Command: ${cmd}`}
          className="mono min-w-0 flex-1 rounded-lg border border-[var(--line)] bg-black px-3 py-2.5 text-[13px] text-emerald-200" />
        <button onClick={copy} className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3.5 text-sm font-bold transition ${copied ? "bg-emerald-500/20 text-emerald-300" : "border border-[var(--line)] hover:border-emerald-400/60 hover:text-emerald-300"}`}>
          {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy</>}
        </button>
      </div>
    </div>
  );
}
const CLIENT_FEATURES = ["Offline SHA-256 receipt sealing", "OSRP Verifier: Ed25519 signature check (osrp.cli verify)", "ScopeGuard policy check (osrp.cli scope-check)", "Evidence Quality Gate check (osrp.cli evidence-check)", "Scope-locked Hackbot simulation", "Official CVSS 3.1 calculator (cvss)"];
const CLIENT_CARDS = [
  { os: "macOS", icon: Laptop, inside: "bugbountython.py + run-mac.command launcher (Python 3, no dependencies).",
    cmds: [["Double-click launcher, or in Terminal:", "./run-mac.command"], ["Direct:", "python3 bugbountython.py"]] },
  { os: "Windows", icon: Monitor, inside: "bugbountython.py + run-windows.bat launcher (Python 3 via the py launcher).",
    cmds: [["Double-click launcher, or in Command Prompt:", "run-windows.bat"], ["Direct:", "py bugbountython.py"]] },
  { os: "Linux", icon: Terminal, inside: "bugbountython.py + run-linux.sh launcher (Python 3, no dependencies).",
    cmds: [["Shell launcher:", "./run-linux.sh"], ["Direct:", "python3 bugbountython.py"]] },
];
const CLIENT_CMDS: Record<string, string> = {
  "bugython challenges": "  #  CHALLENGE                    TRACK    BOUNTY (₹)        ENDS\n  1  PayNest Checkout API         API      8,000–4,00,000    37h\n  2  ChatForge LLM Copilot        AI/LLM   10,000–5,00,000   19h\n  3  ShopStack Storefront         Web      3,000–1,50,000    37h",
  "bugython join": "✓ Joined PayNest Checkout API — scope locked to *.sandbox.paynest.test\n  Hackbot simulation unlocked for this target. Happy hunting.",
  "bugython hunt": "[simulation] scope-locked Hackbot demo — no real scanning\n[recon] 47 routes mapped · 6 unauthenticated (simulated)\n[fuzzer] anomaly: response size shifts when object id changes\n[planner] candidate: broken access control — verify in scope",
  "bugython cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H = 9.8 Critical\nPresets: rce 9.8 · reflected-xss 6.1 · idor 6.5\nOfficial CVSS 3.1 base score — same formula as the web arena.",
  "bugython submit": "Title: IDOR lets any user read another checkout\nSealing proof… sha256:9f2ac41bd807e6a1…\n✓ Sealed receipt saved offline — syncs to triage when you're back online.",
  "bugython verify": "Receipt sha256:9f2ac41bd807e6a1…\n✓ Hash matches sealed payload · integrity intact.\n  (Authorship/time need the server countersignature — RC4.)",
  "python3 -m osrp.cli demo": "OSRP v1 draft — generating demo receipt envelope…\n✓ payload canonicalized · receipt_hash computed\n✓ Ed25519 signature created with demo issuer key\n  (naming/trademark check pending — draft protocol)",
  "python3 -m osrp.cli verify": "Verifying OSRP receipt.json…\n✓ structure valid · receipt_hash matches canonical payload\n✓ Ed25519 signature valid for issuer key_id\n  Full signature verification happens here, not in the browser.",
  "python3 -m osrp.cli scope-check": "Evaluating target against ScopeGuard policy…\n✓ domain in allowed list · path prefix allowed · method allowed\n✓ inside active window · no prohibited action\n→ ALLOW (fail-closed: any unknown denies)",
  "python3 -m osrp.cli evidence-check": "Evidence Quality Gate…\n✓ title · scope · 2+ steps · expected/actual · evidence hash\n✓ environment · impact · CVSS vector · human verified\n→ 100/100 triage-ready",
};
function HunterClient() {
  const [cmd, setCmd] = useState("bugython cvss");
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Bugython Hunter Client <span className="text-[var(--violet)]">Ultimate 3.0 MAX</span></h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">The terminal companion for Bugython Ultimate 3.0 MAX, plus the standalone OSRP Verifier — seal receipts offline, verify OSRP envelopes including Ed25519 signatures, check scope policies and evidence quality without leaving your shell.</p>
      <p className="mt-4 flex max-w-3xl gap-2 rounded-2xl border border-amber-400/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
        <Download size={17} className="mt-0.5 shrink-0" />
        <span>The actual <b>.zip downloads</b> — <b>Bugython Ultimate 3.0 MAX</b> and the <b>OSRP Verifier</b> zips, each with <b>SHA256SUMS</b> — are provided alongside this app in chat. Grab yours there, verify the checksum, unzip, then run the command for your OS or an OSRP command below.</span>
      </p>
      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        {CLIENT_CARDS.map(({ os, icon: Icon, inside, cmds }) => (
          <article key={os} className="flex flex-col rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
            <div className="flex items-center gap-3">
              <span className="grid h-11 w-11 place-items-center rounded-xl border border-emerald-400/40 bg-emerald-500/10 text-emerald-300"><Icon size={21} /></span>
              <div>
                <h2 className="text-xl font-bold leading-none">{os}</h2>
                <p className="mono mt-1 text-xs text-[var(--muted)]">bugython-client · Bugython Ultimate 3.0 MAX + OSRP Verifier</p>
              </div>
            </div>
            <p className="mt-3.5 text-sm text-[var(--muted)]"><span className="font-semibold text-white/85">Inside the zip:</span> {inside}</p>
            <div className="mt-4 space-y-3">
              {cmds.map(([label, c]) => <CopyBlock key={c} label={label} cmd={c} />)}
            </div>
            <ul className="mt-5 space-y-2 border-t border-[var(--line)] pt-4 text-sm text-[var(--muted)]">
              {CLIENT_FEATURES.map(f => (
                <li key={f} className="flex gap-2"><Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" />{f}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>
      <section className="mt-6 overflow-hidden rounded-3xl border border-[var(--line)] bg-black" aria-label="Terminal preview">
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--line)] px-4 py-3">
          <span className="h-3 w-3 rounded-full bg-rose-500/80" /><span className="h-3 w-3 rounded-full bg-amber-400/80" /><span className="h-3 w-3 rounded-full bg-emerald-400/80" />
          <span className="mono ml-2 flex items-center gap-1.5 text-xs text-[var(--muted)]"><Terminal size={13} /> hunter@arena: ~/bugython-client</span>
          <span className="mono ml-auto text-xs text-[var(--emerald)]">3.0 MAX</span>
        </div>
        <div className="flex flex-wrap gap-2 px-4 pt-4" role="group" aria-label="Preview a command">
          {Object.keys(CLIENT_CMDS).map(c => (
            <button key={c} onClick={() => setCmd(c)} aria-pressed={cmd === c}
              className={`mono rounded-full px-3.5 py-1.5 text-xs font-bold transition ${cmd === c ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-emerald-300"}`}>{c}</button>
          ))}
        </div>
        <div className="mono overflow-x-auto p-4 text-[13px] leading-relaxed sm:p-5" aria-live="polite">
          <p className="whitespace-nowrap text-white"><span className="text-[var(--violet)]">$</span> {cmd}</p>
          <pre className="ticker-in mt-1.5 whitespace-pre text-emerald-200/90" key={cmd}>{CLIENT_CMDS[cmd]}</pre>
          <p className="mt-2 text-[var(--muted)]">$ <span className="blink">▌</span></p>
        </div>
      </section>
      <p className="mono mt-4 text-xs text-[var(--muted)]">authorized testing only · the client is scope-locked to challenges you've joined · receipts verify offline · verify zip SHA256SUMS before running</p>
    </div>
  );
}

/* ================= LEADERBOARD ================= */
function Leaderboard({ bonusPoints, team, submissions }: any) {
  const [mode, setMode] = useState<"teams" | "solo">("teams");
  const rows = [...(mode === "teams" ? TEAMS : SOLO)].sort((a, b) => b.points - a.points);
  const medals = ["🥇", "🥈", "🥉"];
  return (
    <div className="pt-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Leaderboard <DemoBadge>Seeded rankings · demo</DemoBadge></h1>
          <p className="mt-1 text-[var(--muted)]">Kochi Night Hunt #07 · points from validated bugs, criticals weighted ×3. Rankings below are seeded demo data; your ledger points are real within this prototype.</p>
        </div>
        <div className="flex rounded-full border border-[var(--line)] p-1" role="group" aria-label="Leaderboard type">
          {(["teams", "solo"] as const).map(m => (
            <button key={m} onClick={() => setMode(m)} aria-pressed={mode === m}
              className={`rounded-full px-5 py-2 text-sm font-bold capitalize transition ${mode === m ? "bg-[var(--emerald)] text-black" : "text-[var(--muted)] hover:text-white"}`}>{m === "teams" ? "Teams" : "Solo hunters"}</button>
          ))}
        </div>
      </div>
      {(team || submissions.length > 0 || bonusPoints > 0) && (
        <div className="mono mt-5 flex flex-wrap gap-x-6 gap-y-1 rounded-2xl border border-violet-400/40 bg-violet-500/10 px-5 py-3.5 text-sm text-violet-200">
          <span>you{team ? ` · Team ${team.name}` : " · solo"}</span>
          <span>{submissions.length} sealed report{submissions.length === 1 ? "" : "s"}</span>
          <span>+{bonusPoints} RewardLedger points</span>
        </div>
      )}
      <div className="mt-6 grid gap-3 sm:grid-cols-3">
        {rows.slice(0, 3).map((r, i) => (
          <article key={r.name} className={`rounded-3xl border p-5 ${i === 0 ? "border-amber-400/60 bg-amber-400/5" : "border-[var(--line)] bg-[var(--surface)]"}`}>
            <p className="text-3xl" aria-hidden>{medals[i]}</p>
            <h2 className="mt-2 text-xl font-bold [overflow-wrap:anywhere]">{r.name}</h2>
            <p className="text-sm text-[var(--muted)]">{r.place}</p>
            <p className="mono mt-3 text-2xl font-extrabold text-[var(--emerald)]">{r.points.toLocaleString()} <span className="text-xs font-medium text-[var(--muted)]">pts</span></p>
            <p className="mono mt-1 text-xs text-[var(--muted)]">{r.bugs} bugs · {r.crits} criticals · {inr(r.earnings)} (seeded)</p>
          </article>
        ))}
      </div>
      <div className="mt-4 overflow-x-auto rounded-3xl border border-[var(--line)] bg-[var(--surface)]">
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead><tr className="mono border-b border-[var(--line)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
            <th className="px-5 py-3.5">Rank</th><th className="px-3 py-3.5">{mode === "teams" ? "Team" : "Hunter"}</th><th className="px-3 py-3.5">Points</th>
            <th className="px-3 py-3.5">Validated</th><th className="px-3 py-3.5">Criticals</th><th className="px-3 py-3.5">Earnings</th><th className="px-5 py-3.5">Streak</th>
          </tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.name} className={`border-b border-[var(--line)]/60 last:border-0 ${i < 3 ? "bg-emerald-500/5" : ""}`}>
                <td className="mono px-5 py-4 font-bold">{i < 3 ? medals[i] : `#${i + 1}`}</td>
                <td className="px-3 py-4"><b className="[overflow-wrap:anywhere]">{r.name}</b><span className="block text-xs text-[var(--muted)]">{r.place}</span></td>
                <td className="mono px-3 py-4 font-bold text-[var(--emerald)]">{r.points.toLocaleString()}</td>
                <td className="mono px-3 py-4">{r.bugs}</td>
                <td className="mono px-3 py-4 text-rose-300">{r.crits}</td>
                <td className="mono px-3 py-4">{inr(r.earnings)}</td>
                <td className="mono px-5 py-4"><Flame size={13} className="mr-1 inline text-amber-400" />{r.streak}d</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ================= TRIAGE ================= */
function Triage({ submissions, decisions, onDecide, role, setRole }: any) {
  const mine: TriageItem[] = submissions.map((s: Submission, i: number) => ({
    id: "mine-" + (s.id || s.hash || i), title: s.title, hunter: s.hunter || "You", challenge: s.challengeName,
    severity: s.severity, score: s.score, status: s.pendingSave ? "Pending Save" : "Pending", bounty: 0,
    note: s.pendingSave ? "Save failed — retry from Submit Bug before triage can see it." : "Your sealed report — awaiting independent judge replay.", mine: true,
  }));
  const [filter, setFilter] = useState("All");
  const all = [...mine, ...SEED_TRIAGE].map(t => decisions[t.id] ? { ...t, status: decisions[t.id].status, bounty: decisions[t.id].bounty, note: decisions[t.id].note } : t);
  const shown = all.filter(t => filter === "All" || t.status === filter);
  const counts = (s: string) => all.filter(t => t.status === s).length;
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Triage queue</h1>
      <p className="mt-1 max-w-2xl text-[var(--muted)]">Judges replay every sealed PoC in the sandbox. Decisions persist, validated bugs write a RewardLedger entry, and a decided report cannot be re-decided.</p>
      <div className="mt-5 rounded-2xl border border-violet-400/40 bg-violet-500/10 px-5 py-4 text-sm text-violet-100">
        <p><b>Demo role: {role}.</b> Triage controls are Judge-only in this prototype. Server-enforced RBAC lives in the standalone core (A01/A02) — this switcher is a UI demo, not security.</p>
        {role !== "Judge" && (
          <button onClick={() => setRole("Judge")} className="mt-3 rounded-xl bg-[var(--violet2)] px-4 py-2.5 text-sm font-bold text-white hover:brightness-125">Switch to Judge demo role</button>
        )}
      </div>
      <div className="mt-6 flex flex-wrap gap-2">
        {["All", "Pending", "Validated", "Critical", "Duplicate", "Informative"].map(f => (
          <button key={f} onClick={() => setFilter(f)} aria-pressed={filter === f}
            className={`mono rounded-full px-4 py-2 text-xs font-bold transition ${filter === f ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
            {f.toUpperCase()}{f !== "All" ? ` · ${counts(f)}` : ` · ${all.length}`}
          </button>
        ))}
      </div>
      {shown.length === 0 && <p className="mt-10 text-[var(--muted)]">Nothing in this bucket right now.</p>}
      <ul className="mt-6 space-y-3">
        {shown.map(t => {
          const decided = !!decisions[t.id];
          const canDecide = role === "Judge" && t.status === "Pending" && !t.mine && !decided;
          return (
            <li key={t.id} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${statusColor(t.status)}`}>{t.status.toUpperCase()}</span>
                <span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${sevColor(t.severity)}`}>{t.severity.toUpperCase()} · {Number(t.score).toFixed(1)}</span>
                {decided && <span className="mono rounded-full border border-emerald-400/40 px-2.5 py-1 text-[11px] text-emerald-300">decision persisted</span>}
                {t.bounty > 0 && <span className="mono ml-auto font-bold text-[var(--emerald)]">{inr(t.bounty)} awarded</span>}
              </div>
              <h2 className="mt-2.5 text-lg font-bold leading-snug [overflow-wrap:anywhere]">{t.title}</h2>
              <p className="mono mt-1 text-xs text-[var(--muted)]">{t.hunter} · {t.challenge}{t.mine ? " · your submission" : ""}</p>
              <p className="mt-2 text-sm text-[var(--muted)]"><span className="font-semibold text-white/80">Judge note:</span> {t.note}</p>
              {t.status === "Pending" && (
                canDecide ? (
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button onClick={() => onDecide(t, true)} className="flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-5 py-2.5 text-sm font-bold text-black hover:brightness-110"><Check size={15} /> Validate</button>
                    <button onClick={() => onDecide(t, false)} className="flex items-center gap-1.5 rounded-xl border border-rose-400/50 px-5 py-2.5 text-sm font-bold text-rose-300 hover:bg-rose-500/10"><X size={15} /> Close as informative</button>
                  </div>
                ) : (
                  <p className="mt-4 flex gap-2 rounded-xl border border-[var(--line)] bg-black/30 px-4 py-3 text-sm text-[var(--muted)]">
                    <Lock size={15} className="mt-0.5 shrink-0" />
                    <span>{t.mine
                      ? "Independent judge required — a hunter cannot validate their own submission (A04), even in Judge demo role."
                      : `Triage actions disabled in ${role} demo role — switch to Judge to decide. Real enforcement is server RBAC in the standalone core.`}</span>
                  </p>
                )
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/* ================= OSRP RECEIPTS (G01/G13) + AI DECISIONS (G12) ================= */
const inputCls3 = "w-full rounded-xl border border-[var(--line)] bg-black/40 px-4 py-3 text-sm placeholder:text-[var(--muted)]";
function OsrpView({ submissions, aiDecisions, onSaveAi }: any) {
  const [source, setSource] = useState("sample");
  const [receipt, setReceipt] = useState<any>(null);
  const [paste, setPaste] = useState("");
  const [verifyResult, setVerifyResult] = useState<any>(null);
  const [aiModel, setAiModel] = useState("hackbot-simulation-v0 (simulation only)");
  async function generate() {
    const sub = submissions.find((s: Submission) => (s.id || s.hash) === source);
    const evidenceHash = await sha256(sub ? (sub.poc || sub.steps || sub.title) : "sample-evidence: IDOR replay transcript, sandbox only");
    const policyDigest = await sha256("scopeguard-policy: sandbox-only, authorized scope required");
    const payload: any = {
      protocol: "OSRP", version: "1.0-draft",
      finding: {
        title: sub ? sub.title : "Sample: IDOR lets any user read another patient's record (simulated sandbox)",
        vuln_type: sub ? sub.vuln : "IDOR",
        target: sub ? `${sub.challengeName} · ${sub.endpoint}` : "portal.sandbox.mediloop.test · GET /api/v2/records/{id}",
      },
      authorization: { policy_digest: policyDigest, scope: "authorized sandbox scope only" },
      evidence_hashes: [evidenceHash],
      researcher: { pseudonym: sub ? (sub.hunter || "you") : "@demo_hunter" },
      severity: { cvss_vector: sub?.vector || "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N", score: sub ? sub.score : 6.5, band: sub ? sub.severity : "Medium" },
      validation: { status: sub ? sub.status : "Validated (sample)", judge: "independent judge (demo)" },
      remediation: { status: "Open", fix_commit_sha: null, regression_result: "not run" },
      issued_at: new Date().toISOString(),
    };
    const receiptHash = await sha256(canonical(payload));
    setReceipt({
      payload, receipt_hash: receiptHash, prev_hash: receipt?.receipt_hash || GENESIS_HASH,
      signature: { alg: "Ed25519", key_id: "demo-issuer-key-pending", value: "UNSIGNED-DEMO — sign with the standalone OSRP core; this browser never fakes a signature" },
    });
    setVerifyResult(null);
  }
  async function verifyPaste() {
    let env: any;
    try { env = JSON.parse(paste); } catch { setVerifyResult({ ok: false, checks: [["Valid JSON", false]], msg: "That is not valid JSON." }); return; }
    const p = env?.payload || {};
    const checks: [string, boolean][] = [
      ["payload object present", !!env?.payload && typeof env.payload === "object"],
      ["protocol = OSRP, version present", p.protocol === "OSRP" && !!p.version],
      ["authorization policy digest", /^[0-9a-f]{64}$/i.test(p.authorization?.policy_digest || "")],
      ["target identity", !!p.finding?.target],
      ["evidence hashes (SHA-256)", Array.isArray(p.evidence_hashes) && p.evidence_hashes.length > 0 && p.evidence_hashes.every((h: string) => /^[0-9a-f]{64}$/i.test(h))],
      ["researcher pseudonym", !!p.researcher?.pseudonym],
      ["CVSS vector + score", /^CVSS:3\.1\//.test(p.severity?.cvss_vector || "") && typeof p.severity?.score === "number"],
      ["validation decision", !!p.validation?.status],
      ["remediation block", !!p.remediation && "status" in p.remediation],
      ["receipt_hash present", /^[0-9a-f]{64}$/i.test(env?.receipt_hash || "")],
      ["prev_hash link present", /^[0-9a-f]{64}$/i.test(env?.prev_hash || "")],
      ["Ed25519 signature block + issuer key_id", env?.signature?.alg === "Ed25519" && !!env?.signature?.key_id && !!env?.signature?.value],
    ];
    let hashOk = false; let computed = "";
    if (env?.payload) { computed = await sha256(canonical(env.payload)); hashOk = computed === String(env.receipt_hash || "").toLowerCase(); }
    checks.push(["receipt_hash = SHA-256(canonical payload)", hashOk]);
    const structureOk = checks.every(([, ok]) => ok);
    setVerifyResult({ ok: structureOk, checks, computed,
      msg: structureOk
        ? "Structure and hash verified in browser. Signature NOT verified here — full Ed25519 signature verification is in the standalone OSRP Verifier provided in chat (python3 -m osrp.cli verify)."
        : "Structure or hash check failed — see checklist. Even a passing hash does not verify the Ed25519 signature; use the standalone OSRP Verifier in chat for that." });
  }
  async function recordAiDecision() {
    const promptHash = await sha256("hackbot-simulation prompt: scope-labelled candidate generation (no real model, no network)");
    const outputHash = await sha256("hackbot-simulation output: candidate findings require human verification");
    const body: any = { model: aiModel, prompt_hash: promptHash, output_hash: outputHash, human_approver_required: true, human_approved: false, simulation_only: true, ts: new Date().toISOString() };
    body.record_hash = await sha256(canonical(body));
    await onSaveAi(body);
  }
  const envelopeFields: [string, string][] = receipt ? [
    ["receipt_hash", receipt.receipt_hash], ["prev_hash", receipt.prev_hash],
    ["signature.alg", receipt.signature.alg], ["signature.key_id (issuer)", receipt.signature.key_id],
    ["signature.value", receipt.signature.value],
    ["authorization.policy_digest", receipt.payload.authorization.policy_digest],
    ["target", receipt.payload.finding.target],
    ["evidence_hashes[0]", receipt.payload.evidence_hashes[0]],
    ["researcher.pseudonym", receipt.payload.researcher.pseudonym],
    ["severity", `${receipt.payload.severity.cvss_vector} = ${Number(receipt.payload.severity.score).toFixed(1)} ${receipt.payload.severity.band}`],
    ["validation", receipt.payload.validation.status],
    ["remediation", `${receipt.payload.remediation.status} · regression ${receipt.payload.remediation.regression_result}`],
  ] : [];
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">OSRP Receipts <DemoBadge>Draft protocol · naming check pending</DemoBadge></h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]"><b className="text-white/90">OSRP — Open Security Receipt Protocol v1 (draft)</b>, subject to naming and trademark checks. The flagship hypothesis (G01/G13): portable, open, independently verifiable security evidence across organizations and tools — one envelope for Web2, Web3 and AI findings. A signature proves integrity and signer identity; it does not prove the underlying claim is true. Independent validation still matters.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Receipt explorer">
          <h2 className="flex items-center gap-2 text-xl font-bold"><FileJson size={20} className="text-[var(--emerald)]" /> Receipt explorer</h2>
          <div className="mt-4 flex flex-wrap gap-2">
            <label className="min-w-0 flex-1 text-sm font-semibold">Finding source
              <select value={source} onChange={e => setSource(e.target.value)} className={`${inputCls3} mt-1.5`}>
                <option value="sample">Sample validated finding (demo)</option>
                {submissions.map((s: Submission) => <option key={s.id || s.hash} value={s.id || s.hash}>{s.title}</option>)}
              </select></label>
            <button onClick={generate} className="mt-auto flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-5 py-3 text-sm font-bold text-black hover:brightness-110">
              <KeyRound size={15} /> Generate demo OSRP receipt</button>
          </div>
          {!receipt && <p className="mt-4 text-sm text-[var(--muted)]">Generate a demo envelope: canonical payload → SHA-256 receipt_hash, chained via prev_hash. The Ed25519 signature block is honestly marked UNSIGNED-DEMO in the browser.</p>}
          {receipt && (
            <div className="mt-5">
              <dl className="space-y-2">
                {envelopeFields.map(([k, v]) => (
                  <div key={k} className="grid gap-0.5 rounded-xl border border-[var(--line)] bg-black/30 px-4 py-2.5 sm:grid-cols-[220px_1fr] sm:gap-3">
                    <dt className="mono text-xs font-bold text-violet-300">{k}</dt>
                    <dd className="mono break-all text-xs text-emerald-200/90">{v}</dd>
                  </div>
                ))}
              </dl>
              <label className="mt-4 block text-xs font-semibold text-[var(--muted)]">Envelope JSON (paste into the verifier on the right, or the standalone OSRP Verifier)
                <textarea readOnly rows={9} value={JSON.stringify(receipt, null, 2)} onFocus={e => e.target.select()}
                  className="mono mt-1.5 w-full rounded-lg border border-[var(--line)] bg-black/50 px-3 py-2 text-[11px] text-emerald-200/90" /></label>
            </div>
          )}
        </section>
        <div className="flex flex-col gap-6 lg:col-span-2">
          <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6" aria-label="Verify OSRP receipt structure and hash">
            <h2 className="text-lg font-bold">Verify structure + hash</h2>
            <label className="mt-3 block text-sm font-semibold">Receipt envelope JSON
              <textarea value={paste} onChange={e => setPaste(e.target.value)} rows={7} placeholder='{"payload":{…},"receipt_hash":"…","prev_hash":"…","signature":{…}}'
                className={`${inputCls3} mono mt-1.5 text-xs`} /></label>
            {receipt && <button onClick={() => setPaste(JSON.stringify(receipt, null, 2))} className="mt-2.5 rounded-lg border border-violet-400/50 px-3.5 py-2 text-xs font-bold text-violet-200 hover:bg-violet-500/15">Load generated receipt</button>}
            <button onClick={verifyPaste} className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-5 py-3.5 font-bold text-black hover:brightness-110">
              <Fingerprint size={17} /> Verify structure &amp; hash</button>
            <p className="mt-3 flex gap-2 text-sm text-amber-200"><AlertTriangle size={16} className="mt-0.5 shrink-0" /><span>Browser checks structure + SHA-256 only. <b>Full Ed25519 signature verification is in the standalone OSRP Verifier provided in chat</b> — never faked here.</span></p>
            {verifyResult && (
              <div className={`mt-4 rounded-2xl border px-4 py-3.5 ${verifyResult.ok ? "border-emerald-400/60 bg-emerald-500/10" : "border-rose-400/60 bg-rose-500/10"}`} role="status">
                <p className={`font-extrabold ${verifyResult.ok ? "text-emerald-300" : "text-rose-300"}`}>{verifyResult.ok ? "Structure + hash verified (signature not checked here)" : "Verification failed"}</p>
                <ul className="mt-2.5 space-y-1 text-[13px]">
                  {verifyResult.checks.map(([label, ok]: any) => (
                    <li key={label} className={`flex gap-2 ${ok ? "text-emerald-200" : "text-rose-200"}`}>
                      {ok ? <Check size={14} className="mt-0.5 shrink-0" /> : <X size={14} className="mt-0.5 shrink-0" />}{label}</li>
                  ))}
                </ul>
                <p className="mt-2.5 text-sm text-white/85">{verifyResult.msg}</p>
              </div>
            )}
          </section>
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="AI decision records">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Bot size={19} className="text-[var(--violet)]" /> AI Decision Records <span className="mono text-xs font-normal text-[var(--muted)]">G12</span></h2>
            <p className="mt-1 text-sm text-[var(--muted)]">Accountable AI: every Hackbot run can leave a signed-decision-style record. Hackbot remains <b className="text-white/85">simulation only</b> — no real model runs here.</p>
            <label className="mt-3 block text-sm font-semibold">Model name
              <input value={aiModel} onChange={e => setAiModel(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
            <button onClick={recordAiDecision} className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--violet2)] px-5 py-3 font-bold text-white hover:brightness-125">
              <FileCheck2 size={16} /> Record AI decision (human approver required)</button>
            {aiDecisions.length > 0 && (
              <ul className="mt-4 space-y-2.5">
                {aiDecisions.slice(0, 4).map((d: any) => (
                  <li key={d.record_hash} className="mono break-all rounded-xl border border-[var(--line)] bg-black/30 px-3.5 py-2.5 text-[11px] leading-relaxed text-[var(--muted)]">
                    <span className="text-violet-300">{d.model}</span>{d.pendingSave ? " · Pending Save" : ""}<br />
                    prompt_hash {d.prompt_hash}<br />output_hash {d.output_hash}<br />
                    human_approver_required: {String(d.human_approver_required)} · approved: {String(d.human_approved)}<br />
                    <span className="text-emerald-300">record_hash {d.record_hash}</span></li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

/* ================= SCOPEGUARD POLICY BUILDER (G06) ================= */
function ScopeGuardBuilder({ policies, onSave }: any) {
  const [name, setName] = useState("Kochi Night Hunt — sandbox policy");
  const [domains, setDomains] = useState("*.sandbox.paynest.test, portal.sandbox.mediloop.test");
  const [paths, setPaths] = useState("/v2/checkout, /v2/refunds, /api/v2/records");
  const [methods, setMethods] = useState<Record<string, boolean>>({ GET: true, POST: true, PUT: false, PATCH: false, DELETE: false });
  const [prohibited, setProhibited] = useState("denial of service, social engineering, production data access, credential stuffing");
  const [starts, setStarts] = useState("");
  const [ends, setEnds] = useState("");
  const [digest, setDigest] = useState("");
  const [test, setTest] = useState({ domain: "api.sandbox.paynest.test", path: "/v2/checkout/session", method: "POST", action: "replay checkout request", when: "" });
  const [verdict, setVerdict] = useState<any>(null);
  const splitList = (s: string) => s.split(",").map(x => x.trim().toLowerCase()).filter(Boolean);
  const policy = useMemo(() => ({
    policy: "scopeguard", version: 1, name: name.trim() || "unnamed policy",
    allowed_domains: splitList(domains), allowed_path_prefixes: splitList(paths),
    allowed_methods: Object.keys(methods).filter(m => methods[m]),
    prohibited_actions: splitList(prohibited),
    active_window: { starts_at: starts ? new Date(starts).toISOString() : null, ends_at: ends ? new Date(ends).toISOString() : null },
    fail_closed: true, authorized_testing_only: true,
  }), [name, domains, paths, methods, prohibited, starts, ends]);
  useEffect(() => { let live = true; sha256(canonical(policy)).then(h => { if (live) setDigest(h); }).catch(() => setDigest("unavailable")); return () => { live = false; }; }, [policy]);
  function domainAllowed(d: string) {
    return policy.allowed_domains.some(p => p.startsWith("*.") ? (d === p.slice(2) || d.endsWith(p.slice(1))) : d === p);
  }
  function runTest() {
    const d = test.domain.trim().toLowerCase().replace(/^https?:\/\//, "").split("/")[0];
    const when = test.when ? new Date(test.when) : new Date();
    const checks: [string, boolean, string][] = [
      ["Domain", !!d && domainAllowed(d), d ? (domainAllowed(d) ? `${d} matches allowed domains` : `${d} is not in allowed domains`) : "no domain given — fail-closed deny"],
      ["Path prefix", policy.allowed_path_prefixes.some(p => test.path.trim().toLowerCase().startsWith(p)), `${test.path || "(empty)"} ${policy.allowed_path_prefixes.some(p => test.path.trim().toLowerCase().startsWith(p)) ? "starts with an allowed prefix" : "matches no allowed path prefix"}`],
      ["Method", policy.allowed_methods.includes(test.method), `${test.method} ${policy.allowed_methods.includes(test.method) ? "is allowed" : "is not in allowed methods"}`],
      ["Prohibited action", !policy.prohibited_actions.some(a => test.action.trim().toLowerCase().includes(a)), policy.prohibited_actions.some(a => test.action.trim().toLowerCase().includes(a)) ? "action matches a prohibited action" : "action matches no prohibited action"],
      ["Active window / expiry", (!policy.active_window.starts_at || when >= new Date(policy.active_window.starts_at)) && (!policy.active_window.ends_at || when <= new Date(policy.active_window.ends_at)),
        policy.active_window.ends_at && when > new Date(policy.active_window.ends_at) ? "policy window has expired" : policy.active_window.starts_at && when < new Date(policy.active_window.starts_at) ? "policy window has not started" : "inside the active window"],
    ];
    setVerdict({ allow: checks.every(([, ok]) => ok), checks });
  }
  async function save() { await onSave({ name: policy.name, policy, policy_digest: digest, ts: new Date().toISOString() }); }
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">ScopeGuard Policy Builder</h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">Machine-readable testing authorization (G06): if it is not explicitly allowed, it is denied. The policy digest binds into OSRP receipts so a finding proves it was in scope. Saved policies persist in app records.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Policy form">
          <label className="block text-sm font-semibold">Policy name
            <input value={name} onChange={e => setName(e.target.value)} className={`${inputCls3} mt-1.5`} /></label>
          <label className="mt-4 block text-sm font-semibold">Allowed domains <span className="font-normal text-[var(--muted)]">(comma-separated, *. wildcard ok)</span>
            <input value={domains} onChange={e => setDomains(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
          <label className="mt-4 block text-sm font-semibold">Allowed path prefixes <span className="font-normal text-[var(--muted)]">(comma-separated)</span>
            <input value={paths} onChange={e => setPaths(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
          <fieldset className="mt-4">
            <legend className="text-sm font-semibold">Allowed methods</legend>
            <div className="mt-2 flex flex-wrap gap-2">
              {Object.keys(methods).map(m => (
                <button key={m} type="button" aria-pressed={methods[m]} onClick={() => setMethods(p => ({ ...p, [m]: !p[m] }))}
                  className={`mono rounded-full px-4 py-2 text-sm font-bold transition ${methods[m] ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{m}</button>
              ))}
            </div>
          </fieldset>
          <label className="mt-4 block text-sm font-semibold">Prohibited actions <span className="font-normal text-[var(--muted)]">(comma-separated)</span>
            <input value={prohibited} onChange={e => setProhibited(e.target.value)} className={`${inputCls3} mt-1.5`} /></label>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-semibold">Active from
              <input type="datetime-local" value={starts} onChange={e => setStarts(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
            <label className="block text-sm font-semibold">Active until (expiry)
              <input type="datetime-local" value={ends} onChange={e => setEnds(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
          </div>
          <button onClick={save} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black hover:brightness-110">
            <ShieldCheck size={18} /> Save policy to app records</button>
          {policies.length > 0 && (
            <div className="mt-6">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--muted)]">Saved policies</h2>
              <ul className="mt-2.5 space-y-2">
                {policies.slice(0, 5).map((p: any) => (
                  <li key={p.policy_digest + (p.ts || "")} className="rounded-xl border border-[var(--line)] bg-black/30 px-4 py-3 text-sm">
                    <b className="[overflow-wrap:anywhere]">{p.name}</b>{p.pendingSave && <span className="mono ml-2 rounded-full border border-amber-400/50 px-2 py-0.5 text-[11px] text-amber-300">Pending Save</span>}
                    <span className="mono mt-1 block break-all text-[11px] text-emerald-300/90">policy_digest {p.policy_digest}</span></li>
                ))}
              </ul>
            </div>
          )}
        </section>
        <div className="flex flex-col gap-6 lg:col-span-2">
          <section className="overflow-hidden rounded-3xl border border-[var(--line)] bg-black" aria-label="Machine-readable policy preview">
            <p className="mono border-b border-[var(--line)] px-4 py-3 text-xs text-[var(--muted)]">scopeguard-policy.json · live preview</p>
            <pre className="mono max-h-80 overflow-auto p-4 text-[11px] leading-relaxed text-emerald-200/90">{JSON.stringify(policy, null, 2)}</pre>
            <p className="mono break-all border-t border-[var(--line)] px-4 py-3 text-[11px] text-violet-300">sha256 policy_digest<br /><span className="text-emerald-300">{digest || "computing…"}</span></p>
          </section>
          <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6" aria-label="Target tester">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Crosshair size={19} className="text-[var(--violet)]" /> Target tester <span className="mono text-xs font-normal text-[var(--muted)]">fail-closed</span></h2>
            <label className="mt-3 block text-sm font-semibold">Domain
              <input value={test.domain} onChange={e => setTest(p => ({ ...p, domain: e.target.value }))} className={`${inputCls3} mono mt-1.5`} /></label>
            <div className="mt-3 grid grid-cols-[1fr_auto] gap-3">
              <label className="block text-sm font-semibold">Path
                <input value={test.path} onChange={e => setTest(p => ({ ...p, path: e.target.value }))} className={`${inputCls3} mono mt-1.5`} /></label>
              <label className="block text-sm font-semibold">Method
                <select value={test.method} onChange={e => setTest(p => ({ ...p, method: e.target.value }))} className={`${inputCls3} mono mt-1.5`}>
                  {["GET", "POST", "PUT", "PATCH", "DELETE"].map(m => <option key={m}>{m}</option>)}
                </select></label>
            </div>
            <label className="mt-3 block text-sm font-semibold">Planned action
              <input value={test.action} onChange={e => setTest(p => ({ ...p, action: e.target.value }))} className={`${inputCls3} mt-1.5`} /></label>
            <label className="mt-3 block text-sm font-semibold">At time <span className="font-normal text-[var(--muted)]">(blank = now)</span>
              <input type="datetime-local" value={test.when} onChange={e => setTest(p => ({ ...p, when: e.target.value }))} className={`${inputCls3} mono mt-1.5`} /></label>
            <button onClick={runTest} className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--violet2)] px-5 py-3.5 font-bold text-white hover:brightness-125">
              <Play size={16} /> Evaluate target</button>
            {verdict && (
              <div className={`mt-4 rounded-2xl border px-4 py-3.5 ${verdict.allow ? "border-emerald-400/60 bg-emerald-500/10" : "border-rose-400/60 bg-rose-500/10"}`} role="status">
                <p className={`text-xl font-extrabold ${verdict.allow ? "text-emerald-300" : "text-rose-300"}`}>{verdict.allow ? "ALLOW — in scope" : "DENY — fail-closed"}</p>
                <ul className="mt-2.5 space-y-1.5 text-[13px]">
                  {verdict.checks.map(([label, ok, reason]: any) => (
                    <li key={label} className="flex gap-2">
                      {ok ? <Check size={14} className="mt-0.5 shrink-0 text-[var(--emerald)]" /> : <X size={14} className="mt-0.5 shrink-0 text-rose-300" />}
                      <span><b>{label}:</b> <span className="text-white/80 [overflow-wrap:anywhere]">{reason}</span></span></li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

/* ================= DISPUTECOURT (G05) ================= */
function DisputeCourt({ submissions, disputes, role, setRole, onSave }: any) {
  const items = [
    ...submissions.map((s: Submission, i: number) => ({ id: "mine-" + (s.id || s.hash || i), title: s.title, hunter: s.hunter || "You", mine: true })),
    ...SEED_TRIAGE.map(t => ({ id: t.id, title: t.title, hunter: t.hunter, mine: false })),
  ];
  const [itemId, setItemId] = useState(items[0]?.id || "");
  const item = items.find(i => i.id === itemId) || items[0];
  const [outcome, setOutcome] = useState("Upheld — validated");
  const [rationale, setRationale] = useState("");
  const [grounds, setGrounds] = useState("");
  const [err, setErr] = useState("");
  const timeline = disputes.filter((d: any) => d.itemId === item?.id).slice().sort((a: any, b: any) => String(a.ts).localeCompare(String(b.ts)));
  async function addRecord(kind: string) {
    if (!item) return;
    const text = kind === "judge_decision" ? rationale.trim() : grounds.trim();
    if (text.length < 10) { setErr(kind === "judge_decision" ? "Add a decision rationale (10+ characters) — every decision accountable." : "Add appeal grounds (10+ characters)."); return; }
    setErr("");
    const body: any = {
      itemId: item.id, title: item.title, kind,
      outcome: kind === "judge_decision" ? outcome : "Appeal filed — awaiting judge review",
      rationale: text, actor_role: role, prev_hash: timeline.length ? timeline[timeline.length - 1].hash : GENESIS_HASH,
      ts: new Date().toISOString(),
    };
    body.hash = await sha256(canonical(body));
    await onSave(body);
    if (kind === "judge_decision") setRationale(""); else setGrounds("");
  }
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">DisputeCourt <DemoBadge>Demo roles · server RBAC in standalone core</DemoBadge></h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">Signed adjudication and appeal history (G05): each judge decision and hunter appeal is a hash-linked record (hash + prev_hash) so the history cannot be quietly rewritten. This prototype's role switch is a UI demo — real enforcement is server RBAC in the standalone core.</p>
      <div className="mt-5 rounded-2xl border border-violet-400/40 bg-violet-500/10 px-5 py-4 text-sm text-violet-100">
        <b>Demo role: {role}.</b> Judge decisions need the Judge demo role; appeals are filed as Hunter.
        <span className="mt-3 flex flex-wrap gap-2">
          {(["Hunter", "Judge"] as const).map(r => (
            <button key={r} onClick={() => setRole(r)} aria-pressed={role === r}
              className={`rounded-full px-4 py-2 text-sm font-bold transition ${role === r ? "bg-[var(--emerald)] text-black" : "border border-violet-400/50 text-violet-200 hover:bg-violet-500/15"}`}>Act as {r}</button>
          ))}
        </span>
      </div>
      <label className="mt-6 block max-w-2xl text-sm font-semibold">Submission under adjudication
        <select value={item?.id || ""} onChange={e => setItemId(e.target.value)} className={`${inputCls3} mt-1.5`}>
          {items.map(i => <option key={i.id} value={i.id}>{i.title} — {i.hunter}</option>)}
        </select></label>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Adjudication timeline">
          <h2 className="flex items-center gap-2 text-xl font-bold"><Scale size={20} className="text-[var(--emerald)]" /> Adjudication &amp; appeal history</h2>
          {item && <p className="mt-1.5 font-semibold [overflow-wrap:anywhere]">{item.title} <span className="mono text-xs font-normal text-[var(--muted)]">· {item.hunter}</span></p>}
          {timeline.length === 0
            ? <p className="mt-4 text-sm text-[var(--muted)]">No decisions or appeals yet for this submission — the first record starts the hash chain from genesis.</p>
            : <ol className="mt-5 space-y-3">
                {timeline.map((d: any) => (
                  <li key={d.hash} className={`rounded-2xl border p-4 ${d.kind === "judge_decision" ? "border-emerald-400/40 bg-emerald-500/5" : "border-violet-400/40 bg-violet-500/5"}`}>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="mono rounded-full border border-current px-2.5 py-1 text-[11px] font-bold">{d.kind === "judge_decision" ? "JUDGE DECISION" : "HUNTER APPEAL"}</span>
                      <span className="font-bold [overflow-wrap:anywhere]">{d.outcome}</span>
                      {d.pendingSave && <span className="mono rounded-full border border-amber-400/50 px-2 py-0.5 text-[11px] text-amber-300">Pending Save</span>}
                      <span className="mono ml-auto text-xs text-[var(--muted)]">{d.ts ? new Date(d.ts).toLocaleString() : ""}</span>
                    </div>
                    <p className="mt-2 text-sm text-white/85 [overflow-wrap:anywhere]">{d.rationale}</p>
                    <p className="mono mt-2.5 break-all text-[11px] leading-relaxed text-[var(--muted)]">
                      hash <span className="text-emerald-300">{d.hash}</span><br />prev_hash {d.prev_hash}</p>
                  </li>
                ))}
              </ol>}
        </section>
        <div className="flex flex-col gap-6 lg:col-span-2">
          <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Judge decision">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Gavel size={18} className="text-[var(--emerald)]" /> Judge decision</h2>
            <label className="mt-3 block text-sm font-semibold">Outcome
              <select value={outcome} onChange={e => setOutcome(e.target.value)} className={`${inputCls3} mt-1.5`}>
                {["Upheld — validated", "Overturned — informative", "Duplicate confirmed", "Severity adjusted", "Appeal rejected"].map(o => <option key={o}>{o}</option>)}
              </select></label>
            <label className="mt-3 block text-sm font-semibold">Rationale
              <textarea value={rationale} onChange={e => setRationale(e.target.value)} rows={3} placeholder="Replayed in sandbox twice; evidence hash matches sealed receipt…" className={`${inputCls3} mt-1.5`} /></label>
            <button onClick={() => addRecord("judge_decision")} disabled={role !== "Judge"}
              className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-5 py-3.5 font-bold text-black transition enabled:hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40">
              <Lock size={16} /> {role === "Judge" ? "Record signed-decision-style entry" : "Judge demo role required"}</button>
          </section>
          <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6" aria-label="File appeal">
            <h2 className="text-lg font-bold">File an appeal</h2>
            <label className="mt-3 block text-sm font-semibold">Grounds
              <textarea value={grounds} onChange={e => setGrounds(e.target.value)} rows={3} placeholder="New evidence: second sandbox account replay attached, hash …" className={`${inputCls3} mt-1.5`} /></label>
            <button onClick={() => addRecord("appeal")} disabled={role !== "Hunter"}
              className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--violet2)] px-5 py-3.5 font-bold text-white transition enabled:hover:brightness-125 disabled:cursor-not-allowed disabled:opacity-40">
              <Send size={16} /> {role === "Hunter" ? "File appeal" : "Hunter demo role required"}</button>
          </section>
          {err && <p className="flex gap-2 rounded-xl border border-rose-400/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200" role="alert"><AlertTriangle size={16} className="shrink-0" />{err}</p>}
        </div>
      </div>
    </div>
  );
}

/* ================= REPLAYLAB (G02) ================= */
function ReplayLab({ submissions, packages, onSave }: any) {
  const [finding, setFinding] = useState("Sample: IDOR on MediLoop patient records (sandbox)");
  const [envName, setEnvName] = useState("mediloop-sandbox");
  const [envVersion, setEnvVersion] = useState("2026.01-sandbox.3");
  const [steps, setSteps] = useState("Log in as sandbox hunter A\nRequest own record /api/v2/records/1001\nChange id to 1002 (hunter B)\nObserve B's record returned");
  const [expected, setExpected] = useState("HTTP 200 with hunter B record fields present");
  const [pkg, setPkg] = useState<any>(null);
  const [tamperText, setTamperText] = useState("");
  const [tamperHash, setTamperHash] = useState("");
  const [tamperResult, setTamperResult] = useState<any>(null);
  async function generate() {
    const expectedHash = await sha256(expected.trim());
    const manifest: any = {
      package: "replaylab-manifest", version: 1, finding: finding.trim(),
      environment: { name: envName.trim(), version: envVersion.trim() },
      deterministic_steps: steps.split("\n").map(s => s.trim()).filter(Boolean),
      expected_result: expected.trim(), expected_result_hash: expectedHash,
      safety: { authorized_scope_required: true, sandbox_only: true, auto_execute: false, executes_in_browser: false },
      created_at: new Date().toISOString(),
    };
    const packageHash = await sha256(canonical(manifest));
    const full = { manifest, package_hash: packageHash };
    setPkg(full);
    setTamperText(JSON.stringify(manifest, null, 2));
    setTamperHash(packageHash);
    setTamperResult(null);
    await onSave({ finding: manifest.finding, manifest, package_hash: packageHash, ts: manifest.created_at });
  }
  async function tamperCheck() {
    let manifest: any;
    try { manifest = JSON.parse(tamperText); } catch { setTamperResult({ ok: false, msg: "Manifest is not valid JSON — tamper check cannot pass." }); return; }
    const computed = await sha256(canonical(manifest));
    const ok = computed === tamperHash.trim().toLowerCase();
    setTamperResult({ ok, computed, msg: ok
      ? "Package intact — recomputed hash matches. (Manifest only; nothing executed.)"
      : "Tampered / mismatch — the manifest no longer hashes to the package hash. Do not trust this copy." });
  }
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">ReplayLab <DemoBadge>Manifests only · nothing executes</DemoBadge></h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">Portable authorized replay packages (G02): a deterministic manifest a judge can re-run inside an isolated sandbox. <b className="text-white/90">Packages are manifests only — nothing executes in the browser</b>, and auto-execute is always false. Saved packages persist in app records.</p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-5">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6 lg:col-span-3" aria-label="Replay package builder">
          <h2 className="flex items-center gap-2 text-xl font-bold"><FlaskConical size={20} className="text-[var(--emerald)]" /> Package manifest builder</h2>
          <label className="mt-4 block text-sm font-semibold">Finding
            <input value={finding} onChange={e => setFinding(e.target.value)} className={`${inputCls3} mt-1.5`} list="replay-findings" />
            <datalist id="replay-findings">{submissions.map((s: Submission) => <option key={s.id || s.hash} value={s.title} />)}</datalist></label>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-semibold">Environment name
              <input value={envName} onChange={e => setEnvName(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
            <label className="block text-sm font-semibold">Environment version
              <input value={envVersion} onChange={e => setEnvVersion(e.target.value)} className={`${inputCls3} mono mt-1.5`} /></label>
          </div>
          <label className="mt-4 block text-sm font-semibold">Deterministic steps <span className="font-normal text-[var(--muted)]">(one per line)</span>
            <textarea value={steps} onChange={e => setSteps(e.target.value)} rows={5} className={`${inputCls3} mt-1.5`} /></label>
          <label className="mt-4 block text-sm font-semibold">Expected result
            <input value={expected} onChange={e => setExpected(e.target.value)} className={`${inputCls3} mt-1.5`} /></label>
          <div className="mono mt-5 rounded-2xl border border-rose-400/40 bg-rose-500/5 px-4 py-3.5 text-[13px] leading-relaxed text-rose-200" aria-label="Safety block">
            safety: {"{"} authorized_scope_required: <b>true</b>, sandbox_only: <b>true</b>, auto_execute: <b>false</b>, executes_in_browser: <b>false</b> {"}"}
          </div>
          <button onClick={generate} className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--emerald)] px-6 py-4 font-bold text-black hover:brightness-110">
            <Repeat size={18} /> Generate package + hash &amp; save</button>
          {pkg && (
            <div className="mt-5">
              <p className="mono break-all rounded-xl bg-black/40 px-4 py-3 text-xs leading-relaxed text-emerald-200/90">
                expected_result_hash {pkg.manifest.expected_result_hash}<br />package_hash {pkg.package_hash}</p>
              <label className="mt-3 block text-xs font-semibold text-[var(--muted)]">Package JSON
                <textarea readOnly rows={8} value={JSON.stringify(pkg, null, 2)} onFocus={e => e.target.select()}
                  className="mono mt-1.5 w-full rounded-lg border border-[var(--line)] bg-black/50 px-3 py-2 text-[11px] text-emerald-200/90" /></label>
            </div>
          )}
          {packages.length > 0 && (
            <div className="mt-6">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--muted)]">Saved replay packages</h3>
              <ul className="mt-2.5 space-y-2">
                {packages.slice(0, 5).map((p: any) => (
                  <li key={p.package_hash} className="rounded-xl border border-[var(--line)] bg-black/30 px-4 py-3 text-sm">
                    <b className="[overflow-wrap:anywhere]">{p.finding}</b>{p.pendingSave && <span className="mono ml-2 rounded-full border border-amber-400/50 px-2 py-0.5 text-[11px] text-amber-300">Pending Save</span>}
                    <span className="mono mt-1 block break-all text-[11px] text-emerald-300/90">package_hash {p.package_hash}</span></li>
                ))}
              </ul>
            </div>
          )}
        </section>
        <section className="rounded-3xl border border-violet-400/30 bg-gradient-to-br from-violet-500/10 to-transparent p-5 sm:p-6 lg:col-span-2" aria-label="Tamper check">
          <h2 className="text-lg font-bold">Tamper check</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Edit the manifest (try changing a step) and recompute — any change breaks the package hash.</p>
          <label className="mt-3 block text-sm font-semibold">Manifest JSON
            <textarea value={tamperText} onChange={e => setTamperText(e.target.value)} rows={10} placeholder="Generate a package first, or paste a manifest…"
              className={`${inputCls3} mono mt-1.5 text-xs`} /></label>
          <label className="mt-3 block text-sm font-semibold">Expected package_hash
            <input value={tamperHash} onChange={e => setTamperHash(e.target.value)} placeholder="64 hex characters" className={`${inputCls3} mono mt-1.5`} /></label>
          <button onClick={tamperCheck} className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--violet2)] px-5 py-3.5 font-bold text-white hover:brightness-125">
            <Fingerprint size={16} /> Recompute &amp; check</button>
          {tamperResult && (
            <div className={`mt-4 rounded-2xl border px-4 py-3.5 ${tamperResult.ok ? "border-emerald-400/60 bg-emerald-500/10" : "border-rose-400/60 bg-rose-500/10"}`} role="status">
              <p className={`font-extrabold ${tamperResult.ok ? "text-emerald-300" : "text-rose-300"}`}>{tamperResult.ok ? "Package intact" : "Tampered / mismatch"}</p>
              <p className="mt-1 text-sm text-white/85">{tamperResult.msg}</p>
              {tamperResult.computed && <p className="mono mt-2 break-all text-[11px] text-[var(--muted)]">computed {tamperResult.computed}</p>}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

/* ================= MARKET & MOATS (supplied-research hypotheses) ================= */
const COMPETITOR_TIERS: [string, [number, string, string, string][]][] = [
  ["Tier 1 — Bug bounty & crowdsourced security", [
    [1, "HackerOne", "Researcher network, enterprise trust, disclosure workflows", "Portable evidence receipts + competitive learning"],
    [2, "Bugcrowd", "Crowdsourced intelligence, taxonomy, researcher matching", "Independently reproducible scoring & evidence verification"],
    [3, "Intigriti", "European relationships, researcher community", "Multilingual education-to-research pipeline"],
    [4, "YesWeHack", "European enterprise relationships, managed programs", "Campus leagues, affordable startup onboarding"],
    [5, "Synack", "Vetted researchers, managed testing", "Open, portable researcher qualifications"],
    [6, "Cobalt", "Pentest-as-a-service, enterprise workflows, decade of test data", "Competition-driven validation, reusable evidence packages"],
  ]],
  ["Tier 2 — Education & competitive arenas", [
    [7, "Hack The Box", "Realistic labs, certifications, practitioner community", "Link lab achievement to sponsored validation"],
    [8, "TryHackMe", "Beginner paths, guided labs, verifiable certificates", "Verified portfolios beyond ordinary certificates"],
    [9, "PortSwigger Web Security Academy", "Free expert web/API/LLM education, Burp ecosystem", "Cross-domain competitions + remediation credentials"],
    [10, "Root-Me", "Diverse challenge library, technical community", "Sponsor-backed pathways, portable evidence"],
    [11, "CyLab Security Academy / picoCTF", "Carnegie Mellon credibility, student competitions", "University-to-enterprise talent pipeline"],
  ]],
  ["Tier 3 — Web3 security competitions", [
    [12, "Immunefi", "Web3 researchers, protocol relationships, AI triage + competitions", "Unified Web2 + Web3 + AI evidence"],
    [13, "Sherlock", "Competitive audits, AI-assisted review", "Portable cross-platform validation records"],
    [14, "Cantina", "Specialist talent, competitive reviews", "Multi-domain competition infrastructure"],
    [15, "CodeHawks", "Competitive auditing, Cyfrin education ecosystem", "Broader enterprise & academic pathways"],
  ]],
  ["Tier 4 — Autonomous & continuous validation", [
    [16, "XBOW", "Specialized AI security research, automated testing", "Human-governed adjudication, open verification"],
    [17, "Pentera", "Exposure validation, remediation orchestration, audit-ready reporting", "Affordable portable competition + evidence infra"],
    [18, "Horizon3.ai", "Autonomous testing, validated findings, fix verification", "Researcher participation, portable qualifications"],
    [19, "AttackIQ", "Control validation, adversarial emulation", "Human + AI competition-based assessment"],
    [20, "SafeBreach", "Validation library (30,000+ methods claimed), benchmarking", "Open evidence standards, education-to-validation"],
  ]],
];
const GAPS: [string, string, string, string, string][] = [
  ["G01", "Evidence locked inside individual platforms", "Open security receipt standard (OSRP)", "P0", "Implemented in OSRP core"],
  ["G02", "Difficult independent reproduction", "Portable authorized replay packages", "P0", "Partial"],
  ["G03", "Inconsistent evidence quality", "Standardized evidence requirements (Quality Gate)", "P0", "Partial"],
  ["G04", "AI-generated low-quality submissions", "Evidence-first submission validation", "P0", "Partial"],
  ["G05", "Disputed judging decisions", "Signed adjudication + appeal history (DisputeCourt)", "P0", "Partial"],
  ["G06", "Ambiguous testing authorization", "Machine-readable scope policies (ScopeGuard)", "P0", "Partial"],
  ["G07", "Weak linkage between findings and fixes", "Commit-bound remediation receipts", "P0", "Partial"],
  ["G08", "Fragmented researcher achievements", "Portable SkillPassport", "P1", "Partial"],
  ["G09", "Education separated from paid research", "Learn-to-earn progression", "P1", "Partial"],
  ["G10", "Expensive entry for smaller organizations", "Self-hosted competition management", "P1", "Roadmap"],
  ["G11", "Sensitive evidence exposed to hosted AI", "Local-first AI analysis", "P1", "Roadmap"],
  ["G12", "Limited AI decision accountability", "Signed AI decision records", "P1", "Partial"],
  ["G13", "Fragmented Web2 / Web3 / AI workflows", "Unified evidence schema (OSRP)", "P1", "Partial"],
  ["G14", "Difficulty comparing security AI models", "Reproducible authorized benchmarks", "P1", "Roadmap"],
  ["G15", "Limited reputation portability", "Federated researcher identity", "P1", "Roadmap"],
  ["G16", "Weak skills-to-recruitment linkage", "Evidence-backed talent marketplace", "P2", "Roadmap"],
  ["G17", "Language barriers in technical education", "Multilingual cybersecurity academy", "P2", "Roadmap"],
  ["G18", "Poor connectivity, expensive lab access", "Offline browser-based learning labs", "P2", "Roadmap"],
  ["G19", "Opaque reward calculations", "Auditable reward ledger", "P1", "Partial"],
  ["G20", "Fragmented security dev tools", "Open SDK, MCP and CI integrations", "P1", "Roadmap"],
];
const SUITES: [string, [string, string][]][] = [
  ["01 · Competition OS", [["Arena", "Live prototype"], ["ChallengeHub", "Live prototype"], ["BugSubmit", "Live prototype"], ["Leaderboard", "Live prototype"], ["TeamSpace", "Live prototype"]]],
  ["02 · Governance OS", [["ScopeGuard", "Live prototype"], ["ComplianceCenter", "Roadmap"], ["AdminControl", "Standalone core"], ["DisclosureCenter", "Roadmap"], ["DisputeCourt", "Live prototype"]]],
  ["03 · Verifiable Evidence OS", [["ProofVault", "Standalone core"], ["ProofVerify", "Live prototype"], ["ReplayLab", "Manifest only"], ["ReceiptRegistry", "Standalone core"], ["TrustGraph", "Standalone core"]]],
  ["04 · AI Security OS", [["Hackbot AI", "Simulation only"], ["DuplicateIQ", "Live prototype"], ["AI Security Arena", "Roadmap"], ["ModelBench", "Roadmap"], ["AgentGovernance", "Live prototype"]]],
  ["05 · Cyber Talent OS", [["CyberAcademy", "Live prototype"], ["SkillPassport", "Live prototype"], ["CyberLab", "Roadmap"], ["CampusLeague", "Roadmap"], ["TalentHub", "Roadmap"]]],
  ["06 · Security Commerce OS", [["SponsorHub", "Live prototype"], ["RewardLedger", "Live prototype"], ["ProgramMarketplace", "Roadmap"], ["ResearcherContracts", "Roadmap"], ["FundingCenter", "Live prototype"]]],
  ["07 · Remediation OS", [["TriageCenter", "Live prototype"], ["CVSS Studio", "Live prototype"], ["RemediationHub", "Live prototype"], ["DevSecOps Connect", "Roadmap"], ["RegressionGuard", "Manifest only"]]],
  ["08 · Intelligence OS", [["SecurityAnalytics", "Roadmap"], ["SecurityKnowledgeGraph", "Roadmap"], ["ThreatIntelligence", "Roadmap"], ["BenchmarkHub", "Roadmap"], ["FederationHub", "Roadmap"]]],
];
const ENGINES12: [string, string][] = [
  ["ScopeGuard", "Enforce explicit testing authorization"], ["Isolation Engine", "Contain authorized laboratory workloads"],
  ["Hackbot AI", "Evidence-grounded AI assistance"], ["Proof Engine", "Canonical signed security receipts"],
  ["Replay Engine", "Independent evidence reproduction"], ["Triage Engine", "Severity, duplicates and adjudication"],
  ["Competition Engine", "Fair competition management"], ["Reward Engine", "Transactional reward accounting"],
  ["TrustGraph Engine", "Portable researcher reputation"], ["ModelBench Engine", "Reproducible AI security evaluation"],
  ["Remediation Engine", "Verified fixes and regression prevention"], ["Federation Engine", "Interoperability across organizations"],
];
const MOATS: [string, string, string][] = [
  ["Evidence network", "Consented, validated security evidence", "Very high"],
  ["Open standard", "Widely adopted security receipt protocol", "Very high"],
  ["Trust network", "Verified researcher and judge histories", "Very high"],
  ["Benchmark data", "Licensed, reproducible security evaluations", "High"],
  ["Integration ecosystem", "SDKs, MCP, CI and third-party adapters", "High"],
  ["Educational network", "Universities and security communities", "High"],
  ["Operational trust", "Independently audited platform security", "Very high"],
];
const TARGETS: [string, string][] = [
  ["Receipt verification", "100% of valid qualification fixtures"],
  ["Tampered evidence rejection", "100% of adversarial test fixtures"],
  ["Unauthorized execution prevention", "All tested boundary violations denied"],
  ["Independent replay success", "≥95% of supported deterministic cases"],
  ["AI triage precision", "≥95% on a held-out labeled dataset"],
  ["Duplicate adjudication accuracy", "≥95% on a held-out dataset"],
  ["Accessibility", "WCAG 2.2 AA qualification"],
  ["Critical security defects", "Zero known unresolved P0/P1 findings"],
];
const PRICING3: [string, string][] = [
  ["Community edition", "Free"], ["Researcher Pro", "₹499/month"], ["Professional team workspace", "₹1,999/month"],
  ["University competition platform", "₹9,999/month"], ["Private competition hosting", "₹14,999/event"],
  ["Enterprise evidence management", "₹24,999/month"], ["Enterprise self-hosted edition", "Custom"],
  ["Security recruitment services", "Contract-based"], ["Verification API", "Usage-based"],
];
const RCS10: [string, string, string][] = [
  ["RC1", "Recover and secure original application", "Source + assets recovered in prior work; standalone React build pending; GitHub branch + draft PR pending; production qualification not established"],
  ["RC2", "ScopeGuard, RBAC, tenant isolation", "Trustworthy authorization"],
  ["RC3", "Competition and adjudication engine", "Real private competitions"],
  ["RC4", "OSRP and independent verifier", "Flagship evidence capability"],
  ["RC5", "Authorized replay and isolated labs", "Reproducible validation"],
  ["RC6", "Governed AI and benchmarks", "Measured AI utility"],
  ["RC7", "Remediation and ecosystem integrations", "Enterprise development workflows"],
  ["RC8", "Campus leagues and SkillPassport", "Researcher network growth"],
  ["RC9", "Federation, SDKs and self-hosting", "Open ecosystem adoption"],
  ["RC10", "Independent security qualification", "Evidence-backed production release"],
];
const CONFIRMED: [string, string][] = [
  ["Nonportable container-scheme asset paths in the original archive", "Assets bundled with this prototype; standalone build must use portable imports (RC1)"],
  ["External actions API absent from the archive", "This prototype uses the hosted app-records API; standalone core ships its own backend (RC1–RC2)"],
  ["Hardcoded challenge stats, leaderboard and activity feeds", "Labelled demo/seeded everywhere; derived data (ledger, decisions) shown separately"],
  ["Predetermined Hackbot findings", "Labelled simulation candidates, human verification + Evidence Gate required"],
  ["Missing manifest, lockfile, backend, migrations and tests in original archive", "Standalone core RC1 deliverable; not claimed done here"],
];
function moduleStatusColor(s: string) {
  return s.startsWith("Live") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300"
    : s.startsWith("Standalone") ? "border-violet-400/50 bg-violet-500/10 text-violet-300"
    : s.startsWith("Simulation") ? "border-amber-400/50 bg-amber-500/10 text-amber-300"
    : s.startsWith("Manifest") ? "border-cyan-400/50 bg-cyan-500/10 text-cyan-300"
    : "border-white/20 bg-white/5 text-[var(--muted)]";
}
function MarketMoat() {
  const [tier, setTier] = useState(0);
  const [gapFilter, setGapFilter] = useState("All");
  const gaps = GAPS.filter(g => gapFilter === "All" || g[3] === gapFilter);
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Market &amp; Moats <DemoBadge>Hypotheses from supplied research</DemoBadge></h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">Competitor positions, vendor figures and G01–G20 gaps below are <b className="text-white/90">hypotheses from supplied research</b> — preliminary public-source analysis, not due diligence, and not a claim of market superiority. The strategy is not to clone any incumbent: it is to build open trust and evidence infrastructure that can integrate with the existing ecosystem. Vendor scale figures are vendor-reported, not independently audited.</p>

      <section className="mt-8" aria-label="Key lessons">
        <h2 className="text-2xl font-bold">Key lessons — what already exists at scale</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ["AI triage exists", "Agentic AI orchestration and AI-assisted triage are already commercialized by incumbents — Hackbot AI alone is not a moat."],
            ["Labs exist", "Realistic labs and free expert academies (including API/LLM topics) are mature — labs alone do not differentiate."],
            ["Certificates exist", "Publicly verifiable certifications already ship at scale — SkillPassport must be backed by validated work, not just issuance."],
            ["Evidence-based findings exist", "Continuous-validation vendors already offer evidence-based findings and fix verification — that ground is occupied, not empty."],
          ].map(([t, d]) => (
            <article key={t} className="rounded-3xl border border-amber-400/35 bg-amber-500/5 p-5">
              <h3 className="font-bold text-amber-200">{t}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[var(--muted)]">{d}</p>
            </article>
          ))}
        </div>
        <p className="mt-4 rounded-3xl border border-emerald-400/50 bg-emerald-500/5 px-5 py-4 text-[15px]">
          <b className="text-emerald-300">Differentiation hypothesis:</b> portable, open, independently verifiable security evidence across organizations and tools — OSRP receipts + ScopeGuard authorization + ReplayLab + DisputeCourt + SkillPassport. To be validated with researchers, sponsors and enterprise customers before major investment.
        </p>
      </section>

      <section className="mt-10" aria-label="Top 20 competitors">
        <h2 className="text-2xl font-bold">Top 20 strategic competitors <span className="mono text-sm font-normal text-[var(--muted)]">(ranked by relevance to this model, not revenue)</span></h2>
        <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Competitor tier">
          {COMPETITOR_TIERS.map(([label], i) => (
            <button key={label} onClick={() => setTier(i)} aria-pressed={tier === i}
              className={`rounded-full px-4 py-2 text-sm font-semibold transition ${tier === i ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{label.split(" — ")[0]}</button>
          ))}
        </div>
        <h3 className="mt-5 text-lg font-bold text-violet-300">{COMPETITOR_TIERS[tier][0]}</h3>
        <div className="mt-3 overflow-x-auto rounded-3xl border border-[var(--line)] bg-[var(--surface)]">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead><tr className="mono border-b border-[var(--line)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
              <th className="px-5 py-3.5">#</th><th className="px-3 py-3.5">Competitor</th><th className="px-3 py-3.5">Moat (hypothesis)</th><th className="px-5 py-3.5">Opportunity hypothesis</th>
            </tr></thead>
            <tbody>
              {COMPETITOR_TIERS[tier][1].map(([rank, name, moat, opp]) => (
                <tr key={rank} className="border-b border-[var(--line)]/60 last:border-0">
                  <td className="mono px-5 py-3.5 font-bold text-[var(--violet)]">{rank}</td>
                  <td className="px-3 py-3.5 font-bold">{name}</td>
                  <td className="px-3 py-3.5 text-[var(--muted)]">{moat}</td>
                  <td className="px-5 py-3.5 text-emerald-200/90">{opp}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {tier === 2 && <p className="mt-3 flex gap-2 text-sm text-amber-200"><AlertTriangle size={16} className="mt-0.5 shrink-0" /><span>Code4rena is excluded from the active top 20 in the supplied research after a reported wind-down — <b>verify independently</b> before relying on this.</span></p>}
      </section>

      <section className="mt-10" aria-label="Market gaps G01 to G20">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-2xl font-bold">Twenty market gaps</h2>
          <div className="flex gap-1.5" role="group" aria-label="Filter gaps by priority">
            {["All", "P0", "P1", "P2"].map(f => (
              <button key={f} onClick={() => setGapFilter(f)} aria-pressed={gapFilter === f}
                className={`mono rounded-full px-3.5 py-1.5 text-xs font-bold transition ${gapFilter === f ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{f}</button>
            ))}
          </div>
        </div>
        <div className="mt-4 overflow-x-auto rounded-3xl border border-[var(--line)] bg-[var(--surface)]">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead><tr className="mono border-b border-[var(--line)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
              <th className="px-5 py-3.5">ID</th><th className="px-3 py-3.5">Potential gap (hypothesis)</th><th className="px-3 py-3.5">Proposed solution</th><th className="px-3 py-3.5">Priority</th><th className="px-5 py-3.5">Honest status</th>
            </tr></thead>
            <tbody>
              {gaps.map(([id, gap, sol, pri, status]) => (
                <tr key={id} className="border-b border-[var(--line)]/60 last:border-0">
                  <td className="mono px-5 py-3 font-bold text-[var(--violet)]">{id}</td>
                  <td className="px-3 py-3">{gap}</td>
                  <td className="px-3 py-3 text-[var(--muted)]">{sol}</td>
                  <td className="px-3 py-3"><span className={`mono rounded-full border px-2.5 py-1 text-[11px] font-bold ${pri === "P0" ? "border-rose-400/60 bg-rose-500/10 text-rose-300" : pri === "P1" ? "border-amber-400/50 bg-amber-500/10 text-amber-300" : "border-white/20 bg-white/5 text-[var(--muted)]"}`}>{pri}</span></td>
                  <td className="px-5 py-3"><span className={`mono inline-block rounded-full border px-2.5 py-1 text-[11px] font-bold ${status.startsWith("Implemented") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300" : status === "Partial" ? "border-amber-400/50 bg-amber-500/10 text-amber-300" : "border-white/20 bg-white/5 text-[var(--muted)]"}`}>{status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-sm text-[var(--muted)]">P0 = G01–G07, the evidence foundation. “Partial” means a working prototype slice here, not a production capability.</p>
      </section>

      <section className="mt-10" aria-label="40 module ecosystem">
        <h2 className="text-2xl font-bold">40-module ecosystem · 8 suites</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">Roadmap modules are marked Roadmap — never presented as live.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {SUITES.map(([suite, mods]) => (
            <article key={suite} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <h3 className="font-bold text-violet-300">{suite}</h3>
              <ul className="mt-3 space-y-2">
                {mods.map(([name, status]) => (
                  <li key={name} className="flex flex-wrap items-center gap-2 text-sm">
                    <span className="min-w-0 flex-1 font-semibold">{name}</span>
                    <span className={`mono rounded-full border px-2 py-0.5 text-[10px] font-bold ${moduleStatusColor(status)}`}>{status}</span>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-2">
        <section aria-label="Twelve core engines">
          <h2 className="text-2xl font-bold">12 core engines</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {ENGINES12.map(([name, desc]) => (
              <article key={name} className="rounded-2xl border border-violet-400/25 bg-gradient-to-br from-violet-500/10 to-transparent p-4">
                <h3 className="font-bold text-violet-200">{name}</h3>
                <p className="mt-1 text-sm text-[var(--muted)]">{desc}</p>
              </article>
            ))}
          </div>
        </section>
        <section aria-label="Seven moats and flywheel">
          <h2 className="text-2xl font-bold">7 long-term moats</h2>
          <div className="mt-4 overflow-hidden rounded-3xl border border-[var(--line)] bg-[var(--surface)]">
            <ul className="divide-y divide-[var(--line)]">
              {MOATS.map(([moat, asset, def]) => (
                <li key={moat} className="flex flex-wrap items-center gap-2 px-5 py-3 text-sm">
                  <span className="min-w-0 flex-1"><b>{moat}</b><span className="block text-xs text-[var(--muted)]">{asset}</span></span>
                  <span className="mono text-xs font-bold text-[var(--emerald)]">{def}</span>
                </li>
              ))}
            </ul>
          </div>
          <h3 className="mt-6 font-bold">Network-effect flywheel <span className="mono text-xs font-normal text-[var(--muted)]">(proposed mechanism)</span></h3>
          <ol className="mt-3 flex flex-wrap items-center gap-2" aria-label="Flywheel: researchers, validated evidence, trust, sponsors, competitions, back to researchers">
            {["Researchers compete", "Validated evidence (OSRP)", "Portable trust grows", "Sponsors fund sprints", "More competitions", "↺ back to researchers"].map((step, i, arr) => (
              <li key={step} className="flex items-center gap-2">
                <span className={`rounded-full border px-3.5 py-2 text-[13px] font-bold ${i === arr.length - 1 ? "border-violet-400/60 bg-violet-500/10 text-violet-200" : "border-emerald-400/40 bg-emerald-500/5 text-emerald-200"}`}>{step}</span>
                {i < arr.length - 1 && <ChevronRight size={15} className="text-[var(--muted)]" aria-hidden />}
              </li>
            ))}
          </ol>
          <p className="mt-2.5 text-sm text-[var(--muted)]">Defensible only if real customers and researchers participate and the evidence stays trustworthy. Strongest combination: evidence network + open standard + trusted researcher network.</p>
        </section>
      </div>

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-2">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Measurable targets">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Measurable targets <DemoBadge>Proposed targets — not achieved results</DemoBadge></h2>
          <ul className="mt-4 divide-y divide-[var(--line)]">
            {TARGETS.map(([metric, target]) => (
              <li key={metric} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                <span className="min-w-0 flex-1 font-semibold">{metric}</span>
                <span className="mono text-right text-[13px] text-emerald-300">{target}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-[var(--muted)]">Publish measured results, not feature counts or subjective scores.</p>
        </section>
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Business model">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Business model <DemoBadge>Pricing hypotheses — not validated</DemoBadge></h2>
          <ul className="mt-4 divide-y divide-[var(--line)]">
            {PRICING3.map(([plan, price]) => (
              <li key={plan} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                <span className="min-w-0 flex-1 font-semibold">{plan}</span>
                <span className="mono font-extrabold text-[var(--emerald)]">{price}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-[var(--muted)]">Entry point hypothesis: open evidence platform + private competitions — not a global public marketplace on day one.</p>
        </section>
      </div>

      <section className="mt-10" aria-label="RC1 to RC10 roadmap">
        <h2 className="text-2xl font-bold">Development priorities · RC1–RC10</h2>
        <ol className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
          {RCS10.map(([rc, title, outcome]) => (
            <li key={rc} className={`rounded-3xl border p-5 ${rc === "RC1" ? "border-amber-400/50 bg-amber-500/5" : "border-[var(--line)] bg-[var(--surface)]"}`}>
              <p className="mono text-sm font-extrabold text-[var(--emerald)]">{rc}</p>
              <h3 className="mt-1.5 font-bold leading-snug">{title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-[var(--muted)]">{outcome}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="mt-10 rounded-3xl border border-amber-400/40 bg-amber-500/5 p-5 sm:p-6" aria-label="Confirmed source findings">
        <h2 className="text-xl font-bold">Independently confirmed source findings — and disposition in the 3.0 package</h2>
        <ul className="mt-4 space-y-3">
          {CONFIRMED.map(([finding, disposition]) => (
            <li key={finding} className="grid gap-1 text-sm sm:grid-cols-2 sm:gap-4">
              <span className="flex gap-2"><AlertTriangle size={15} className="mt-0.5 shrink-0 text-amber-300" /><b>{finding}</b></span>
              <span className="text-[var(--muted)]">{disposition}</span>
            </li>
          ))}
        </ul>
        <p className="mt-4 text-sm text-amber-200">Production qualification: <b>not established</b>. Honesty labels are a feature.</p>
      </section>
    </div>
  );
}

/* ================= AUDIT & ROADMAP ================= */
const AUDIT: [string, string, string][] = [
  ["A01", "No authentication supplied", "Standalone core RC1–RC2"],
  ["A02", "Triage open via navigation (no RBAC)", "Partial — demo role UI; server RBAC in standalone core"],
  ["A03", "Ownership / tenant isolation unverified", "Standalone core RC2"],
  ["A04", "Users can validate own reports", "Fixed in web prototype — independent-judge rule"],
  ["A05", "Hackbot has no execution sandbox", "Roadmap RC5 — labelled simulation only"],
  ["A06", "Receipt timestamp client-controlled", "Roadmap RC4 — RFC 3161 trusted timestamps"],
  ["A07", "SHA-256 receipts unsigned", "Partial — ProofVerify now; Ed25519 countersignature RC4"],
  ["A08", "No scope enforcement", "Fixed in web prototype — ScopeGuard"],
  ["A09", "Bounty awards calculated in frontend", "Partial — RewardLedger; transactional ledger in standalone core"],
  ["A10", "Hackbot predetermined findings", "Partial — labelled candidates, verify in scope; real AI RC6"],
  ["A11", "Custom severity math", "Fixed — official CVSS 3.1 + CVSS Studio"],
  ["A12", "Duplicate check vs seed titles only", "Fixed — DuplicateIQ vs persisted submissions"],
  ["A13", "Triage decisions lost on unmount", "Fixed — decisions persist in app records"],
  ["A14", "Points without durable transaction", "Fixed — idempotent RewardLedger entries"],
  ["A15", "Countdown resets on reload", "Fixed — persisted sprint deadline"],
  ["A16", "Invite codes via Math.random()", "Fixed — crypto.getRandomValues"],
  ["A17", "Submit to unjoined challenges", "Fixed — joined-only submission"],
  ["A18", "Failed save silently session-only", "Fixed — explicit Pending Save + retry"],
  ["A19", "Hardcoded leaderboard", "Partial — labelled seeded; ledger points derived"],
  ["A20", "Live feed cycles preset events", "Partial — labelled demo feed; real streaming roadmap"],
  ["A21", "No standalone build manifest", "Standalone core RC1"],
  ["A22", "Extensive TypeScript any", "Partial — typed core paths; strict pass roadmap"],
  ["A23", "No tests or CI", "Standalone core / Roadmap RC8"],
  ["A24", "No reduced-motion support", "Fixed — prefers-reduced-motion CSS"],
  ["A25", "No monitoring / recovery tooling", "Roadmap RC8"],
];
const MODULES: [string, string, string][] = [
  ["01 Arena", "Live competition dashboard", "Live in prototype"], ["02 ChallengeHub", "Authorized challenge catalog", "Live in prototype"],
  ["03 BugSubmit", "Structured reporting", "Live in prototype"], ["04 Hackbot AI", "Scope-restricted assistant", "Live in prototype (simulation)"],
  ["05 Leaderboard", "Verified rankings", "Live in prototype (seeded)"], ["06 TriageCenter", "Independent review", "Live in prototype"],
  ["07 ScopeGuard", "Authorization policies", "Live in prototype"], ["08 CyberLab", "Isolated training labs", "Roadmap RC5"],
  ["09 ProofVault", "Encrypted evidence storage", "Standalone core"], ["10 ProofVerify", "Receipt verification", "Live in prototype"],
  ["11 ReplayLab", "Reproducible validation", "Roadmap"], ["12 DuplicateIQ", "Duplicate assessment", "Live in prototype"],
  ["13 CVSS Studio", "Standards severity scoring", "Live in prototype"], ["14 SponsorHub", "Sponsor programs", "Live in prototype"],
  ["15 RewardLedger", "Auditable rewards", "Live in prototype"], ["16 TeamSpace", "Team collaboration", "Live in prototype (basic)"],
  ["17 CyberAcademy", "Learning paths", "Live in prototype"], ["18 SkillPassport", "Verified credentials", "Live in prototype (preview)"],
  ["19 AI Security Arena", "LLM/agent evaluation", "Roadmap RC6"], ["20 RemediationHub", "Fix tracking & retest", "Live in prototype"],
  ["21 DevSecOps Connect", "Repo/CI integrations", "Roadmap RC7"], ["22 ComplianceCenter", "Governance & disclosure", "Roadmap"],
  ["23 SecurityAnalytics", "Program analytics", "Roadmap"], ["24 AdminControl", "Platform administration", "Standalone core"],
];
const ENGINES = [
  ["ScopeGuard Engine", "Explicit target authorization and testing boundaries."],
  ["Isolation Engine", "Ephemeral, resource-limited security labs."],
  ["Hackbot AI Engine", "Evidence-grounded analysis and defensive assistance."],
  ["Proof Engine", "Canonical evidence, signatures and trusted timestamps."],
  ["Replay Engine", "Independent validation of authorized lab findings."],
  ["Triage Engine", "Severity, duplicates, review and dispute handling."],
  ["Competition Engine", "Fair scoring, event deadlines and rankings."],
  ["Reward Engine", "Auditable rewards and approved payout workflows."],
];
const RCS: [string, string, string, string][] = [
  ["RC1", "Standalone foundation", "Weeks 1–2", "Reproducible build, auth, database, API validation, tests."],
  ["RC2", "Security & governance", "Weeks 3–4", "RBAC, tenant isolation, scope authorization, secure invitations, audit logs."],
  ["RC3", "Competition infrastructure", "Weeks 5–6", "Persistent events, deadlines, rankings, duplicates, transactional rewards."],
  ["RC4", "Verifiable evidence", "Weeks 7–8", "Signed receipts (Ed25519), RFC 3161 timestamps, encrypted evidence storage."],
  ["RC5", "Real authorized laboratories", "Weeks 9–12", "Isolated workers, resource controls, lifecycle management, boundary testing."],
  ["RC6", "Hackbot AI", "Weeks 13–16", "Real model integration, evidence-grounded analysis, policy enforcement."],
  ["RC7", "Enterprise ecosystem", "Weeks 17–20", "SponsorHub depth, CyberAcademy, SkillPassport, repository integrations."],
  ["RC8", "Production qualification", "Weeks 21–24", "Accessibility, three-browser tests, DR, SBOM, independent security assessment."],
];
const CHECKLIST = [
  "All six original modules preserved", "All 25 audit requirements addressed", "Real authentication and tenant isolation",
  "Official CVSS scoring validated", "Real database persistence and recovery", "Independent signed receipt verification",
  "Authorized lab isolation independently tested", "Real AI evaluation with reproducible benchmarks",
  "No simulated production findings or earnings", "Chromium, Firefox and WebKit tests", "WCAG 2.2 AA accessibility qualification",
  "Complete SBOM and signed build provenance", "Independent adversarial security assessment", "Reproducible release ZIP and SHA256SUMS",
];
const PRICING: [string, string, string][] = [
  ["Community", "Free", "Students and researchers"], ["Hunter Pro", "₹499/month", "Individual researchers"],
  ["Team Pro", "₹1,999/month", "Research teams"], ["Campus", "₹9,999/month", "Educational institutions"],
  ["Sponsor", "₹24,999/month", "Security program sponsors"], ["Enterprise", "Custom", "Private enterprise programs"],
];
function auditStatusColor(s: string) {
  return s.startsWith("Fixed") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300"
    : s.startsWith("Partial") ? "border-amber-400/50 bg-amber-500/10 text-amber-300"
    : s.startsWith("Standalone") ? "border-violet-400/50 bg-violet-500/10 text-violet-300"
    : "border-white/20 bg-white/5 text-[var(--muted)]";
}
/* ================= RC1 SOURCE RECOVERY (uploaded source audit) ================= */
const RC1_FILES = ["app.py", "server.py", "test_app.py", "verify.py", "docker-compose.yml", "ARCHITECTURE.md", "AUDIT-REMEDIATION.md", "ROADMAP.md", "bugbountython.py", "App.tsx"];
const RC1_TABS: [string, string, string[]][] = [
  ["findings", "Audit findings", [
    "Uploaded backend is newer than the prior Ultimate 2.0 core.",
    "Ed25519 receipts are implemented via the cryptography dependency — docs corrected: A07 is Ed25519, not HMAC, and the backend is not stdlib-only.",
    "Cross-tenant triage is blocked, and the reward pool cap is enforced.",
    "ScopeGuard hostname matching is stricter (lookalike domains rejected).",
    "The offline verifier uses a trusted public key.",
    "Uploaded App.tsx is the pre-3.0 baseline: 14 tabs, no OSRP or Blueprint views. It is preserved as legacy/App.ultimate-2.0.tsx in the RC1 pack.",
  ]],
  ["pack", "RC1 pack contents", [
    "Standalone frontend scaffold uses the current 3.0 source with portable relative asset imports (hero.webp, hackbot.webp) — no container paths.",
    "package.json plus Vite, TypeScript, Tailwind and PostCSS configs included.",
    "localStorage records fallback is labelled demo persistence — it is not server authentication.",
    "Backend server now serves frontend/dist and its assets.",
    "Demo records endpoint is disabled unless BUGBOUNTYTHON_RECORDS_DEV=1.",
    "Docker Compose sets DB and key paths on the data volume; Dockerfile and requirements included.",
    "Download provided in chat: Bugython-RC1-Standalone.zip — 2,430,309 bytes, with SHA256SUMS updated. Verify the checksum before running anything.",
  ]],
  ["tests", "Tests", [
    "Backend tests: 8/8 pass — including receipt tamper detection, ScopeGuard lookalike domains, cross-tenant triage blocking, and the reward pool cap.",
    "OSRP protocol tests: 15/15 pass.",
    "Passing local tests are evidence, not independent qualification — see “Not qualified”.",
  ]],
  ["pending", "Not qualified", [
    "npm build was not run in the packaging environment: npm unavailable and Node is 16. No lockfile, no CI.",
    "No GitHub branch or draft PR yet.",
    "Still pending: PostgreSQL, OIDC, MFA, isolated labs, real AI, RFC 3161 trusted timestamps, and independent assessment.",
    "Qualification stays 37/100 and full acceptance gates stay 0/16 until the build and independent evidence exist.",
  ]],
];
function Rc1Panel() {
  const [tab, setTab] = useState("findings");
  const active = RC1_TABS.find(t => t[0] === tab) || RC1_TABS[0];
  return (
    <section className="mt-8 rounded-3xl border border-cyan-400/40 bg-gradient-to-br from-cyan-500/10 via-[var(--surface)] to-emerald-500/5 p-5 sm:p-6" aria-label="RC1 Source Recovery">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-bold"><FileCheck2 size={22} className="text-cyan-300" /> RC1 Source Recovery</h2>
        <span className="mono rounded-full border border-cyan-400/50 bg-cyan-500/10 px-3 py-1 text-[11px] font-bold text-cyan-200">UPLOADED SOURCE AUDIT</span>
        <span className="mono rounded-full border border-amber-400/60 bg-amber-500/10 px-3 py-1 text-[11px] font-bold text-amber-300">NOT PRODUCTION-QUALIFIED</span>
      </div>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--muted)]">
        Status after auditing the uploaded source: the backend recovered is <b className="text-white/90">newer than the prior Ultimate 2.0 core</b> (real Ed25519 receipts, cross-tenant triage blocked, pool cap enforced), while the uploaded frontend was the <b className="text-white/90">pre-3.0 baseline</b> and is preserved as legacy in the pack. All existing views, workflows, data and images in this app are preserved.
      </p>
      <dl className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" aria-label="RC1 status summary">
        {[["Backend tests", "8/8 pass"], ["OSRP protocol tests", "15/15 pass"], ["Qualification", "37/100"], ["Full acceptance gates", "0/16"], ["Bugython RC1 zip (in chat)", "2,430,309 bytes"]].map(([l, v]) => (
          <div key={l} className="rounded-2xl border border-[var(--line)] bg-black/30 px-4 py-3.5">
            <dt className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{l}</dt>
            <dd className={`mono mt-1 break-words text-lg font-extrabold ${v === "0/16" || v === "37/100" ? "text-amber-300" : "text-[var(--emerald)]"}`}>{v}</dd>
          </div>
        ))}
      </dl>
      <h3 className="mt-5 text-sm font-bold">Uploaded files inspected <span className="mono text-xs font-normal text-[var(--muted)]">({RC1_FILES.length})</span></h3>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Uploaded files inspected">
        {RC1_FILES.map(f => (
          <li key={f} className="mono rounded-full border border-cyan-400/30 bg-black/30 px-3 py-1.5 text-xs font-semibold text-cyan-100 [overflow-wrap:anywhere]">{f}</li>
        ))}
      </ul>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="RC1 detail sections">
        {RC1_TABS.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id}
            className={`rounded-full px-4 py-2 text-sm font-bold transition ${tab === id ? (id === "pending" ? "bg-amber-400 text-black" : "bg-[var(--emerald)] text-black") : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
            {label}
          </button>
        ))}
      </div>
      <div className="mt-4 rounded-2xl border border-[var(--line)] bg-black/30 p-4 sm:p-5" aria-live="polite">
        <h3 className="flex items-center gap-2 font-bold">
          {active[0] === "pending" ? <AlertTriangle size={17} className="shrink-0 text-amber-300" /> : active[0] === "tests" ? <FlaskConical size={17} className="shrink-0 text-[var(--emerald)]" /> : active[0] === "pack" ? <Download size={17} className="shrink-0 text-cyan-300" /> : <ShieldCheck size={17} className="shrink-0 text-[var(--emerald)]" />}
          {active[1]}
        </h3>
        <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[var(--muted)]">
          {active[2].map(line => (
            <li key={line} className="flex gap-2.5">
              {active[0] === "pending"
                ? <X size={15} className="mt-0.5 shrink-0 text-amber-300" aria-hidden />
                : <Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" aria-hidden />}
              <span className="[overflow-wrap:anywhere]">{line}</span>
            </li>
          ))}
        </ul>
      </div>
      <p className="mono mt-4 text-xs leading-relaxed text-[var(--muted)]">
        Bugython-RC1-Standalone.zip · 2,430,309 bytes · SHA256SUMS updated · provided in chat — verify before running · demo records endpoint off unless <span className="text-cyan-200">BUGBOUNTYTHON_RECORDS_DEV=1</span>
      </p>
    </section>
  );
}
/* ================= OSRP UPLOAD AUDIT (uploaded OSRP file audit) ================= */
const OSRP_UPLOAD_FILES = ["OSRP-SCHEMA-NOTES.md", "test-vectors.json", "init.py", "cli.py", "cvss4.py", "jcs.py", "receipt_1.py", "receipt.py", "test_blueprint.py", "test_osrp.py"];
const OSRP_MISSING = ["trust.py", "manifests", "docs/openapi.json", "release SBOM", "MCP server"];
function OsrpUploadAuditPanel() {
  const [tab, setTab] = useState("canonical");
  const tabs: [string, string, string[]][] = [
    ["canonical", "Canonical decision", [
      "receipt_1.py content is the current receipt.py — it adds RFC 8785 canonicalization, schema osrp/v1, expanded receipt types (checkpoint, key_rotation, key_revocation), and legacy canonical verification.",
      "The uploaded receipt.py is the older legacy version and is preserved as legacy/receipt-legacy.py.",
      "All other uploaded files match protocol-core exactly.",
    ]],
    ["tests", "Tests & CLI", [
      "As uploaded: test_osrp passes 7/7; test_blueprint fails importing osrp.trust (trust.py was not in the upload).",
      "With the canonical receipt and the missing pieces supplied, tests pass 15/15.",
      "The CLI verifies the positive test vector and rejects the tampered negative vector with a receipt_hash or signature mismatch.",
    ]],
    ["downloads", "Downloads in chat", [
      "OSRP-Verifier-v1.2.zip — 68,255 bytes, with no receipt_1 duplicate inside.",
      "Bugython-RC1-Standalone.zip — 2,430,309 bytes.",
      "SHA256SUMS updated for both packs. Verify the checksum before running anything.",
    ]],
    ["cautions", "Cautions — not qualified", [
      "Pure-Python Ed25519 is a reference implementation, not constant-time production cryptography. Production signing needs an audited library.",
      "CVSS 4.0 scoring is pending a qualified macrovector table.",
      "RFC 3161 trusted timestamps are pending.",
      "Qualification remains 37/100 and full acceptance gates remain 0/16. Passing local tests are evidence, not independent qualification.",
    ]],
  ];
  const active = tabs.find(t => t[0] === tab) || tabs[0];
  return (
    <section className="mt-8 rounded-3xl border border-cyan-400/40 bg-gradient-to-br from-cyan-500/10 via-[var(--surface)] to-emerald-500/5 p-5 sm:p-6" aria-label="OSRP Upload Audit">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-bold"><FileJson size={22} className="text-cyan-300" /> OSRP Upload Audit</h2>
        <span className="mono rounded-full border border-cyan-400/50 bg-cyan-500/10 px-3 py-1 text-[11px] font-bold text-cyan-200">UPLOADED SOURCE AUDIT</span>
        <span className="mono rounded-full border border-amber-400/60 bg-amber-500/10 px-3 py-1 text-[11px] font-bold text-amber-300">NOT PRODUCTION-QUALIFIED</span>
      </div>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--muted)]">
        Status after auditing the uploaded OSRP files: <b className="text-white/90">receipt_1.py is the canonical current receipt.py</b> (RFC 8785 canonicalization, schema osrp/v1, expanded receipt types, legacy canonical verification); the uploaded receipt.py is preserved as <span className="mono text-cyan-200">legacy/receipt-legacy.py</span>. Every other uploaded file matches protocol-core exactly. All existing views, workflows, data and images in this app are preserved.
      </p>
      <dl className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" aria-label="OSRP upload audit summary">
        {[["Uploaded files", "10"], ["test_osrp (as uploaded)", "7/7 pass"], ["test_blueprint (as uploaded)", "fails · osrp.trust"], ["With canonical + missing pieces", "15/15 pass"], ["Qualification · gates", "37/100 · 0/16"]].map(([l, v]) => (
          <div key={l} className="rounded-2xl border border-[var(--line)] bg-black/30 px-4 py-3.5">
            <dt className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{l}</dt>
            <dd className={`mono mt-1 break-words text-lg font-extrabold ${v.startsWith("37") || v.startsWith("fails") ? "text-amber-300" : "text-[var(--emerald)]"}`}>{v}</dd>
          </div>
        ))}
      </dl>
      <h3 className="mt-5 text-sm font-bold">Uploaded files inspected <span className="mono text-xs font-normal text-[var(--muted)]">({OSRP_UPLOAD_FILES.length})</span></h3>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Uploaded OSRP files inspected">
        {OSRP_UPLOAD_FILES.map(f => (
          <li key={f} className="mono rounded-full border border-cyan-400/30 bg-black/30 px-3 py-1.5 text-xs font-semibold text-cyan-100 [overflow-wrap:anywhere]">{f}</li>
        ))}
      </ul>
      <h3 className="mt-5 text-sm font-bold">Missing from the upload</h3>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Files missing from the upload">
        {OSRP_MISSING.map(f => (
          <li key={f} className="mono rounded-full border border-amber-400/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-200 [overflow-wrap:anywhere]">{f}</li>
        ))}
      </ul>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="OSRP upload audit detail sections">
        {tabs.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id}
            className={`rounded-full px-4 py-2 text-sm font-bold transition ${tab === id ? (id === "cautions" ? "bg-amber-400 text-black" : "bg-[var(--emerald)] text-black") : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
            {label}
          </button>
        ))}
      </div>
      <div className="mt-4 rounded-2xl border border-[var(--line)] bg-black/30 p-4 sm:p-5" aria-live="polite">
        <h3 className="flex items-center gap-2 font-bold">
          {active[0] === "cautions" ? <AlertTriangle size={17} className="shrink-0 text-amber-300" /> : active[0] === "tests" ? <FlaskConical size={17} className="shrink-0 text-[var(--emerald)]" /> : active[0] === "downloads" ? <Download size={17} className="shrink-0 text-cyan-300" /> : <ShieldCheck size={17} className="shrink-0 text-[var(--emerald)]" />}
          {active[1]}
        </h3>
        <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[var(--muted)]">
          {active[2].map(line => (
            <li key={line} className="flex gap-2.5">
              {active[0] === "cautions"
                ? <X size={15} className="mt-0.5 shrink-0 text-amber-300" aria-hidden />
                : <Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" aria-hidden />}
              <span className="[overflow-wrap:anywhere]">{line}</span>
            </li>
          ))}
        </ul>
      </div>
      <p className="mono mt-4 text-xs leading-relaxed text-[var(--muted)]">
        OSRP-Verifier-v1.2.zip · 68,255 bytes · Bugython-RC1-Standalone.zip · 2,430,309 bytes · SHA256SUMS updated · provided in chat — verify before running
      </p>
    </section>
  );
}
/* ================= FRONTEND UPLOAD AUDIT (uploaded frontend scaffold audit) ================= */
const FRONTEND_UPLOAD_FILES = ["App.tsx", "index.css", "main.tsx", "vite-env.d.ts", "index.html", "package.json", "postcss.config.js", "tailwind.config.js", "tsconfig.json", "vite.config.ts"];
const FRONTEND_ASSETS = ["hero.webp", "hackbot.webp"];
function FrontendUploadAuditPanel() {
  const [tab, setTab] = useState("match");
  const tabs: [string, string, string[]][] = [
    ["match", "Exact match", [
      "All ten uploaded frontend files matched the RC1 frontend exactly: App.tsx, index.css, main.tsx, vite-env.d.ts, index.html, package.json, postcss.config.js, tailwind.config.js, tsconfig.json and vite.config.ts.",
      "The uploaded App.tsx was a prior RC1 snapshot — it did not include the RC1 Source Recovery or OSRP Upload Audit panels that this artifact has.",
      "The RC1 standalone App.tsx was upgraded from the current artifact source: portable relative asset imports, localStorage records fallback, 297,199 bytes, 3,628 lines, no container paths.",
      "Assets hero.webp and hackbot.webp were not in the upload and remain in frontend/src/assets — every existing view, workflow, data and image in this app is preserved.",
    ]],
    ["fixes", "Fixes applied", [
      "Build script changed from tsc -b to tsc --noEmit — tsconfig has noEmit true, no composite and no references, so tsc -b could never build.",
      "Added a typecheck script, Node >=18 engines, .nvmrc 20 and .gitignore.",
      "PostCSS and Tailwind configs import cleanly as ES modules; package.json and tsconfig.json parse cleanly.",
      "Download in chat: Bugython-RC1-Standalone.zip at 2,430,309 bytes, SHA256SUMS updated. Verify the checksum before running anything.",
    ]],
    ["pending", "Still pending", [
      "Still pending: npm install, lockfile, tsc typecheck, Vite build, browser test and CI.",
      "The packaging environment runs Node 16 with no npm; Vite 5 needs Node 18+.",
      "The Google Fonts import is an external runtime dependency — self-host the fonts for offline builds.",
      "Qualification remains 37/100 and full acceptance gates remain 0/16. This audit is evidence, not independent qualification.",
    ]],
  ];
  const active = tabs.find(t => t[0] === tab) || tabs[0];
  return (
    <section className="mt-8 rounded-3xl border border-cyan-400/40 bg-gradient-to-br from-cyan-500/10 via-[var(--surface)] to-emerald-500/5 p-5 sm:p-6" aria-label="Frontend Upload Audit">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-bold"><FileJson size={22} className="text-cyan-300" /> Frontend Upload Audit</h2>
        <span className="mono rounded-full border border-cyan-400/50 bg-cyan-500/10 px-3 py-1 text-[11px] font-bold text-cyan-200">UPLOADED FRONTEND AUDIT</span>
        <span className="mono rounded-full border border-amber-400/60 bg-amber-500/10 px-3 py-1 text-[11px] font-bold text-amber-300">NOT PRODUCTION-QUALIFIED</span>
      </div>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--muted)]">
        Status after auditing the uploaded frontend scaffold: <b className="text-white/90">all ten files matched the RC1 frontend exactly</b>, but the uploaded App.tsx was a prior RC1 snapshot without the RC1 Source Recovery and OSRP Upload Audit panels. The RC1 standalone App.tsx was upgraded from the current artifact source (297,199 bytes, 3,628 lines, portable relative asset imports, no container paths). All existing views, workflows, data and images in this app are preserved.
      </p>
      <dl className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" aria-label="Frontend upload audit summary">
        {[["Uploaded files", "10 / 10 match"], ["Standalone App.tsx", "297,199 bytes"], ["Lines", "3,628"], ["Bugython RC1 zip (in chat)", "2,430,309 bytes"], ["Qualification · gates", "37/100 · 0/16"]].map(([l, v]) => (
          <div key={l} className="rounded-2xl border border-[var(--line)] bg-black/30 px-4 py-3.5">
            <dt className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{l}</dt>
            <dd className={`mono mt-1 break-words text-lg font-extrabold ${v.startsWith("37") ? "text-amber-300" : "text-[var(--emerald)]"}`}>{v}</dd>
          </div>
        ))}
      </dl>
      <h3 className="mt-5 text-sm font-bold">Uploaded frontend files inspected <span className="mono text-xs font-normal text-[var(--muted)]">({FRONTEND_UPLOAD_FILES.length})</span></h3>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Uploaded frontend files inspected">
        {FRONTEND_UPLOAD_FILES.map(f => (
          <li key={f} className="mono rounded-full border border-cyan-400/30 bg-black/30 px-3 py-1.5 text-xs font-semibold text-cyan-100 [overflow-wrap:anywhere]">{f}</li>
        ))}
      </ul>
      <h3 className="mt-5 text-sm font-bold">Assets not in the upload — remain in <span className="mono text-cyan-200">frontend/src/assets</span></h3>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Assets remaining in frontend src assets">
        {FRONTEND_ASSETS.map(f => (
          <li key={f} className="mono rounded-full border border-amber-400/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-200 [overflow-wrap:anywhere]">{f}</li>
        ))}
      </ul>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="Frontend upload audit detail sections">
        {tabs.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} aria-pressed={tab === id}
            className={`rounded-full px-4 py-2 text-sm font-bold transition ${tab === id ? (id === "pending" ? "bg-amber-400 text-black" : "bg-[var(--emerald)] text-black") : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>
            {label}
          </button>
        ))}
      </div>
      <div className="mt-4 rounded-2xl border border-[var(--line)] bg-black/30 p-4 sm:p-5" aria-live="polite">
        <h3 className="flex items-center gap-2 font-bold">
          {active[0] === "pending" ? <AlertTriangle size={17} className="shrink-0 text-amber-300" /> : active[0] === "fixes" ? <Wrench size={17} className="shrink-0 text-cyan-300" /> : <ShieldCheck size={17} className="shrink-0 text-[var(--emerald)]" />}
          {active[1]}
        </h3>
        <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[var(--muted)]">
          {active[2].map(line => (
            <li key={line} className="flex gap-2.5">
              {active[0] === "pending"
                ? <X size={15} className="mt-0.5 shrink-0 text-amber-300" aria-hidden />
                : <Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" aria-hidden />}
              <span className="[overflow-wrap:anywhere]">{line}</span>
            </li>
          ))}
        </ul>
      </div>
      <p className="mono mt-4 text-xs leading-relaxed text-[var(--muted)]">
        Bugython-RC1-Standalone.zip · 2,430,309 bytes · SHA256SUMS updated · provided in chat — verify before running · packaging env Node 16, no npm · Vite 5 needs Node 18+
      </p>
    </section>
  );
}
function AuditRoadmap() {
  const [filter, setFilter] = useState("All");
  const shown = AUDIT.filter(([, , s]) => filter === "All" || s.startsWith(filter));
  return (
    <div className="pt-8">
      <h1 className="text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Audit &amp; Roadmap</h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">The technical audit, in the open. Engineering maturity was assessed at <b className="text-white">32/100</b> for the earlier prototype (concept potential 94/100); after the uploaded-source audit and RC1 recovery, qualification stands at <b className="text-amber-300">37/100</b> with full acceptance gates at <b className="text-amber-300">0/16</b> — target is evidence-backed quality, not a claimed score. <b className="text-amber-300">This build is not production-qualified.</b> Honesty labels are a feature.</p>

      <Rc1Panel />

      <OsrpUploadAuditPanel />

      <FrontendUploadAuditPanel />

      <section className="mt-8" aria-label="Audit findings A01 to A25">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-2xl font-bold">Findings A01–A25</h2>
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by status">
            {["All", "Fixed", "Partial", "Standalone", "Roadmap"].map(f => (
              <button key={f} onClick={() => setFilter(f)} aria-pressed={filter === f}
                className={`mono rounded-full px-3.5 py-1.5 text-xs font-bold transition ${filter === f ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{f}</button>
            ))}
          </div>
        </div>
        <div className="mt-4 overflow-x-auto rounded-3xl border border-[var(--line)] bg-[var(--surface)]">
          <table className="w-full min-w-[620px] text-left text-sm">
            <thead><tr className="mono border-b border-[var(--line)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
              <th className="px-5 py-3.5">ID</th><th className="px-3 py-3.5">Finding</th><th className="px-5 py-3.5">Honest status</th>
            </tr></thead>
            <tbody>
              {shown.map(([id, finding, status]) => (
                <tr key={id} className="border-b border-[var(--line)]/60 last:border-0">
                  <td className="mono px-5 py-3 font-bold text-[var(--violet)]">{id}</td>
                  <td className="px-3 py-3">{finding}</td>
                  <td className="px-5 py-3"><span className={`mono inline-block rounded-full border px-2.5 py-1 text-[11px] font-bold ${auditStatusColor(status)}`}>{status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-10" aria-label="RC1 to RC8 roadmap">
        <h2 className="text-2xl font-bold">Ultimate upgrade roadmap · RC1–RC8</h2>
        <ol className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {RCS.map(([rc, title, when, desc]) => (
            <li key={rc} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <p className="mono text-sm font-extrabold text-[var(--emerald)]">{rc} <span className="font-medium text-[var(--muted)]">· {when}</span></p>
              <h3 className="mt-1.5 font-bold">{title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-[var(--muted)]">{desc}</p>
            </li>
          ))}
        </ol>
        <p className="mt-3 text-sm text-[var(--muted)]">Indicative six-month roadmap. RC1–RC4 first: a trustworthy competition platform with signed evidence is valuable before hosted execution labs.</p>
      </section>

      <section className="mt-10" aria-label="24 module map">
        <h2 className="text-2xl font-bold">24-module ecosystem</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {MODULES.map(([name, purpose, status]) => (
            <article key={name} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
              <h3 className="font-bold">{name}</h3>
              <p className="mt-0.5 text-sm text-[var(--muted)]">{purpose}</p>
              <span className={`mono mt-2.5 inline-block rounded-full border px-2.5 py-1 text-[11px] font-bold ${status.startsWith("Live") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300" : status.startsWith("Standalone") ? "border-violet-400/50 bg-violet-500/10 text-violet-300" : "border-white/20 bg-white/5 text-[var(--muted)]"}`}>{status}</span>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-10" aria-label="Eight core engines">
        <h2 className="text-2xl font-bold">Eight core platform engines</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {ENGINES.map(([name, desc]) => (
            <article key={name} className="rounded-2xl border border-violet-400/25 bg-gradient-to-br from-violet-500/10 to-transparent p-4">
              <h3 className="font-bold text-violet-200">{name}</h3>
              <p className="mt-1 text-sm leading-relaxed text-[var(--muted)]">{desc}</p>
            </article>
          ))}
        </div>
      </section>

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-2">
        <section className="rounded-3xl border border-amber-400/40 bg-amber-500/5 p-5 sm:p-6" aria-label="Production qualification checklist">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Production qualification <span className="mono rounded-full border border-amber-400/60 px-3 py-1 text-sm text-amber-300">0/14 · not yet qualified</span></h2>
          <ul className="mt-4 space-y-2 text-sm text-[var(--muted)]">
            {CHECKLIST.map(c => (
              <li key={c} className="flex gap-2.5"><span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded border border-[var(--line)] text-[10px]" aria-hidden> </span><span>{c}</span></li>
            ))}
          </ul>
          <p className="mt-4 text-sm text-amber-200">Proposed acceptance gates — none independently qualified yet. We will not claim otherwise.</p>
        </section>
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Illustrative pricing">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Pricing <DemoBadge>Illustrative only</DemoBadge></h2>
          <ul className="mt-4 divide-y divide-[var(--line)]">
            {PRICING.map(([plan, price, who]) => (
              <li key={plan} className="flex flex-wrap items-center gap-2 py-3 text-sm">
                <span className="min-w-0 flex-1"><b>{plan}</b><span className="block text-xs text-[var(--muted)]">{who}</span></span>
                <span className="mono font-extrabold text-[var(--emerald)]">{price}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-[var(--muted)]">From the audit's proposed business model — illustrative scenario pricing, not an offer. India-first: campus leagues, INR pricing, English / Malayalam / Hindi over time.</p>
        </section>
      </div>
    </div>
  );
}

/* ================= BLUEPRINT / ARCHITECTURE (Ultimate 3.0 MAX) =================
   Target architecture is labelled as target throughout — never as
   implemented functionality. Statuses: Live prototype, Standalone core,
   Manifest only, Simulation only, Roadmap. */
const BP_STATS: [string, string][] = [["40", "modules"], ["12", "core engines"], ["16", "security domains"], ["20", "market gaps"], ["10", "release phases"], ["100", "target quality score"]];
const BP_MODULE_NOTES: Record<string, string> = {
  "CyberLab": "Roadmap — execution disabled pending qualified isolation",
  "Hackbot AI": "Simulation only — no real model, no scanning",
  "ReplayLab": "Manifest only — nothing executes",
  "RegressionGuard": "Manifest only — regression result bound into receipts",
};
const BP_ENGINES: [string, string, string][] = [
  ["ScopeGuard", "Explicit authorization, policy evaluation, expiration", "Core"],
  ["Isolation", "Authorized lab lifecycle, limits, containment", "Disabled — pending qualified infrastructure"],
  ["Hackbot AI", "Model routing, defensive assistance, evidence grounding", "Simulation only"],
  ["Proof", "Canonical receipts, signatures, timestamp verification", "Core"],
  ["Replay", "Deterministic reproduction of supported evidence", "Manifest only"],
  ["Triage", "CVSS, duplicate review, validation, appeals", "Core"],
  ["Competition", "Enrollment, deadlines, ranking, scoring", "Core — partial"],
  ["Reward", "Atomic ledger entries, reward reconciliation", "Core"],
  ["TrustGraph", "Credential trust, issuer reputation, revocation", "Core — partial"],
  ["ModelBench", "Reproducible model evaluation", "Roadmap"],
  ["Remediation", "Version-bound fixes, regression evidence", "Core — partial"],
  ["Federation", "Open schemas, adapters, interoperable credentials", "Schema — partial"],
];
const BP_DOMAINS = ["Web application security", "API security", "Mobile security", "Cloud security", "Smart contract security", "AI and LLM security", "Agent and MCP security", "Software supply chain", "Container security", "Kubernetes security", "Identity and access security", "Privacy and data protection", "WASM security", "IoT security", "Secure code review", "Cryptographic assurance"];
const BP_LIFECYCLE: [string, string][] = [
  ["Authorize", "Record approved scope, policy and asset identity"],
  ["Collect", "Collect permitted evidence, calculate artifact digests"],
  ["Seal", "Canonicalize and digitally sign the evidence manifest"],
  ["Validate", "Obtain an independent reviewer decision"],
  ["Remediate", "Bind the approved fix to a specific software version"],
  ["Verify", "Verify signatures, trust, evidence integrity, lifecycle status"],
  ["Credential", "Issue portable achievements where justified"],
];
const BP_SCHEMA = `{
  "schema": "osrp/v1",
  "receiptId": "<unique-id>",
  "tenantId": "<tenant-id>",
  "receiptType": "finding-validation",
  "authorization": {
    "scopeId": "<scope-id>",
    "policyDigest": "<sha256>",
    "validUntil": "<timestamp>"
  },
  "subject": {
    "assetId": "<authorized-asset>",
    "versionDigest": "<sha256>"
  },
  "evidence": {
    "manifestDigest": "<sha256>",
    "environmentDigest": "<sha256>"
  },
  "decision": {
    "status": "validated",
    "reviewerId": "<reviewer-id>",
    "severityStandard": "CVSS:4.0",
    "decisionDigest": "<sha256>"
  },
  "issuer": { "keyId": "<key-id>", "algorithm": "Ed25519" },
  "issuedAt": "<timestamp>",
  "previousReceiptDigest": "<sha256>",
  "signature": "<signature>"
}`;
const BP_STANDARDS: [string, string, boolean][] = [
  ["RFC 8785 canonicalization", "Implemented in standalone core, with historical receipt compatibility", true],
  ["Ed25519 signatures", "Implemented in standalone core (browser never fakes a signature)", true],
  ["Trust store — key rotation & revocation", "Implemented in standalone core", true],
  ["Checkpoints with rollback detection", "Implemented in standalone core", true],
  ["Positive & negative test vectors", "Included with the OSRP Verifier", true],
  ["RFC 3161 trusted timestamps", "Pending — not yet integrated", false],
];
const BP_WORKSPACES: [string, string[], string[]][] = [
  ["Researcher", ["Arena", "ChallengeHub", "BugSubmit", "Leaderboard", "TeamSpace", "ProofVerify", "SkillPassport", "RewardLedger"], ["Challenges in authorized scope", "Evidence-backed submissions", "Portable credentials and rewards"]],
  ["Judge", ["TriageCenter", "DuplicateIQ", "DisputeCourt", "ReplayLab", "CVSS Studio", "ProofVerify"], ["Independent reviews", "Duplicate assessment", "Signed decisions and appeals"]],
  ["Sponsor", ["SponsorHub", "ScopeGuard", "FundingCenter", "RewardLedger", "RemediationHub", "ProgramMarketplace"], ["Programs and explicit authorization", "Budgets and escrow accounting", "Remediation evidence"]],
  ["Student", ["CyberAcademy", "CyberLab", "CampusLeague", "SkillPassport", "Arena"], ["Structured learning paths", "Authorized labs (Roadmap — execution disabled)", "Campus competitions"]],
  ["Security team", ["ScopeGuard", "ComplianceCenter", "DisclosureCenter", "RemediationHub", "RegressionGuard", "ProofVault", "SecurityAnalytics"], ["Governance and disclosure lifecycle", "Finding-to-fix tracking", "Compliance evidence"]],
  ["Administrator", ["AdminControl", "ComplianceCenter", "ReceiptRegistry", "TrustGraph", "FederationHub"], ["Tenants and policies", "Operations and security controls", "Issuer trust and revocation"]],
];
type BpLang = "en" | "ml" | "hi";
const BP_I18N: Record<BpLang, { label: string; tagline: string[]; proof: string; challenges: string; submit: string; verify: string }> = {
  en: { label: "English", tagline: ["Learn", "Compete", "Validate", "Prove", "Remediate", "Earn"], proof: "Proof over Promises", challenges: "Challenges", submit: "Submit evidence", verify: "Verify receipt" },
  ml: { label: "മലയാളം", tagline: ["പഠിക്കുക", "മത്സരിക്കുക", "സാധൂകരിക്കുക", "തെളിയിക്കുക", "പരിഹരിക്കുക", "സമ്പാദിക്കുക"], proof: "വാഗ്ദാനങ്ങളല്ല തെളിവ്", challenges: "വെല്ലുവിളികൾ", submit: "തെളിവ് സമർപ്പിക്കുക", verify: "രസീത് പരിശോധിക്കുക" },
  hi: { label: "हिन्दी", tagline: ["सीखें", "प्रतिस्पर्धा करें", "सत्यापित करें", "सिद्ध करें", "सुधारें", "कमाएँ"], proof: "वादों से बढ़कर प्रमाण", challenges: "चुनौतियाँ", submit: "साक्ष्य जमा करें", verify: "रसीद सत्यापित करें" },
};
const BP_RCS: [string, string, string, string][] = [
  ["RC1", "Foundation and preservation", "Standalone working application", "Partial"],
  ["RC2", "Zero-trust governance", "Secure multi-tenant foundation", "Partial"],
  ["RC3", "Competition and triage", "Real private competition platform", "Partial"],
  ["RC4", "Verifiable evidence protocol", "Flagship proof infrastructure", "Core implemented — pending RFC 3161 and encrypted vault"],
  ["RC5", "Authorized CyberLab", "Qualified authorized laboratories", "Blocked — pending isolated infrastructure"],
  ["RC6", "Governed AI", "Measured AI functionality", "Blocked — pending real model and benchmarks"],
  ["RC7", "Remediation and integrations", "Enterprise security workflows", "Partial"],
  ["RC8", "Talent and commerce", "Researcher and customer ecosystem", "Partial"],
  ["RC9", "Federation and distribution", "Complete 40-module platform", "Roadmap"],
  ["RC10", "Independent qualification", "Evidence-backed release candidate", "Not started"],
];
const BP_RUBRIC: [string, number, number][] = [
  ["Original feature preservation", 4, 8], ["Functional completeness", 5, 12],
  ["Authentication and authorization", 6, 12], ["Tenant isolation and data security", 4, 10],
  ["Authorized compute containment", 0, 10], ["Evidence integrity and verification", 8, 12],
  ["Database consistency and recovery", 2, 8], ["Real AI quality and governance", 1, 8],
  ["Accessibility and browser compatibility", 1, 5], ["Performance and reliability", 1, 5],
  ["Supply-chain security", 2, 5], ["Documentation and reproducibility", 3, 5],
];
const BP_GATES = [
  "Original six modules and all original assets preserved", "A01–A25 independently reproduced and resolved where applicable",
  "40 modules functionally implemented", "12 engines independently tested", "16 security domains supported through authorized workflows",
  "20 competitive gaps mapped to working features", "Authentication and cross-tenant qualification", "OSRP independent offline verification",
  "Historical receipt compatibility", "Authorized laboratory boundary qualification", "Real model benchmarks with unchanged scoring",
  "Three-browser functional qualification", "Manual WCAG 2.2 AA assessment", "PostgreSQL backup and disaster recovery",
  "Independent adversarial assessment", "Reproducible ZIP, SBOM and signed provenance",
];
const BP_PARTIAL = [
  "Existing views, workflows, data and images preserved in this prototype",
  "OSRP canonicalization, Ed25519, trust store and checkpoints implemented in standalone core",
  "ScopeGuard policies, Evidence Quality Gate, DisputeCourt history and RewardLedger working as prototype slices",
  "Blueprint and OSRP Verifier zips with SHA256SUMS provided in chat",
  "RC1 source recovery: uploaded backend audited (Ed25519 receipts, cross-tenant triage blocked, pool cap enforced), backend tests 8/8 and OSRP tests 15/15 pass; Bugython-RC1-Standalone.zip (2,430,309 bytes, SHA256SUMS) provided in chat — npm build not yet run, qualification stays 37/100, gates 0/16",
];
const BP_DELIVERABLES = ["OpenAPI 3.1 draft", "Python SDK", "TypeScript SDK types", "MCP read-only tools: osrp_verify · scope_check · evidence_gate", "CycloneDX SBOM", "Manifests", "i18n seed (English / Malayalam / Hindi)", "Feature preservation matrix", "A01–A25 ledger", "Qualification report"];
const BP_INTEGRATIONS = ["AirZk", "HackaSandbox", "Contextodian", "AgentGit", "Browasm", "GitDrive", "KeraLLM", "ShipOS", "BEST AI AGENT"];
const BP_ROLLOUT: [string, string, string][] = [
  ["Stage 1", "Open OSRP specification and verifier", "Developers and researchers"],
  ["Stage 2", "Private competition management", "Colleges and communities"],
  ["Stage 3", "Evidence and remediation workspace", "Startups and security teams"],
  ["Stage 4", "Governed AI and authorized labs", "Professional researchers"],
  ["Stage 5", "SkillPassport and campus network", "Universities and recruiters"],
  ["Stage 6", "Federation and enterprise platform", "Global organizations"],
];
const BP_FOUNDATIONAL: [string, string, TabId][] = [
  ["ScopeGuard", "Prove that an activity was authorized", "scopeguard"],
  ["OSRP", "Make security evidence portable and tamper-evident", "osrp"],
  ["ProofVerify", "Independent verification without trusting the platform", "verify"],
  ["ReplayLab", "Reproduce supported findings and validate fixes (manifest only)", "replay"],
  ["SkillPassport", "Turn independently validated work into portable professional trust", "academy"],
];
function bpStatusColor(s: string) {
  return s === "Core" || s.startsWith("Live") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300"
    : s.includes("partial") || s === "Partial" ? "border-cyan-400/50 bg-cyan-500/10 text-cyan-300"
    : s.startsWith("Standalone") ? "border-violet-400/50 bg-violet-500/10 text-violet-300"
    : s.startsWith("Simulation") || s.startsWith("Blocked") ? "border-amber-400/50 bg-amber-500/10 text-amber-300"
    : s.startsWith("Manifest") || s.startsWith("Schema") ? "border-cyan-400/50 bg-cyan-500/10 text-cyan-300"
    : s.startsWith("Core implemented") ? "border-emerald-400/50 bg-emerald-500/10 text-emerald-300"
    : "border-white/20 bg-white/5 text-[var(--muted)]";
}
function Blueprint({ go }: { go: (t: TabId) => void }) {
  const [workspace, setWorkspace] = useState("Researcher");
  const [lang, setLang] = useState<BpLang>("en");
  const ws = BP_WORKSPACES.find(w => w[0] === workspace) || BP_WORKSPACES[0];
  const t = BP_I18N[lang];
  const rubricTotal = BP_RUBRIC.reduce((a, [, got]) => a + got, 0);
  return (
    <div className="pt-8">
      <h1 className="flex flex-wrap items-center gap-3 text-[clamp(1.9rem,5vw,3rem)] font-bold tracking-tight">Blueprint / Architecture <DemoBadge>Target architecture — not implemented functionality</DemoBadge></h1>
      <p className="mt-1 max-w-3xl text-[var(--muted)]">Bugython Ultimate 3.0 MAX — The Verifiable Cybersecurity OS. <b className="text-white/90">Proof over Promises. Learn. Compete. Validate. Prove. Remediate. Earn.</b> The numbers below describe the <b className="text-amber-300">target architecture</b>; every module and engine carries its honest current status, and nothing roadmap is presented as live.</p>
      <p className="mono mt-2 text-xs text-[var(--muted)]">Formerly BugBountython.</p>

      <section className="mt-6" aria-label="Target architecture header stats">
        <p className="mono text-[11px] font-bold uppercase tracking-[0.18em] text-cyan-300">Target architecture</p>
        <dl className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
          {BP_STATS.map(([v, l]) => (
            <div key={l} className="rounded-3xl border border-cyan-400/30 bg-[var(--surface)] px-4 py-5 text-center">
              <dd className="mono text-[clamp(1.8rem,5vw,2.6rem)] font-extrabold leading-none text-[var(--emerald)]">{v}</dd>
              <dt className="mt-1.5 text-xs uppercase tracking-wider text-[var(--muted)]">{l}</dt>
            </div>
          ))}
        </dl>
        <p className="mt-2 text-sm text-[var(--muted)]">Target architecture, not currently implemented functionality. Current evidence-backed internal estimate: <b className="text-amber-300">{rubricTotal}/100</b> (rubric below), full acceptance gates <b className="text-amber-300">0/16</b>.</p>
        <div className="mt-4 flex flex-wrap items-center gap-3 rounded-3xl border border-cyan-400/40 bg-cyan-500/5 px-5 py-4">
          <p className="min-w-0 flex-1 text-sm text-[var(--muted)]"><b className="text-cyan-200">RC1 Source Recovery:</b> uploaded backend audited — Ed25519 receipts, cross-tenant triage blocked, pool cap enforced; backend tests 8/8, OSRP tests 15/15. <span className="mono text-xs">Bugython-RC1-Standalone.zip · 2,430,309 bytes · SHA256SUMS</span> provided in chat. npm build not yet run, so qualification stays 37/100.</p>
          <button onClick={() => go("audit")} className="flex shrink-0 items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110"><FileCheck2 size={15} /> Open RC1 panel in Audit</button>
        </div>
      </section>

      <section className="mt-8 rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Language">
        <h2 className="flex flex-wrap items-center gap-2 text-xl font-bold"><Globe size={20} className="text-cyan-300" /> Language <span className="mono text-xs font-normal text-[var(--muted)]">tagline + key labels · i18n seed</span></h2>
        <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Language toggle">
          {(Object.keys(BP_I18N) as BpLang[]).map(l => (
            <button key={l} onClick={() => setLang(l)} aria-pressed={lang === l}
              className={`rounded-full px-5 py-2.5 text-sm font-bold transition ${lang === l ? "bg-[var(--emerald)] text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{BP_I18N[l].label}</button>
          ))}
        </div>
        <p lang={lang} className="mt-5 text-[clamp(1.15rem,3.5vw,1.6rem)] font-bold leading-snug">{t.tagline.join(" · ")}</p>
        <p lang={lang} className="mt-1 font-semibold text-emerald-300">{t.proof}</p>
        <div className="mt-4 flex flex-wrap gap-2" lang={lang}>
          <button onClick={() => go("challenges")} className="rounded-xl bg-[var(--emerald)] px-5 py-3 text-sm font-bold text-black hover:brightness-110">{t.challenges}</button>
          <button onClick={() => go("submit")} className="rounded-xl border border-cyan-400/50 px-5 py-3 text-sm font-bold text-cyan-200 hover:bg-cyan-500/10">{t.submit}</button>
          <button onClick={() => go("verify")} className="rounded-xl border border-violet-400/50 px-5 py-3 text-sm font-bold text-violet-200 hover:bg-violet-500/10">{t.verify}</button>
        </div>
        <p className="mt-3 text-sm text-[var(--muted)]">Seed translations for the tagline and key labels only — full English / Malayalam / Hindi localization is roadmap work.</p>
      </section>

      <section className="mt-8" aria-label="Role workspaces">
        <h2 className="text-2xl font-bold">Role workspaces</h2>
        <p className="mt-1 max-w-3xl text-sm text-amber-200"><b>UI workspace only</b> — selecting a workspace highlights relevant modules below. It is <b>not authentication or server authorization</b>; the existing demo role limits remain, and server-enforced RBAC lives in the standalone core.</p>
        <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Workspace selector">
          {BP_WORKSPACES.map(([name]) => (
            <button key={name} onClick={() => setWorkspace(name)} aria-pressed={workspace === name}
              className={`rounded-full px-4 py-2.5 text-sm font-bold transition ${workspace === name ? "bg-cyan-400 text-black" : "border border-[var(--line)] text-[var(--muted)] hover:text-white"}`}>{name}</button>
          ))}
        </div>
        <div className="mt-4 rounded-3xl border border-cyan-400/40 bg-cyan-500/5 p-5" aria-live="polite">
          <h3 className="font-bold text-cyan-200">{ws[0]} workspace priorities</h3>
          <ul className="mt-2.5 grid gap-2 text-sm sm:grid-cols-3">
            {ws[2].map(p => <li key={p} className="flex gap-2"><Check size={15} className="mt-0.5 shrink-0 text-cyan-300" /><span>{p}</span></li>)}
          </ul>
          <p className="mono mt-3 text-xs text-[var(--muted)]">highlighted modules: {ws[1].join(" · ")}</p>
        </div>
      </section>

      <section className="mt-10" aria-label="Eight operating suites, 40 modules">
        <h2 className="text-2xl font-bold">Eight operating suites · 40 modules</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">Honest status per module: Live prototype · Standalone core · Manifest only · Simulation only · Roadmap. Cyan outline = relevant to the {workspace} workspace.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {SUITES.map(([suite, mods]) => (
            <article key={suite} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <h3 className="font-bold text-violet-300">{suite}</h3>
              <ul className="mt-3 space-y-2">
                {mods.map(([name, status]) => {
                  const hot = ws[1].includes(name);
                  return (
                    <li key={name} className={`rounded-xl px-2.5 py-1.5 ${hot ? "bg-cyan-500/10 outline outline-1 outline-cyan-400/60" : ""}`}>
                      <span className="flex flex-wrap items-center gap-2 text-sm">
                        <span className="min-w-0 flex-1 font-semibold">{name}</span>
                        <span className={`mono rounded-full border px-2 py-0.5 text-[10px] font-bold ${moduleStatusColor(status)}`}>{status}</span>
                      </span>
                      {BP_MODULE_NOTES[name] && <span className="mt-0.5 block text-xs text-amber-200/90">{BP_MODULE_NOTES[name]}</span>}
                    </li>
                  );
                })}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-10" aria-label="Twelve core engines">
        <h2 className="text-2xl font-bold">Twelve core engines</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {BP_ENGINES.map(([name, desc, status]) => (
            <article key={name} className="rounded-3xl border border-violet-400/25 bg-gradient-to-br from-violet-500/10 to-transparent p-5">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-bold text-violet-200">{name}</h3>
                <span className={`mono ml-auto rounded-full border px-2.5 py-1 text-[10px] font-bold ${bpStatusColor(status)}`}>{status}</span>
              </div>
              <p className="mt-1.5 text-sm text-[var(--muted)]">{desc}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-10 rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Sixteen security domains">
        <h2 className="text-2xl font-bold">Sixteen security domains</h2>
        <p className="mt-1 flex gap-2 text-sm text-amber-200"><ShieldCheck size={16} className="mt-0.5 shrink-0" /><span>All practical testing is limited to <b>explicitly authorized assets and controlled environments</b> — domain coverage never authorizes a target.</span></p>
        <ol className="mt-4 flex flex-wrap gap-2">
          {BP_DOMAINS.map((d, i) => (
            <li key={d} className="rounded-full border border-[var(--line)] bg-black/30 px-3.5 py-2 text-[13px] font-semibold">
              <span className="mono mr-1.5 text-xs text-cyan-300">{String(i + 1).padStart(2, "0")}</span>{d}
            </li>
          ))}
        </ol>
      </section>

      <section className="mt-10" aria-label="OSRP lifecycle and schema">
        <h2 className="text-2xl font-bold">OSRP — Open Security Receipt Protocol</h2>
        <p className="mt-1 max-w-3xl text-sm text-[var(--muted)]">Draft protocol, subject to naming and trademark checks. A signature proves <b className="text-white/90">integrity and issuer identity — not truth of the underlying claim</b>. Independent validation still matters.</p>
        <ol className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
          {BP_LIFECYCLE.map(([step, desc], i) => (
            <li key={step} className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-4">
              <p className="mono text-xs font-extrabold text-cyan-300">{i + 1}</p>
              <h3 className="mt-1 font-bold">{step}</h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--muted)]">{desc}</p>
            </li>
          ))}
        </ol>
        <div className="mt-4 grid items-start gap-4 lg:grid-cols-2">
          <div className="overflow-hidden rounded-3xl border border-[var(--line)] bg-black">
            <p className="mono border-b border-[var(--line)] px-4 py-3 text-xs text-[var(--muted)]">proposed receipt schema · osrp/v1 (preview)</p>
            <pre className="mono max-h-96 overflow-auto p-4 text-[11px] leading-relaxed text-emerald-200/90">{BP_SCHEMA}</pre>
          </div>
          <div className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
            <h3 className="font-bold">Standards status</h3>
            <ul className="mt-3 space-y-2.5">
              {BP_STANDARDS.map(([name, status, done]) => (
                <li key={name} className="flex gap-2.5 text-sm">
                  {done ? <Check size={16} className="mt-0.5 shrink-0 text-[var(--emerald)]" /> : <Clock size={16} className="mt-0.5 shrink-0 text-amber-300" />}
                  <span><b>{name}</b><span className="block text-[var(--muted)]">{status}</span></span>
                </li>
              ))}
            </ul>
            <button onClick={() => go("osrp")} className="mt-4 flex items-center gap-1.5 rounded-xl bg-[var(--emerald)] px-4 py-2.5 text-sm font-bold text-black hover:brightness-110"><FileJson size={15} /> Open OSRP Receipts</button>
          </div>
        </div>
      </section>

      <div className="mt-10 grid items-start gap-4 lg:grid-cols-2">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Design system">
          <h2 className="text-xl font-bold">Design system</h2>
          <dl className="mt-4 space-y-3 text-sm">
            {[["Theme", "Obsidian dark"], ["Background", "#070B10"], ["Surface", "#101820"], ["Primary accent", "Emerald #10B981"], ["Secondary accent", "Cyan #22D3EE"], ["Typography (blueprint)", "Inter and JetBrains Mono"], ["Accessibility", "WCAG 2.2 AA target — not yet qualified"]].map(([k, v]) => (
              <div key={k} className="flex flex-wrap items-center gap-2">
                <dt className="w-44 shrink-0 text-[var(--muted)]">{k}</dt>
                <dd className="mono flex items-center gap-2 font-semibold">
                  {v.startsWith("#") && <span className="h-4 w-4 rounded border border-white/25" style={{ background: v }} aria-hidden />}
                  {v.includes("#") && !v.startsWith("#") && <span className="h-4 w-4 rounded border border-white/25" style={{ background: v.split(" ")[1] }} aria-hidden />}
                  {v}
                </dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 text-sm text-[var(--muted)]">This prototype renders Space Grotesk + JetBrains Mono on the blueprint palette; reduced-motion preferences are respected. Manual WCAG 2.2 AA assessment has not been performed.</p>
        </section>
        <section className="rounded-3xl border border-emerald-400/40 bg-emerald-500/5 p-5 sm:p-6" aria-label="Five foundational technologies">
          <h2 className="text-xl font-bold">Five foundational technologies</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Build these exceptionally well, then expand the ecosystem around them.</p>
          <ul className="mt-4 space-y-2.5">
            {BP_FOUNDATIONAL.map(([name, desc, target]) => (
              <li key={name}>
                <button onClick={() => go(target)} className="flex w-full flex-wrap items-center gap-2 rounded-2xl border border-[var(--line)] bg-black/30 px-4 py-3 text-left transition hover:border-emerald-400/60">
                  <b className="text-emerald-300">{name}</b>
                  <span className="min-w-0 flex-1 text-sm text-[var(--muted)]">{desc}</span>
                  <ChevronRight size={15} className="text-[var(--muted)]" aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="mt-10" aria-label="RC1 to RC10 roadmap">
        <h2 className="text-2xl font-bold">Release roadmap · RC1–RC10</h2>
        <p className="mt-1 max-w-3xl text-sm text-[var(--muted)]">Exit gates from the blueprint, with honest current status. GitHub branch, commits, draft PR and CI are <b className="text-amber-300">pending repository access</b> — no URLs or SHAs are invented here.</p>
        <ol className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
          {BP_RCS.map(([rc, title, gate, status]) => (
            <li key={rc} className="flex flex-col rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <p className="mono text-sm font-extrabold text-[var(--emerald)]">{rc}</p>
              <h3 className="mt-1.5 font-bold leading-snug">{title}</h3>
              <p className="mt-1.5 text-sm text-[var(--muted)]"><span className="font-semibold text-white/80">Exit gate:</span> {gate}</p>
              <span className={`mono mt-auto inline-block self-start rounded-full border px-2.5 py-1 pt-1 text-[11px] font-bold ${bpStatusColor(status)}`} style={{ marginTop: "auto" }}>{status}</span>
            </li>
          ))}
        </ol>
      </section>

      <div className="mt-10 grid items-start gap-4 lg:grid-cols-2">
        <section className="rounded-3xl border border-amber-400/40 bg-amber-500/5 p-5 sm:p-6" aria-label="Qualification rubric">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Qualification rubric <span className="mono rounded-full border border-amber-400/60 px-3 py-1 text-sm text-amber-300">{rubricTotal}/100 · internal estimate</span></h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Evidence-backed internal estimate — no category earns full credit without supporting test evidence, and an unresolved critical defect blocks release regardless of total.</p>
          <ul className="mt-4 space-y-3">
            {BP_RUBRIC.map(([label, got, max]) => (
              <li key={label}>
                <div className="flex flex-wrap items-baseline gap-2 text-sm">
                  <span className="min-w-0 flex-1 font-semibold">{label}</span>
                  <span className="mono font-bold text-amber-300">{got}/{max}</span>
                </div>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={got} aria-valuemin={0} aria-valuemax={max} aria-label={`${label}: ${got} of ${max}`}>
                  <div className="h-full rounded-full bg-gradient-to-r from-amber-400 to-[var(--emerald)]" style={{ width: (got / max) * 100 + "%" }} />
                </div>
              </li>
            ))}
          </ul>
        </section>
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Acceptance tracker">
          <h2 className="flex flex-wrap items-center gap-3 text-xl font-bold">Acceptance tracker <span className="mono rounded-full border border-rose-400/60 px-3 py-1 text-sm text-rose-300">0/16 full gates</span></h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Manual planning tracker — checking an item does not constitute engineering evidence.</p>
          <ul className="mt-4 space-y-2 text-sm text-[var(--muted)]">
            {BP_GATES.map(g => (
              <li key={g} className="flex gap-2.5"><span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded border border-[var(--line)]" aria-hidden /><span>{g}</span></li>
            ))}
          </ul>
          <h3 className="mt-5 font-bold text-cyan-200">Partial progress <span className="mono text-xs font-normal text-[var(--muted)]">(listed separately — not counted as passed)</span></h3>
          <ul className="mt-2.5 space-y-2 text-sm text-[var(--muted)]">
            {BP_PARTIAL.map(p => (
              <li key={p} className="flex gap-2"><span className="mono mt-0.5 shrink-0 text-cyan-300" aria-hidden>◐</span><span>{p}</span></li>
            ))}
          </ul>
        </section>
      </div>

      <div className="mt-10 grid items-start gap-4 lg:grid-cols-2">
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Deliverables status">
          <h2 className="flex flex-wrap items-center gap-2 text-xl font-bold"><Download size={20} className="text-[var(--emerald)]" /> Deliverables status</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">The <b className="text-white/90">Blueprint zip</b> and <b className="text-white/90">OSRP Verifier v1.1 zip</b> are provided alongside this app in chat, each with <b className="text-white/90">SHA256SUMS</b> — verify the checksum before running anything. Contents include:</p>
          <ul className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
            {BP_DELIVERABLES.map(d => (
              <li key={d} className="flex gap-2"><Check size={15} className="mt-0.5 shrink-0 text-[var(--emerald)]" /><span className="[overflow-wrap:anywhere]">{d}</span></li>
            ))}
          </ul>
          <p className="mt-4 rounded-2xl border border-amber-400/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200"><b>CVSS 4.0:</b> vector parser included; scoring is pending a qualified macrovector table — no CVSS 4.0 score is faked. This app scores with official CVSS 3.1.</p>
          <h3 className="mt-5 font-bold">Ecosystem integrations</h3>
          <p className="mt-1 text-sm text-[var(--muted)]">Adapter proposals only — compatibility not verified, and the platform must keep working standalone when an integration is unavailable.</p>
          <ul className="mt-2.5 flex flex-wrap gap-2">
            {BP_INTEGRATIONS.map(name => (
              <li key={name} className="mono rounded-full border border-white/20 bg-white/5 px-3 py-1.5 text-xs font-bold text-[var(--muted)]">{name} · proposal</li>
            ))}
          </ul>
        </section>
        <section className="rounded-3xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:p-6" aria-label="Commercial rollout">
          <h2 className="text-xl font-bold">Commercial rollout</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Do not wait for all 40 modules before testing market demand.</p>
          <ol className="mt-4 space-y-3">
            {BP_ROLLOUT.map(([stage, product, audience]) => (
              <li key={stage} className="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--line)] bg-black/30 px-4 py-3.5">
                <span className="mono shrink-0 rounded-full bg-violet-500/15 px-2.5 py-1 text-[11px] font-bold text-violet-300">{stage.toUpperCase()}</span>
                <span className="min-w-0 flex-1"><b className="block leading-snug">{product}</b><span className="text-xs text-[var(--muted)]">{audience}</span></span>
              </li>
            ))}
          </ol>
          <p className="mt-4 text-sm text-[var(--muted)]">Positioning: complement existing security providers before attempting to replace them. No market-superiority claim is made without reproducible comparative evidence.</p>
        </section>
      </div>
    </div>
  );
}
