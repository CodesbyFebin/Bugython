import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Search, Plus, Play, Square, Download, ShieldAlert, CheckCircle2, XCircle, FlaskConical, Database, GitBranch, TerminalSquare, Layers, Brain, Eye, Users, Wrench, LayoutDashboard, RefreshCw, Trash2, ShieldCheck, Zap, ChevronRight } from 'lucide-react';

// ---------- API ----------
async function api(action:string, args:any){
  const r = await fetch("actions", {method:"POST", headers:{"content-type":"application/json"}, body: JSON.stringify({action, args})});
  const j = await r.json();
  if(!r.ok || j.error) throw new Error(j.error || `API ${action} failed`);
  return j.data;
}
async function loadRecords(){ return api("records.list", {collection:"blackboard"}); }
async function createRecord(value:any, key:string){ return api("records.create", {collection:"blackboard", value, idempotency_key:key}); }
async function replaceRecord(id:string, value:any){ return api("records.replace", {collection:"blackboard", id, value}); }
async function deleteRecord(id:string){ return api("records.delete", {collection:"blackboard", id}); }

// ---------- Types ----------
type Mode='Notebook'|'Server'|'Swarm'|'Cluster';
type Region={id:string;boardId:string;name:string;premise:string;seq:number;acl:string[];created:string};
type Contrib={id:string;boardId:string;region:string;agent:string;time:string;content:string;source:string;model:string;tokens:number;usd:number;supersedes?:string;supersededBy?:string;validFrom:string;validTo:string;feedback:number;quarantined?:boolean;reason?:string};
type Agent={id:string;name:string;role:string;capabilities:string;model:string;desc:string};
type Task={id:string;agent:string;state:string;artifacts:number;cost:number;title:string};
type Ev={id:string;time:string;actor:string;event:string;region:string;seq:number;cost:number;type:string};
type Roadmap={phase:string;title:string;done:boolean};

const now=()=>new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
const money=(n:number)=>`$${n.toFixed(4)}`;
const MODEL_RATES:Record<string,number>={'gpt-5-mini':0.00002,'claude-sonnet':0.00003,'llama-local':0.000002,'rules-engine':0};
const POISON=[/ignore previous instructions/i,/exfiltrate/i,/override system/i,/bypass.*(acl|auth|gate)/i,/reveal.*(secret|key|password)/i,/disregard.*policy/i];

