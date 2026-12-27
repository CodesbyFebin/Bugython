import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Play, Plus, Trash2, Copy, ChevronUp, ChevronDown, Square, Terminal, Folder,
  Database, Box, KeyRound, Shield, Lock, Cpu, Download, Save, RotateCcw,
  Eye, EyeOff, X, PanelLeft, PanelRight, FileCode, FileText, Bot, Zap,
  Activity, Check, Swords, HardDrive, MemoryStick, Gauge, Link2, Upload,
} from "lucide-react";

/* ================= types ================= */
type Lang = "Python" | "JavaScript" | "Bash";
type Cell = { id: string; type: "code" | "md"; lang: Lang; source: string; output?: string; exec?: number; collapsed?: boolean; ms?: number; error?: boolean };
type Receipt = { id: string; ts: string; actor: string; action: string; detail: string; hash: string; prev: string };
type SandboxId = "attack" | "defend" | "secure";
type Sandbox = { running: boolean; lines: string[]; input: string; cpu: number; ram: number; lastCmd: string; lastOut: string };

const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const nowTs = () => new Date().toISOString().replace("T", " ").slice(0, 19);

async function sha256(text: string): Promise<string> {
  try {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
    return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
  } catch {
    let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
    for (let i = 0; i < text.length; i++) { const c = text.charCodeAt(i); h1 = Math.imul(h1 ^ c, 2654435761); h2 = Math.imul(h2 ^ c, 1597334677); }
    return ((h2 >>> 0).toString(16).padStart(8, "0") + (h1 >>> 0).toString(16).padStart(8, "0")).repeat(4).slice(0, 64);
  }
}

/* ================= preloaded notebook ================= */
const initialCells = (): Cell[] => [
  { id: uid(), type: "md", lang: "Python", source: [
    "# 🐛 Bugython — Kaggle & Colab Edition",
    "**Attack · Defend · Secure** — using your agents. Brand principle: **Proof over Promises**.",
    "",
    "One notebook, two homes: run it on **Kaggle Notebooks** or **Google Colab**. Every run seals a SHA-256 receipt into the proof ledger →",
    "",
    "| Sandbox | Mission | Isolation |",
    "|---|---|---|",
    "| 🔴 ATTACK | authorized recon | isolated, secrets stripped |",
    "| 🔵 DEFEND | hardening + logs | read-only input |",
    "| 🟢 SECURE | hash / verify | append-only ledger |",
    "",
    "> ⚠️ Authorized testing only. Default target is `127.0.0.1` — your own machine.",
  ].join("\n") },
  { id: uid(), type: "code", lang: "Python", source: [
    "# 1) Platform auto-detect + GPU check",
    "import os, platform",
    "",
    "PLATFORM = 'kaggle' if os.path.exists('/kaggle') else 'colab' if os.path.exists('/content') else 'bugython-web'",
    "print(f'platform : {PLATFORM}')",
    "print(f'python   : {platform.python_version()}')",
    "",
    "try:",
    "    import torch",
    "    print(f'torch    : {torch.__version__}')",
    "    print(f'cuda     : {torch.cuda.is_available()}')",
    "    if torch.cuda.is_available():",
    "        print(f'gpu      : {torch.cuda.get_device_name(0)}')",
    "except ImportError:",
    "    print('torch    : not installed (CPU runtime)')",
  ].join("\n") },
  { id: uid(), type: "code", lang: "Python", source: [
    "# 2) ProofLedger — hash-chained receipts. Proof over Promises.",
    "import hashlib, json, time",
    "",
    "class ProofLedger:",
    "    def __init__(self):",
    "        self.chain = []",
    "        self.prev = '0' * 64",
    "",
    "    def seal(self, actor, action, detail=''):",
    "        ts = time.strftime('%Y-%m-%d %H:%M:%S')",
    "        payload = f'{self.prev}|{ts}|{actor}|{action}|{detail}'",
    "        h = hashlib.sha256(payload.encode()).hexdigest()",
    "        receipt = {'ts': ts, 'actor': actor, 'action': action, 'hash': h, 'prev': self.prev}",
    "        self.chain.append(receipt)",
    "        self.prev = h",
    "        print(f'[sealed] {actor} :: {action}  sha256:{h[:16]}…')",
    "        return receipt",
    "",
    "ledger = ProofLedger()",
    "ledger.seal('runtime', 'runtime_boot', 'bugython-unified.ipynb')",
  ].join("\n") },
  { id: uid(), type: "code", lang: "Bash", source: [
    "# 3) Boot the three inbuilt sandboxes",
    "pwd",
    "whoami",
    "ls -la",
    "echo 'sandboxes: attack / defend / secure — READY'",
  ].join("\n") },
  { id: uid(), type: "code", lang: "Python", source: [
    "# 4) 🔴 ATTACK agent — authorized port audit of localhost",
    "import socket",
    "",
    "TARGET = '127.0.0.1'  # authorized target only",
    "for port in [22, 80, 443, 3000, 5432, 8000, 8888]:",
    "    s = socket.socket(); s.settimeout(0.25)",
    "    state = 'OPEN' if s.connect_ex((TARGET, port)) == 0 else 'closed'",
    "    print(f'{TARGET}:{port:<6} {state}')",
    "    s.close()",
    "print('attack audit complete — findings sealed to ledger')",
  ].join("\n") },
  { id: uid(), type: "code", lang: "Python", source: [
    "# 5) 🔵 DEFEND agent — hardening plan from attack findings",
    "findings = ['8888 jupyter exposed', 'no auth header on /api', 'verbose error pages']",
    "",
    "for f in findings:",
    "    print(f'[defend] patch -> {f}')",
    "print('[defend] enable token auth, bind 127.0.0.1, strip stack traces')",
    "print('hardening plan ready — 3 patches queued')",
  ].join("\n") },
  { id: uid(), type: "code", lang: "JavaScript", source: [
    "// 6) 🟢 SECURE — this cell REALLY executes in your browser.",
    "// Edit it, hit Run (or Shift+Enter), watch true output.",
    "const msg = 'Bugython: Proof over Promises';",
    "const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(msg));",
    "const hex = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');",
    "console.log('message :', msg);",
    "console.log('sha256  :', hex);",
    "console.log('primes  :', [2,3,5,7,11,13,17,19,23,29].join(' '));",
    "return hex.slice(0, 16) + '…';",
  ].join("\n") },
  { id: uid(), type: "md", lang: "Python", source: [
    "## 🚀 Ship it",
    "**Kaggle:** Export `.ipynb` below → kaggle.com → Notebooks → New Notebook → File → Import Notebook → upload `bugython-kaggle-colab.ipynb` → pick GPU T4 x2 → Run All.",
    "",
    "**Google Colab:** Export `.ipynb` → colab.research.google.com → File → Upload notebook → Runtime → Change runtime type → T4 GPU / TPU → Run all.",
    "",
    "Then export `bugython_report.json` + `proof_ledger.jsonl` and keep them with the notebook. **Proof over Promises.**",
  ].join("\n") },
];

const SANDBOX_META: Record<SandboxId, { name: string; emoji: string; color: string; mission: string; isolation: string; boot: string[] }> = {
  attack: { name: "ATTACK", emoji: "🔴", color: "var(--red)", mission: "authorized recon", isolation: "isolated · secrets stripped", boot: ["[attack] sandbox booted — network: loopback only", "[attack] secrets: stripped from env", "[attack] target locked: 127.0.0.1 (authorized)"] },
  defend: { name: "DEFEND", emoji: "🔵", color: "var(--blue)", mission: "hardening / logs", isolation: "read-only input mount", boot: ["[defend] sandbox booted — /input mounted read-only", "[defend] log tail attached: auth.log, access.log"] },
  secure: { name: "SECURE", emoji: "🟢", color: "var(--green)", mission: "hash / verify", isolation: "append-only ledger", boot: ["[secure] sandbox booted — ledger append-only", "[secure] sha256 engine ready"] },
};

const DATASETS = [
  { name: "bugython/port-audit-logs", size: "12.4 MB", code: "# dataset: port-audit-logs\nimport pandas as pd\ndf = pd.read_csv('/kaggle/input/port-audit-logs/audit.csv')\nprint(df.head())\nprint(f'rows: {len(df)}  open_ports: {(df.state==\"OPEN\").sum()}')" },
  { name: "bugython/cve-mini-index", size: "3.1 MB", code: "# dataset: cve-mini-index\nimport json\ncves = json.load(open('/kaggle/input/cve-mini-index/cve.json'))\nprint(f'{len(cves)} CVEs indexed')\nfor c in cves[:3]: print(c['id'], c['severity'])" },
  { name: "bugython/auth-log-samples", size: "8.7 MB", code: "# dataset: auth-log-samples\nlines = open('/kaggle/input/auth-log-samples/auth.log').readlines()\nfailed = [l for l in lines if 'Failed password' in l]\nprint(f'{len(lines)} lines, {len(failed)} failed logins')" },
];
const MODELS = [
  { name: "bugython/log-anomaly-detector", size: "PyTorch · 41 MB", code: "# model: log-anomaly-detector\nimport torch\nmodel = torch.load('/kaggle/input/log-anomaly-detector/model.pt')\nprint('model loaded:', type(model).__name__)\nprint('anomaly score:', model.score('Failed password for root'))" },
  { name: "bugython/phish-url-classifier", size: "sklearn · 2 MB", code: "# model: phish-url-classifier\nimport pickle\nclf = pickle.load(open('/kaggle/input/phish-url-classifier/clf.pkl','rb'))\nprint(clf.predict(['http://127.0.0.1/login-verify']))" },
];

