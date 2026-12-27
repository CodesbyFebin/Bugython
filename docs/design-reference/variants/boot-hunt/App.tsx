import { useEffect, useMemo, useRef, useState } from "react";
import { Shield, Crosshair, Lock, Bot, Target, Bug, FileCheck2, FileText, LayoutDashboard, Search, Plus, RotateCcw, ChevronRight, Terminal } from "lucide-react";

/* ---------- types & seed ---------- */
type Lane = "ATTACK" | "DEFEND" | "SECURE";
type View = "COMMAND"|"HUNT"|"DEFEND"|"SECURE"|"AGENTS"|"TARGETS"|"FINDINGS"|"EVIDENCE"|"REPORTS";
interface TargetT { id:string; name:string; scope:string; status:string }
interface Finding { id:string; title:string; severity:string; target:string; status:string; lane:Lane }
interface Agent { id:string; name:string; lane:Lane; state:string; task:string }
interface Receipt { id:string; hash:string; action:string; time:string }

const SEED_TARGETS: Omit<TargetT,"id">[] = [
  {name:"api.acme-pay.example",scope:"*.acme-pay.example / REST v2",status:"IN SCOPE"},
  {name:"shop.northwind.example",scope:"checkout + auth flows",status:"IN SCOPE"},
  {name:"vault.helix.example",scope:"key mgmt API, read-only",status:"MONITORING"},
  {name:"iot.fleetline.example",scope:"device gateway :8443",status:"IN SCOPE"},
  {name:"portal.civic.example",scope:"citizen portal, staging",status:"PAUSED"},
  {name:"cdn.orbit.example",scope:"edge cache + origin shield",status:"MONITORING"},
];
const SEED_FINDINGS: Omit<Finding,"id">[] = [
  {title:"SQLi in /v2/search sort parameter",severity:"CRITICAL",target:"api.acme-pay.example",status:"OPEN",lane:"ATTACK"},
  {title:"Stored XSS via invoice memo field",severity:"HIGH",target:"shop.northwind.example",status:"TRIAGED",lane:"ATTACK"},
  {title:"SSRF to metadata endpoint blocked by egress policy",severity:"HIGH",target:"iot.fleetline.example",status:"OPEN",lane:"DEFEND"},
  {title:"Rate limit absent on password reset",severity:"MEDIUM",target:"portal.civic.example",status:"OPEN",lane:"DEFEND"},
  {title:"JWT alg confusion rejected — proof attached",severity:"MEDIUM",target:"api.acme-pay.example",status:"FIXED",lane:"SECURE"},
  {title:"Outdated TLS cipher suite on gateway",severity:"LOW",target:"iot.fleetline.example",status:"TRIAGED",lane:"SECURE"},
  {title:"IDOR on order export endpoint",severity:"HIGH",target:"shop.northwind.example",status:"OPEN",lane:"ATTACK"},
  {title:"Secret detected in build artifact, rotated",severity:"CRITICAL",target:"vault.helix.example",status:"FIXED",lane:"SECURE"},
];
const SEED_AGENTS: Omit<Agent,"id">[] = [
  {name:"hunt.recon-01",lane:"ATTACK",state:"ONLINE",task:"mapping api.acme-pay surface"},
  {name:"hunt.fuzzer-02",lane:"ATTACK",state:"ONLINE",task:"fuzzing /v2/search params"},
  {name:"hunt.auth-03",lane:"ATTACK",state:"IDLE",task:"awaiting scope window"},
  {name:"defend.waf-01",lane:"DEFEND",state:"ONLINE",task:"tuning SSRF egress rules"},
  {name:"defend.anomaly-02",lane:"DEFEND",state:"ONLINE",task:"watching reset endpoint"},
  {name:"defend.patch-03",lane:"DEFEND",state:"IDLE",task:"patch queue empty"},
  {name:"secure.vault-01",lane:"SECURE",state:"ONLINE",task:"verifying secret rotation"},
  {name:"secure.sbom-02",lane:"SECURE",state:"ONLINE",task:"scanning build artifacts"},
  {name:"secure.audit-03",lane:"SECURE",state:"ONLINE",task:"sealing evidence chain"},
];
const SEED_RECEIPTS: Omit<Receipt,"id">[] = [
  {hash:"9f2c41a8b7e03d5f",action:"finding.sealed — SQLi proof",time:"09:41:07"},
  {hash:"c41d90e2a1b855aa",action:"agent.run — hunt.fuzzer-02",time:"09:38:52"},
  {hash:"77aa10f3d9c24e61",action:"policy.check — default deny",time:"09:35:19"},
  {hash:"e08b3c6f5129d470",action:"secret.rotated — vault.helix",time:"09:31:44"},
  {hash:"3d5f9a02bc781e94",action:"waf.rule — egress SSRF block",time:"09:27:03"},
  {hash:"a6e714c09f2b3d88",action:"chain.genesis — verified",time:"09:20:00"},
];
const REPORTS = [
  {name:"Weekly proof pack — acme-pay",status:"READY",detail:"3 findings · 12 receipts · chain verified"},
  {name:"Devpost submission draft",status:"DRAFT",detail:"Attack / Defend / Secure lanes summarised"},
  {name:"Triage digest — high severity",status:"READY",detail:"4 open items awaiting owner review"},
  {name:"SBOM + secret rotation attestation",status:"SEALED",detail:"Hash-sealed, exportable evidence bundle"},
];