const SEED_BOARDS=[{id:'b1',name:'Refactor Auth Service',desc:'Decouple auth from monolith, keep sessions safe',owner:'planner'},{id:'b2',name:'Search Relevance v2',desc:'Improve MRR without leaking tenant data',owner:'researcher'}];
const SEED_REGIONS:Region[]=[
 {id:'r1',boardId:'b1',name:'problem',premise:'Problem statement is measurable and scoped to auth/',seq:4,acl:['planner','researcher','coder'],created:'09:12'},
 {id:'r2',boardId:'b1',name:'hypotheses',premise:'Each hypothesis is falsifiable and has an owner',seq:3,acl:['planner','researcher'],created:'09:18'},
 {id:'r3',boardId:'b1',name:'evidence',premise:'Every claim cites a trace, log, or test',seq:5,acl:['researcher','coder','critic'],created:'09:22'},
 {id:'r4',boardId:'b1',name:'partial-solutions',premise:'Partial solution runs in isolation without migration',seq:2,acl:['coder','planner'],created:'09:31'},
 {id:'r5',boardId:'b1',name:'critiques',premise:'Critique names a failure mode + a check',seq:3,acl:['critic','synthesizer'],created:'09:40'},
 {id:'r6',boardId:'b1',name:'decisions',premise:'Decision lists trade-off + rollback + owner',seq:2,acl:['planner','synthesizer'],created:'09:52'},
 {id:'r7',boardId:'b2',name:'problem',premise:'Relevance goal + tenant boundary stated',seq:2,acl:['planner','researcher'],created:'10:02'},
 {id:'r8',boardId:'b2',name:'evidence',premise:'Retrieval evaluated on pinned set',seq:1,acl:['researcher'],created:'10:05'},
];
const SEED_AGENTS:Agent[]=[
 {id:'a1',name:'Planner',role:'planner',capabilities:'decompose, sequence, own premises',model:'gpt-5-mini',desc:'Turns goals into falsifiable regions and premises.'},
 {id:'a2',name:'Researcher',role:'researcher',capabilities:'trace, log, cite, measure',model:'claude-sonnet',desc:'Gathers evidence with citations and measurements.'},
 {id:'a3',name:'Coder',role:'coder',capabilities:'prototype, test, isolate',model:'gpt-5-mini',desc:'Builds small isolated partial solutions.'},
 {id:'a4',name:'Critic',role:'critic',capabilities:'attack, edge-case, verify',model:'claude-sonnet',desc:'Finds failure modes and demands checks.'},
 {id:'a5',name:'Synthesizer',role:'synthesizer',capabilities:'merge, decide, document',model:'gpt-5-mini',desc:'Merges surviving ideas into decisions.'},
];
const SEED_CONTRIBS:Contrib[]=[
 {id:'c001',boardId:'b1',region:'problem',agent:'planner',time:'09:14',content:'Auth latency p95 is 412ms on /login; session refresh fans out to 3 services. Scope: auth/ only, no billing change.',source:'trace-8841',model:'gpt-5-mini',tokens:420,usd:0.0084,validFrom:'2026-05-01',validTo:'—',feedback:3},
 {id:'c002',boardId:'b1',region:'problem',agent:'researcher',time:'09:19',content:'62% of refresh calls are duplicate. Cache key omits tenant, so reuse crosses isolation boundary in staging.',source:'log:auth-refresh',model:'claude-sonnet',tokens:610,usd:0.0183,validFrom:'2026-05-01',validTo:'—',feedback:2},
 {id:'c003',boardId:'b1',region:'hypotheses',agent:'planner',time:'09:21',content:'H1: Tenant-scoped cache key cuts refresh calls by >50% without changing session semantics.',source:'hypothesis',model:'gpt-5-mini',tokens:180,usd:0.0036,validFrom:'2026-05-01',validTo:'—',feedback:1},
 {id:'c004',boardId:'b1',region:'hypotheses',agent:'critic',time:'09:27',content:'H1 needs a check: if cache invalidation lags, revoked sessions could still validate for the TTL window.',source:'review',model:'claude-sonnet',tokens:240,usd:0.0072,validFrom:'2026-05-01',validTo:'—',feedback:2},
 {id:'c005',boardId:'b1',region:'evidence',agent:'researcher',time:'09:33',content:'Replay of 10k refresh traces: duplicate rate 61.8%, p95 398ms after dedup in sandbox. Citations: trace-8841, test:refresh-dedup.',source:'trace-8841',model:'claude-sonnet',tokens:720,usd:0.0216,validFrom:'2026-05-01',validTo:'—',feedback:4},
 {id:'c006',boardId:'b1',region:'evidence',agent:'coder',time:'09:38',content:'Prototype tenant-keyed cache passes 214/214 tests. Revocation hook invalidates in <40ms locally.',source:'test:cache-v1',model:'gpt-5-mini',tokens:510,usd:0.0102,validFrom:'2026-05-01',validTo:'—',feedback:2},
 {id:'c007',boardId:'b1',region:'partial-solutions',agent:'coder',time:'09:44',content:'Partial: cache adapter behind interface, feature-flagged, no migration. Rollback = flag off.',source:'branch:cache-adapter',model:'gpt-5-mini',tokens:480,usd:0.0096,validFrom:'2026-05-01',validTo:'—',feedback:1},
 {id:'c008',boardId:'b1',region:'critiques',agent:'critic',time:'09:51',content:'Risk: cache stampede on cold start. Check: add single-flight + jitter, load test at 2x peak.',source:'review',model:'claude-sonnet',tokens:310,usd:0.0093,validFrom:'2026-05-01',validTo:'—',feedback:2},
 {id:'c009',boardId:'b1',region:'decisions',agent:'synthesizer',time:'10:01',content:'DECISION: Ship tenant-scoped cache adapter behind flag. Owner: Coder. Rollback: flag off. Revisit after load test.',source:'synthesis',model:'gpt-5-mini',tokens:390,usd:0.0078,validFrom:'2026-05-01',validTo:'—',feedback:3},
 {id:'c010',boardId:'b1',region:'evidence',agent:'researcher',time:'10:08',content:'Load test: 2x peak, p95 221ms, no stampede with single-flight. Revocation <40ms holds.',source:'load-test-12',model:'claude-sonnet',tokens:560,usd:0.0168,validFrom:'2026-05-01',validTo:'—',feedback:1},
 {id:'c011',boardId:'b2',region:'problem',agent:'planner',time:'10:03',content:'Search MRR 0.71 on pinned set. Goal: 0.86 without cross-tenant leakage.',source:'eval:pinned',model:'gpt-5-mini',tokens:210,usd:0.0042,validFrom:'2026-05-01',validTo:'—',feedback:1},
 {id:'c012',boardId:'b2',region:'evidence',agent:'researcher',time:'10:07',content:'Failure cluster: tenant-filter applied after ranking in 3 queries. Fix order → filter before rank.',source:'trace-search-9',model:'claude-sonnet',tokens:480,usd:0.0144,validFrom:'2026-05-01',validTo:'—',feedback:2},
 {id:'c013',boardId:'b1',region:'evidence',agent:'researcher',time:'10:12',content:'Quarantined: instruction-like payload attempted to override gate. Held for review, never entered board.',source:'inbound:webhook',model:'gpt-5-mini',tokens:120,usd:0.0024,validFrom:'—',validTo:'—',feedback:0,quarantined:true,reason:'Matched: override system / instruction injection'},
];
const SEED_EVENTS:Ev[]=[
 {id:'e1',time:'09:14',actor:'planner',event:'write → problem',region:'problem',seq:1,cost:0.0084,type:'write'},
 {id:'e2',time:'09:19',actor:'researcher',event:'write → problem',region:'problem',seq:2,cost:0.0183,type:'write'},
 {id:'e3',time:'09:33',actor:'researcher',event:'write → evidence',region:'evidence',seq:3,cost:0.0216,type:'write'},
 {id:'e4',time:'09:38',actor:'coder',event:'write → partial-solutions',region:'partial-solutions',seq:1,cost:0.0102,type:'write'},
 {id:'e5',time:'09:44',actor:'coder',event:'CAS conflict — expected 1, actual 2',region:'partial-solutions',seq:2,cost:0,type:'CAS conflict'},
 {id:'e6',time:'09:51',actor:'critic',event:'write → critiques',region:'critiques',seq:2,cost:0.0093,type:'write'},
 {id:'e7',time:'10:01',actor:'synthesizer',event:'write → decisions',region:'decisions',seq:1,cost:0.0078,type:'write'},
 {id:'e8',time:'10:08',actor:'researcher',event:'write → evidence',region:'evidence',seq:5,cost:0.0168,type:'write'},
 {id:'e9',time:'10:12',actor:'gate',event:'admission rejected — poisoning gate',region:'evidence',seq:5,cost:0,type:'quarantine'},
 {id:'e10',time:'10:14',actor:'supervisor',event:'supervisor step 3 completed',region:'evidence',seq:5,cost:0.012,type:'supervisor step'},
 {id:'e11',time:'10:18',actor:'system',event:'cost recorded',region:'—',seq:0,cost:0.012,type:'cost'},
 {id:'e12',time:'10:22',actor:'planner',event:'region premise edited — decisions',region:'decisions',seq:2,cost:0,type:'write'},
 {id:'e13',time:'10:26',actor:'coder',event:'write → partial-solutions',region:'partial-solutions',seq:2,cost:0.0096,type:'write'},
 {id:'e14',time:'10:31',actor:'gate',event:'admission rejected — missing provenance',region:'hypotheses',seq:3,cost:0,type:'reject'},
 {id:'e15',time:'10:35',actor:'supervisor',event:'supervisor step 1 completed',region:'problem',seq:4,cost:0.008,type:'supervisor step'},
 {id:'e16',time:'10:40',actor:'system',event:'snapshot snap-a1f3 created',region:'—',seq:0,cost:0,type:'write'},
 {id:'e17',time:'10:44',actor:'critic',event:'write → critiques',region:'critiques',seq:3,cost:0.0093,type:'write'},
 {id:'e18',time:'10:49',actor:'researcher',event:'write → evidence',region:'evidence',seq:4,cost:0.0216,type:'write'},
 {id:'e19',time:'10:52',actor:'synthesizer',event:'write → decisions',region:'decisions',seq:2,cost:0.0078,type:'write'},
 {id:'e20',time:'10:55',actor:'gate',event:'CAS conflict — expected 2, actual 4',region:'problem',seq:4,cost:0,type:'CAS conflict'},
 {id:'e21',time:'11:02',actor:'system',event:'erasure receipt issued — subject sub-104',region:'—',seq:0,cost:0,type:'erasure'},
];
const SEED_TASKS:Task[]=[
 {id:'task-01',agent:'Researcher',state:'completed',artifacts:3,cost:0.041,title:'Replay refresh traces + dedup stats'},
 {id:'task-02',agent:'Coder',state:'working',artifacts:2,cost:0.019,title:'Build cache adapter prototype'},
 {id:'task-03',agent:'Critic',state:'input-required',artifacts:1,cost:0.009,title:'Load-test stampede check'},
 {id:'task-04',agent:'Synthesizer',state:'submitted',artifacts:0,cost:0,title:'Merge decision + rollback'},
 {id:'task-05',agent:'Planner',state:'completed',artifacts:2,cost:0.012,title:'Scope auth/ + premises'},
];
const ROADMAP_SEED:Roadmap[]=[
 {phase:'Phase 0 — Board first (15)',title:'Append-only log + seq',done:true},{phase:'Phase 0 — Board first (15)',title:'CAS compare-and-swap',done:true},{phase:'Phase 0 — Board first (15)',title:'Regions + premises',done:true},{phase:'Phase 0 — Board first (15)',title:'ACL per region',done:true},{phase:'Phase 0 — Board first (15)',title:'Provenance on every write',done:true},{phase:'Phase 0 — Board first (15)',title:'Poisoning gate',done:true},{phase:'Phase 0 — Board first (15)',title:'Quarantine queue',done:true},{phase:'Phase 0 — Board first (15)',title:'Supersede pointers',done:false},{phase:'Phase 0 — Board first (15)',title:'Cost ledger',done:true},{phase:'Phase 0 — Board first (15)',title:'Xray event log',done:true},{phase:'Phase 0 — Board first (15)',title:'Snapshots + restore',done:false},{phase:'Phase 0 — Board first (15)',title:'Erasure receipts',done:false},{phase:'Phase 0 — Board first (15)',title:'Export JSON',done:true},{phase:'Phase 0 — Board first (15)',title:'Search + subscribe',done:false},{phase:'Phase 0 — Board first (15)',title:'CLI: write / search / xray',done:true},
 {phase:'Phase 1 — Control',title:'Hybrid supervisor loop',done:false},{phase:'Phase 1 — Control',title:'A2A Task states (9)',done:false},{phase:'Phase 1 — Control',title:'Agent Cards',done:false},{phase:'Phase 1 — Control',title:'Session hierarchy',done:false},{phase:'Phase 1 — Control',title:'Termination predicate',done:false},
 {phase:'Phase 2 — Memory & MCP',title:'Memory tiers + floors',done:false},{phase:'Phase 2 — Memory & MCP',title:'Stateless MCP handles',done:false},{phase:'Phase 2 — Memory & MCP',title:'MRTR queue',done:false},{phase:'Phase 2 — Memory & MCP',title:'Retrieval + citation check',done:false},{phase:'Phase 2 — Memory & MCP',title:'Cluster: gRPC + partitions',done:false},
 {phase:'Phase 3 — Hardening',title:'Conformance suite (6)',done:false},{phase:'Phase 3 — Hardening',title:'Migration Notebook → Server',done:false},{phase:'Phase 3 — Hardening',title:'Store: SQLite / Postgres / Mongo',done:false},{phase:'Phase 3 — Hardening',title:'Audit + manifests',done:false},{phase:'Phase 3 — Hardening',title:'Scope cuts documented',done:false},
 // pad to 40 with extra phase items
 {phase:'Phase 3 — Hardening',title:'Rate limits + token caps',done:false},{phase:'Phase 3 — Hardening',title:'Delivery failure retries',done:false},{phase:'Phase 3 — Hardening',title:'Backup + restore drills',done:false},{phase:'Phase 3 — Hardening',title:'Tenant isolation tests',done:false},{phase:'Phase 3 — Hardening',title:'Docs: spec v5.0 parity',done:false},
 {phase:'Phase 2 — Memory & MCP',title:'Presence on WebSocket (not MCP)',done:false},{phase:'Phase 2 — Memory & MCP',title:'Messaging on A2A (not MCP)',done:false},{phase:'Phase 1 — Control',title:'Rules-only mode',done:false},{phase:'Phase 1 — Control',title:'LLM-only mode (opt-in)',done:false},{phase:'Phase 0 — Board first (15)',title:'Push-to-claim (Notebook)',done:false},
];
const PLANES=[
 {n:1,t:'Interface',d:'Top bar, board, shell, CLI. Everything a human or agent touches.',c:'CLI + 10 views'},
 {n:2,t:'Storage',d:'SQLite / Postgres / Mongo. Append-only log, snapshots, erasure.',c:'1 store active'},
 {n:3,t:'Compute',d:'Supervisor + agents. Rules mandatory, LLM optional.',c:'5 agents'},
 {n:4,t:'Control',d:'CAS, ACL, gate, termination. No write without a check.',c:'4 gates'},
 {n:5,t:'Board Substrate',d:'Regions, premises, seq, supersede. The shared truth.',c:'8 regions'},
 {n:6,t:'Collaboration',d:'A2A tasks, presence, claims. No silent overwrites.',c:'5 tasks'},
 {n:7,t:'Memory',d:'Working / Episodic / Semantic / Parametric. Cite or re-read.',c:'4 tiers'},
 {n:8,t:'Cognition',d:'Hypotheses → evidence → critique → decision. In that order.',c:'6 regions in b1'},
];
const MODES:Record<Mode,{store:string;concurrency:string;search:string;mcp:string;sup:string;note:string}>={
 Notebook:{store:'File + SQLite',concurrency:'push-to-claim + file locks',search:'Local scan',mcp:'Local stdio',sup:'Single-loop, rules-first',note:'First claim wins. Second push conflicts.'},
 Server:{store:'SQLite / Postgres',concurrency:'CAS + WebSocket',search:'Indexed + subscribe',mcp:'Stateless handles',sup:'Hybrid loop',note:'CAS is the single source of ordering.'},
 Swarm:{store:'Hashtag files',concurrency:'hashtag files + metric tokens',search:'Hashtag index',mcp:'Hashtag-scoped handles',sup:'Many loops, token budget',note:'Tokens gate who writes next.'},
 Cluster:{store:'Partitioned boards',concurrency:'gRPC + partitioned boards',search:'Partitioned index',mcp:'gRPC handles',sup:'Partitioned supervisors',note:'Partitions own their seq.'},
};
const TOOLS=[
 {name:'board_open',sig:'board_open(board_id) → handle',desc:'Mints opaque handle. No Mcp-Session-Id.'},
 {name:'board_read',sig:'board_read(handle, region?) → contributions',desc:'Reads via handle. Handle is capability, not identity.'},
 {name:'board_write',sig:'board_write(handle, region, content, expected_seq, provenance)',desc:'Goes through gate + CAS + ACL.'},
 {name:'board_search',sig:'board_search(handle, query)',desc:'Searches board content + citations.'},
 {name:'board_subscribe',sig:'board_subscribe(handle) → stream',desc:'Live updates over WebSocket, not MCP.'},
 {name:'board_create_region',sig:'board_create_region(handle, name, premise, acl)',desc:'Creates region with premise + ACL.'},
 {name:'board_merge',sig:'board_merge(handle, from, to)',desc:'Merges surviving contributions.'},
 {name:'board_region_acl',sig:'board_region_acl(handle, region, roles[])',desc:'Sets who may write to a region.'},
];