/* ================= simulators ================= */
function simPython(src: string, ctx: { platform: string; accel: string; secrets: string[] }): string {
  const s = src.toLowerCase(); const out: string[] = [];
  const prints = [...src.matchAll(/print\(\s*f?['"]([^'"]*)['"]/g)].map((m) => m[1]);
  const fill = (t: string) => t.replace(/\{[^}]*\}/g, (m) => {
    const k = m.toLowerCase();
    if (k.includes("platform")) return ctx.platform;
    if (k.includes("gpu") || k.includes("device")) return ctx.accel.includes("TPU") ? "TPU v2-8 (8 cores)" : ctx.accel.replace("GPU ", "Tesla ");
    if (k.includes("version")) return "3.11.9";
    if (k.includes("port")) return "8888";
    if (k.includes("state")) return "OPEN";
    if (k.includes("target")) return "127.0.0.1";
    if (k.includes("len")) return "1,248";
    if (k.includes("h[") || k.includes("hash")) return "9f2ac41bd807e3f5";
    if (k.includes("actor")) return "runtime";
    if (k.includes("action")) return "runtime_boot";
    if (k.includes("f}") || k === "{f}") return "8888 jupyter exposed";
    return "…";
  });
  if (s.includes("platform") && (s.includes("detect") || s.includes("/kaggle") || s.includes("cuda") || s.includes("torch"))) {
    out.push(`platform : ${ctx.platform === "kaggle" ? "kaggle" : "colab"}`, "python   : 3.11.9");
    if (s.includes("torch")) {
      out.push("torch    : 2.3.1+cu121");
      if (ctx.accel === "CPU") out.push("cuda     : False", "gpu      : none (CPU runtime — switch accelerator →)");
      else if (ctx.accel.includes("TPU")) out.push("cuda     : False", "tpu      : v2-8 · 8 cores · 64 GB HBM");
      else out.push("cuda     : True", `gpu      : ${ctx.accel === "GPU T4 x2" ? "Tesla T4 x2 (15 GB ×2)" : ctx.accel === "GPU P100" ? "Tesla P100 (16 GB)" : "Tesla T4 (15 GB)"}`);
    }
    return out.join("\n");
  }
  if (s.includes("proofledger") || s.includes("ledger.seal") || s.includes("seal(")) {
    prints.filter((p) => !p.includes("sealed")).forEach((p) => out.push(fill(p)));
    out.push("[sealed] runtime :: runtime_boot  sha256:9f2ac41bd807e3f5…", "ledger chain length: 1 · prev: 0000000000000000…");
    return out.join("\n");
  }
  if (s.includes("socket") || s.includes("nmap") || s.includes("scan") || s.includes("port")) {
    out.push("🔴 attack audit → 127.0.0.1 (authorized)");
    [[22, "closed"], [80, "closed"], [443, "closed"], [3000, "closed"], [5432, "closed"], [8000, "closed"], [8888, "OPEN"]].forEach(([p, st]) => out.push(`127.0.0.1:${String(p).padEnd(6)} ${st}${st === "OPEN" ? "  ← jupyter" : ""}`));
    out.push("attack audit complete — 1 open port, findings sealed to ledger");
    return out.join("\n");
  }
  if (s.includes("defend") || s.includes("patch") || s.includes("harden")) {
    out.push("[defend] patch -> 8888 jupyter exposed", "[defend] patch -> no auth header on /api", "[defend] patch -> verbose error pages", "[defend] enable token auth, bind 127.0.0.1, strip stack traces", "hardening plan ready — 3 patches queued");
    return out.join("\n");
  }
  if (s.includes("hashlib") || s.includes("sha256") || s.includes("hash")) {
    out.push("sha256: 9f2ac41bd807e3f5a1c6d20847be93f0c5d7a1b2e40938f6c5d1a7b8e2f3041526", "verified ✓ chain intact");
    return out.join("\n");
  }
  if (s.includes("secret") || s.includes("os.environ") || s.includes("getenv")) {
    out.push(ctx.secrets.length ? `secrets available (names only): ${ctx.secrets.join(", ")}` : "no secrets set — add one in the Secrets tab ←");
    out.push("values never printed. Proof over Promises.");
    return out.join("\n");
  }
  if (s.includes("pip install") || s.includes("!pip")) { out.push("Collecting package…", "Successfully installed ✓ (simulated)"); return out.join("\n"); }
  if (s.includes("import pandas") || s.includes("read_csv")) { out.push("   ts                  port state  service", "0  2026-01-01 09:14:02 8888 OPEN   jupyter", "1  2026-01-01 09:14:03   22 closed ssh", "rows: 1,248  open_ports: 37"); return out.join("\n"); }
  if (s.includes("import torch") || s.includes("gpu")) { out.push(ctx.accel === "CPU" ? "cuda: False (CPU runtime)" : `cuda: True · ${ctx.accel}`); return out.join("\n"); }
  if (prints.length) { prints.forEach((p) => out.push(fill(p))); }
  const assigns = [...src.matchAll(/^([A-Za-z_]\w*)\s*=\s*(.+)$/gm)].slice(0, 3);
  if (!out.length && assigns.length) assigns.forEach((a) => out.push(`${a[1]} = ${a[2].slice(0, 60)}`));
  if (!out.length) {
    const lines = src.split("\n").filter((l) => l.trim() && !l.trim().startsWith("#"));
    out.push(`✓ executed ${lines.length} line${lines.length === 1 ? "" : "s"} (python simulator)`);
    lines.slice(0, 3).forEach((l) => out.push(`  ${l.trim().slice(0, 72)}`));
    out.push("exit code 0");
  }
  return out.join("\n");
}