/* ---------- records API ---------- */
async function api(action:string, args:Record<string,unknown>){
  const res = await fetch("actions",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({action,args})});
  const json = await res.json().catch(()=>null);
  if(!res.ok || !json || json.error) throw new Error((json&&json.error)||`request failed ${res.status}`);
  return json.data;
}
async function loadCollection<T extends object>(collection:string, seed:Omit<T,"id">[]):Promise<{rows:(T&{id:string})[];live:boolean}>{
  try{
    const data = await api("records.list",{collection});
    const records = data.records as {id:string;value:Omit<T,"id">}[];
    if(records.length>0) return {rows:records.map(r=>({...r.value,id:r.id} as T&{id:string})),live:true};
    const created:(T&{id:string})[]=[];
    for(const s of seed){
      const rec = await api("records.create",{collection,value:s});
      created.push({...s,id:rec.id} as T&{id:string});
    }
    return {rows:created,live:true};
  }catch{
    return {rows:seed.map((s,i)=>({...s,id:`seed-${collection}-${i}`} as T&{id:string})),live:false};
  }
}

/* ---------- boot schedule ---------- */
const MODULES = ["hunt.recon","hunt.crawler","hunt.fuzzer","hunt.sqli","hunt.xss","hunt.ssrf","hunt.auth","hunt.api","defend.waf","defend.rate","defend.bot","defend.anomaly","defend.patch","defend.rollback","secure.vault","secure.secrets","secure.sbom","secure.sign","secure.policy","secure.audit","evidence.chain","evidence.receipt","evidence.merkle","evidence.export","agent.swarm","agent.planner","agent.executor","agent.reviewer","sandbox.zkvm","sandbox.browser","sandbox.net","intel.cve","intel.feeds","intel.graph","report.devpost","report.pdf","report.triage","core.router","core.store","core.sync"];
interface LogLine{t:number;text:string;kind?:"warn"|"ok"|"head"}
const LOG:LogLine[]=[
  {t:0.2,text:"BUGYTHON BIOS v3.0 — POST",kind:"head"},
  {t:0.7,text:"CPU ............ OK"},
  {t:1.2,text:"MEM 32768 MB ... OK"},
  {t:1.7,text:"ENTROPY POOL ... SEEDED"},
  {t:2.2,text:"SECURE BOOT .... VERIFIED",kind:"ok"},
  {t:2.7,text:"TPM / KEY VAULT  UNLOCKED"},
  {t:3.3,text:"loading kernel bugython-core",kind:"head"},
  {t:4.0,text:"mounting /evidence (append-only)"},
  {t:4.7,text:"hash chain genesis ... SHA-256 OK",kind:"ok"},
  {t:5.5,text:"sandbox runtime .... zkVM READY"},
  {t:6.3,text:"network policy ..... DEFAULT DENY",kind:"warn"},
  {t:7.1,text:"clock sync ......... OK"},
  {t:8.2,text:"loading modules [40] ...",kind:"head"},
  {t:9.5,text:"hunt.* ............. ARMED"},
  {t:11.0,text:"defend.* ........... ARMED"},
  {t:12.5,text:"secure.* ........... ARMED"},
  {t:13.8,text:"evidence.* ......... SEALING"},
  {t:14.4,text:"catalog routes ..... 60 REGISTERED"},
  {t:14.8,text:"data collections ... targets/findings/agents/receipts INTACT",kind:"ok"},
  {t:15.4,text:"ATTACK agents ...... ONLINE",kind:"ok"},
  {t:16.0,text:"DEFEND agents ...... ONLINE",kind:"ok"},
  {t:16.6,text:"SECURE agents ...... ONLINE",kind:"ok"},
  {t:17.3,text:"orchestrator ....... HANDSHAKE OK"},
  {t:18.2,text:"integrity check .... PASS",kind:"ok"},
  {t:18.8,text:"route table ........ PRESERVED"},
  {t:19.3,text:"ALL SYSTEMS NOMINAL",kind:"ok"},
  {t:19.7,text:"ENTERING COMMAND ...",kind:"head"},
];
function phaseOf(s:number){return s<3?"POST":s<8?"KERNEL":s<15?"MODULES":s<18?"AGENTS":"READY";}
const fmtT=(s:number)=>`[${s.toFixed(2).padStart(5,"0")}]`;