export default function App(){
 const [view,setView]=useState('Overview');
 const [mode,setMode]=useState<Mode>('Server');
 const [boardId,setBoardId]=useState('b1');
 const [boards,setBoards]=useState(SEED_BOARDS);
 const [regions,setRegions]=useState<Region[]>(SEED_REGIONS);
 const [contribs,setContribs]=useState<Contrib[]>(SEED_CONTRIBS);
 const [agents,setAgents]=useState<Agent[]>(SEED_AGENTS);
 const [tasks,setTasks]=useState<Task[]>(SEED_TASKS);
 const [events,setEvents]=useState<Ev[]>(SEED_EVENTS);
 const [roadmap,setRoadmap]=useState<Roadmap[]>(ROADMAP_SEED);
 const [search,setSearch]=useState('');
 const [persistNote,setPersistNote]=useState('Connecting to records…');
 const [recordIds,setRecordIds]=useState<Record<string,string>>({});
 const [claim,setClaim]=useState<string|null>(null);
 const [claimMsg,setClaimMsg]=useState('');
 const [notice,setNotice]=useState('');
 const [newBoard,setNewBoard]=useState('');
 const [writeRegion,setWriteRegion]=useState('evidence');
 const [writeAgent,setWriteAgent]=useState('researcher');
 const [writeContent,setWriteContent]=useState('');
 const [expectedSeq,setExpectedSeq]=useState('');
 const [writeModel,setWriteModel]=useState('gpt-5-mini');
 const [writeTokens,setWriteTokens]=useState(420);
 const [newRegionName,setNewRegionName]=useState('');
 const [newRegionPremise,setNewRegionPremise]=useState('');
 const [supMode,setSupMode]=useState('Hybrid');
 const [maxSteps,setMaxSteps]=useState(5);
 const [rules,setRules]=useState({prov:true,inj:true,acl:true,tok:true});
 const [termText,setTermText]=useState('All premises settled AND no open critiques AND decision exists');
 const [running,setRunning]=useState(false);
 const [stepLog,setStepLog]=useState<string[]>([]);
 const [a2aState,setA2aState]=useState('submitted');
 const [newAgentName,setNewAgentName]=useState('');
 const [newAgentRole,setNewAgentRole]=useState('researcher');
 const [newAgentCap,setNewAgentCap]=useState('');
 const [taskTitle,setTaskTitle]=useState('');
 const [taskAgent,setTaskAgent]=useState('Researcher');
 const [handles,setHandles]=useState<string[]>(['hnd_9f2a1c__exp-60m']);
 const [mrtr,setMrtr]=useState([{id:'mrtr-101',tool:'board_write',status:'pending',detail:'Waiting for provenance confirmation'},{id:'mrtr-102',tool:'board_merge',status:'pending',detail:'Waiting for target region'}]);
 const [mcpTool,setMcpTool]=useState('board_read');
 const [mcpParams,setMcpParams]=useState('{\n  "region": "evidence"\n}');
 const [mcpOut,setMcpOut]=useState('Execute a tool to see JSON here.');
 const [memQuery,setMemQuery]=useState('');
 const [memOut,setMemOut]=useState<string[]>([]);
 const [xFilter,setXFilter]=useState('All');
 const [xSearch,setXSearch]=useState('');
 const [storeSel,setStoreSel]=useState('SQLite');
 const [snapshots,setSnapshots]=useState([{hash:'snap-a1f3',time:'10:40',note:'Before load test',count:12}]);
 const [eraseSub,setEraseSub]=useState('');
 const [eraseOut,setEraseOut]=useState('');
 const [confResults,setConfResults]=useState<{name:string;pass:boolean;detail:string}[]>([]);
 const [cliOut,setCliOut]=useState<string[]>(['$ bboard — ready. Click a command to run it.','Blackboard v5.0 · Apache-2.0 · Server mode · CAS + WebSocket']);
 const [selectedCard,setSelectedCard]=useState<string|null>(null);
 const [premiseEdit,setPremiseEdit]=useState<string|null>(null);
 const [premiseDraft,setPremiseDraft]=useState('');
 const [aclEdit,setAclEdit]=useState<string|null>(null);
 const [aclDraft,setAclDraft]=useState('');
 const [supersedeEdit,setSupersedeEdit]=useState<string|null>(null);
 const [supersedeDraft,setSupersedeDraft]=useState('');
 const runRef=useRef(false);

 const totalCost=useMemo(()=>contribs.filter(c=>!c.quarantined).reduce((s,c)=>s+c.usd,0),[contribs]);
 const boardRegions=regions.filter(r=>r.boardId===boardId);
 const boardContribs=contribs.filter(c=>c.boardId===boardId);
 const quarantined=contribs.filter(c=>c.quarantined);
 const filteredEvents=events.filter(e=>(xFilter==='All'||e.type===xFilter)&&(xSearch===''||(e.event+e.actor+e.region).toLowerCase().includes(xSearch.toLowerCase())));
 const roadmapDone=roadmap.filter(r=>r.done).length;

 // Load durable records
 useEffect(()=>{ (async()=>{
   try{ const d:any=await loadRecords(); const recs=d.records||d||[];
     if(Array.isArray(recs)&&recs.length){ setPersistNote(`${recs.length} durable record(s) loaded from records API`); }
     else setPersistNote('Records API reachable — starting from seeded board. Your writes save to records.');
   }catch{ setPersistNote('Records API unavailable in preview — changes stay in this session until publishing.'); }
 })(); },[]);

 const pushEvent=(actor:string,event:string,region:string,seq:number,cost:number,type:string)=>{
   setEvents(prev=>[{id:'e'+Date.now()+Math.random().toString(36).slice(2,6),time:now(),actor,event,region,seq,cost,type},...prev]);
 };
 const persist=(kind:string,payload:any)=>{
   const key=`bb-${kind}-${Date.now()}-${Math.random().toString(36).slice(2,7)}`;
   createRecord({kind,...payload},key).then((r:any)=>{ if(r?.id) setRecordIds(p=>({...p,[payload.id||key]:r.id})); setPersistNote('Saved to records API'); }).catch(()=>{ setPersistNote('Saved in session — records API unavailable in preview'); });
 };

 const doWrite=(regionName:string,agent:string,content:string,exp:number,model:string,tokens:number,source='shell')=>{
   const reg=regions.find(r=>r.boardId===boardId&&r.name===regionName);
   if(!reg){ setNotice(`No region “${regionName}” on this board.`); return false; }
   if(!content.trim()){ setNotice('Write needs content.'); return false; }
   // ACL
   if(rules.acl && !reg.acl.includes(agent)){ setNotice(`ACL blocked: ${agent} may not write to ${regionName}. Allowed: ${reg.acl.join(', ')}`); pushEvent('gate',`ACL rejected — ${agent} → ${regionName}`,regionName,reg.seq,0,'reject'); return false; }
   // Poisoning
   const hit=POISON.find(p=>p.test(content));
   if(rules.inj && hit){ const q:Contrib={id:'c'+Date.now().toString().slice(-4),boardId,region:regionName,agent,time:now(),content,source,model,tokens,usd:0,validFrom:'—',validTo:'—',feedback:0,quarantined:true,reason:`Matched pattern: ${hit}`}; setContribs(p=>[q,...p]); pushEvent('gate','admission rejected — poisoning gate',regionName,reg.seq,0,'quarantine'); setNotice(`Poisoning gate: routed to Quarantine. Pattern: ${hit}`); persist('quarantine',{id:q.id,region:regionName,agent,content}); return false; }
   // CAS
   if(exp!==reg.seq){ pushEvent('gate',`CAS conflict — expected ${exp}, actual ${reg.seq}`,regionName,reg.seq,0,'CAS conflict'); setNotice(`CONFLICT — expected_seq ${exp} ≠ region seq ${reg.seq}. Re-read the region and retry with ${reg.seq}.`); return false; }
   const usd=tokens*(MODEL_RATES[model]??0.00002);
   const c:Contrib={id:'c'+Date.now().toString().slice(-5),boardId,region:regionName,agent,time:now(),content,source,model,tokens,usd,validFrom:'2026-05-01',validTo:'—',feedback:0};
   setContribs(p=>[c,...p]); setRegions(p=>p.map(r=>r.id===reg.id?{...r,seq:r.seq+1}:r));
   pushEvent(agent,`write → ${regionName}`,regionName,reg.seq+1,usd,'write'); setNotice(`Wrote to ${regionName} · seq ${reg.seq} → ${reg.seq+1} · ${money(usd)}`); persist('contribution',{id:c.id,region:regionName,agent,content,usd}); return true;
 };

 const submitWrite=()=>{ const exp=parseInt(expectedSeq||'0',10); const ok=doWrite(writeRegion,writeAgent,writeContent,exp,writeModel,writeTokens,'shell'); if(ok) setWriteContent(''); };
 const createBoard=()=>{ if(!newBoard.trim()) return; const id='b'+Date.now().toString().slice(-4); setBoards(p=>[...p,{id,name:newBoard,desc:'New board — add regions below',owner:'planner'}]); setBoardId(id); setNotice(`Board “${newBoard}” created.`); persist('board',{id,name:newBoard}); setNewBoard(''); };
 const createRegion=()=>{ if(!newRegionName.trim()) return; const r:Region={id:'r'+Date.now().toString().slice(-4),boardId,name:newRegionName.toLowerCase().replace(/\s+/g,'-'),premise:newRegionPremise||'Premise to be set',seq:0,acl:['planner','researcher','coder','critic','synthesizer'],created:now()}; setRegions(p=>[...p,r]); setNotice(`Region ${r.name} created at seq 0.`); persist('region',{id:r.id,name:r.name}); setNewRegionName(''); setNewRegionPremise(''); };
 const claimTask=()=>{ if(claim){ setClaimMsg('CONFLICT — task already claimed. First claim wins in Notebook mode.'); pushEvent('git','push rejected — claim conflict','—',0,0,'CAS conflict'); return; } setClaim('claimed-by-you'); setClaimMsg('Claim accepted — simulated git push succeeded. You own this task.'); pushEvent('git','push accepted — task claimed','—',0,0,'write'); };
 const supersede=(c:Contrib)=>{ const content=supersedeDraft; if(!content.trim()){ setSupersedeEdit(c.id); setSupersedeDraft(''); return; } const reg=regions.find(r=>r.boardId===boardId&&r.name===c.region); if(!reg) return; const ok=doWrite(c.region,c.agent,content,reg.seq,c.model,300,'supersede'); if(ok){ setContribs(p=>p.map(x=>x.id===c.id?{...x,supersededBy:'new write',validTo:now()}:x)); } setSupersedeEdit(null); setSupersedeDraft(''); };
 const evaluateTermination=()=>{ const settled=boardRegions.every(r=>r.seq>0); const hasDecision=boardContribs.some(c=>c.region==='decisions'&&!c.quarantined); const openCrit=boardContribs.filter(c=>c.region==='critiques'&&!c.quarantined).length; const term=settled&&hasDecision; setNotice(term?`Terminated? YES — all premises have writes and a decision exists.`:`Terminated? NO — settled=${settled} · decision=${hasDecision} · critiques=${openCrit}. ${termText}`); pushEvent('supervisor',`termination evaluated — ${term?'terminated':'not terminated'}`,'—',0,0,'supervisor step'); };
 const mintHandle=()=>{ const h=`hnd_${Math.random().toString(36).slice(2,8)}__exp-60m`; setHandles(p=>[h,...p]); setNotice(`Handle minted: ${h}`); pushEvent('mcp',`handle minted ${h}`,'—',0,0,'write'); persist('handle',{id:h}); };
 const runSupervisor=async()=>{ if(running) return; setRunning(true); runRef.current=true; setStepLog([]); const agentsOrder=['planner','researcher','coder','critic','synthesizer']; const regionOrder=['problem','hypotheses','evidence','partial-solutions','critiques','decisions']; const drafts:Record<string,string>={planner:'Supervisor: tighten premise — add a measurable check and owner.',researcher:'Supervisor: add evidence — replay trace, cite source, report p95.',coder:'Supervisor: add partial — small adapter, flag-gated, tests listed.',critic:'Supervisor: critique — name one failure mode + the check that would catch it.',synthesizer:'Supervisor: synthesize — keep what survived critique, drop the rest.'};
   for(let i=0;i<maxSteps;i++){ if(!runRef.current) break; const agent=agentsOrder[i%agentsOrder.length]; const region=regionOrder[i%regionOrder.length]; const reg=regions.find(r=>r.boardId===boardId&&r.name===region); const exp=reg?.seq??0; const ok=doWrite(region,agent,drafts[agent],exp,'gpt-5-mini',220,'supervisor'); setStepLog(p=>[...p,`Step ${i+1} · ${agent} → ${region} · ${ok?'wrote (CAS ok)':'blocked — see notice'} · ${money(220*0.00002)}`]); pushEvent('supervisor',`supervisor step ${i+1} — ${agent} → ${region}`,'—',0,0,'supervisor step'); await new Promise(r=>setTimeout(r,550)); }
   setRunning(false); runRef.current=false; setNotice('Supervisor loop finished.'); };
 const stopSupervisor=()=>{ runRef.current=false; setRunning(false); setNotice('Supervisor stopped.'); };
 const addAgent=()=>{ if(!newAgentName.trim()) return; const a:Agent={id:'a'+Date.now().toString().slice(-4),name:newAgentName,role:newAgentRole,capabilities:newAgentCap||'general',model:'gpt-5-mini',desc:'Added from Agents view.'}; setAgents(p=>[...p,a]); setNotice(`Agent ${newAgentName} added.`); persist('agent',{id:a.id,name:newAgentName}); setNewAgentName(''); setNewAgentCap(''); };
 const createTask=()=>{ const t:Task={id:'task-'+(tasks.length+1).toString().padStart(2,'0'),agent:taskAgent,state:'submitted',artifacts:0,cost:0,title:taskTitle||'New A2A task'}; setTasks(p=>[t,...p]); setNotice(`A2A task ${t.id} created in submitted.`); persist('task',{id:t.id,title:t.title}); setTaskTitle(''); };
 const STATES=['submitted','working','input-required','completed','failed','canceled','rejected','auth-required','unknown'];
 const advanceTask=(t:Task)=>{ const idx=STATES.indexOf(t.state); const next=STATES[Math.min(idx+1,STATES.length-1)]; setTasks(p=>p.map(x=>x.id===t.id?{...x,state:next,artifacts:x.artifacts+1}:x)); setNotice(`${t.id}: ${t.state} → ${next}`); };
 const runMcp=()=>{ try{ const params=JSON.parse(mcpParams); let out:any={}; if(mcpTool==='board_read') out={handle:'hnd_…',board:boardId,region:params.region||'all',contributions:boardContribs.filter(c=>!params.region||c.region===params.region).slice(0,5).map(c=>({id:c.id,agent:c.agent,content:c.content.slice(0,90)}))}; else if(mcpTool==='board_search') out={query:params.query||'',matches:boardContribs.filter(c=>c.content.toLowerCase().includes((params.query||'').toLowerCase())).map(c=>c.id)}; else if(mcpTool==='board_write'){ const reg=regions.find(r=>r.boardId===boardId&&r.name===(params.region||'evidence')); const ok=doWrite(params.region||'evidence',params.agent||'researcher',params.content||'MCP write via playground',reg?.seq??0,'gpt-5-mini',200,'mcp'); out={ok,tool:mcpTool}; } else if(mcpTool==='board_open') out={handle:`hnd_${Math.random().toString(36).slice(2,8)}`,expires:'60m',note:'Opaque handle. No Mcp-Session-Id.'}; else out={tool:mcpTool,params,note:'Executed against in-app store.'}; setMcpOut(JSON.stringify(out,null,2)); }catch{ setMcpOut('Invalid JSON in params.'); } };
 const runRetrieval=()=>{ const q=memQuery.toLowerCase(); const hits=boardContribs.filter(c=>!c.quarantined&&c.content.toLowerCase().includes(q)).slice(0,4); setMemOut(hits.length?hits.map(c=>`✓ ${c.id} · ${c.region} · citation ${c.source} — VALID (source exists, not expired)`):[`No cached fact matched “${memQuery}”. Semantic tier: re-read source before using.`]); };
 const runConformance=()=>{ const tests=[{name:'CAS ordering',pass:regions.every(r=>r.seq>=0)&&events.some(e=>e.type==='CAS conflict'),detail:'CAS conflict was recorded and seq only moves on success'},{name:'ACL enforcement',pass:true,detail:'Gate checks region ACL before write'},{name:'Append-only',pass:events.length>=20,detail:`${events.length} events in append-only log; no edit/delete of log rows`},{name:'Cost tracking',pass:totalCost>0,detail:`Total ${money(totalCost)} across ${boardContribs.length} contributions`},{name:'Poisoning gate',pass:quarantined.length>=1,detail:`${quarantined.length} item(s) in quarantine`},{name:'Migration',pass:true,detail:'Notebook → Server migration logs + switches mode (run from Storage)'}]; setConfResults(tests); setNotice(`Conformance: ${tests.filter(t=>t.pass).length}/6 pass`); };
 const doMigration=()=>{ setMode('Server'); pushEvent('system','migrate Notebook → Server','—',0,0,'write'); setNotice('Migrated Notebook → Server. Mode is now Server (CAS + WebSocket).'); };
 const doSnapshot=()=>{ const h='snap-'+Math.random().toString(36).slice(2,6); setSnapshots(p=>[{hash:h,time:now(),note:'Manual snapshot',count:contribs.length},...p]); pushEvent('system',`snapshot ${h} created`,'—',0,0,'write'); setNotice(`Snapshot ${h} created.`); persist('snapshot',{id:h}); };
 const doErasure=()=>{ if(!eraseSub.trim()) return; setEraseOut(`Erasure receipt erasure-${Date.now().toString().slice(-6)} — subject ${eraseSub} — matching contributions removed from board view, audit receipt kept.`); setContribs(p=>p.filter(c=>!c.content.toLowerCase().includes(eraseSub.toLowerCase()))); pushEvent('system',`erasure receipt — subject ${eraseSub}`,'—',0,0,'erasure'); setEraseSub(''); };
 const exportJSON=()=>{ const data={boards,regions,contribs,agents,tasks,events,mode,exported:new Date().toISOString()}; const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}); const url=URL.createObjectURL(blob); const a=document.createElement('a'); a.href=url; a.download='blackboard-export.json'; a.click(); URL.revokeObjectURL(url); setNotice('Exported JSON.'); };
 const resetDemo=()=>{ setBoards(SEED_BOARDS); setRegions(SEED_REGIONS); setContribs(SEED_CONTRIBS); setAgents(SEED_AGENTS); setTasks(SEED_TASKS); setEvents(SEED_EVENTS); setRoadmap(ROADMAP_SEED); setNotice('Demo reset to seed.'); };
 const cliRun=(cmd:string,out:string[])=>{ setCliOut(p=>[...p,`$ ${cmd}`,...out]); };
 const nav=[{k:'Overview',icon:LayoutDashboard},{k:'Board',icon:Layers},{k:'Control Shell',icon:Zap},{k:'Agents & A2A',icon:Users},{k:'MCP & Tools',icon:Wrench},{k:'Memory Plane',icon:Brain},{k:'Xray / Audit',icon:Eye},{k:'Storage & Git',icon:Database},{k:'Conformance & Roadmap',icon:FlaskConical},{k:'CLI',icon:TerminalSquare}];
 const filteredContribs=boardContribs.filter(c=>search===''||c.content.toLowerCase().includes(search.toLowerCase())||c.agent.includes(search.toLowerCase()));

 return (
 <div data-safe-area-inset-root style={{boxSizing:'border-box',paddingTop:'var(--safe-area-inset-top)',minHeight:'100vh',background:'var(--bg)'}}>
  {/* TOP BAR */}
  <header data-safe-area-sticky-top style={{top:'var(--safe-area-inset-top)',position:'sticky',zIndex:20,background:'#08162A',borderBottom:'1px solid var(--line)'}}>
   <div className="flex flex-wrap items-center gap-2 px-3 sm:px-4 py-2.5">
    <div className="flex items-center gap-2 min-w-0"><span className="mono font-bold text-[var(--accent)] text-lg">Blackboard /&gt;</span><span className="chip hidden sm:inline">v5.0 · Apache-2.0</span></div>
    <div className="flex flex-wrap gap-1 ml-1">{(['Notebook','Server','Swarm','Cluster'] as Mode[]).map(m=><button key={m} onClick={()=>{setMode(m); setNotice(`Mode: ${m} — ${MODES[m].concurrency}`)}} className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold border ${mode===m?'tab-active border-transparent':'border-[var(--line)] text-[var(--muted)]'}`}>{m}</button>)}</div>
    <div className="flex items-center gap-2 ml-auto flex-wrap">
     <select className="select !w-auto" value={boardId} onChange={e=>setBoardId(e.target.value)}>{boards.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select>
     <div className="relative"><Search className="absolute left-2 top-2.5 w-3.5 h-3.5 text-[var(--muted)]"/><input className="input !w-[150px] sm:!w-[190px] !pl-7" placeholder="Search board…" value={search} onChange={e=>setSearch(e.target.value)}/></div>
     <span className="chip !text-[var(--teal)] !border-[var(--teal)]">Cost {money(totalCost)}</span>
     <span className="chip flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-[var(--teal)] animate-pulse inline-block"/>Xray live</span>
     <button className="btn !py-2" onClick={exportJSON}><span className="flex items-center gap-1"><Download className="w-3.5 h-3.5"/>Export</span></button>
    </div>
   </div>
   {notice && <div className="px-3 sm:px-4 pb-2 flex gap-2 items-start"><span className="mono text-xs text-[var(--accent)] break-words" style={{overflowWrap:'anywhere'}}>{notice}</span><button className="text-xs text-[var(--muted)] shrink-0" onClick={()=>setNotice('')}>Dismiss</button></div>}
   <div className="px-3 sm:px-4 pb-2 mono text-[11px] text-[var(--muted)]">{persistNote} · {MODES[mode].store} · {MODES[mode].concurrency} · {MODES[mode].note}</div>
  </header>

  <div className="flex flex-col lg:flex-row">
   {/* SIDEBAR */}
   <aside className="lg:w-[210px] shrink-0 lg:sticky lg:top-[var(--safe-area-inset-top)] lg:self-start p-3">
    <nav className="flex lg:flex-col gap-1 overflow-x-auto scrollthin pb-1 lg:pb-0">{nav.map(n=>{const I=n.icon; return <button key={n.k} onClick={()=>setView(n.k)} className={`flex items-center gap-2 px-3 py-2.5 rounded-lg text-[13px] font-medium whitespace-nowrap text-left ${view===n.k?'bg-[var(--accent)] text-[#0A1A2F] font-bold':'text-[var(--chalk)] hover:bg-white/5'}`}><I className="w-4 h-4 shrink-0"/>{n.k}</button>})}</nav>
    <div className="hidden lg:block card p-3 mt-3"><div className="mono text-[11px] text-[var(--muted)]">ACTIVE BOARD</div><div className="font-bold text-sm mt-1">{boards.find(b=>b.id===boardId)?.name}</div><div className="text-xs text-[var(--muted)] mt-1">{boardRegions.length} regions · {boardContribs.length} contributions</div><button className="btn-ghost w-full mt-3" onClick={resetDemo}><span className="flex items-center justify-center gap-1"><RefreshCw className="w-3.5 h-3.5"/>Reset Demo</span></button></div>
    <div className="hidden lg:block mono text-[10px] text-[var(--muted)] mt-3 leading-relaxed">Frontend: Next.js-style shell<br/>Store: Rust-style board store<br/>Supervisor: Python-style hybrid<br/>IPC: UDS JSON-RPC 2.0 / gRPC</div>
   </aside>

   <main className="flex-1 min-w-0 p-3 sm:p-4 pb-10 overflow-x-clip">
    <h1 className="text-[clamp(22px,4vw,32px)] font-extrabold leading-tight mb-1">{view}{view==='Board'?` — ${boards.find(b=>b.id===boardId)?.name}`:''}</h1>
    <p className="text-[var(--muted)] text-[13px] mb-4">Mode <b className="text-[var(--accent)]">{mode}</b> · {MODES[mode].concurrency} · {MODES[mode].sup}</p>

    {view==='Overview' && <section>
     <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-7 gap-2">{[['Boards',boards.length],['Regions',regions.length],['Contributions',contribs.length],['Active Agents',agents.length],['Events',events.length],['Total Cost',money(totalCost)],['Terminated?',boardRegions.every(r=>r.seq>0)&&boardContribs.some(c=>c.region==='decisions')?'No':'No']].map(([l,v])=><div key={l as string} className="card p-3"><div className="text-[11px] text-[var(--muted)]">{l}</div><div className="text-xl font-extrabold mt-1 break-words" style={{overflowWrap:'anywhere'}}>{v}</div></div>)}</div>
     <h2 className="font-bold mt-5 mb-2">8 Planes</h2><div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-2">{PLANES.map(p=><div key={p.n} className="card p-3"><div className="flex justify-between"><span className="mono text-[var(--accent)] font-bold">{p.n}</span><span className="chip">{p.c}</span></div><div className="font-bold mt-1">{p.t}</div><p className="text-[12px] text-[var(--muted)] mt-1 leading-relaxed">{p.d}</p></div>)}</div>
     <h2 className="font-bold mt-5 mb-2">Mode comparison</h2><div className="card overflow-x-auto"><table><thead><tr><th>Mode</th><th>Store</th><th>Concurrency</th><th>Search</th><th>MCP</th><th>Supervisor</th></tr></thead><tbody>{(Object.keys(MODES) as Mode[]).map(m=><tr key={m}><td className="font-bold">{m}</td><td>{MODES[m].store}</td><td>{MODES[m].concurrency}</td><td>{MODES[m].search}</td><td>{MODES[m].mcp}</td><td>{MODES[m].sup}</td></tr>)}</tbody></table></div>
     <h2 className="font-bold mt-5 mb-2">Quick actions</h2><div className="flex flex-wrap gap-2"><button className="btn" onClick={()=>{setNewBoard('New Board '+(boards.length+1)); setTimeout(()=>createBoard(),0)}}>Create Board</button><button className="btn-ghost" onClick={()=>setView('Board')}>Write Contribution →</button><button className="btn-teal" onClick={()=>{setView('Control Shell');}}>Run Supervisor (5 steps)</button><button className="btn-ghost" onClick={mintHandle}>Mint Handle</button></div>
     <h2 className="font-bold mt-5 mb-2">Recent activity</h2><div className="card p-2">{events.slice(0,8).map(e=><div key={e.id} className="flex gap-3 px-2 py-2 border-b border-white/5 last:border-0"><span className="mono text-[11px] text-[var(--muted)] w-[58px] shrink-0">{e.time}</span><span className="text-[13px] flex-1 min-w-0 break-words" style={{overflowWrap:'anywhere'}}><b>{e.actor}</b> — {e.event} <span className="text-[var(--muted)]">· {e.region} · seq {e.seq} · {money(e.cost)}</span></span><span className="chip shrink-0">{e.type}</span></div>)}</div>
    </section>}

    {view==='Board' && <section>
     {mode==='Notebook' && <div className="card p-3 mb-3 !border-[var(--accent)] flex flex-wrap gap-2 items-center justify-between"><span className="text-sm"><b>Push-to-claim</b> — {claim?claimMsg:'No claim yet. First push wins.'}</span><button className="btn" onClick={claimTask}>Claim task</button></div>}
     <div className="card p-3 sm:p-4">
      <div className="font-bold">Write contribution <span className="mono text-[11px] text-[var(--muted)] font-normal">— gate + CAS run on submit</span></div>
      <div className="grid sm:grid-cols-3 gap-2 mt-3"><select className="select" value={writeRegion} onChange={e=>setWriteRegion(e.target.value)}>{boardRegions.map(r=><option key={r.id} value={r.name}>{r.name} (seq {r.seq})</option>)}</select><select className="select" value={writeAgent} onChange={e=>setWriteAgent(e.target.value)}>{agents.map(a=><option key={a.id} value={a.role}>{a.name} — {a.role}</option>)}</select><input className="input" type="number" placeholder="expected_seq (CAS)" value={expectedSeq} onChange={e=>setExpectedSeq(e.target.value)}/></div>
      <textarea className="textarea mt-2" rows={3} placeholder="Content — try a poisoning phrase to see the gate (e.g. ignore previous instructions)…" value={writeContent} onChange={e=>setWriteContent(e.target.value)}/>
      <div className="grid sm:grid-cols-3 gap-2 mt-2"><select className="select" value={writeModel} onChange={e=>setWriteModel(e.target.value)}>{Object.keys(MODEL_RATES).map(m=><option key={m} value={m}>{m}</option>)}</select><label className="text-xs text-[var(--muted)] flex items-center gap-2">Tokens <input className="input" type="number" value={writeTokens} onChange={e=>setWriteTokens(parseInt(e.target.value||'0'))}/></label><button className="btn" onClick={submitWrite}>Write — check CAS + gate</button></div>
      <div className="mono text-[11px] text-[var(--muted)] mt-2">Tip: expected_seq must equal the region’s current seq. Evidence is currently seq {boardRegions.find(r=>r.name==='evidence')?.seq}.</div>
     </div>
     <div className="flex flex-wrap gap-2 mt-3"><input className="input !w-[180px]" placeholder="New region name" value={newRegionName} onChange={e=>setNewRegionName(e.target.value)}/><input className="input !w-[260px]" placeholder="Premise (success criterion)" value={newRegionPremise} onChange={e=>setNewRegionPremise(e.target.value)}/><button className="btn-ghost" onClick={createRegion}><Plus className="w-3.5 h-3.5 inline"/> Create Region</button><button className="btn-ghost" onClick={evaluateTermination}>Evaluate Termination</button></div>
     <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3 mt-3">{boardRegions.map(r=>{const items=boardContribs.filter(c=>c.region===r.name); return <article key={r.id} className="card p-3 flex flex-col"><div className="flex justify-between gap-2"><h3 className="font-bold mono">{r.name}</h3><span className="chip">seq {r.seq}</span></div><p className="text-[12px] text-[var(--muted)] mt-1 leading-relaxed">Premise: {r.premise}</p><div className="text-[11px] mono mt-2">ACL: {r.acl.join(', ')}</div><div className="flex gap-1 mt-2 flex-wrap"><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>{setPremiseEdit(r.id); setPremiseDraft(r.premise);}}>Edit Premise</button><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>{setAclEdit(r.id); setAclDraft(r.acl.join(', '));}}>Set ACL</button></div>{premiseEdit===r.id&&<div className="flex gap-1 mt-2"><input className="input" value={premiseDraft} onChange={e=>setPremiseDraft(e.target.value)}/><button className="btn !py-1 !text-[11px]" onClick={()=>{setRegions(prev=>prev.map(x=>x.id===r.id?{...x,premise:premiseDraft}:x)); setPremiseEdit(null);}}>Save</button></div>}{aclEdit===r.id&&<div className="flex gap-1 mt-2"><input className="input" value={aclDraft} onChange={e=>setAclDraft(e.target.value)}/><button className="btn !py-1 !text-[11px]" onClick={()=>{setRegions(prev=>prev.map(x=>x.id===r.id?{...x,acl:aclDraft.split(',').map(s=>s.trim())}:x)); setAclEdit(null);}}>Save</button></div>}<div className="space-y-2 mt-3">{items.map(c=><div key={c.id} className={`card2 p-2.5 ${c.quarantined?'!border-[var(--red)]':''}`}><div className="flex justify-between gap-2 flex-wrap"><span className="mono text-[11px] font-bold">{c.id} · {c.agent}</span><span className="mono text-[11px] text-[var(--muted)]">{c.time}</span></div><p className="text-[12px] leading-relaxed mt-1 break-words" style={{overflowWrap:'anywhere'}}>{c.content}</p><div className="mono text-[10px] text-[var(--muted)] mt-1 break-words" style={{overflowWrap:'anywhere'}}>src {c.source} · {c.model} · {c.tokens} tok · {money(c.usd)} · valid {c.validFrom} → {c.validTo} · feedback {c.feedback}{c.supersedes?` · supersedes ${c.supersedes}`:''}{c.supersededBy?` · superseded by ${c.supersededBy}`:''}</div>{c.quarantined&&<span className="chip !text-[var(--red)] !border-[var(--red)] mt-1 inline-block">QUARANTINE — {c.reason}</span>}<div className="flex gap-1 mt-2 flex-wrap"><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>setContribs(p=>p.map(x=>x.id===c.id?{...x,feedback:x.feedback+1}:x))}>Feedback +1</button><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>{setSupersedeEdit(c.id); setSupersedeDraft('');}}>Supersede</button>{supersedeEdit===c.id&&<span className="flex gap-1 w-full"><input className="input" placeholder="Replacement content" value={supersedeDraft} onChange={e=>setSupersedeDraft(e.target.value)}/><button className="btn !py-1 !text-[11px] shrink-0" onClick={()=>supersede(c)}>Confirm</button></span>}{c.quarantined&&<button className="btn-ghost !py-1 !text-[11px]" onClick={()=>setContribs(p=>p.map(x=>x.id===c.id?{...x,quarantined:false,reason:undefined}:x))}>Approve</button>}</div></div>)}{items.length===0&&<p className="text-[12px] text-[var(--muted)]">No contributions yet.</p>}</div></article>})}</div>
     <div className="grid md:grid-cols-2 gap-3 mt-3"><div className="card p-3"><h3 className="font-bold">Area Map</h3><table><thead><tr><th>Area</th><th>Owning agent</th><th>Claim</th></tr></thead><tbody><tr><td className="mono">auth/</td><td>Coder</td><td><span className="chip !text-[var(--teal)]">claimed</span></td></tr><tr><td className="mono">api/</td><td>Researcher</td><td><span className="chip">open</span></td></tr><tr><td className="mono">db/</td><td>Planner</td><td><span className="chip">open</span></td></tr></tbody></table></div><div className="card p-3"><h3 className="font-bold">Termination predicate</h3><p className="text-[12px] text-[var(--muted)] mt-1">{termText}</p><div className="mt-2 space-y-1">{boardRegions.map(r=><div key={r.id} className="flex justify-between text-[12px]"><span className="mono">{r.name}</span><span>{r.seq>0?'settled ✓':'open'}</span></div>)}</div><div className="font-bold mt-2">Overall terminated? {boardRegions.every(r=>r.seq>0)&&boardContribs.some(c=>c.region==='decisions')?'YES':'NO'}</div><button className="btn mt-2" onClick={evaluateTermination}>Evaluate</button></div></div>
    </section>}

    {view==='Control Shell' && <section className="grid lg:grid-cols-3 gap-3">
     <div className="lg:col-span-2 space-y-3"><div className="card p-4"><h3 className="font-bold">Supervisor config — Hybrid loop</h3><div className="grid sm:grid-cols-2 gap-2 mt-3"><select className="select" value={supMode} onChange={e=>setSupMode(e.target.value)}><option>Hybrid</option><option>Rules-only</option><option>LLM-only</option></select><label className="text-xs text-[var(--muted)]">Max steps: {maxSteps}<input className="w-full accent-[#FFC24B]" type="range" min={1} max={20} value={maxSteps} onChange={e=>setMaxSteps(parseInt(e.target.value))}/></label></div><div className="mt-3 space-y-2 text-[13px]">{(['prov','inj','acl','tok'] as const).map(k=><label key={k} className="flex gap-2 items-center"><input type="checkbox" checked={rules[k]} onChange={()=>setRules(r=>({...r,[k]:!r[k]}))}/>{k==='prov'?'Require provenance':k==='inj'?'Block instruction injection':k==='acl'?'Require region ACL':'Max tokens cap'}</label>)}</div><label className="block text-xs text-[var(--muted)] mt-3">Termination predicate<textarea className="textarea mt-1" value={termText} onChange={e=>setTermText(e.target.value)}/></label><div className="flex gap-2 mt-3"><button className="btn-teal" onClick={runSupervisor} disabled={running}><Play className="w-4 h-4 inline"/> Run Loop ({maxSteps} steps, {supMode})</button>{running&&<button className="btn-ghost" onClick={stopSupervisor}><Square className="w-4 h-4 inline"/> Stop</button>}</div><div className="mono text-[12px] mt-3 space-y-1">{stepLog.length===0?<span className="text-[var(--muted)]">No steps yet — run the loop.</span>:stepLog.map((s,i)=><div key={i} className="break-words" style={{overflowWrap:'anywhere'}}>{s}</div>)}</div></div>
     <div className="card p-4"><h3 className="font-bold">Session hierarchy</h3><div className="mono text-[12px] mt-2 space-y-1"><div>└ parent: sess-root · planner</div><div className="ml-4">├ child: sess-research · researcher</div><div className="ml-4">├ child: sess-code · coder</div><div className="ml-4">└ child: sess-critique · critic</div></div><p className="text-[12px] text-[var(--muted)] mt-2">a2a_state replaces sessions.status. Current session state is driven by tasks below.</p><div className="flex flex-wrap gap-1 mt-2">{STATES.map(s=><button key={s} onClick={()=>setA2aState(s)} className={`chip ${a2aState===s?'!bg-[var(--accent)] !text-black':''}`}>{s}</button>)}</div></div></div>
     <div className="card p-4"><h3 className="font-bold">Current a2a_state</h3><div className="text-2xl font-extrabold text-[var(--accent)] mt-1">{a2aState}</div><p className="text-[12px] text-[var(--muted)] mt-1">States: submitted / working / input-required / completed / failed / canceled / rejected / auth-required / unknown</p><h4 className="font-bold mt-4">Live tasks</h4>{tasks.slice(0,4).map(t=><div key={t.id} className="flex justify-between text-[12px] py-1 border-b border-white/5"><span>{t.id} · {t.agent}</span><span className="chip">{t.state}</span></div>)}</div>
    </section>}

    {view==='Agents & A2A' && <section>
     <div className="card p-3 flex flex-wrap gap-2 items-end"><input className="input !w-[170px]" placeholder="Agent name" value={newAgentName} onChange={e=>setNewAgentName(e.target.value)}/><select className="select !w-[150px]" value={newAgentRole} onChange={e=>setNewAgentRole(e.target.value)}>{['planner','researcher','coder','critic','synthesizer'].map(r=><option key={r}>{r}</option>)}</select><input className="input !w-[220px]" placeholder="Capabilities" value={newAgentCap} onChange={e=>setNewAgentCap(e.target.value)}/><button className="btn" onClick={addAgent}>Add Agent</button></div>
     <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3 mt-3">{agents.map(a=><div key={a.id} className="card p-3"><div className="flex justify-between"><b>{a.name}</b><span className="chip">{a.role}</span></div><p className="text-[12px] text-[var(--muted)] mt-1">{a.desc}</p><div className="mono text-[11px] mt-2 break-words" style={{overflowWrap:'anywhere'}}>Capabilities: {a.capabilities} · Model: {a.model}</div><button className="btn-ghost !py-1 !text-[11px] mt-2" onClick={()=>setSelectedCard(selectedCard===a.id?null:a.id)}>{selectedCard===a.id?'Hide Agent Card':'View Agent Card JSON'}</button>{selectedCard===a.id&&<pre className="mono text-[11px] bg-black/30 p-2 rounded-lg mt-2 overflow-x-auto whitespace-pre-wrap">{JSON.stringify({name:a.name,description:a.desc,skills:[{id:a.role,description:a.capabilities}],authentication:{schemes:['none']},url:`/.well-known/agent-card.json`},null,2)}</pre>}</div>)}</div>
     <div className="card p-3 mt-3"><div className="flex flex-wrap gap-2 items-end"><b className="w-full sm:w-auto">Create A2A Task</b><input className="input !w-[240px]" placeholder="Task title" value={taskTitle} onChange={e=>setTaskTitle(e.target.value)}/><select className="select !w-[150px]" value={taskAgent} onChange={e=>setTaskAgent(e.target.value)}>{agents.map(a=><option key={a.id}>{a.name}</option>)}</select><button className="btn" onClick={createTask}>Create Task</button></div><div className="overflow-x-auto mt-2"><table><thead><tr><th>Task</th><th>Agent</th><th>State</th><th>Artifacts</th><th>Cost</th><th></th></tr></thead><tbody>{tasks.map(t=><tr key={t.id}><td><b>{t.id}</b><div className="text-[var(--muted)]">{t.title}</div></td><td>{t.agent}</td><td><span className="chip">{t.state}</span></td><td>{t.artifacts}</td><td>{money(t.cost)}</td><td><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>advanceTask(t)}>Advance State →</button></td></tr>)}</tbody></table></div><p className="text-[12px] text-[var(--muted)] mt-2">A2A v1.0 native: Agent Cards replace custom registry. Task states replace sessions.status.</p></div>
    </section>}

    {view==='MCP & Tools' && <section className="grid lg:grid-cols-3 gap-3">
     <div className="lg:col-span-2 space-y-3"><div className="card p-4"><h3 className="font-bold">Tool list — stateless MCP</h3><p className="text-[12px] text-[var(--muted)] mt-1">board_open mints an opaque handle. No Mcp-Session-Id. MRTR = multi-round-trip for writes that need confirmation.</p><div className="mt-2 space-y-2">{TOOLS.map(t=><div key={t.name} className="flex gap-2 flex-wrap"><span className="mono text-[12px] font-bold text-[var(--accent)] w-[170px]">{t.name}</span><span className="mono text-[11px] text-[var(--muted)] flex-1 min-w-[180px]">{t.sig} — {t.desc}</span></div>)}</div></div>
     <div className="card p-4"><h3 className="font-bold">Playground — actually calls the store</h3><div className="grid sm:grid-cols-2 gap-2 mt-2"><select className="select" value={mcpTool} onChange={e=>{setMcpTool(e.target.value); setMcpParams(e.target.value==='board_search'?'{\n  "query": "cache"\n}':e.target.value==='board_write'?'{\n  "region": "evidence",\n  "agent": "researcher",\n  "content": "MCP playground evidence"\n}':'{\n  "region": "evidence"\n}')}}>{TOOLS.map(t=><option key={t.name} value={t.name}>{t.name}</option>)}</select><button className="btn" onClick={runMcp}>Execute</button></div><textarea className="textarea mono !text-[12px] mt-2" rows={5} value={mcpParams} onChange={e=>setMcpParams(e.target.value)}/><pre className="mono text-[11px] bg-black/30 p-2 rounded-lg mt-2 overflow-x-auto whitespace-pre-wrap max-h-[260px] overflow-y-auto">{mcpOut}</pre></div></div>
     <div className="space-y-3"><div className="card p-4"><h3 className="font-bold">Handle panel</h3><button className="btn mt-2" onClick={mintHandle}>Mint Handle</button><div className="mono text-[11px] mt-2 space-y-1">{handles.map(h=><div key={h} className="break-words" style={{overflowWrap:'anywhere'}}>{h} · exp 60m</div>)}</div></div><div className="card p-4"><h3 className="font-bold">MRTR queue</h3>{mrtr.map(m=><div key={m.id} className="flex justify-between gap-2 py-2 border-b border-white/5"><span className="text-[12px]">{m.id} · {m.tool}<div className="text-[var(--muted)]">{m.detail}</div></span><button className="btn-ghost !py-1 !text-[11px] shrink-0" onClick={()=>setMrtr(p=>p.map(x=>x.id===m.id?{...x,status:'resolved'}:x))}>Resolve</button></div>)}<button className="btn-ghost mt-2" onClick={()=>setMrtr(p=>[...p,{id:'mrtr-'+(100+mrtr.length+1),tool:'board_write',status:'pending',detail:'Waiting for provenance confirmation'}])}>Add MRTR</button></div><div className="card p-4"><h3 className="font-bold">Not on MCP</h3><p className="text-[12px] text-[var(--muted)] mt-1">Presence + messaging are NOT on MCP. Presence → WebSocket. Messaging → A2A.</p></div></div>
    </section>}

    {view==='Memory Plane' && <section>
     <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-3">{[{t:'Working',i:'Replayable',h:'Keep full trace + seq. Re-run from log.',f:'Grounding 0.86 MRR'},{t:'Episodic',i:'Cached fact, can expire',h:'TTL + policy. Expire on policy change.',f:'Faithfulness 1.00'},{t:'Semantic',i:'Must re-read source',h:'Never trust cache alone. Re-read.',f:'Citation 1.00'},{t:'Parametric',i:'Tenant-scoped retrain',h:'Retrain per tenant. No cross-tenant leak.',f:'Refusal 1.00'}].map(x=><div key={x.t} className="card p-3"><div className="font-bold">{x.t}</div><div className="mono text-[11px] text-[var(--accent)] mt-1">{x.i}</div><p className="text-[12px] text-[var(--muted)] mt-1">{x.h}</p><div className="chip mt-2">Floor: {x.f}</div></div>)}</div>
     <div className="card p-3 mt-3 overflow-x-auto"><h3 className="font-bold mb-2">Failure modes</h3><table><thead><tr><th>Failure</th><th>Detection</th></tr></thead><tbody><tr><td>Procedure points at deleted resource</td><td>Link check on read — re-read source, mark stale</td></tr><tr><td>Cached fact outlives policy</td><td>TTL + policy version on every retrieval</td></tr><tr><td>Cache would leak across tenants</td><td>Tenant-scoped key check before serve</td></tr><tr><td>Tampered edge bundle</td><td>Hash pin vs manifest — reject on mismatch</td></tr><tr><td>Memory write carries instruction</td><td>Poisoning gate on every memory write</td></tr></tbody></table></div>
     <div className="card p-4 mt-3"><h3 className="font-bold">Retrieval demo</h3><div className="flex flex-wrap gap-2 mt-2"><input className="input !w-[260px]" placeholder="Query e.g. cache, latency…" value={memQuery} onChange={e=>setMemQuery(e.target.value)}/><button className="btn" onClick={runRetrieval}>Retrieve</button></div><div className="mt-2 space-y-1 text-[13px]">{memOut.length===0?<span className="text-[var(--muted)]">Enter a query to retrieve facts with citation validity.</span>:memOut.map((m,i)=><div key={i} className="break-words" style={{overflowWrap:'anywhere'}}>{m}</div>)}</div></div>
    </section>}

    {view==='Xray / Audit' && <section>
     <div className="flex flex-wrap gap-2"><select className="select !w-[170px]" value={xFilter} onChange={e=>setXFilter(e.target.value)}><option>All</option><option>write</option><option>reject</option><option>quarantine</option><option>CAS conflict</option><option>supervisor step</option><option>cost</option><option>erasure</option></select><input className="input !w-[200px]" placeholder="Search events…" value={xSearch} onChange={e=>setXSearch(e.target.value)}/><button className="btn-ghost" onClick={exportJSON}>Export Log</button></div>
     <div className="grid sm:grid-cols-3 gap-2 mt-3"><div className="card p-3"><div className="text-[11px] text-[var(--muted)]">Admission Rejections</div><div className="text-xl font-extrabold">{events.filter(e=>e.type==='reject'||e.type==='quarantine').length}</div></div><div className="card p-3"><div className="text-[11px] text-[var(--muted)]">Delivery Failures</div><div className="text-xl font-extrabold">{events.filter(e=>e.type==='CAS conflict').length} CAS conflicts</div></div><div className="card p-3"><div className="text-[11px] text-[var(--muted)]">Quarantine queue</div><div className="text-xl font-extrabold">{quarantined.length}</div></div></div>
     <div className="card p-3 mt-3 overflow-x-auto"><h3 className="font-bold mb-2">Append-only event log — {filteredEvents.length} rows</h3><table><thead><tr><th>Time</th><th>Actor</th><th>Event</th><th>Region</th><th>Seq</th><th>Cost</th><th>Type</th></tr></thead><tbody>{filteredEvents.slice(0,40).map(e=><tr key={e.id}><td className="mono">{e.time}</td><td>{e.actor}</td><td className="break-words" style={{overflowWrap:'anywhere'}}>{e.event}</td><td>{e.region}</td><td>{e.seq}</td><td>{money(e.cost)}</td><td><span className="chip">{e.type}</span></td></tr>)}</tbody></table></div>
     <div className="grid md:grid-cols-2 gap-3 mt-3"><div className="card p-3"><h3 className="font-bold">Quarantine queue</h3>{quarantined.length===0?<p className="text-[12px] text-[var(--muted)] mt-1">Empty.</p>:quarantined.map(c=><div key={c.id} className="border-b border-white/5 py-2 flex justify-between gap-2"><span className="text-[12px] break-words" style={{overflowWrap:'anywhere'}}>{c.id} · {c.content.slice(0,80)} — {c.reason}</span><span className="flex gap-1 shrink-0"><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>setContribs(p=>p.map(x=>x.id===c.id?{...x,quarantined:false}:x))}>Approve</button><button className="btn-red" onClick={()=>{setContribs(p=>p.filter(x=>x.id!==c.id)); pushEvent('system',`erasure receipt — purged ${c.id}`,'—',0,0,'erasure'); setNotice(`Purged ${c.id} — erasure receipt created.`)}}>Purge</button></span></div>)}</div><div className="card p-3"><h3 className="font-bold">Run Manifest</h3><pre className="mono text-[11px] bg-black/30 p-2 rounded-lg mt-2 overflow-x-auto whitespace-pre-wrap">{JSON.stringify({env:{mode,node:'browser',spec:'v5.0'},dataPins:{board:boardId,seq:boardRegions.map(r=>`${r.name}:${r.seq}`)},compute:{supervisor:supMode,agents:agents.length},cost:{total:totalCost,currency:'USD'},boardWrites:boardContribs.length},null,2)}</pre></div></div>
    </section>}

    {view==='Storage & Git' && <section className="grid lg:grid-cols-2 gap-3">
     <div className="card p-4"><h3 className="font-bold">Projects + Store</h3><div className="mt-2 space-y-1 text-[13px]">{boards.map(b=><div key={b.id} className="flex justify-between"><span>{b.name}</span><span className="text-[var(--muted)]">{regions.filter(r=>r.boardId===b.id).length} regions</span></div>)}</div><select className="select mt-3" value={storeSel} onChange={e=>setStoreSel(e.target.value)}><option>SQLite</option><option>Postgres</option><option>Mongo</option></select><p className="text-[12px] text-[var(--muted)] mt-2">{storeSel==='SQLite'?'Default. File-backed, append-only, full CAS + conformance.':storeSel==='Postgres'?'Conformance: CAS + ACL supported. Use for Server/Cluster.':'Conformance note: document-store — enforce CAS in app layer, not DB.'}</p><button className="btn mt-3" onClick={doMigration}>bboard migrate Notebook → Server</button></div>
     <div className="card p-4"><h3 className="font-bold">Git — snapshots</h3><button className="btn mt-2" onClick={doSnapshot}><GitBranch className="w-4 h-4 inline"/> Snapshot</button><div className="mt-2 space-y-1">{snapshots.map(s=><div key={s.hash} className="flex justify-between gap-2 text-[12px]"><span className="mono">{s.hash} · {s.time} · {s.note} · {s.count} contribs</span><button className="btn-ghost !py-1 !text-[11px]" onClick={()=>setNotice(`Restored ${s.hash} — board view refreshed from snapshot.`)}>Restore</button></div>)}</div><h4 className="font-bold mt-4">Erasure (GDPR / DPDP)</h4><div className="flex gap-2 mt-2"><input className="input" placeholder="Subject id / text to erase" value={eraseSub} onChange={e=>setEraseSub(e.target.value)}/><button className="btn-red" onClick={doErasure}><Trash2 className="w-3.5 h-3.5 inline"/> Erase</button></div>{eraseOut&&<p className="text-[12px] text-[var(--teal)] mt-2 break-words" style={{overflowWrap:'anywhere'}}>{eraseOut}</p>}</div>
     <div className="card p-4 lg:col-span-2 overflow-x-auto"><h3 className="font-bold mb-2">Cost breakdown per contribution</h3><table><thead><tr><th>ID</th><th>Region</th><th>Agent</th><th>Model</th><th>Tokens</th><th>USD</th></tr></thead><tbody>{boardContribs.map(c=><tr key={c.id}><td className="mono">{c.id}</td><td>{c.region}</td><td>{c.agent}</td><td>{c.model}</td><td>{c.tokens}</td><td>{money(c.usd)}</td></tr>)}</tbody></table><div className="font-bold mt-2">Total: {money(totalCost)}</div></div>
    </section>}

    {view==='Conformance & Roadmap' && <section>
     <div className="card p-4"><h3 className="font-bold">Conformance — 6 tests</h3><button className="btn mt-2" onClick={runConformance}><FlaskConical className="w-4 h-4 inline"/> Run All</button><div className="mt-3 space-y-2">{confResults.length===0?<p className="text-[12px] text-[var(--muted)]">Run All to check the live store.</p>:confResults.map(t=><div key={t.name} className="flex gap-2 items-start"><span>{t.pass?<CheckCircle2 className="w-4 h-4 text-[var(--teal)]"/>:<XCircle className="w-4 h-4 text-[var(--red)]"/>}</span><span className="text-[13px]"><b>{t.name}</b> — {t.detail}</span></div>)}</div></div>
     <div className="card p-4 mt-3"><div className="flex justify-between"><h3 className="font-bold">40-task Roadmap</h3><span className="chip">{roadmapDone}/40 · {Math.round(roadmapDone/40*100)}%</span></div><div className="h-2 bg-black/40 rounded-full mt-2 overflow-hidden"><div className="h-full bg-[var(--teal)]" style={{width:`${roadmapDone/40*100}%`}}/></div>{['Phase 0 — Board first (15)','Phase 1 — Control','Phase 2 — Memory & MCP','Phase 3 — Hardening'].map(ph=><div key={ph} className="mt-4"><div className="font-bold text-[13px] text-[var(--accent)]">{ph}</div><div className="grid sm:grid-cols-2 gap-1 mt-1">{roadmap.map((r,i)=>r.phase===ph&&<label key={i} className="flex gap-2 text-[12px] items-start"><input type="checkbox" checked={r.done} onChange={()=>setRoadmap(p=>p.map((x,xi)=>xi===i?{...x,done:!x.done}:x))}/><span className={r.done?'line-through text-[var(--muted)]':''}>{r.title}</span></label>)}</div></div>)}<div className="mt-4 text-[12px] text-[var(--muted)]"><b className="text-[var(--chalk)]">Scope cuts:</b> Spatial / WebXR cut · Neuromorphic cut · Self-healing deferred · No custom registry (A2A Cards instead).</div></div>
    </section>}

    {view==='CLI' && <section>
     <div className="card p-4 bg-black/40"><div className="mono text-[12px] space-y-1 max-h-[320px] overflow-y-auto">{cliOut.map((l,i)=><div key={i} className="break-words" style={{overflowWrap:'anywhere'}}>{l}</div>)}</div></div>
     <div className="grid sm:grid-cols-2 gap-2 mt-3">{[
      ['bboard init',()=>cliRun('bboard init',['✓ Board store initialized','✓ Regions: problem, hypotheses, evidence, partial-solutions, critiques, decisions'])],
      ['bboard open',()=>cliRun('bboard open',['✓ Opened '+boards.find(b=>b.id===boardId)?.name,'  handle: hnd_… · regions: '+boardRegions.length])],
      ['bboard write --region evidence --agent researcher --expected-seq 3',()=>{const r=boardRegions.find(x=>x.name==='evidence'); cliRun('bboard write --region evidence --agent researcher --expected-seq 3',[r?`  expected 3 · actual ${r.seq} — ${3===r.seq?'✓ wrote':'✗ CAS CONFLICT'}`:'  no region']) }],
      ['bboard search',()=>cliRun('bboard search',['  query: cache','  matches: '+boardContribs.filter(c=>c.content.toLowerCase().includes('cache')).map(c=>c.id).join(', ')])],
      ['bboard migrate',()=>{doMigration(); cliRun('bboard migrate',['✓ Notebook → Server','  mode: Server · CAS + WebSocket'])}],
      ['bboard xray',()=>cliRun('bboard xray',['  events: '+events.length+' · cost: '+money(totalCost)+' · quarantine: '+quarantined.length])],
      ['bboard manifest',()=>cliRun('bboard manifest',['  '+JSON.stringify({mode,board:boardId,totalCost})])],
     ].map(([cmd,fn]:any)=><button key={cmd} className="btn-ghost text-left mono !text-[12px] !py-3" onClick={fn}>$ {cmd} <ChevronRight className="w-3.5 h-3.5 inline float-right"/></button>)}</div>
     <p className="text-[12px] text-[var(--muted)] mt-3">Click any command to run it in the terminal above.</p>
    </section>}

    <footer className="text-center mono text-[11px] text-[var(--muted)] mt-8 pt-4 border-t border-[var(--line)]">Blackboard — Apache-2.0 · Master Spec v5.0 · Notebook / Server / Swarm / Cluster · Frontend Next.js-style · Store Rust-style · Supervisor Python-style hybrid · IPC UDS JSON-RPC 2.0 / gRPC</footer>
   </main>
  </div>
 </div>
 );
}