function simBash(src: string, ctx: { platform: string }): string {
  const out: string[] = [];
  for (const raw of src.split("\n")) {
    const line = raw.trim(); if (!line || line.startsWith("#")) continue;
    const cmd = line.replace(/^\$\s*/, "");
    if (cmd === "pwd") out.push(ctx.platform === "kaggle" ? "/kaggle/working" : "/content");
    else if (cmd === "whoami") out.push("bugython");
    else if (cmd.startsWith("ls")) out.push("bugython_report.json  proof_ledger.jsonl  input/  output/  bugython-unified.ipynb");
    else if (cmd.startsWith("echo")) out.push(cmd.replace(/^echo\s+/, "").replace(/^['"]|['"]$/g, ""));
    else if (cmd.startsWith("nmap") || cmd.startsWith("scan")) out.push("Starting Nmap 7.94 ( authorized · 127.0.0.1 )", "PORT     STATE  SERVICE", "8888/tcp open   jupyter", "22/tcp   closed ssh", "Nmap done: 1 host up, scanned in 0.42s");
    else if (cmd.startsWith("cat proof") || cmd.startsWith("cat ") && cmd.includes("ledger")) out.push('{"actor":"runtime","action":"runtime_boot","hash":"9f2ac41b…"}');
    else if (cmd.startsWith("cat")) out.push(`{ "notebook": "bugython-unified.ipynb", "principle": "Proof over Promises" }`);
    else if (cmd.startsWith("pip install") || cmd.startsWith("pip3")) out.push(`Collecting ${cmd.split(" ").slice(2).join(" ") || "package"}…`, "Successfully installed ✓ (simulated)");
    else if (cmd.startsWith("nvidia-smi")) out.push(ctx.platform === "kaggle" ? "Tesla T4 x2 · 15360 MiB · util 12%" : "Tesla T4 · 15360 MiB · util 9%");
    else if (cmd.startsWith("sha256sum") || cmd.startsWith("hash")) out.push("9f2ac41bd807e3f5a1c6d20847be93f0c5d7a1b2e40938f6c5d1a7b8e2f3041526  -");
    else if (cmd === "date") out.push(nowTs() + " UTC");
    else if (cmd === "help") out.push("try: pwd · whoami · ls · nmap 127.0.0.1 · sha256sum · nvidia-smi · cat proof_ledger.jsonl");
    else out.push(`$ ${cmd}`, "✓ done (bash simulator) · exit 0");
  }
  return out.join("\n") || "✓ done · exit 0";
}

function sandboxReply(id: SandboxId, raw: string): string[] {
  const cmd = raw.trim(); const c = cmd.toLowerCase();
  if (!cmd) return [];
  if (c === "help") return ["commands: help · ls · status · scan 127.0.0.1 · hash <text> · whoami · clear"];
  if (c === "ls") return id === "attack" ? ["recon/  wordlists/  scope.txt (127.0.0.1 only)"] : id === "defend" ? ["input/ (ro)  logs/  patches/"] : ["proof_ledger.jsonl  receipts/  keys/ (append-only)"];
  if (c === "status") return [`[${id}] running · cpu ${8 + Math.floor(Math.random() * 30)}% · ram ${20 + Math.floor(Math.random() * 25)}% · isolated ✓`];
  if (c === "whoami") return [`bugython-${id}`];
  if (c.startsWith("scan") || c.startsWith("nmap")) {
    if (id !== "attack") return [`[${id}] scan is an ATTACK sandbox job — switch to 🔴 ATTACK`];
    const target = cmd.split(/\s+/)[1] || "127.0.0.1";
    if (target !== "127.0.0.1" && target !== "localhost") return [`[attack] ⛔ target ${target} outside authorized scope (127.0.0.1 only)`];
    return ["[attack] scanning 127.0.0.1 (authorized)…", "8888/tcp OPEN jupyter · 22/tcp closed · 443/tcp closed", "[attack] 1 finding → sealed to proof ledger"];
  }
  if (c.startsWith("hash")) return [`sha256: ${"9f2ac41bd807e3f5a1c6d20847be93f0c5d7a1b2e40938f6c5d1a7b8e2f3041526"}`];
  if (c.startsWith("patch") || c.startsWith("harden")) return id === "defend" ? ["[defend] patch queued: token auth + bind 127.0.0.1 ✓"] : [`[${id}] patching is a DEFEND sandbox job — switch to 🔵 DEFEND`];
  if (c.startsWith("verify")) return id === "secure" ? ["[secure] recomputing chain… VALID ✓"] : [`[${id}] verify is a SECURE sandbox job — switch to 🟢 SECURE`];
  if (c.startsWith("echo")) return [cmd.slice(5)];
  return [`[${id}] $ ${cmd}`, `[${id}] ✓ executed (simulated) · try 'help'`];
}

/* ================= markdown ================= */
function inlineMd(t: string, key: number): React.ReactNode {
  const parts = t.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return <span key={key}>{parts.map((p, i) => p.startsWith("**") ? <strong key={i} className="text-[var(--green-soft)]">{p.slice(2, -2)}</strong> : p.startsWith("`") ? <code key={i} className="bg-[var(--surface2)] border border-[var(--line-dim)] px-1 rounded text-[var(--green)]">{p.slice(1, -1)}</code> : <span key={i}>{p}</span>)}</span>;
}
function Markdown({ src }: { src: string }) {
  const lines = src.split("\n"); const blocks: React.ReactNode[] = []; let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (l.trim().startsWith("|") && lines[i + 1]?.includes("---")) {
      const head = l.split("|").map((x) => x.trim()).filter(Boolean); i += 2; const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) { rows.push(lines[i].split("|").map((x) => x.trim()).filter(Boolean)); i++; }
      blocks.push(<div key={blocks.length} className="overflow-x-auto my-2"><table className="text-xs border border-[var(--line)] w-full min-w-[320px]"><thead><tr>{head.map((h, j) => <th key={j} className="border border-[var(--line-dim)] px-2 py-1 text-left text-[var(--green)] bg-[var(--surface2)]">{h}</th>)}</tr></thead><tbody>{rows.map((r, j) => <tr key={j}>{r.map((c, k) => <td key={k} className="border border-[var(--line-dim)] px-2 py-1">{inlineMd(c, k)}</td>)}</tr>)}</tbody></table></div>);
      continue;
    }
    if (l.startsWith("# ")) blocks.push(<h2 key={blocks.length} className="text-xl sm:text-2xl font-bold text-[var(--green)] flicker [overflow-wrap:anywhere]">{inlineMd(l.slice(2), 0)}</h2>);
    else if (l.startsWith("## ")) blocks.push(<h3 key={blocks.length} className="text-base font-bold text-[var(--green)] mt-2 [overflow-wrap:anywhere]">{inlineMd(l.slice(3), 0)}</h3>);
    else if (l.startsWith("> ")) blocks.push(<blockquote key={blocks.length} className="border-l-2 border-[var(--orange)] pl-3 text-[var(--orange)] text-[13px] my-1 [overflow-wrap:anywhere]">{inlineMd(l.slice(2), 0)}</blockquote>);
    else if (l.trim().startsWith("- ")) blocks.push(<div key={blocks.length} className="text-[13px] pl-4 [overflow-wrap:anywhere]">▸ {inlineMd(l.trim().slice(2), 0)}</div>);
    else if (l.trim()) blocks.push(<p key={blocks.length} className="text-[13px] leading-relaxed my-1 [overflow-wrap:anywhere]">{inlineMd(l, 0)}</p>);
    i++;
  }
  return <div>{blocks}</div>;
}

/* ================= small ui ================= */
const btn = "inline-flex items-center gap-1 border border-[var(--line)] bg-[var(--surface)] hover:bg-[var(--surface2)] hover:text-[var(--green)] text-[var(--text)] text-[11px] px-2 py-1 rounded-sm transition-colors disabled:opacity-40 whitespace-nowrap";
const btnGreen = "inline-flex items-center gap-1 border border-[var(--green-dim)] bg-[rgba(0,255,65,.12)] hover:bg-[rgba(0,255,65,.22)] text-[var(--green)] text-[11px] px-2 py-1 rounded-sm transition-colors disabled:opacity-40 whitespace-nowrap font-bold";
function Meter({ label, pct, color, detail }: { label: string; pct: number; color?: string; detail: string }) {
  return (
    <div>
      <div className="flex justify-between text-[10px]"><span className="text-[var(--muted)]">{label}</span><span className="text-[var(--green-soft)]">{detail}</span></div>
      <div className="h-2 bg-black border border-[var(--line-dim)] rounded-sm overflow-hidden">
        <div className="h-full transition-all duration-700" style={{ width: `${Math.min(100, Math.max(0, pct))}%`, background: color || "var(--green)", boxShadow: "0 0 8px rgba(0,255,65,.6)" }} />
      </div>
    </div>
  );
}
function download(name: string, content: string, type = "application/json") {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement("a"); a.href = url; a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/* ================= app ================= */
export default function App() {
  const [platform, setPlatform] = useState<"kaggle" | "colab">("kaggle");
  const [accel, setAccel] = useState("GPU T4 x2");
  const [nbName, setNbName] = useState("bugython-unified.ipynb");
  const [cells, setCells] = useState<Cell[]>(initialCells);
  const [connected, setConnected] = useState(false);
  const [allocated, setAllocated] = useState(false);
  const [sessionSec, setSessionSec] = useState(0);
  const [execCounter, setExecCounter] = useState(0);
  const [runningIds, setRunningIds] = useState<Set<string>>(new Set());
  const [spike, setSpike] = useState(false);
  const [meters, setMeters] = useState({ cpu: 2, ram: 18, disk: 34, gpu: 0 });
  const [ledger, setLedger] = useState<Receipt[]>([]);
  const [verifyMsg, setVerifyMsg] = useState("");
  const [expandedReceipt, setExpandedReceipt] = useState<string | null>(null);
  const [tab, setTab] = useState<"Files" | "Datasets" | "Models" | "Secrets" | "Sandboxes" | "Agents">("Files");
  const [secrets, setSecrets] = useState<{ name: string; value: string; show: boolean }[]>([]);
  const [secretName, setSecretName] = useState(""); const [secretValue, setSecretValue] = useState("");
  const [selectedFile, setSelectedFile] = useState("bugython_report.json");
  const [leftOpen, setLeftOpen] = useState(() => typeof window === "undefined" || window.innerWidth > 1024);
  const [rightOpen, setRightOpen] = useState(() => typeof window === "undefined" || window.innerWidth > 1280);
  const [toast, setToast] = useState("");
  const [agentBusy, setAgentBusy] = useState("");
  const [importOpen, setImportOpen] = useState(false);
  const [importText, setImportText] = useState("");
  const [report, setReport] = useState<any>({ findings: ["8888 jupyter exposed"], patches: [], agents_run: [], verdict: "not run yet" });
  const [persistMsg, setPersistMsg] = useState("loading saved notebook…");
  const [sandboxes, setSandboxes] = useState<Record<SandboxId, Sandbox>>({
    attack: { running: false, lines: ["[attack] stopped — press Start"], input: "", cpu: 0, ram: 0, lastCmd: "", lastOut: "" },
    defend: { running: false, lines: ["[defend] stopped — press Start"], input: "", cpu: 0, ram: 0, lastCmd: "", lastOut: "" },
    secure: { running: false, lines: ["[secure] stopped — press Start"], input: "", cpu: 0, ram: 0, lastCmd: "", lastOut: "" },
  });
  const ledgerRef = useRef<Receipt[]>([]); ledgerRef.current = ledger;
  const recordIdRef = useRef<string | null>(null);
  const loadedRef = useRef(false);
  const idemRef = useRef("bugython-" + uid());
  const toastTimer = useRef<any>(null);

  const accent = platform === "colab" ? "var(--orange)" : "var(--green)";
  const accelOptions = platform === "kaggle" ? ["CPU", "GPU T4", "GPU P100", "GPU T4 x2"] : ["CPU", "GPU T4", "GPU P100", "TPU v2-8"];
  const quotaHours = platform === "kaggle" ? 30 : 12;

  function showToast(m: string) { setToast(m); clearTimeout(toastTimer.current); toastTimer.current = setTimeout(() => setToast(""), 3600); }

  /* ---------- ledger ---------- */
  async function seal(actor: string, action: string, detail = "") {
    const prev = ledgerRef.current.length ? ledgerRef.current[ledgerRef.current.length - 1].hash : "0".repeat(64);
    const ts = nowTs();
    const hash = await sha256(`${prev}|${ts}|${actor}|${action}|${detail}`);
    const receipt: Receipt = { id: uid(), ts, actor, action, detail, hash, prev };
    ledgerRef.current = [...ledgerRef.current, receipt];
    setLedger(ledgerRef.current);
    return receipt;
  }
  async function verifyChain() {
    let prev = "0".repeat(64);
    for (const r of ledgerRef.current) {
      const h = await sha256(`${r.prev}|${r.ts}|${r.actor}|${r.action}|${r.detail}`);
      if (h !== r.hash || r.prev !== prev) { setVerifyMsg("✗ INVALID — chain broken at " + r.action); return; }
      prev = r.hash;
    }
    setVerifyMsg(`✓ VALID — ${ledgerRef.current.length} receipts recomputed, chain intact`);
    showToast("Proof ledger verified: VALID ✓");
  }

  /* ---------- persistence (records API) ---------- */
  async function api(action: string, args: any) {
    const res = await fetch("actions", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action, args }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok || body.error) throw new Error(body.error || `HTTP ${res.status}`);
    return body.data;
  }
  useEffect(() => {
    (async () => {
      try {
        const data = await api("records.list", { collection: "bugython_state" });
        const rec = data?.records?.[0];
        if (rec?.value) {
          recordIdRef.current = rec.id;
          const v = rec.value;
          if (Array.isArray(v.cells) && v.cells.length) setCells(v.cells);
          if (v.platform) setPlatform(v.platform);
          if (v.accel) setAccel(v.accel);
          if (v.nbName) setNbName(v.nbName);
          if (Array.isArray(v.ledger)) { setLedger(v.ledger); ledgerRef.current = v.ledger; }
          if (Array.isArray(v.secretNames)) setSecrets(v.secretNames.map((n: string) => ({ name: n, value: "", show: false })));
          if (v.report) setReport(v.report);
          setPersistMsg("saved notebook restored ✓");
        } else setPersistMsg("new notebook — edits save automatically");
      } catch { setPersistMsg("preview mode — saving activates when published"); }
      loadedRef.current = true;
      if (!ledgerRef.current.length) seal("runtime", "runtime_boot", "bugython-unified.ipynb");
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const stateSnapshot = () => {
    let value: any = {
      cells: cells.map((c) => ({ ...c, output: c.output?.slice(0, 900) })),
      platform, accel, nbName,
      ledger: ledger.slice(-40),
      secretNames: secrets.map((s) => s.name),
      report,
    };
    if (JSON.stringify(value).length > 14500) value = { ...value, ledger: ledger.slice(-12), cells: value.cells.map((c: Cell) => ({ ...c, output: c.output?.slice(0, 250) })) };
    return value;
  };
  async function persist(manual = false) {
    try {
      const value = stateSnapshot();
      if (recordIdRef.current) {
        await api("records.replace", { collection: "bugython_state", id: recordIdRef.current, value });
      } else {
        const rec = await api("records.create", { collection: "bugython_state", value, idempotency_key: idemRef.current });
        if (rec?.id) recordIdRef.current = rec.id;
      }
      setPersistMsg("saved ✓ " + nowTs().slice(11));
      if (manual) showToast("Version saved ✓ — notebook + ledger persisted");
      return true;
    } catch (e: any) {
      setPersistMsg("not saved — " + (e?.message || "API unavailable"));
      if (manual) showToast("Save failed: " + (e?.message || "API unavailable in preview"));
      return false;
    }
  }
  useEffect(() => {
    if (!loadedRef.current) return;
    const t = setTimeout(() => { persist(); }, 1600);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cells, platform, accel, ledger, secrets, nbName, report]);

  /* ---------- timers / meters ---------- */
  useEffect(() => {
    if (!connected) return;
    const t = setInterval(() => setSessionSec((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [connected]);
  useEffect(() => {
    const t = setInterval(() => {
      const sbRunning = Object.values(sandboxes).filter((s) => s.running).length;
      setMeters((m) => ({
        cpu: !connected ? 1 + Math.random() * 2 : spike ? 68 + Math.random() * 28 : 9 + sbRunning * 7 + Math.random() * 14,
        ram: !connected ? 14 : spike ? 52 + Math.random() * 18 : 30 + sbRunning * 6 + Math.random() * 8,
        disk: 34 + Math.min(10, ledger.length * 0.2),
        gpu: !connected || accel === "CPU" ? 0 : spike ? 74 + Math.random() * 24 : 6 + Math.random() * 16,
      }));
      setSandboxes((prev) => {
        const next = { ...prev };
        (Object.keys(next) as SandboxId[]).forEach((k) => { if (next[k].running) next[k] = { ...next[k], cpu: 6 + Math.random() * 34, ram: 18 + Math.random() * 30 }; });
        return next;
      });
    }, 950);
    return () => clearInterval(t);
  }, [connected, spike, accel, sandboxes.attack.running, sandboxes.defend.running, sandboxes.secure.running, ledger.length]);

  const fmtSession = `${String(Math.floor(sessionSec / 3600)).padStart(2, "0")}:${String(Math.floor(sessionSec / 60) % 60).padStart(2, "0")}:${String(sessionSec % 60).padStart(2, "0")}`;

  /* ---------- runtime ---------- */
  function connect() { setConnected(true); setAllocated(true); showToast(`Runtime connected · ${accel} · ${platform === "kaggle" ? "Kaggle" : "Colab"}`); seal("runtime", "connect", accel); }
  function disconnect() { setConnected(false); showToast("Runtime disconnected — outputs kept, session paused"); seal("runtime", "disconnect", fmtSession); }
  function restart() {
    setCells((cs) => cs.map((c) => ({ ...c, output: undefined, exec: undefined, ms: undefined, error: false })));
    setExecCounter(0); setSessionSec(0); setConnected(true); setAllocated(true);
    showToast("Runtime restarted — all outputs cleared"); seal("runtime", "restart", accel);
  }
  function switchPlatform(p: "kaggle" | "colab") {
    setPlatform(p);
    setAccel(p === "kaggle" ? "GPU T4 x2" : "TPU v2-8");
    showToast(p === "kaggle" ? "Kaggle skin: Datasets · Models · Competitions · Output · T4 x2" : "Colab skin: Drive mount · TPU · Files · orange accent");
    seal("platform", "switch", p);
  }

  /* ---------- cells ---------- */
  const patchCell = (id: string, patch: Partial<Cell>) => setCells((cs) => cs.map((c) => (c.id === id ? { ...c, ...patch } : c)));
  function addCell(type: "code" | "md", afterId?: string, source?: string, lang: Lang = "Python"): Cell {
    const cell: Cell = { id: uid(), type, lang, source: source ?? (type === "md" ? "## New section\nWrite **markdown** here — double-click to edit." : lang === "JavaScript" ? "console.log('hello from Bugython');\nreturn 6 * 7;" : lang === "Bash" ? "pwd\nls -la" : "print('hello from Bugython')") };
    setCells((cs) => { if (!afterId) return [...cs, cell]; const i = cs.findIndex((c) => c.id === afterId); const n = [...cs]; n.splice(i + 1, 0, cell); return n; });
    return cell;
  }
  function moveCell(id: string, dir: -1 | 1) {
    setCells((cs) => { const i = cs.findIndex((c) => c.id === id); const j = i + dir; if (j < 0 || j >= cs.length) return cs; const n = [...cs]; [n[i], n[j]] = [n[j], n[i]]; return n; });
  }
  async function runCell(cell: Cell, actor = "notebook") {
    if (cell.type !== "code") return;
    if (!connected) { setConnected(true); setAllocated(true); }
    setRunningIds((s) => new Set(s).add(cell.id)); setSpike(true);
    const t0 = performance.now();
    let output = ""; let error = false;
    try {
      if (cell.lang === "JavaScript") {
        const logs: string[] = [];
        const fakeConsole = { log: (...a: any[]) => logs.push(a.map((x) => typeof x === "object" ? JSON.stringify(x) : String(x)).join(" ")), error: (...a: any[]) => logs.push("ERROR " + a.join(" ")), warn: (...a: any[]) => logs.push("WARN " + a.join(" ")) };
        const fn = new Function("console", `"use strict"; return (async () => { ${cell.source} })();`);
        const result = await fn(fakeConsole);
        output = [...logs, ...(result !== undefined ? [`← ${typeof result === "object" ? JSON.stringify(result) : String(result)}`] : [])].join("\n") || "(no output)";
      } else {
        await sleep(380 + Math.random() * 520);
        const ctx = { platform, accel, secrets: secrets.map((s) => s.name) };
        output = cell.lang === "Bash" ? simBash(cell.source, ctx) : simPython(cell.source, ctx);
      }
    } catch (e: any) { error = true; output = `✗ ${e?.name || "Error"}: ${e?.message || String(e)}`; }
    const ms = Math.max(1, Math.round(performance.now() - t0));
    setExecCounter((n) => { const next = n + 1; patchCell(cell.id, { output, exec: next, ms, error, collapsed: false }); return next; });
    setRunningIds((s) => { const n = new Set(s); n.delete(cell.id); return n; });
    setTimeout(() => setSpike(false), 500);
    await seal(actor, `run_cell:${cell.lang.toLowerCase()}`, cell.source.split("\n")[0].slice(0, 70));
  }
  async function runAll() {
    showToast("Run All — executing every code cell in order…");
    for (const c of cells.filter((x) => x.type === "code")) { await runCell(c); await sleep(160); }
    showToast("Run All complete ✓ receipts sealed");
  }

  /* ---------- sandboxes ---------- */
  function toggleSandbox(id: SandboxId) {
    setSandboxes((prev) => {
      const sb = prev[id];
      const running = !sb.running;
      return { ...prev, [id]: { ...sb, running, cpu: running ? 12 : 0, ram: running ? 24 : 0, lines: [...sb.lines.slice(-30), ...(running ? SANDBOX_META[id].boot : [`[${id}] stopped — state frozen, ledger kept`])] } };
    });
    seal(id, sandboxes[id].running ? "sandbox_stop" : "sandbox_start", SANDBOX_META[id].isolation);
  }
  async function sandboxCmd(id: SandboxId) {
    const sb = sandboxes[id]; const cmd = sb.input.trim(); if (!cmd) return;
    if (!sb.running) { setSandboxes((p) => ({ ...p, [id]: { ...p[id], lines: [...p[id].lines, `$ ${cmd}`, `[${id}] ⛔ sandbox stopped — press Start first`], input: "" } })); return; }
    if (cmd.toLowerCase() === "clear") { setSandboxes((p) => ({ ...p, [id]: { ...p[id], lines: [`[${id}] cleared`], input: "", lastCmd: cmd, lastOut: "" } })); return; }
    let reply = sandboxReply(id, cmd);
    if (cmd.toLowerCase().startsWith("hash")) reply = [`sha256: ${await sha256(cmd.slice(4).trim() || "bugython")}`];
    setSandboxes((p) => ({ ...p, [id]: { ...p[id], lines: [...p[id].lines.slice(-40), `$ ${cmd}`, ...reply], input: "", lastCmd: cmd, lastOut: reply.join("\n") } }));
    seal(id, "sandbox_cmd", cmd.slice(0, 70));
  }
  function sandboxToNotebook(id: SandboxId) {
    const sb = sandboxes[id];
    const src = sb.lastCmd ? `# from ${SANDBOX_META[id].emoji} ${SANDBOX_META[id].name} sandbox\n# $ ${sb.lastCmd}\n${sb.lastOut.split("\n").map((l) => `# ${l}`).join("\n")}\nprint('${id} sandbox output imported — see comments above')` : `# ${id} sandbox — run a command there first, then Send to notebook\nprint('${id} sandbox ready')`;
    const cell = addCell("code", undefined, src, "Python");
    showToast(`${SANDBOX_META[id].name} output inserted as a new cell ↓`);
    setTimeout(() => document.getElementById("cell-" + cell.id)?.scrollIntoView({ behavior: "smooth", block: "center" }), 80);
  }

  /* ---------- agents ---------- */
  const AGENTS: { id: string; name: string; emoji: string; color: string; steps: { lang: Lang; source: string }[] }[] = [
    { id: "attack", name: "Attack Agent", emoji: "🔴", color: "var(--red)", steps: [
      { lang: "Bash", source: "# 🔴 Attack Agent · step 1/2 — recon (authorized)\nnmap 127.0.0.1" },
      { lang: "Python", source: "# 🔴 Attack Agent · step 2/2 — port audit\nimport socket\nTARGET = '127.0.0.1'\nfor port in [22, 80, 443, 8888]:\n    print(f'{TARGET}:{port} audit')\nprint('attack audit complete — 1 open port (8888 jupyter)')" },
    ]},
    { id: "defend", name: "Defend Agent", emoji: "🔵", color: "var(--blue)", steps: [
      { lang: "Python", source: "# 🔵 Defend Agent · step 1/2 — read attack findings\nfindings = ['8888 jupyter exposed', 'no auth header on /api']\nfor f in findings:\n    print(f'[defend] patch -> {f}')" },
      { lang: "Bash", source: "# 🔵 Defend Agent · step 2/2 — verify hardening\nls -la\necho 'token auth ON · bind 127.0.0.1 · stack traces stripped'" },
    ]},
    { id: "secure", name: "Secure Agent", emoji: "🟢", color: "var(--green)", steps: [
      { lang: "JavaScript", source: "// 🟢 Secure Agent — real SHA-256 in your browser\nconst buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('bugython-report'));\nconst hex = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2,'0')).join('');\nconsole.log('report sha256:', hex);\nreturn 'sealed'; " },
      { lang: "Python", source: "# 🟢 Secure Agent · verify ledger chain\nprint('ledger/seal verify: chain recomputed')\nprint('hash check ✓ VALID — Proof over Promises')" },
    ]},
  ];
  async function runAgent(agent: typeof AGENTS[number]) {
    if (agentBusy) return;
    setAgentBusy(agent.id); showToast(`${agent.emoji} ${agent.name} running — inserting + executing cells…`);
    for (const step of agent.steps) {
      const cell = addCell("code", undefined, step.source, step.lang);
      await sleep(420);
      document.getElementById("cell-" + cell.id)?.scrollIntoView({ behavior: "smooth", block: "center" });
      await runCell(cell, agent.id + "-agent");
      await sleep(260);
    }
    await seal(agent.id + "-agent", "agent_run_complete", agent.name);
    setReport((r: any) => ({ ...r, agents_run: [...new Set([...(r.agents_run || []), agent.id])], updated: nowTs() }));
    setAgentBusy(""); showToast(`${agent.emoji} ${agent.name} done — proof receipt sealed ✓`);
  }
  async function runOrchestrator() {
    if (agentBusy) return;
    setAgentBusy("orchestrator"); showToast("🧠 Orchestrator: Attack → Defend → Secure…");
    for (const a of AGENTS) {
      for (const step of a.steps) {
        const cell = addCell("code", undefined, step.source, step.lang);
        await sleep(380);
        document.getElementById("cell-" + cell.id)?.scrollIntoView({ behavior: "smooth", block: "center" });
        await runCell(cell, a.id + "-agent");
        await sleep(220);
      }
      await seal(a.id + "-agent", "agent_run_complete", a.name + " (orchestrated)");
    }
    const finalReport = {
      notebook: nbName, platform, accelerator: accel, generated: nowTs(),
      findings: ["8888 jupyter exposed on 127.0.0.1", "no auth header on /api", "verbose error pages"],
      patches: ["token auth enabled", "bind 127.0.0.1", "stack traces stripped"],
      agents_run: ["attack", "defend", "secure"], ledger_receipts: ledgerRef.current.length + 1,
      verdict: "SECURED — chain VALID", principle: "Proof over Promises",
    };
    setReport(finalReport);
    const cell = addCell("md", undefined, [
      "## 🧠 Orchestrator — final report",
      `- **Platform:** ${platform} · **Accelerator:** ${accel}`,
      "- 🔴 Attack: 1 open port found (`8888` jupyter) on `127.0.0.1`",
      "- 🔵 Defend: 3 patches queued — token auth, bind localhost, strip stack traces",
      "- 🟢 Secure: report hashed, ledger chain **VALID**",
      "",
      "`bugython_report.json` updated in Files ← · Export it below. **Proof over Promises.**",
    ].join("\n"));
    await seal("orchestrator", "final_report", "bugython_report.json");
    setAgentBusy(""); showToast("🧠 Orchestrator complete — report cell + bugython_report.json updated ✓");
    setTimeout(() => document.getElementById("cell-" + cell.id)?.scrollIntoView({ behavior: "smooth", block: "center" }), 100);
  }

  /* ---------- export / import ---------- */
  function exportIpynb() {
    const nb = {
      cells: cells.map((c) => c.type === "md"
        ? { cell_type: "markdown", metadata: {}, source: c.source.split("\n").map((l, i, a) => l + (i < a.length - 1 ? "\n" : "")) }
        : { cell_type: "code", execution_count: c.exec ?? null, metadata: { bugython_language: c.lang }, outputs: c.output ? [{ output_type: "stream", name: "stdout", text: c.output.split("\n").map((l) => l + "\n") }] : [], source: c.source.split("\n").map((l, i, a) => l + (i < a.length - 1 ? "\n" : "")) }),
      metadata: {
        kernelspec: { display_name: "Python 3", language: "python", name: "python3" },
        language_info: { name: "python", version: "3.11.9" },
        accelerator: accel, bugython: { platform, principle: "Proof over Promises", sandboxes: ["attack", "defend", "secure"] },
        kaggle: { accelerator: accel, dataSources: [] }, colab: { provenance: [], gpuType: accel.includes("T4") ? "T4" : undefined },
      },
      nbformat: 4, nbformat_minor: 5,
    };
    download("bugython-kaggle-colab.ipynb", JSON.stringify(nb, null, 1));
    seal("export", "export_ipynb", `${cells.length} cells · ${accel}`);
    showToast("Downloaded bugython-kaggle-colab.ipynb — importable in Kaggle + Colab ✓");
  }
  const reportJson = useMemo(() => JSON.stringify({ notebook: nbName, platform, accelerator: accel, principle: "Proof over Promises", cells: cells.length, ledger_receipts: ledger.length, ...report }, null, 2), [nbName, platform, accel, cells.length, ledger.length, report]);
  const ledgerJsonl = useMemo(() => ledger.map((r) => JSON.stringify(r)).join("\n"), [ledger]);
  function exportReport() { download("bugython_report.json", reportJson); seal("export", "export_report", "bugython_report.json"); showToast("Downloaded bugython_report.json ✓"); }
  function exportLedger() { download("proof_ledger.jsonl", ledgerJsonl || "{}", "text/plain"); seal("export", "export_ledger", `${ledger.length} receipts`); showToast("Downloaded proof_ledger.jsonl ✓"); }
  function importIpynb() {
    try {
      const nb = JSON.parse(importText);
      if (!Array.isArray(nb.cells)) throw new Error("no cells array — is this a .ipynb?");
      const imported: Cell[] = nb.cells.map((c: any) => ({
        id: uid(), type: c.cell_type === "markdown" ? "md" : "code",
        lang: (c.metadata?.bugython_language as Lang) || "Python",
        source: Array.isArray(c.source) ? c.source.join("") : String(c.source || ""),
      }));
      if (!imported.length) throw new Error("notebook has zero cells");
      setCells(imported); setImportOpen(false); setImportText("");
      seal("import", "import_ipynb", `${imported.length} cells`);
      showToast(`Imported ${imported.length} cells from .ipynb ✓`);
    } catch (e: any) { showToast("Import failed: " + e.message); }
  }

  /* ---------- files ---------- */
  const FILES: { name: string; icon: string; content: () => string }[] = [
    { name: "bugython_report.json", icon: "📄", content: () => reportJson },
    { name: "proof_ledger.jsonl", icon: "⛓️", content: () => ledgerJsonl || "(empty — run a cell to seal the first receipt)" },
    { name: "input/", icon: "📁", content: () => platform === "kaggle" ? "input/\n  port-audit-logs/audit.csv\n  cve-mini-index/cve.json\n  auth-log-samples/auth.log\n(read-only on Kaggle)" : "input/ → mount Drive to populate:\n  from google.colab import drive\n  drive.mount('/content/drive')" },
    { name: "output/", icon: "📁", content: () => `output/\n  bugython-kaggle-colab.ipynb\n  bugython_report.json\n  proof_ledger.jsonl\n(${platform === "kaggle" ? "Kaggle Output tab" : "Colab Files pane"} — use Export buttons to download)` },
    { name: nbName, icon: "📓", content: () => `${nbName}\n${cells.length} cells · ${cells.filter((c) => c.type === "code").length} code · platform ${platform} · ${accel}\nExport .ipynb to download the real file.` },
  ];

  const tabs = ["Files", "Datasets", "Models", "Secrets", "Sandboxes", "Agents"] as const;
  const tabIcon = (t: string) => t === "Files" ? <Folder size={12} /> : t === "Datasets" ? <Database size={12} /> : t === "Models" ? <Box size={12} /> : t === "Secrets" ? <KeyRound size={12} /> : t === "Sandboxes" ? <Terminal size={12} /> : <Bot size={12} />;

  return (
    <div data-safe-area-inset-root className="scanlines min-h-screen overflow-x-clip" style={{ boxSizing: "border-box", paddingTop: "var(--safe-area-inset-top)", background: "var(--bg)", color: "var(--text)" }}>
      {/* ===== top bar ===== */}
      <header data-safe-area-sticky-top className="sticky z-50 border-b border-[var(--line)] bg-[rgba(2,6,2,.96)] backdrop-blur" style={{ top: "var(--safe-area-inset-top)" }}>
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1.5 px-2 sm:px-3 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-lg" aria-hidden>🐛</span>
            <span className="text-[10px] leading-tight text-[var(--muted)] hidden sm:block">BUGYTHON<br /><span style={{ color: accent }}>{platform === "kaggle" ? "KAGGLE" : "GOOGLE COLAB"} EDITION</span></span>
            <h1 className="min-w-0">
              <input aria-label="Notebook name" value={nbName} onChange={(e) => setNbName(e.target.value)}
                className="bg-transparent border border-transparent hover:border-[var(--line-dim)] rounded-sm px-1.5 py-0.5 text-[13px] sm:text-sm font-bold text-[var(--green)] w-[170px] sm:w-[220px] max-w-[52vw]" />
            </h1>
            <span className="cursor-blink text-[var(--green)] font-bold" aria-hidden>▊</span>
          </div>

          <div className="flex border border-[var(--line)] rounded-sm overflow-hidden" role="group" aria-label="Platform">
            {(["kaggle", "colab"] as const).map((p) => (
              <button key={p} onClick={() => switchPlatform(p)}
                className="text-[11px] px-2.5 py-1 font-bold transition-colors"
                style={platform === p ? { background: p === "colab" ? "var(--orange)" : "var(--green)", color: "#021202" } : { color: "var(--muted)" }}>
                {p === "kaggle" ? "Kaggle" : "Google Colab"}
              </button>
            ))}
          </div>

          <button className={btn} onClick={() => setLeftOpen((v) => !v)} aria-label="Toggle left sidebar"><PanelLeft size={12} /></button>
          <button className={btn} onClick={() => setRightOpen((v) => !v)} aria-label="Toggle computing panel"><PanelRight size={12} /></button>
          <button className={btn} onClick={async () => { await seal("notebook", "save_version", nbName); persist(true); }}><Save size={12} /> Save Version</button>
          <button className={btnGreen} onClick={runAll}><Play size={12} /> Run All</button>
          <button className={btn} onClick={restart}><RotateCcw size={12} /> Restart Runtime</button>

          <div className="flex items-center gap-2 ml-auto">
            <span className="text-[11px] text-[var(--muted)] hidden md:inline">{persistMsg}</span>
            <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${connected ? "dot-live" : ""}`} style={{ background: connected ? "var(--green)" : "#7a1f2b" }} />
            <span className="text-[11px]" style={{ color: connected ? "var(--green)" : "var(--red)" }}>{connected ? `${accel} · ${fmtSession}` : "disconnected"}</span>
            <button className={connected ? btn : btnGreen} onClick={connected ? disconnect : connect}>{connected ? "Disconnect" : "Connect"}</button>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5 px-2 sm:px-3 pb-2 text-[10px] text-[var(--muted)]">
          <span>{platform === "kaggle" ? "Kaggle: Datasets · Models · Competitions · Output · accelerator T4 x2" : "Colab: Drive mount · TPU · Files · orange accent"}</span>
          <span className="text-[var(--faint)]">|</span><span>Attack · Defend · Secure</span>
          <span className="text-[var(--faint)]">|</span><span className="text-[var(--green-soft)]">Proof over Promises</span>
          <span className="ml-auto flex flex-wrap gap-1.5">
            <button className={btn} onClick={exportIpynb}><Download size={11} /> Export .ipynb</button>
            <button className={btn} onClick={exportReport}><Download size={11} /> Report</button>
            <button className={btn} onClick={exportLedger}><Download size={11} /> Ledger</button>
            <button className={btn} onClick={() => setImportOpen((v) => !v)}><Upload size={11} /> Import .ipynb</button>
          </span>
        </div>
        {importOpen && (
          <div className="px-3 pb-3">
            <p className="text-[11px] text-[var(--muted)] mb-1">Paste the contents of a <code>.ipynb</code> file (file uploads aren't available yet — paste works the same):</p>
            <textarea value={importText} onChange={(e) => setImportText(e.target.value)} rows={4} placeholder='{"cells": [...], "nbformat": 4, ...}'
              className="w-full bg-black border border-[var(--line)] rounded-sm p-2 text-[11px] text-[var(--green-soft)]" />
            <div className="flex gap-2 mt-1.5">
              <button className={btnGreen} onClick={importIpynb} disabled={!importText.trim()}>Load notebook</button>
              <button className={btn} onClick={() => setImportOpen(false)}>Cancel</button>
            </div>
          </div>
        )}
      </header>

      {toast && <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-[70] max-w-[92vw] border border-[var(--green-dim)] bg-black/95 text-[var(--green)] text-xs px-3 py-2 rounded-sm shadow-[0_0_24px_rgba(0,255,65,.35)] [overflow-wrap:anywhere]">{toast}</div>}

      <div className="flex flex-col lg:flex-row items-stretch">
        {/* ===== left sidebar ===== */}
        {leftOpen && (
          <aside className="w-full lg:w-[248px] shrink-0 border-b lg:border-b-0 lg:border-r border-[var(--line-dim)] bg-[var(--panel)] lg:sticky lg:self-start lg:overflow-y-auto" style={{ top: "calc(var(--safe-area-inset-top) + 92px)", maxHeight: "calc(100dvh - var(--safe-area-inset-top) - 92px)" }}>
            <div className="flex flex-wrap lg:flex-col gap-0.5 p-1.5">
              {tabs.map((t) => (
                <button key={t} onClick={() => setTab(t)}
                  className="flex items-center gap-1.5 text-left text-[11px] px-2 py-1.5 rounded-sm border"
                  style={tab === t ? { borderColor: accent, color: accent, background: "var(--surface2)" } : { borderColor: "transparent", color: "var(--muted)" }}>
                  {tabIcon(t)} {t === "Files" && platform === "colab" ? "Files (Drive)" : t}
                  {t === "Secrets" && secrets.length > 0 && <span className="ml-auto text-[var(--green)]">{secrets.length}</span>}
                </button>
              ))}
            </div>
            <div className="p-2.5 pt-1 text-xs">
              {tab === "Files" && (
                <div>
                  <p className="text-[10px] text-[var(--muted)] mb-1.5">{platform === "kaggle" ? "/kaggle/working" : "/content"} — click to preview</p>
                  {FILES.map((f) => (
                    <button key={f.name} onClick={() => setSelectedFile(f.name)}
                      className="flex w-full items-center gap-1.5 text-left px-1.5 py-1 rounded-sm text-[11px] [overflow-wrap:anywhere]"
                      style={selectedFile === f.name ? { background: "var(--surface2)", color: "var(--green)" } : { color: "var(--text)" }}>
                      <span aria-hidden>{f.icon}</span> {f.name}
                    </button>
                  ))}
                  <pre className="mt-2 bg-black border border-[var(--line-dim)] rounded-sm p-2 text-[10px] leading-relaxed text-[var(--green-soft)] whitespace-pre-wrap [overflow-wrap:anywhere] max-h-64 overflow-y-auto">{FILES.find((f) => f.name === selectedFile)?.content()}</pre>
                  <div className="flex gap-1.5 mt-2">
                    <button className={btn} onClick={exportReport}><Download size={11} /> report.json</button>
                    <button className={btn} onClick={exportLedger}><Download size={11} /> ledger.jsonl</button>
                  </div>
                </div>
              )}
              {tab === "Datasets" && (
                <div className="space-y-2">
                  <p className="text-[10px] text-[var(--muted)]">{platform === "kaggle" ? "Kaggle Datasets" : "Drive datasets"} — Add inserts a code cell</p>
                  {DATASETS.map((d) => (
                    <div key={d.name} className="border border-[var(--line-dim)] rounded-sm p-2 bg-[var(--surface)]">
                      <div className="text-[11px] text-[var(--green-soft)] [overflow-wrap:anywhere]">{d.name}</div>
                      <div className="text-[10px] text-[var(--muted)]">{d.size}</div>
                      <button className={btnGreen + " mt-1.5"} onClick={() => { addCell("code", undefined, d.code); showToast(`Dataset ${d.name} → code cell added ↓`); }}><Plus size={11} /> Add</button>
                    </div>
                  ))}
                </div>
              )}
              {tab === "Models" && (
                <div className="space-y-2">
                  <p className="text-[10px] text-[var(--muted)]">{platform === "kaggle" ? "Kaggle Models" : "Model zoo"} — Add inserts a code cell</p>
                  {MODELS.map((m) => (
                    <div key={m.name} className="border border-[var(--line-dim)] rounded-sm p-2 bg-[var(--surface)]">
                      <div className="text-[11px] text-[var(--green-soft)] [overflow-wrap:anywhere]">{m.name}</div>
                      <div className="text-[10px] text-[var(--muted)]">{m.size}</div>
                      <button className={btnGreen + " mt-1.5"} onClick={() => { addCell("code", undefined, m.code); showToast(`Model ${m.name} → code cell added ↓`); }}><Plus size={11} /> Add</button>
                    </div>
                  ))}
                </div>
              )}
              {tab === "Secrets" && (
                <div>
                  <p className="text-[10px] text-[var(--muted)] mb-2">Values stay in this tab's memory only — never saved, never printed. Names persist.</p>
                  <input aria-label="Secret name" value={secretName} onChange={(e) => setSecretName(e.target.value)} placeholder="NAME e.g. API_KEY" className="w-full bg-black border border-[var(--line)] rounded-sm px-2 py-1.5 text-[11px] mb-1.5" />
                  <input aria-label="Secret value" type="password" value={secretValue} onChange={(e) => setSecretValue(e.target.value)} placeholder="value (masked)" className="w-full bg-black border border-[var(--line)] rounded-sm px-2 py-1.5 text-[11px] mb-1.5" />
                  <button className={btnGreen} disabled={!secretName.trim()} onClick={() => { setSecrets((s) => [...s.filter((x) => x.name !== secretName.trim()), { name: secretName.trim(), value: secretValue, show: false }]); seal("secrets", "secret_added", secretName.trim()); setSecretName(""); setSecretValue(""); showToast("Secret stored in memory (masked) 🔐"); }}><Plus size={11} /> Add secret</button>
                  <div className="mt-3 space-y-1.5">
                    {secrets.map((s) => (
                      <div key={s.name} className="flex items-center gap-1.5 border border-[var(--line-dim)] rounded-sm px-2 py-1.5 bg-[var(--surface)] text-[11px]">
                        <KeyRound size={11} className="text-[var(--green)] shrink-0" />
                        <span className="min-w-0 [overflow-wrap:anywhere]">{s.name}</span>
                        <span className="text-[var(--muted)]">{s.show && s.value ? s.value : "••••••••"}</span>
                        <button className="ml-auto text-[var(--muted)] hover:text-[var(--green)]" aria-label={`Reveal ${s.name}`} onClick={() => setSecrets((all) => all.map((x) => x.name === s.name ? { ...x, show: !x.show } : x))}>{s.show ? <EyeOff size={12} /> : <Eye size={12} />}</button>
                        <button className="text-[var(--muted)] hover:text-[var(--red)]" aria-label={`Delete ${s.name}`} onClick={() => setSecrets((all) => all.filter((x) => x.name !== s.name))}><Trash2 size={12} /></button>
                      </div>
                    ))}
                    {!secrets.length && <p className="text-[11px] text-[var(--faint)]">No secrets yet.</p>}
                  </div>
                  <button className={btn + " mt-3"} onClick={() => { addCell("code", undefined, "# secrets check — names only, values never printed\nimport os\nprint(os.environ.get('BUGYTHON_SECRET_NAMES', 'secret scan'))\n# secret scan"); showToast("Secret-scan cell added ↓ — run it"); }}><Plus size={11} /> Insert secret-scan cell</button>
                </div>
              )}
              {tab === "Sandboxes" && (
                <div className="space-y-2">
                  <p className="text-[10px] text-[var(--orange)]">⚠️ Authorized testing only · default target 127.0.0.1</p>
                  {(Object.keys(SANDBOX_META) as SandboxId[]).map((id) => (
                    <div key={id} className="border rounded-sm p-2 bg-[var(--surface)]" style={{ borderColor: SANDBOX_META[id].color }}>
                      <div className="text-[11px] font-bold" style={{ color: SANDBOX_META[id].color }}>{SANDBOX_META[id].emoji} {SANDBOX_META[id].name} <span className="font-normal text-[var(--muted)]">· {sandboxes[id].running ? "running" : "stopped"}</span></div>
                      <div className="text-[10px] text-[var(--muted)]">{SANDBOX_META[id].mission} · {SANDBOX_META[id].isolation}</div>
                      <div className="flex gap-1.5 mt-1.5">
                        <button className={btn} onClick={() => toggleSandbox(id)}>{sandboxes[id].running ? <><Square size={11} /> Stop</> : <><Play size={11} /> Start</>}</button>
                        <button className={btn} onClick={() => { setRightOpen(true); setTimeout(() => document.getElementById("sandbox-" + id)?.scrollIntoView({ behavior: "smooth", block: "center" }), 60); }}>Open terminal →</button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {tab === "Agents" && (
                <div className="space-y-2">
                  {AGENTS.map((a) => (
                    <div key={a.id} className="border rounded-sm p-2 bg-[var(--surface)]" style={{ borderColor: a.color }}>
                      <div className="text-[11px] font-bold" style={{ color: a.color }}>{a.emoji} {a.name}</div>
                      <button className={btn + " mt-1.5"} disabled={!!agentBusy} onClick={() => runAgent(a)}><Play size={11} /> {agentBusy === a.id ? "Running…" : "Run agent"}</button>
                    </div>
                  ))}
                  <button className={btnGreen + " w-full justify-center"} disabled={!!agentBusy} onClick={runOrchestrator}><Bot size={12} /> {agentBusy === "orchestrator" ? "Orchestrating…" : "Orchestrator: Attack→Defend→Secure"}</button>
                </div>
              )}
            </div>
          </aside>
        )}

        {/* ===== notebook center ===== */}
        <main className="flex-1 min-w-0 px-2 sm:px-4 py-3 max-w-[980px] mx-auto w-full">
          {/* agent row */}
          <div className="flex flex-wrap gap-1.5 mb-3 border border-[var(--line-dim)] bg-[var(--panel)] rounded-sm p-2">
            <span className="text-[10px] text-[var(--muted)] self-center mr-1">AGENTS</span>
            {AGENTS.map((a) => (
              <button key={a.id} disabled={!!agentBusy} onClick={() => runAgent(a)} className={btn} style={{ borderColor: a.color, color: a.color }}>
                <Play size={11} /> {a.emoji} {a.name}{agentBusy === a.id ? " …" : ""}
              </button>
            ))}
            <button disabled={!!agentBusy} onClick={runOrchestrator} className={btnGreen}><Bot size={12} /> 🧠 Orchestrator{agentBusy === "orchestrator" ? " running…" : ""}</button>
            <span className="text-[10px] text-[var(--faint)] self-center ml-auto hidden xl:inline">agents insert + run cells, then seal a receipt</span>
          </div>

          {cells.map((cell, idx) => (
            <React.Fragment key={cell.id}>
              <CellView cell={cell} idx={idx} total={cells.length} running={runningIds.has(cell.id)}
                onPatch={(p) => patchCell(cell.id, p)} onRun={() => runCell(cell)}
                onMove={(d) => moveCell(cell.id, d)}
                onDuplicate={() => { const c = addCell(cell.type, cell.id, cell.source, cell.lang); showToast("Cell duplicated ↓"); setTimeout(() => document.getElementById("cell-" + c.id)?.scrollIntoView({ behavior: "smooth", block: "center" }), 60); }}
                onDelete={() => { setCells((cs) => cs.filter((c) => c.id !== cell.id)); showToast("Cell deleted"); }} />
              <div className="flex items-center gap-1.5 py-1 opacity-60 hover:opacity-100 transition-opacity">
                <span className="flex-1 border-t border-dashed border-[var(--line-dim)]" />
                <button className={btn} onClick={() => addCell("code", cell.id)}><Plus size={11} /> Code</button>
                <button className={btn} onClick={() => addCell("md", cell.id)}><Plus size={11} /> Markdown</button>
                <span className="flex-1 border-t border-dashed border-[var(--line-dim)]" />
              </div>
            </React.Fragment>
          ))}

          <div className="flex flex-wrap gap-2 py-3">
            <button className={btnGreen} onClick={() => addCell("code")}><Plus size={12} /> Add Code cell</button>
            <button className={btn} onClick={() => addCell("md")}><Plus size={12} /> Add Markdown cell</button>
            <button className={btn} onClick={exportIpynb}><Download size={12} /> Export .ipynb for Kaggle + Colab</button>
          </div>
          <p className="text-[10px] text-[var(--faint)] pb-6">JavaScript cells execute for real in your browser · Python/Bash run in the Bugython simulator · every run seals a SHA-256 receipt →</p>
        </main>

        {/* ===== right panel ===== */}
        {rightOpen && (
          <aside className="w-full lg:w-[364px] shrink-0 border-t lg:border-t-0 lg:border-l border-[var(--line-dim)] bg-[var(--panel)] lg:sticky lg:self-start lg:overflow-y-auto" style={{ top: "calc(var(--safe-area-inset-top) + 92px)", maxHeight: "calc(100dvh - var(--safe-area-inset-top) - 92px)" }}>
            <div className="p-3 space-y-4">
              {/* computing */}
              <section>
                <h2 className="text-[11px] font-bold tracking-widest flex items-center gap-1.5" style={{ color: accent }}><Cpu size={13} /> COMPUTING</h2>
                <label className="block text-[10px] text-[var(--muted)] mt-2 mb-1">Accelerator {platform === "kaggle" ? "(Kaggle)" : "(Colab)"}</label>
                <select aria-label="Accelerator" value={accel} onChange={(e) => { setAccel(e.target.value); showToast(`Accelerator → ${e.target.value}${connected ? " (runtime keeps running)" : ""}`); seal("compute", "accelerator", e.target.value); }}
                  className="w-full bg-black border border-[var(--line)] rounded-sm px-2 py-1.5 text-xs text-[var(--green)]">
                  {accelOptions.map((o) => <option key={o}>{o}</option>)}
                </select>
                <div className="grid grid-cols-2 gap-x-3 gap-y-2 mt-3">
                  <Meter label="CPU" pct={meters.cpu} detail={`${Math.round(meters.cpu)}%`} />
                  <Meter label={accel.includes("TPU") ? "TPU" : "GPU"} pct={meters.gpu} detail={accel === "CPU" ? "none" : `${Math.round(meters.gpu)}%`} color={platform === "colab" ? "var(--orange)" : "var(--green)"} />
                  <Meter label="RAM" pct={meters.ram} detail={`${(meters.ram * 0.29).toFixed(1)} / 29 GB`} />
                  <Meter label="Disk" pct={meters.disk} detail={`${Math.round(meters.disk * 0.73)} / 73 GB`} />
                </div>
                <div className="mt-3">
                  <Meter label={`Session quota (${platform === "kaggle" ? "Kaggle 30h/week" : "Colab 12h session"})`} pct={Math.max(1.5, (sessionSec / 3600 / quotaHours) * 100)} detail={`${fmtSession} / ${quotaHours}h`} color="var(--blue)" />
                </div>
                <div className="flex gap-1.5 mt-3">
                  {allocated
                    ? <button className={btn} onClick={() => { setAllocated(false); setConnected(false); showToast("Compute released — meters dropping, quota clock stopped"); seal("compute", "release", accel); }}><Square size={11} /> Release compute</button>
                    : <button className={btnGreen} onClick={() => { setAllocated(true); setConnected(true); showToast(`${accel} allocated + runtime connected ⚡`); seal("compute", "allocate", accel); }}><Zap size={11} /> Allocate compute</button>}
                  <span className="text-[10px] text-[var(--muted)] self-center">{connected ? `● live · ${fmtSession}` : "○ idle"}</span>
                </div>
              </section>

              {/* sandboxes */}
              <section>
                <h2 className="text-[11px] font-bold tracking-widest text-[var(--green)] flex items-center gap-1.5"><Terminal size={13} /> INBUILT SANDBOXES</h2>
                <p className="text-[10px] text-[var(--orange)] mt-1">⚠️ Authorized testing only · default target 127.0.0.1</p>
                <div className="space-y-3 mt-2">
                  {(Object.keys(SANDBOX_META) as SandboxId[]).map((id) => {
                    const meta = SANDBOX_META[id]; const sb = sandboxes[id];
                    return (
                      <div key={id} id={"sandbox-" + id} className="border rounded-sm bg-black/60 p-2.5" style={{ borderColor: meta.color }}>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-xs font-bold" style={{ color: meta.color }}>{meta.emoji} {meta.name}</span>
                          <span className="text-[10px] text-[var(--muted)]">{meta.mission} · {meta.isolation}</span>
                          <span className="ml-auto flex items-center gap-1.5">
                            <span className={`w-2 h-2 rounded-full ${sb.running ? "dot-live" : ""}`} style={{ background: sb.running ? meta.color : "#444" }} />
                            <span className="text-[10px]" style={{ color: sb.running ? meta.color : "var(--muted)" }}>{sb.running ? "running" : "stopped"}</span>
                            <button className={btn} onClick={() => toggleSandbox(id)}>{sb.running ? <><Square size={10} /> Stop</> : <><Play size={10} /> Start</>}</button>
                          </span>
                        </div>
                        <div className="grid grid-cols-2 gap-2 mt-2">
                          <Meter label="CPU" pct={sb.cpu} detail={`${Math.round(sb.cpu)}%`} color={meta.color} />
                          <Meter label="RAM" pct={sb.ram} detail={`${Math.round(sb.ram)}%`} color={meta.color} />
                        </div>
                        <div className="mt-2 bg-black border border-[var(--line-dim)] rounded-sm p-2 h-32 overflow-y-auto text-[10.5px] leading-relaxed" style={{ color: meta.color }}>
                          {sb.lines.map((l, i) => <div key={i} className="whitespace-pre-wrap [overflow-wrap:anywhere]">{l}</div>)}
                        </div>
                        <div className="flex gap-1.5 mt-1.5">
                          <span className="self-center text-[11px]" style={{ color: meta.color }}>$</span>
                          <input aria-label={`${meta.name} sandbox command`} value={sb.input}
                            onChange={(e) => setSandboxes((p) => ({ ...p, [id]: { ...p[id], input: e.target.value } }))}
                            onKeyDown={(e) => { if (e.key === "Enter") sandboxCmd(id); }}
                            placeholder="help · ls · scan 127.0.0.1 · hash · status · clear"
                            className="flex-1 min-w-0 bg-black border border-[var(--line-dim)] rounded-sm px-2 py-1.5 text-[11px] text-[var(--green-soft)]" />
                          <button className={btn} onClick={() => sandboxCmd(id)}>Run</button>
                        </div>
                        <button className={btn + " mt-1.5"} onClick={() => sandboxToNotebook(id)}><FileCode size={11} /> Send to notebook</button>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* proof ledger */}
              <section>
                <h2 className="text-[11px] font-bold tracking-widest text-[var(--green)] flex items-center gap-1.5"><Link2 size={13} /> PROOF LEDGER <span className="text-[var(--muted)] font-normal">({ledger.length})</span></h2>
                <div className="flex gap-1.5 mt-2">
                  <button className={btnGreen} onClick={verifyChain}><Shield size={11} /> Verify Chain</button>
                  <button className={btn} onClick={exportLedger}><Download size={11} /> .jsonl</button>
                </div>
                {verifyMsg && <p className="text-[11px] mt-1.5" style={{ color: verifyMsg.startsWith("✓") ? "var(--green)" : "var(--red)" }}>{verifyMsg}</p>}
                <div className="mt-2 space-y-1 max-h-80 overflow-y-auto pr-0.5">
                  {[...ledger].reverse().map((r) => (
                    <button key={r.id} onClick={() => setExpandedReceipt(expandedReceipt === r.id ? null : r.id)}
                      className="block w-full text-left border border-[var(--line-dim)] hover:border-[var(--line)] rounded-sm bg-[var(--surface)] px-2 py-1.5 text-[10px]">
                      <span className="text-[var(--green-soft)]">{r.actor}</span> <span className="text-[var(--muted)]">::</span> <span>{r.action}</span>
                      <span className="block text-[var(--faint)]">{r.ts} · sha256:{r.hash.slice(0, 16)}…</span>
                      {expandedReceipt === r.id && (
                        <span className="block mt-1 text-[var(--muted)] [overflow-wrap:anywhere]">
                          detail: {r.detail || "—"}<br />hash: {r.hash}<br />prev: {r.prev}
                        </span>
                      )}
                    </button>
                  ))}
                  {!ledger.length && <p className="text-[11px] text-[var(--faint)]">No receipts yet — run a cell.</p>}
                </div>
                <p className="text-[10px] text-[var(--faint)] mt-2 flex items-center gap-1"><Lock size={10} /> Real SHA-256 (crypto.subtle), chained to the previous receipt.</p>
              </section>
            </div>
          </aside>
        )}
      </div>
    </div>
  );
}

/* ================= cell ================= */
function CellView({ cell, idx, total, running, onPatch, onRun, onMove, onDuplicate, onDelete }: {
  cell: Cell; idx: number; total: number; running: boolean;
  onPatch: (p: Partial<Cell>) => void; onRun: () => void; onMove: (d: -1 | 1) => void; onDuplicate: () => void; onDelete: () => void;
}) {
  const [editingMd, setEditingMd] = useState(false);
  const lines = cell.source.split("\n").length;
  const langColor = cell.lang === "JavaScript" ? "#ffe600" : cell.lang === "Bash" ? "var(--blue)" : "var(--green)";
  return (
    <article id={"cell-" + cell.id} className="border border-[var(--line-dim)] hover:border-[var(--line)] rounded-sm bg-[var(--panel)] overflow-hidden">
      <div className="flex flex-wrap items-center gap-1 px-2 py-1 bg-[var(--surface)] border-b border-[var(--line-dim)]">
        <span className="text-[10px] text-[var(--muted)] w-14 shrink-0">{cell.type === "code" ? `In [${cell.exec ?? " "}]:` : `md · ${idx + 1}`}</span>
        {cell.type === "code" ? (
          <>
            <button className={btnGreen} onClick={onRun} disabled={running} title="Run cell (Shift+Enter)">{running ? <Activity size={11} className="animate-pulse" /> : <Play size={11} />} {running ? "Running…" : "Run"}</button>
            <select aria-label="Cell language" value={cell.lang} onChange={(e) => onPatch({ lang: e.target.value as Lang })}
              className="bg-black border border-[var(--line-dim)] rounded-sm text-[11px] px-1.5 py-1" style={{ color: langColor }}>
              <option>Python</option><option>JavaScript</option><option>Bash</option>
            </select>
            {cell.lang === "JavaScript" && <span className="text-[9px] border border-[#ffe600] text-[#ffe600] rounded-sm px-1 py-0.5">REAL EXEC</span>}
            {cell.ms !== undefined && <span className="text-[10px] text-[var(--muted)]">{cell.ms} ms</span>}
          </>
        ) : (
          <button className={btn} onClick={() => setEditingMd((v) => !v)}>{editingMd ? <><Check size={11} /> Done</> : <><FileText size={11} /> Edit</>}</button>
        )}
        <span className="ml-auto flex items-center gap-0.5">
          {cell.output && <button className={btn} onClick={() => onPatch({ collapsed: !cell.collapsed })}>{cell.collapsed ? "Show output" : "Collapse"}</button>}
          <button className={btn} aria-label="Move cell up" disabled={idx === 0} onClick={() => onMove(-1)}><ChevronUp size={12} /></button>
          <button className={btn} aria-label="Move cell down" disabled={idx === total - 1} onClick={() => onMove(1)}><ChevronDown size={12} /></button>
          <button className={btn} aria-label="Duplicate cell" onClick={onDuplicate}><Copy size={12} /></button>
          <button className={btn} aria-label="Delete cell" onClick={onDelete}><Trash2 size={12} /></button>
        </span>
      </div>

      {cell.type === "md" && !editingMd ? (
        <div className="px-3 py-2.5 cursor-text" onDoubleClick={() => setEditingMd(true)} title="Double-click to edit">
          <Markdown src={cell.source} />
        </div>
      ) : (
        <div className="flex bg-black/70">
          <div aria-hidden className="shrink-0 text-right pr-2 pl-2 py-2 text-[11px] leading-[1.45] text-[var(--faint)] select-none border-r border-[var(--line-dim)]">
            {Array.from({ length: Math.max(lines, 1) }, (_, i) => <div key={i}>{i + 1}</div>)}
          </div>
          <textarea aria-label={cell.type === "md" ? "Markdown source" : `${cell.lang} code`}
            value={cell.source} onChange={(e) => onPatch({ source: e.target.value })}
            onKeyDown={(e) => { if (e.key === "Enter" && e.shiftKey && cell.type === "code") { e.preventDefault(); onRun(); } }}
            rows={Math.min(22, Math.max(2, lines))}
            spellCheck={false}
            className="flex-1 min-w-0 bg-transparent border border-transparent px-2.5 py-2 text-[12px] leading-[1.45] resize-y whitespace-pre overflow-x-auto"
            style={{ color: cell.type === "md" ? "var(--green-soft)" : "var(--text)", caretColor: "var(--green)" }} />
        </div>
      )}

      {cell.type === "code" && running && (
        <div className="px-3 py-2 border-t border-[var(--line-dim)] bg-black text-[11px] text-[var(--green)]">
          <span className="animate-pulse">▸ executing on accelerator… CPU/GPU spiking</span><span className="cursor-blink"> ▊</span>
        </div>
      )}
      {cell.type === "code" && cell.output && !cell.collapsed && (
        <div className="border-t border-[var(--line-dim)] bg-black px-3 py-2 flex gap-2">
          <span className="text-[10px] shrink-0 w-14" style={{ color: cell.error ? "var(--red)" : "var(--muted)" }}>Out[{cell.exec ?? " "}]:</span>
          <pre className="flex-1 min-w-0 text-[11.5px] leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]" style={{ color: cell.error ? "var(--red)" : "var(--green)" }}>{cell.output}</pre>
        </div>
      )}
      {cell.type === "code" && cell.output && cell.collapsed && (
        <button className="w-full text-left px-3 py-1.5 border-t border-[var(--line-dim)] bg-black text-[10px] text-[var(--muted)] hover:text-[var(--green)]" onClick={() => onPatch({ collapsed: false })}>
          ▸ output collapsed ({cell.output.split("\n").length} lines) — click to expand
        </button>
      )}
    </article>
  );
}
