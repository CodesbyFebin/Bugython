import { useMemo, useRef, useState } from "react";
import { api } from "./api";
import { useLoad, fmtTime } from "./hooks";

type Lang = "python" | "javascript" | "bash";
type Cell = { id: number; pos: number; kind: "code" | "markdown"; source: string; lang?: Lang; output: { output: { kind: string; text?: string; caption?: string; columns?: string[]; rows?: string[][]; title?: string; labels?: string[]; values?: number[]; unit?: string; items?: { label: string; value: string }[]; note?: string }; vars: { name: string; type: string; value: string }[]; simulated: boolean } | null; runs: number };
type NotebookDoc = { id: number; title: string; cells: Cell[]; simulated_kernel: boolean };
type Catalog = { runtimes: any[]; datasets: any[]; models: any[]; simulated_kernel: boolean };
type Platform = "kaggle" | "colab";

const DATASET_TEMPLATES = [
  { name: "Port audit logs", ref: "bugython/port-audit-logs", source: "import pandas as pd\ndf = pd.read_csv('/kaggle/input/port-audit-logs/audit.csv')\nprint(df.head())\nprint(df['state'].value_counts())" },
  { name: "CVE mini index", ref: "bugython/cve-mini-index", source: "import json\nfrom pathlib import Path\np = Path('/kaggle/input/cve-mini-index/cve.json')\ncves = json.loads(p.read_text())\nprint('CVEs indexed:', len(cves))\nfor item in cves[:5]:\n    print(item.get('id'), item.get('severity'))" },
  { name: "Auth log samples", ref: "bugython/auth-log-samples", source: "from pathlib import Path\nlines = Path('/kaggle/input/auth-log-samples/auth.log').read_text().splitlines()\nfailed = [line for line in lines if 'Failed password' in line]\nprint('lines:', len(lines), 'failed logins:', len(failed))" },
];
const MODEL_TEMPLATES = [
  { name: "Log anomaly detector", ref: "bugython/log-anomaly-detector", source: "# Attach the model dataset in Kaggle or Colab before loading.\nimport torch\nmodel_path = '/kaggle/input/log-anomaly-detector/model.pt'\nprint('model path configured:', model_path)\nprint('Load only trusted, checksum-verified model artifacts.')" },
  { name: "Phishing URL classifier", ref: "bugython/phish-url-classifier", source: "# Attach the model dataset in Kaggle or Colab before loading.\nimport joblib\nmodel_path = '/kaggle/input/phish-url-classifier/clf.joblib'\nprint('model path configured:', model_path)\nprint('Verify artifact provenance before deserialization.')" },
];