/* ---------- small UI ---------- */
const sevColor=(s:string)=>s==="CRITICAL"?"text-[var(--red)] border-[var(--red)]":s==="HIGH"?"text-[var(--amber)] border-[var(--amber)]":s==="MEDIUM"?"text-yellow-200 border-yellow-200/60":"text-[var(--green-dim)] border-[var(--line)]";
function Panel({title,children,right}:{title:string;children:React.ReactNode;right?:React.ReactNode}){
  return <section className="border border-[var(--line)] bg-[var(--panel)] min-w-0">
    <div className="flex items-center justify-between gap-2 border-b border-[var(--line)] px-3 py-2">
      <h2 className="text-xs tracking-[0.2em] text-[var(--green)]">{title}</h2>{right}
    </div><div className="p-3">{children}</div>
  </section>;
}
function SearchBox({value,onChange,label}:{value:string;onChange:(v:string)=>void;label:string}){
  return <label className="flex items-center gap-2 border border-[var(--line)] bg-black px-2 py-1.5 min-w-0 flex-1 sm:flex-none">
    <Search size={14} className="text-[var(--muted)] shrink-0"/>
    <input aria-label={label} value={value} onChange={e=>onChange(e.target.value)} placeholder={label}
      className="bg-transparent outline-none text-sm w-full sm:w-48 placeholder:text-[var(--muted)] text-[var(--text)]"/>
  </label>;
}
function FilterRow({options,value,onChange}:{options:string[];value:string;onChange:(v:string)=>void}){
  return <div className="flex flex-wrap gap-1.5">{options.map(o=>(
    <button key={o} onClick={()=>onChange(o)} className={`px-2.5 py-1 text-[11px] tracking-widest border ${value===o?"bg-[var(--green)] text-black border-[var(--green)] font-bold":"border-[var(--line)] text-[var(--muted)] hover:text-[var(--green)] hover:border-[var(--line-bright)]"}`}>{o}</button>
  ))}</div>;
}

