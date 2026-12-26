import {useEffect, useState} from "react";
import {api, type Me} from "./api";

type Receipt = {payload: Record<string, unknown>; sha256: string; signature: string; signing: string};
type Approval = {id:string;state:string;legacy:boolean;request: {requester_id:number;expires_at:number;binding: Record<string, unknown>};request_sha256:string;receipt:Receipt|null};
type Workload = {id:string;name:string;description:string;source_digest:string;files:{path:string;sha256:string}[];network:string;capabilities:string[];budget_seconds:number};
type Catalog = {catalog:{schema:string;workloads:Workload[]};scope:string;catalog_sha256:string;policies:Record<string,Record<string,unknown>>;policy_sha256:Record<string,string>;runtime_pin:Record<string,unknown>|null;requests:Approval[];executionEnabled:false};
type Scope = {id:string;title:string;scope:string;status:string;authorized:boolean;policy:{state:string}|null};

export function ExecutionAuthorization({me}:{me:Me}) {
  const [data,setData]=useState<Catalog|null>(null);
  const [scopes,setScopes]=useState<Scope[]>([]);
  const [challenge,setChallenge]=useState("");
  const [workload,setWorkload]=useState("");
  const [review,setReview]=useState("");
  const [code,setCode]=useState("");
  const [msg,setMsg]=useState("");
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  async function refresh(){
    const [c,s]=await Promise.all([api<Catalog>("/execution-authorization"),api<{challenges:Scope[]}>("/scopeguard")]);
    setData(c);setScopes(s.challenges);
  }
  useEffect(()=>{void refresh().catch(e=>setError(e instanceof Error?e.message:"Authorization unavailable"));},[]);
  async function act(path:string,body:Record<string,unknown>,label:string){
    setBusy(true);setError("");setMsg("");
    try{await api("/execution-authorization/"+path,body);setMsg(label);await refresh();}
    catch(e){setError(e instanceof Error?e.message:"Request rejected");}
    finally{setCode("");setBusy(false);}
  }
  const active=data?.requests.find(r=>r.id===review&&!r.legacy);
  const selected=data?.catalog.workloads.find(w=>w.id===workload);
  const candidates=scopes.filter(s=>s.status==="live"&&s.authorized&&s.scope===data?.scope&&s.policy?.state==="approved");
  return <section>
    <h2>Workload authorization preflight</h2>
    <p>Signed governance approval only. An approved request cannot launch a workload.</p>
    {error&&<p className="error" role="alert">{error}</p>}
    {msg&&<p className="notice" role="status">{msg}</p>}
    {!data?<p>Loading authorization catalog…</p>:<>
      <p><strong>Pinned educational catalog:</strong> {data.catalog.workloads.length} local fixtures. No external targets.</p>
      <p>Scope: <code>{data.scope}</code> (reserved, no network access intended).</p>
      <details><summary>Review pinned catalog and runtime identity</summary>
        <p>Catalog digest: <code style={{overflowWrap:"anywhere"}}>{data.catalog_sha256}</code></p>
        <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(data.catalog,null,2)}</pre>
        {data.runtime_pin&&<pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(data.runtime_pin,null,2)}</pre>}
      </details>
      {!data.runtime_pin&&<p className="notice">An independent runtime key and tenant project pin must be configured before requesting approval.</p>}
      {data.runtime_pin&&me.role==="sponsor"&&<form onSubmit={e=>{e.preventDefault();if(selected)void act("request",{challenge_id:challenge,workload_id:selected.id,catalog_sha256:data.catalog_sha256,source_digest:selected.source_digest,execution_policy_sha256:data.policy_sha256[selected.id],mfa_code:code},"Signed request recorded; awaiting a judge.");}}>
        <label className="field"><span>Educational workload</span><select value={workload} onChange={e=>setWorkload(e.target.value)} required>
          <option value="">Select pinned workload</option>{data.catalog.workloads.map(w=><option key={w.id} value={w.id}>{w.name}</option>)}
        </select></label>
        {selected&&<div>
          <p>{selected.description}</p>
          <p>Source digest: <code style={{overflowWrap:"anywhere"}}>{selected.source_digest}</code></p>
          <p>{selected.files.length} pinned source file(s). Network: {selected.network}. Catalog budget ceiling: {selected.budget_seconds}s.</p>
          <details><summary>Review source files and requested containment limits</summary>
            <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify({files:selected.files,policy:data.policies[selected.id],policy_sha256:data.policy_sha256[selected.id]},null,2)}</pre>
          </details>
        </div>}
        <label className="field"><span>Approved educational challenge</span><select value={challenge} onChange={e=>setChallenge(e.target.value)} required>
          <option value="">Select challenge</option>{candidates.map(c=><option key={c.id} value={c.id}>{c.title} ({c.id})</option>)}
        </select></label>
        {!candidates.length&&<p>No live approved challenge for this fixture scope.</p>}
        <label className="field"><span>Fresh authenticator code</span><input value={code} onChange={e=>setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required/></label>
        <button className="primary" disabled={busy||!challenge||!selected}>Request signed preflight approval</button>
      </form>}
      {data.runtime_pin&&me.role==="judge"&&<form onSubmit={e=>{e.preventDefault();if(active)void act("approve",{id:active.id,request_sha256:active.request_sha256,mfa_code:code},"Signed authorization recorded. Execution remains disabled.");}}>
        <label className="field"><span>Pending tenant request</span><select value={review} onChange={e=>setReview(e.target.value)} required>
          <option value="">Select request</option>{data.requests.filter(r=>r.state==="pending"&&!r.legacy).map(r=><option key={r.id} value={r.id}>{r.id}</option>)}
        </select></label>
        {active&&active.state==="pending"&&<><p>Review exact request digest: <code style={{overflowWrap:"anywhere"}}>{active.request_sha256}</code></p>
          <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(active.request,null,2)}</pre>
          <label className="field"><span>Fresh authenticator code</span><input value={code} onChange={e=>setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required/></label>
          <button className="primary" disabled={busy}>Approve reviewed request</button></>}
      </form>}
      <h3>Tenant approval records</h3>
      {!data.requests.length&&<p>No authorization requests recorded.</p>}
      <ul>{data.requests.map(r=><li key={r.id}><b>{r.state}</b>{r.legacy&&<span> · Historical RC23 approval; request again using the current catalog.</span>} · <code style={{overflowWrap:"anywhere"}}>{r.id}</code>
        <details><summary>Signed record and scope</summary><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(r,null,2)}</pre></details>
        {r.state==="approved"&&!r.legacy&&r.receipt&&<button disabled={busy} onClick={()=>void act("validate",{id:r.id,receipt_sha256:r.receipt!.sha256},"Current authorization verified; no execution authorized.")}>Verify current approval</button>}
        {["pending","approved"].includes(r.state)&&["sponsor","judge"].includes(me.role)&&<button disabled={busy} onClick={()=>void act("revoke",{id:r.id},"Local approval revoked.")}>Revoke preflight approval</button>}
      </li>)}</ul>
    </>}
  </section>;
}