function download(name: string, data: string, mime = "application/json") {
  const url = URL.createObjectURL(new Blob([data], { type: mime }));
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function downloadBase64(name: string, encoded: string, mime: string) {
  const binary = atob(encoded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  const url = URL.createObjectURL(new Blob([bytes], { type: mime }));
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function CellOutput({ cell }: { cell: Cell }) {
  if (!cell.output) return null;
  const out = cell.output.output;
  return <div className="notebook-output">
    {out.kind === "table" ? <div style={{ overflowX: "auto" }}>
      <p className="muted small">{out.caption}</p>
      <table className="table"><thead><tr>{(out.columns || []).map(c => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>{(out.rows || []).map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j}>{v}</td>)}</tr>)}</tbody></table>
    </div> : out.kind === "metrics" ? <div className="cards">{(out.items || []).map(v => <div className="card" key={v.label}><div className="k">{v.label}</div><div className="v">{v.value}</div></div>)}</div>
      : out.kind === "bars" ? <div><b>{out.title}</b>{(out.labels || []).map((label, i) => <div key={label} className="row"><span>{label}</span><span>{(out.values || [])[i]}{out.unit || ""}</span></div>)}</div>
        : <pre>{out.text || JSON.stringify(out, null, 2)}</pre>}
    {cell.output.simulated && <span className="pill warn">SIMULATED OUTPUT · no code executed</span>}
    {cell.output.vars?.length > 0 && <details><summary>Variables ({cell.output.vars.length})</summary><pre>{JSON.stringify(cell.output.vars, null, 2)}</pre></details>}
  </div>;
}

export function Notebook({ me }: { me: { email: string; role: string; tenant: string } }) {
  const list = useLoad<{ notebooks: { id: number; title: string; cells: number; updated: number }[] }>(() => api("/notebooks"), []);
  const catalog = useLoad<Catalog>(() => api("/notebooks/catalog"), []);
  const [platform, setPlatform] = useState<Platform>("kaggle");
  const [openId, setOpenId] = useState<number | null>(null);
  const nb = useLoad<NotebookDoc>(() => openId ? api("/notebooks/" + openId) : Promise.resolve(null as any), [openId]);
  const receipts = useLoad<{ receipts: { seq: number; hash: string; prev: string; actor: string; action: string; detail: string; ts: number }[] }>(
    () => openId ? api("/notebooks/" + openId + "/receipts") : Promise.resolve(null as any), [openId]);
  const [newTitle, setNewTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<number, string>>({});
  const fileRef = useRef<HTMLInputElement>(null);
  const cur = nb.data;

  async function act(fn: () => Promise<any>) {
    setBusy(true); setErr(null); setNotice(null);
    try { await fn(); nb.reload(); list.reload(); receipts.reload(); }
    catch (e: any) { setErr(e?.message || "Request failed"); }
    finally { setBusy(false); }
  }
  async function create(title: string) {
    const doc = await api<NotebookDoc>("/notebooks", { title });
    setNewTitle(""); setOpenId(doc.id); setNotice("Notebook created in your tenant workspace.");
    list.reload();
  }
  async function addCell(kind: "code" | "markdown", source = "", lang: Lang = "python") {
    if (!openId) return;
    await act(async () => { await api("/notebooks/" + openId + "/cells", { kind, source, lang }); });
  }
  async function saveCell(c: Cell) {
    const source = drafts[c.id];
    if (source === undefined || source === c.source) return;
    await act(async () => { await api("/notebooks/" + cur!.id + "/cells/" + c.id, { source, lang: c.lang || "python" }); });
    setDrafts(p => { const n = { ...p }; delete n[c.id]; return n; });
    setNotice("Cell saved.");
  }
  async function createStarterPack() {
    setBusy(true); setErr(null); setNotice(null);
    try {
      const doc = await api<NotebookDoc>("/notebooks", { title: "Bugython Kaggle + Colab Starter Lab" });
      const cells: { kind: "markdown" | "code"; lang: Lang; source: string }[] = [
        { kind: "markdown", lang: "python", source: "# Bugython Kaggle + Colab Lab\n\n**Attack · Defend · Secure** using safe, data-first workflows. Import this notebook into Kaggle or Colab to use a hosted Python runtime.\n\n- Python/Bash execution inside Bugython preview is simulated.\n- Hosted Kaggle/Colab execution happens only after you export and import this notebook there.\n- Use only datasets and targets you are authorized to access.\n- Never print, upload or commit secret values." },
        { kind: "code", lang: "python", source: "# 1. Detect the hosted notebook runtime and available hardware\nimport os, platform\nPLATFORM = 'kaggle' if os.path.exists('/kaggle') else 'colab' if os.path.exists('/content') else 'local'\nprint('platform:', PLATFORM)\nprint('python:', platform.python_version())\ntry:\n    import torch\n    print('torch:', torch.__version__)\n    print('cuda available:', torch.cuda.is_available())\n    if torch.cuda.is_available(): print('gpu:', torch.cuda.get_device_name(0))\nexcept ImportError:\n    print('torch is not installed')" },
        { kind: "code", lang: "python", source: "# 2. Proof ledger — deterministic SHA-256 chain for notebook actions\nimport hashlib, json, time\nclass ProofLedger:\n    def __init__(self): self.events=[]; self.previous='0'*64\n    def seal(self, actor, action, detail=''):\n        seq=len(self.events)+1\n        body={'seq':seq,'actor':actor,'action':action,'detail':detail,'ts':time.time(),'prev':self.previous}\n        digest=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()\n        body['sha256']=digest; self.events.append(body); self.previous=digest\n        return body\nledger=ProofLedger()\nprint(ledger.seal('notebook','runtime_boot',PLATFORM))" },
        { kind: "code", lang: "python", source: "# 3. ATTACK research — inspect an explicitly supplied dataset, not a network target\nfrom pathlib import Path\nimport pandas as pd\nDATA_PATH = Path('/kaggle/input/port-audit-logs/audit.csv') if PLATFORM == 'kaggle' else Path('/content/drive/MyDrive/port-audit-logs/audit.csv')\nif DATA_PATH.exists():\n    df=pd.read_csv(DATA_PATH)\n    print(df.head())\n    print('rows:',len(df))\nelse:\n    print('Dataset not attached. Add an authorized CSV dataset, then update DATA_PATH.')" },
        { kind: "code", lang: "python", source: "# 4. DEFEND — summarize supplied authentication logs\nfrom pathlib import Path\nLOG_PATH=Path('/kaggle/input/auth-log-samples/auth.log') if PLATFORM == 'kaggle' else Path('/content/drive/MyDrive/auth-log-samples/auth.log')\nif LOG_PATH.exists():\n    lines=LOG_PATH.read_text(errors='replace').splitlines()\n    failed=[line for line in lines if 'Failed password' in line]\n    print('log lines:',len(lines),'failed-login events:',len(failed))\nelse:\n    print('Attach an authorized authentication-log sample before analysis.')" },
        { kind: "code", lang: "python", source: "# 5. SECURE — verify file integrity without exposing its contents\nfrom pathlib import Path\nimport hashlib\ndef sha256_file(path):\n    h=hashlib.sha256()\n    with open(path,'rb') as f:\n        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)\n    return h.hexdigest()\nprint('SHA-256 helper ready; pass only an artifact you are authorized to inspect.')" },
        { kind: "code", lang: "python", source: "# 6. Secrets hygiene — report variable names only, never values\nimport os\nsecret_markers=('TOKEN','SECRET','PASSWORD','API_KEY','PRIVATE_KEY')\nnames=sorted(k for k in os.environ if any(m in k.upper() for m in secret_markers))\nprint('Potential secret variable names:',names)\nprint('Secret values were not read or printed.')" },
        { kind: "markdown", lang: "python", source: "## Export and run\n\n1. Export this notebook from Bugython.\n2. Import it into Kaggle Notebooks or Google Colab.\n3. Attach authorized datasets and verify their provenance.\n4. Select an available hosted runtime/accelerator.\n5. Run cells in the hosted notebook and export results and evidence separately.\n\n**Proof over Promises.**" }
      ];
      for (const cell of cells) await api("/notebooks/" + doc.id + "/cells", cell);
      setOpenId(doc.id); setDrafts({}); list.reload();
      setNotice("Starter notebook created with platform detection, data-first ATTACK/DEFEND/SECURE examples and a proof-ledger template.");
    } catch (e: any) { setErr(e?.message || "Starter notebook creation failed"); }
    finally { setBusy(false); }
  }

  async function exportIpynb() {
    if (!cur) return;
    await act(async () => {
      const doc = await api<any>("/notebooks/" + cur.id + "/export");
      doc.metadata = { ...(doc.metadata || {}), bugython: { ...(doc.metadata?.bugython || {}), platform, tenant: me.tenant, simulated_kernel: true } };
      download(cur.title.toLowerCase().replace(/[^a-z0-9]+/g, "-") + "-bugython.ipynb", JSON.stringify(doc, null, 2), "application/x-ipynb+json");
      setNotice("Valid nbformat 4.5 notebook exported. Run it in Kaggle or Colab for a real hosted Python runtime.");
    });
  }
  async function exportExternalPackage(provider: Platform) {
    if (!cur) return;
    await act(async () => {
      const pack = await api<{filename:string;base64:string;content_type:string;bytes:number;execution_status:string}>(
        "/notebooks/" + cur.id + "/external-export", { provider });
      downloadBase64(pack.filename, pack.base64, pack.content_type);
      setNotice(provider === "kaggle"
        ? "Kaggle CLI package prepared. Configure your own Kaggle token locally, edit kernel-metadata.json, then run kaggle kernels push. No remote execution has occurred."
        : "Colab upload package prepared. Upload notebook.ipynb in your own Colab account and choose a runtime. No remote execution has occurred.");
    });
  }

  async function importIpynb(file?: File) {
    if (!file) return;
    setErr(null); setNotice(null); setBusy(true);
    try {
      const parsed = JSON.parse(await file.text());
      if (parsed.nbformat !== 4 || !Array.isArray(parsed.cells)) throw new Error("Expected a Jupyter nbformat 4 .ipynb file.");
      const title = file.name.replace(/\.ipynb$/i, "").slice(0, 120) || "Imported notebook";
      const doc = await api<NotebookDoc>("/notebooks", { title });
      for (const c of parsed.cells) {
        const kind = c.cell_type === "markdown" ? "markdown" : c.cell_type === "code" ? "code" : null;
        if (!kind) continue;
        const source = Array.isArray(c.source) ? c.source.join("") : String(c.source || "");
        const lang = String(parsed.metadata?.kernelspec?.language || "python").toLowerCase();
        await api("/notebooks/" + doc.id + "/cells", { kind, source, lang: (["python","javascript","bash"].includes(lang) ? lang : "python") });
      }
      setOpenId(doc.id); list.reload(); setNotice("Notebook source imported. Prior outputs and execution counts were discarded because external runtime output is unverified; Bugython preview execution remains simulated.");
    } catch (e: any) { setErr(e?.message || "Could not import notebook"); }
    finally { setBusy(false); if (fileRef.current) fileRef.current.value = ""; }
  }
  async function insertTemplate(title: string, source: string) {
    if (!openId) { await create(title); return; }
    await addCell("code", source, "python");
  }
  const recentReceipts = useMemo(() => receipts.data?.receipts || [], [receipts.data]);

  return <section className="lab-workspace">
    <div className="lab-hero">
      <div>
        <p className="k">BUGYTHON · UNIFIED LAB</p>
        <h2>LAB / NOTEBOOK</h2>
        <p className="muted">Kaggle + Google Colab notebook authoring, dataset/model templates and verifiable workspace history.</p>
      </div>
      <div className="lab-status">
        <span className="pill ok">TENANT: {me.tenant}</span>
        <span className="pill warn">BUGYTHON KERNEL: SIMULATED</span>
      </div>
    </div>

    <div className="lab-toolbar item">
      <div className="row">
        <button className={platform === "kaggle" ? "primary" : "ghost"} onClick={() => setPlatform("kaggle")}>Kaggle</button>
        <button className={platform === "colab" ? "primary" : "ghost"} onClick={() => setPlatform("colab")}>Google Colab</button>
        <a className="chip" href="https://www.kaggle.com/code" target="_blank" rel="noreferrer">Open Kaggle ↗</a>
        <a className="chip" href="https://colab.research.google.com/" target="_blank" rel="noreferrer">Open Colab ↗</a>
      </div>
      <p className="muted small">{platform === "kaggle" ? "Kaggle workflow: export .ipynb, import into Kaggle Notebooks, attach datasets/models and select an accelerator." : "Colab workflow: export .ipynb, upload to Colab, mount Drive and select a runtime accelerator."}</p>
      <div className="row">
        <input aria-label="New notebook title" placeholder="New notebook title" value={newTitle} onChange={e => setNewTitle(e.target.value)} />
        <button className="primary" disabled={busy} onClick={() => act(() => create(newTitle || "Untitled Bugython Lab"))}>+ New notebook</button>
        <button disabled={busy} onClick={createStarterPack}>Load Kaggle + Colab starter pack</button>
        <button disabled={busy} onClick={() => fileRef.current?.click()}>Import .ipynb</button>
        <input ref={fileRef} type="file" accept=".ipynb,application/x-ipynb+json,application/json" hidden onChange={e => importIpynb(e.target.files?.[0])} />
      </div>
    </div>

    {(err || notice) && <p className={err ? "error" : "notice"} role="status">{err || notice}</p>}
    {catalog.err && <p className="muted small">Catalog unavailable: {catalog.err}</p>}
    <div className="lab-layout">
      <aside className="lab-sidebar">
        <div className="item">
          <h3>NOTEBOOKS</h3>
          {list.data?.notebooks.map(n => <button key={n.id} className="lab-notebook-link" aria-current={openId === n.id ? "page" : undefined} onClick={() => { setOpenId(n.id); setDrafts({}); }}>{n.title}<small>{n.cells} cells · {fmtTime(n.updated)}</small></button>)}
          {list.data?.notebooks.length === 0 && <p className="muted small">No notebooks yet.</p>}
        </div>
        <div className="item">
          <h3>DATASETS</h3>
          {(catalog.data?.datasets || []).map((d: any) => <div className="lab-template" key={d.name || d.id}><b>{d.name}</b><p className="muted small">{d.description || d.size || "Dataset reference"}</p><button disabled={busy} onClick={() => insertTemplate(d.name || "Dataset analysis", `# Dataset: ${d.name}\n# Attach this dataset in ${platform === "kaggle" ? "Kaggle" : "Colab"} before running.\nprint("Dataset attached:", ${JSON.stringify(d.name || "dataset")})`)}>Add loader cell</button></div>)}
          {DATASET_TEMPLATES.map(d => <div className="lab-template" key={d.ref}><b>{d.name}</b><p className="muted small">{d.ref} · template only</p><button disabled={busy} onClick={() => insertTemplate(d.name, d.source)}>Add code</button></div>)}
        </div>
        <div className="item">
          <h3>MODELS</h3>
          {(catalog.data?.models || []).map((m: any) => <div className="lab-template" key={m.name || m.id}><b>{m.name}</b><p className="muted small">{m.description || m.framework || "Model reference"}</p><button disabled={busy} onClick={() => insertTemplate(m.name || "Model evaluation", `# Model: ${m.name}\n# Attach and verify the model artifact in your hosted runtime first.\nprint("Model reference:", ${JSON.stringify(m.name || "model")})`)}>Add model cell</button></div>)}
          {MODEL_TEMPLATES.map(m => <div className="lab-template" key={m.ref}><b>{m.name}</b><p className="muted small">{m.ref} · loader template only</p><button disabled={busy} onClick={() => insertTemplate(m.name, m.source)}>Add code</button></div>)}
        </div>
      </aside>

      <div className="lab-main">
        {!cur ? <div className="item lab-empty"><h3>Choose a notebook or create one</h3><p className="muted">Your notebooks are private to your Bugython tenant.</p></div> : <>
          <div className="item lab-notebook-head">
            <div><h3>{cur.title}</h3><p className="muted small">{cur.cells.length} cells · updated {fmtTime((cur as any).updated || 0)} · tenant {me.tenant}</p></div>
            <div className="row">
              <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/run", {}))}>Run all (simulated)</button>
              <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/restart", {}))}>Restart</button>
              <button className="primary" disabled={busy} onClick={exportIpynb}>Export .ipynb</button><button disabled={busy} onClick={() => exportExternalPackage("kaggle")}>Kaggle CLI package</button><button disabled={busy} onClick={() => exportExternalPackage("colab")}>Colab upload package</button>
            </div>
          </div>
          {cur.cells.map(c => <article className="item lab-cell" key={c.id}>
            <div className="item-head">
              <span className="pill">{c.kind.toUpperCase()} · {c.kind === "code" ? (c.lang || "python").toUpperCase() : "NOTES"} · RUNS {c.runs}</span>
              <div className="row">
                {c.kind === "code" && <select aria-label="Cell language" value={c.lang || "python"} onChange={e => act(() => api("/notebooks/" + cur.id + "/cells/" + c.id, { source: drafts[c.id] ?? c.source, lang: e.target.value }))}>
                  <option value="python">Python</option><option value="javascript">JavaScript</option><option value="bash">Bash</option>
                </select>}
                <button disabled={busy} onClick={() => saveCell(c)}>Save</button>
                {c.kind === "code" && <button className="primary" disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/cells/" + c.id + "/run", {}))}>Run · simulated</button>}
                <button disabled={busy} onClick={() => act(() => api("/notebooks/" + cur.id + "/cells/" + c.id + "/delete", {}))}>Delete</button>
              </div>
            </div>
            <textarea aria-label={c.kind + " cell source"} spellCheck={false} value={drafts[c.id] ?? c.source}
              onChange={e => setDrafts(p => ({ ...p, [c.id]: e.target.value }))} rows={c.kind === "markdown" ? 4 : 9} />
            <CellOutput cell={c} />
          </article>)}
          <div className="item row">
            <button disabled={busy} onClick={() => addCell("code")}>+ Code cell</button>
            <button disabled={busy} onClick={() => addCell("markdown")}>+ Markdown cell</button>
            <button disabled={busy} onClick={() => addCell("code", "# New analysis cell\nprint('Ready for Kaggle / Colab runtime')", "python")}>+ Python starter</button>
          </div>
          <div className="item">
            <h3>PROOF LEDGER</h3>
            <p className="muted small">Notebook cell runs and lifecycle actions produce tenant-scoped hash-chained receipts.</p>
            {recentReceipts.length ? <table className="table"><thead><tr><th>Seq</th><th>Action</th><th>Detail</th><th>Hash</th></tr></thead><tbody>
              {recentReceipts.slice(0, 12).map(r => <tr key={r.seq}><td>{r.seq}</td><td>{r.action}</td><td>{r.detail}</td><td><code>{r.hash.slice(0, 12)}…</code></td></tr>)}
            </tbody></table> : <p className="muted small">No notebook receipts yet.</p>}
          </div>
        </>}
      </div>
    </div>
    <p className="muted small">Signed in as {me.email} ({me.role}). Python/Bash/JavaScript cell execution in this Bugython workspace remains simulated; the exported notebook runs only after import into the selected hosted runtime. Dataset and model entries above are references/templates, not provisioned Kaggle assets.</p>
  </section>;
}