export default function App(){
  const [view,setView]=useState<View>("COMMAND");
  const [targets,setTargets]=useState<TargetT[]>([]);
  const [findings,setFindings]=useState<Finding[]>([]);
  const [agents,setAgents]=useState<Agent[]>([]);
  const [receipts,setReceipts]=useState<Receipt[]>([]);
  const [live,setLive]=useState<boolean|null>(null);
  const [clock,setClock]=useState("");
  const [query,setQuery]=useState("");
  const [filter,setFilter]=useState("ALL");
  const [newName,setNewName]=useState("");
  const [newScope,setNewScope]=useState("");
  const [notice,setNotice]=useState("");

  /* boot state — initial load only, replay on demand */
  const [bootRun,setBootRun]=useState(0);
  const [bootState,setBootState]=useState<"booting"|"fading"|"done">("booting");
  const [elapsed,setElapsed]=useState(0);
  const logRef=useRef<HTMLDivElement>(null);

  useEffect(()=>{
    if(bootState!=="booting")return;
    setElapsed(0);
    const start=performance.now();
    const id=setInterval(()=>{
      const s=(performance.now()-start)/1000;
      if(s>=20){setElapsed(20);clearInterval(id);setBootState("fading");}
      else setElapsed(s);
    },50);
    return ()=>clearInterval(id);
  },[bootRun,bootState==="booting"]);

  useEffect(()=>{
    if(bootState!=="fading")return;
    const id=setTimeout(()=>setBootState("done"),720);
    return ()=>clearTimeout(id);
  },[bootState]);

  const skip=()=>{ if(bootState==="booting") setBootState("fading"); };
  useEffect(()=>{
    if(bootState!=="booting")return;
    const onKey=(e:KeyboardEvent)=>{
      if(e.key==="Escape"||e.key==="Enter"||e.key===" "){e.preventDefault();skip();}
    };
    window.addEventListener("keydown",onKey);
    return ()=>window.removeEventListener("keydown",onKey);
  });

  const shownLog=useMemo(()=>LOG.filter(l=>elapsed>=l.t),[elapsed]);
  useEffect(()=>{ const el=logRef.current; if(el) el.scrollTop=el.scrollHeight; },[shownLog.length]);
  const modulesDone = elapsed<8?0:elapsed>=15?40:Math.floor(((elapsed-8)/7)*40);
  const pct=Math.min(100,Math.floor((elapsed/20)*100));

  /* data — loaded once, preserved across boot/skip/replay/routes */
  useEffect(()=>{
    (async()=>{
      const [t,f,a,r]=await Promise.all([
        loadCollection<TargetT>("targets",SEED_TARGETS),
        loadCollection<Finding>("findings",SEED_FINDINGS),
        loadCollection<Agent>("agents",SEED_AGENTS),
        loadCollection<Receipt>("receipts",SEED_RECEIPTS),
      ]);
      setTargets(t.rows);setFindings(f.rows);setAgents(a.rows);setReceipts(r.rows);
      setLive(t.live&&f.live&&a.live&&r.live);
    })();
  },[]);

  useEffect(()=>{
    const tick=()=>setClock(new Date().toLocaleTimeString("en-GB"));
    tick();const id=setInterval(tick,1000);return ()=>clearInterval(id);
  },[]);

  const go=(v:View)=>{setView(v);setQuery("");setFilter("ALL");setNotice("");};

  async function persist(collection:string,row:{id:string}){
    if(row.id.startsWith("seed-")||row.id.startsWith("local-"))return;
    const {id,...value}=row as Record<string,unknown>&{id:string};
    try{ await api("records.replace",{collection,id,value}); }
    catch{ setNotice("Storage unavailable — change kept on screen only."); }
  }
  const cycleFinding=(f:Finding)=>{
    const next=f.status==="OPEN"?"TRIAGED":f.status==="TRIAGED"?"FIXED":"OPEN";
    const updated={...f,status:next};
    setFindings(fs=>fs.map(x=>x.id===f.id?updated:x));
    void persist("findings",updated);
  };
  const toggleAgent=(a:Agent)=>{
    const updated={...a,state:a.state==="ONLINE"?"IDLE":"ONLINE"};
    setAgents(as=>as.map(x=>x.id===a.id?updated:x));
    void persist("agents",updated);
  };
  async function addTarget(){
    const name=newName.trim(); if(!name){setNotice("Enter a target name first.");return;}
    const value={name,scope:newScope.trim()||"scope TBD",status:"IN SCOPE"};
    try{
      const rec=await api("records.create",{collection:"targets",value});
      setTargets(ts=>[{...value,id:rec.id},...ts]);setNotice(`Target ${name} saved.`);
    }catch{
      setTargets(ts=>[{...value,id:`local-${Date.now()}`},...ts]);
      setNotice("Storage unavailable — target kept on screen only.");
    }
    setNewName("");setNewScope("");
  }

  const openFindings=findings.filter(f=>f.status!=="FIXED").length;
  const onlineAgents=agents.filter(a=>a.state==="ONLINE").length;
  const q=query.trim().toLowerCase();
  const match=(...parts:string[])=>!q||parts.join(" ").toLowerCase().includes(q);

  const NAV:{v:View;icon:React.ReactNode}[]=[
    {v:"COMMAND",icon:<LayoutDashboard size={15}/>},{v:"HUNT",icon:<Crosshair size={15}/>},
    {v:"DEFEND",icon:<Shield size={15}/>},{v:"SECURE",icon:<Lock size={15}/>},
    {v:"AGENTS",icon:<Bot size={15}/>},{v:"TARGETS",icon:<Target size={15}/>},
    {v:"FINDINGS",icon:<Bug size={15}/>},{v:"EVIDENCE",icon:<FileCheck2 size={15}/>},
    {v:"REPORTS",icon:<FileText size={15}/>},
  ];

  const findingRow=(f:Finding)=>(
    <div key={f.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-[var(--line)]/60 py-2 last:border-0">
      <span className={`text-[10px] px-1.5 py-0.5 border tracking-widest ${sevColor(f.severity)}`}>{f.severity}</span>
      <span className="text-sm flex-1 min-w-[180px] [overflow-wrap:anywhere]">{f.title}</span>
      <span className="text-xs text-[var(--muted)] [overflow-wrap:anywhere]">{f.target}</span>
      <button onClick={()=>cycleFinding(f)} title="Advance status"
        className="text-[11px] tracking-widest border border-[var(--line)] px-2 py-1 text-[var(--green)] hover:bg-[var(--green)] hover:text-black">{f.status} ▸</button>
    </div>
  );
  const agentRow=(a:Agent)=>(
    <div key={a.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-[var(--line)]/60 py-2 last:border-0">
      <span className={`w-2 h-2 rounded-full shrink-0 ${a.state==="ONLINE"?"bg-[var(--green)] pulse-dot":"bg-[var(--muted)]"}`}/>
      <span className="text-sm [overflow-wrap:anywhere]">{a.name}</span>
      <span className="text-[10px] tracking-widest text-[var(--amber)]">{a.lane}</span>
      <span className="text-xs text-[var(--muted)] flex-1 min-w-[140px] [overflow-wrap:anywhere]">{a.task}</span>
      <button onClick={()=>toggleAgent(a)} className="text-[11px] tracking-widest border border-[var(--line)] px-2 py-1 text-[var(--green)] hover:bg-[var(--green)] hover:text-black">{a.state}</button>
    </div>
  );

  function laneView(lane:Lane,title:string,blurb:string){
    const laneAgents=agents.filter(a=>a.lane===lane);
    const laneFindings=findings.filter(f=>f.lane===lane&&(filter==="ALL"||f.status===filter)&&match(f.title,f.target,f.severity));
    return <div className="space-y-4">
      <p className="text-sm text-[var(--muted)]">{blurb}</p>
      <div className="flex flex-wrap gap-2 items-center"><SearchBox value={query} onChange={setQuery} label={`Search ${title.toLowerCase()} queue`}/>
        <FilterRow options={["ALL","OPEN","TRIAGED","FIXED"]} value={filter} onChange={setFilter}/></div>
      <Panel title={`${title} QUEUE`}>{laneFindings.length?laneFindings.map(findingRow):<p className="text-sm text-[var(--muted)]">Queue clear for this filter.</p>}</Panel>
      <Panel title={`${title} AGENTS`}>{laneAgents.map(agentRow)}</Panel>
    </div>;
  }

  return (
  <div data-safe-area-inset-root className="min-h-screen bg-[var(--bg)] overflow-x-clip" style={{boxSizing:"border-box",paddingTop:"var(--safe-area-inset-top)"}}>

    {/* ======== DASHBOARD (mounted underneath, never reset by boot) ======== */}
    <header data-safe-area-sticky-top className="sticky z-30 bg-black/95 border-b border-[var(--line)]" style={{top:"var(--safe-area-inset-top)"}}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5">
        <span className="font-bold tracking-[0.25em] text-[var(--green)]">BUGYTHON</span>
        <span className="text-[10px] tracking-[0.25em] text-[var(--muted)] hidden sm:inline">PROOF OVER PROMISES</span>
        <span className="ml-auto flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
          <span className="text-[var(--muted)] tabular-nums">{clock}</span>
          <span className="text-[var(--green)]"><span className="inline-block w-2 h-2 rounded-full bg-[var(--green)] pulse-dot mr-1.5"/>ALL SYSTEMS NOMINAL</span>
          <button onClick={()=>{setBootRun(r=>r+1);setBootState("booting");}}
            className="flex items-center gap-1.5 border border-[var(--line-bright)] text-[var(--green)] px-2.5 py-1 text-[11px] tracking-widest hover:bg-[var(--green)] hover:text-black">
            <RotateCcw size={12}/>REPLAY BOOT</button>
        </span>
      </div>
      <nav aria-label="Routes" className="md:hidden flex gap-1 overflow-x-auto thin-scroll px-3 pb-2">
        {NAV.map(n=><button key={n.v} onClick={()=>go(n.v)}
          className={`shrink-0 px-2.5 py-1.5 text-[11px] tracking-widest border ${view===n.v?"bg-[var(--green)] text-black font-bold border-[var(--green)]":"border-[var(--line)] text-[var(--muted)]"}`}>{n.v}</button>)}
      </nav>
    </header>

    <div className="flex items-start max-w-[1400px] mx-auto w-full">
      <aside className="hidden md:flex flex-col gap-1 w-48 shrink-0 p-3 sticky" style={{top:"calc(var(--safe-area-inset-top) + 49px)"}}>
        {NAV.map(n=><button key={n.v} onClick={()=>go(n.v)}
          className={`flex items-center gap-2.5 px-3 py-2 text-left text-xs tracking-[0.2em] border ${view===n.v?"bg-[var(--panel2)] text-[var(--green)] border-[var(--line-bright)]":"border-transparent text-[var(--muted)] hover:text-[var(--green)]"}`}>
          {n.icon}{n.v}{view===n.v&&<ChevronRight size={13} className="ml-auto"/>}</button>)}
        <div className="mt-4 border border-[var(--line)] p-3 text-[11px] leading-relaxed text-[var(--muted)]">
          <div className="text-[var(--green)] tracking-widest mb-1">EVIDENCE CHAIN</div>
          append-only · SHA-256<br/>head {receipts[0]?receipts[0].hash.slice(0,10)+"…":"—"}<br/>
          {live===null?"collections loading…":live?"collections: saved":"collections: on-screen seed"}
        </div>
      </aside>

      <main className="flex-1 min-w-0 p-3 sm:p-5 space-y-4">
        <h1 className="text-xl sm:text-2xl font-bold tracking-[0.2em] text-[var(--green)]">{view}<span className="blink">_</span></h1>
        {notice&&<p role="status" className="text-xs border border-[var(--amber)] text-[var(--amber)] px-3 py-2">{notice}</p>}

        {view==="COMMAND"&&<div className="space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {[{label:"TARGETS",value:targets.length,to:"TARGETS" as View},{label:"OPEN FINDINGS",value:openFindings,to:"FINDINGS" as View},
              {label:"AGENTS ONLINE",value:`${onlineAgents}/${agents.length}`,to:"AGENTS" as View},{label:"EVIDENCE RECEIPTS",value:receipts.length,to:"EVIDENCE" as View}]
              .map(s=><button key={s.label} onClick={()=>go(s.to)} className="text-left border border-[var(--line)] bg-[var(--panel)] p-3 hover:border-[var(--line-bright)]">
                <div className="text-[10px] tracking-[0.2em] text-[var(--muted)]">{s.label}</div>
                <div className="text-3xl font-bold text-[var(--green)] tabular-nums mt-1">{s.value}</div></button>)}
          </div>
          <div className="grid md:grid-cols-3 gap-3">
            {([["ATTACK","HUNT","Agents hunt for exploitable proof."],["DEFEND","DEFEND","Agents block, patch, roll back."],["SECURE","SECURE","Agents seal secrets and policy."]] as [Lane,View,string][]).map(([lane,to,blurb])=>(
              <button key={lane} onClick={()=>go(to)} className="text-left border border-[var(--line)] bg-[var(--panel)] p-3 hover:border-[var(--line-bright)]">
                <div className="flex justify-between items-center"><span className="text-xs tracking-[0.25em] text-[var(--green)]">{lane}</span>
                <span className="text-[11px] text-[var(--muted)]">{agents.filter(a=>a.lane===lane&&a.state==="ONLINE").length}/3 online</span></div>
                <p className="text-xs text-[var(--muted)] mt-2">{blurb}</p>
                <p className="text-xs mt-2">{findings.filter(f=>f.lane===lane&&f.status!=="FIXED").length} open in lane ▸</p>
              </button>))}
          </div>
          <div className="grid lg:grid-cols-2 gap-4 items-start">
            <Panel title="RECENT FINDINGS">{findings.slice(0,5).map(findingRow)}</Panel>
            <div className="space-y-4">
              <Panel title="EVIDENCE CHAIN — LATEST RECEIPTS">
                {receipts.slice(0,4).map(r=><div key={r.id} className="flex flex-wrap gap-x-3 gap-y-0.5 py-1.5 border-b border-[var(--line)]/60 last:border-0 text-xs">
                  <span className="text-[var(--green)] tabular-nums">sha256:{r.hash.slice(0,12)}…</span>
                  <span className="flex-1 min-w-[140px] [overflow-wrap:anywhere]">{r.action}</span>
                  <span className="text-[var(--muted)] tabular-nums">{r.time}</span></div>)}
              </Panel>
              <Panel title="ACTIVITY" right={<Terminal size={14} className="text-[var(--muted)]"/>}>
                <div className="text-xs leading-relaxed text-[var(--muted)]">
                  <p><span className="text-[var(--green)]">&gt;</span> orchestrator handshake OK — 3 lanes reporting</p>
                  <p><span className="text-[var(--green)]">&gt;</span> {openFindings} findings open, {findings.filter(f=>f.status==="FIXED").length} fixed with proof</p>
                  <p><span className="text-[var(--amber)]">&gt;</span> network policy DEFAULT DENY — egress watched</p>
                  <p><span className="text-[var(--green)]">&gt;</span> chain head {receipts[0]?.hash.slice(0,12)??"—"} verified<span className="blink"> ▊</span></p>
                </div>
              </Panel>
            </div>
          </div>
        </div>}

        {view==="HUNT"&&laneView("ATTACK","HUNT","Attack agents hunt. Every claim ships with a reproducible proof.")}
        {view==="DEFEND"&&laneView("DEFEND","DEFEND","Defend agents block and patch — then prove the block held.")}
        {view==="SECURE"&&laneView("SECURE","SECURE","Secure agents guard vault, secrets, SBOM and policy.")}

        {view==="AGENTS"&&<div className="space-y-4">
          <div className="flex flex-wrap gap-2 items-center"><SearchBox value={query} onChange={setQuery} label="Search agents"/>
            <FilterRow options={["ALL","ATTACK","DEFEND","SECURE"]} value={filter} onChange={setFilter}/></div>
          <Panel title="AGENT ROSTER">
            {agents.filter(a=>(filter==="ALL"||a.lane===filter)&&match(a.name,a.task,a.state)).map(agentRow)}
            {agents.filter(a=>(filter==="ALL"||a.lane===filter)&&match(a.name,a.task,a.state)).length===0&&<p className="text-sm text-[var(--muted)]">No agents match.</p>}
          </Panel></div>}

        {view==="TARGETS"&&<div className="space-y-4">
          <div className="flex flex-wrap gap-2 items-center"><SearchBox value={query} onChange={setQuery} label="Search targets"/>
            <FilterRow options={["ALL","IN SCOPE","MONITORING","PAUSED"]} value={filter} onChange={setFilter}/></div>
          <Panel title="ADD TARGET">
            <div className="flex flex-wrap gap-2">
              <input aria-label="Target name" value={newName} onChange={e=>setNewName(e.target.value)} placeholder="host.example"
                className="flex-1 min-w-[160px] bg-black border border-[var(--line)] px-2 py-2 text-sm outline-none placeholder:text-[var(--muted)]"/>
              <input aria-label="Target scope" value={newScope} onChange={e=>setNewScope(e.target.value)} placeholder="scope notes"
                className="flex-1 min-w-[160px] bg-black border border-[var(--line)] px-2 py-2 text-sm outline-none placeholder:text-[var(--muted)]"/>
              <button onClick={addTarget} className="flex items-center gap-1 bg-[var(--green)] text-black font-bold px-3 py-2 text-xs tracking-widest"><Plus size={14}/>ADD</button>
            </div>
          </Panel>
          <Panel title="TARGETS">
            {targets.filter(t=>(filter==="ALL"||t.status===filter)&&match(t.name,t.scope)).map(t=>(
              <div key={t.id} className="flex flex-wrap gap-x-3 gap-y-1 py-2 border-b border-[var(--line)]/60 last:border-0 items-center">
                <span className="text-sm text-[var(--green)] [overflow-wrap:anywhere]">{t.name}</span>
                <span className="text-xs text-[var(--muted)] flex-1 min-w-[140px] [overflow-wrap:anywhere]">{t.scope}</span>
                <span className="text-[10px] tracking-widest border border-[var(--line)] px-1.5 py-0.5">{t.status}</span>
              </div>))}
            {targets.filter(t=>(filter==="ALL"||t.status===filter)&&match(t.name,t.scope)).length===0&&<p className="text-sm text-[var(--muted)]">No targets match.</p>}
          </Panel></div>}

        {view==="FINDINGS"&&<div className="space-y-4">
          <div className="flex flex-wrap gap-2 items-center"><SearchBox value={query} onChange={setQuery} label="Search findings"/>
            <FilterRow options={["ALL","CRITICAL","HIGH","MEDIUM","LOW"]} value={filter} onChange={setFilter}/></div>
          <Panel title="FINDINGS — TAP STATUS TO ADVANCE">
            {findings.filter(f=>(filter==="ALL"||f.severity===filter)&&match(f.title,f.target,f.status)).map(findingRow)}
            {findings.filter(f=>(filter==="ALL"||f.severity===filter)&&match(f.title,f.target,f.status)).length===0&&<p className="text-sm text-[var(--muted)]">No findings match.</p>}
          </Panel></div>}

        {view==="EVIDENCE"&&<div className="space-y-4">
          <SearchBox value={query} onChange={setQuery} label="Search receipts"/>
          <Panel title="EVIDENCE RECEIPTS — APPEND-ONLY">
            {receipts.filter(r=>match(r.hash,r.action)).map((r,i)=>(
              <div key={r.id} className="flex flex-wrap gap-x-3 gap-y-1 py-2 border-b border-[var(--line)]/60 last:border-0 text-xs items-center">
                <span className="text-[var(--muted)]">#{String(receipts.length-i).padStart(3,"0")}</span>
                <span className="text-[var(--green)] tabular-nums [overflow-wrap:anywhere]">sha256:{r.hash}</span>
                <span className="flex-1 min-w-[160px] [overflow-wrap:anywhere]">{r.action}</span>
                <span className="text-[var(--muted)] tabular-nums">{r.time}</span>
              </div>))}
            {receipts.filter(r=>match(r.hash,r.action)).length===0&&<p className="text-sm text-[var(--muted)]">No receipts match.</p>}
          </Panel></div>}

        {view==="REPORTS"&&<div className="space-y-4">
          <FilterRow options={["ALL","READY","DRAFT","SEALED"]} value={filter} onChange={setFilter}/>
          <div className="grid sm:grid-cols-2 gap-3">
            {REPORTS.filter(r=>filter==="ALL"||r.status===filter).map(r=>(
              <div key={r.name} className="border border-[var(--line)] bg-[var(--panel)] p-4">
                <div className="flex flex-wrap justify-between gap-2">
                  <span className="text-sm text-[var(--green)] [overflow-wrap:anywhere]">{r.name}</span>
                  <span className={`text-[10px] tracking-widest border px-1.5 py-0.5 h-fit ${r.status==="SEALED"?"text-[var(--amber)] border-[var(--amber)]":"border-[var(--line)]"}`}>{r.status}</span>
                </div>
                <p className="text-xs text-[var(--muted)] mt-2">{r.detail}</p>
              </div>))}
          </div>
          {REPORTS.filter(r=>filter==="ALL"||r.status===filter).length===0&&<p className="text-sm text-[var(--muted)]">No reports with that status.</p>}
        </div>}
      </main>
    </div>

    {/* ======== BOOT OVERLAY ======== */}
    {bootState!=="done"&&(
    <div role="dialog" aria-label="Bugython boot sequence"
      className={`fixed inset-0 z-[100] overflow-y-auto bg-black text-[var(--green)] pt-[max(1rem,var(--safe-area-inset-top))] pb-4 ${bootState==="fading"?"boot-fade":"boot-in"}`}>
      <div className="scanlines absolute inset-0 pointer-events-none z-20"/>
      <div className="vignette absolute inset-0 pointer-events-none z-20"/>
      <div className="scanbar z-20"/>
      <div className="relative z-10 min-h-full flex flex-col max-w-6xl mx-auto px-4 sm:px-6 crt-flicker">
        <div className="text-center pt-4 sm:pt-8 pb-4">
          <div className="glitch-wrap">
            <span className="glitch font-bold tracking-[0.12em] leading-none text-[clamp(2.4rem,11vw,5.5rem)]" data-text="BUGYTHON">BUGYTHON</span>
          </div>
          <p className="mt-3 text-[10px] sm:text-xs tracking-[0.35em] text-[var(--green-dim)]">VERIFIABLE CYBERSECURITY OS — PROOF OVER PROMISES</p>
          <p className="mt-1.5 text-xs sm:text-sm text-[var(--muted)]">Agents hunt. Agents defend. Evidence seals.</p>
        </div>

        <div className="grid lg:grid-cols-[1.15fr_1fr] gap-4 flex-1 min-h-0 items-start">
          <div className="border border-[var(--line)] bg-black/80 min-w-0">
            <div className="border-b border-[var(--line)] px-3 py-1.5 text-[10px] tracking-[0.25em] text-[var(--muted)]">POST LOG — /dev/tty0</div>
            <div ref={logRef} className="thin-scroll overflow-y-auto h-[34vh] lg:h-[42vh] px-3 py-2 text-[11px] sm:text-xs leading-[1.7]">
              {shownLog.map((l,i)=>(
                <p key={i} className={`whitespace-pre-wrap [overflow-wrap:anywhere] ${l.kind==="warn"?"text-[var(--amber)]":l.kind==="head"?"text-white font-bold":l.kind==="ok"?"text-[var(--green)]":"text-[var(--green-dim)]"}`}>
                  <span className="text-[var(--muted)]">{fmtT(l.t)}</span> {l.text}
                </p>))}
              <p><span className="text-[var(--muted)]">{fmtT(elapsed)}</span> <span className="blink">▊</span></p>
            </div>
          </div>

          <div className="border border-[var(--line)] bg-black/80 min-w-0">
            <div className="border-b border-[var(--line)] px-3 py-1.5 flex justify-between text-[10px] tracking-[0.25em] text-[var(--muted)]">
              <span>MODULE LOADING</span><span className="text-[var(--green)] tabular-nums">MODULES {modulesDone}/40</span>
            </div>
            <div className="grid grid-cols-2 gap-x-3 px-3 py-2 text-[10px] sm:text-[11px] leading-[1.65]">
              {MODULES.map((m,i)=>{
                const done=i<modulesDone;
                return <p key={m} className={`flex justify-between gap-1 min-w-0 ${done?"text-[var(--green-dim)]":"text-[var(--muted)]/60"}`}>
                  <span className="truncate">{m}</span>
                  <span className={done?"text-[var(--green)]":""}>{done?"[ OK ]":"...."}</span>
                </p>;
              })}
            </div>
          </div>
        </div>

        <div className="pt-4 pb-2">
          <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-xs">
            <span className="tracking-[0.3em] text-[var(--amber)]">{phaseOf(elapsed)}</span>
            <span className="text-2xl font-bold tabular-nums">{pct}%</span>
            <span className="text-[var(--muted)] tabular-nums">{elapsed.toFixed(1).padStart(4,"0")}s / 20.0s</span>
          </div>
          <div className="mt-2 flex gap-[3px]" aria-hidden="true">
            {Array.from({length:40}).map((_,i)=>(
              <span key={i} className={`h-4 flex-1 ${i<Math.round((elapsed/20)*40)?"bg-[var(--green)] shadow-[0_0_6px_rgba(51,255,102,.7)]":"bg-[var(--line)]/40"}`}/>
            ))}
          </div>
          <p className="mt-2 text-[11px] tracking-widest text-[var(--muted)]" aria-hidden="true">
            {"█".repeat(Math.round((elapsed/20)*28))}{"░".repeat(28-Math.round((elapsed/20)*28))}
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-[10px] sm:text-[11px] tracking-widest text-[var(--muted)]">
            <span>BUGYTHON // initial load only // routes + collections preserved</span>
            <span className="hidden sm:inline">ESC / ENTER to skip</span>
            <button onClick={skip} autoFocus
              className="ml-auto border border-[var(--green)] text-[var(--green)] px-4 py-2 text-xs tracking-[0.25em] font-bold hover:bg-[var(--green)] hover:text-black">
              SKIP [ESC]</button>
          </div>
        </div>
      </div>
    </div>)}
  </div>);
}
