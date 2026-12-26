import {useEffect, useState} from "react";
import {api, type Me} from "./api";

type Receipt = {payload: Record<string, unknown>; sha256: string; signature: string; signing: string};
type Approval = {id:string;state:string;request: {requester_id:number;expires_at:number;binding: Record<string, unknown>};request_sha256:string;receipt:Receipt|null};
type Catalog = {catalog:{id:string;scope:string;fixture:{sha256:string;content:string};policy:Record<string,unknown>};catalog_sha256:string;runtime_pin:Record<string,unknown>|null;requests:Approval[];executionEnabled:false};
type Scope = {id:string;title:string;scope:string;status:string;authorized:boolean;policy:{state:string}|null};

export function ExecutionAuthorization({me}:{me:Me}) {
  const [data,setData]=useState<Catalog|null>(null);
  const [scopes,setScopes]=useState<Scope[]>([]);
  const [challenge,setChallenge]=useState("");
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
  const active=data?.requests.find(r=>r.id===review);
  const candidates=scopes.filter(s=>s.status==="live"&&s.authorized&&s.scope===data?.catalog.scope&&s.policy?.state==="approved");
  return <section>
    <h2>Workload authorization preflight</h2>
    <p>Signed governance approval only. An approved request cannot launch a workload.</p>
    {error&&<p className="error" role="alert">{error}</p>}
    {msg&&<p className="notice" role="status">{msg}</p>}
    {!data?<p>Loading authorization catalog…</p>:<>
      <p><strong>Fixed educational fixture:</strong> {data.catalog.id}</p>
      <p>Scope: <code>{data.catalog.scope}</code> (reserved, no network access intended).</p>
      <details><summary>Review immutable fixture and requested limits</summary>
        <p>Catalog digest: <code style={{overflowWrap:"anywhere"}}>{data.catalog_sha256}</code></p>
        <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(data.catalog,null,2)}</pre>
        {data.runtime_pin&&<pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(data.runtime_pin,null,2)}</pre>}
      </details>
      {!data.runtime_pin&&<p className="notice">An independent runtime key and tenant project pin must be configured before requesting approval.</p>}
      {data.runtime_pin&&me.role==="sponsor"&&<form onSubmit={e=>{e.preventDefault();void act("request",{challenge_id:challenge,catalog_sha256:data.catalog_sha256,mfa_code:code},"Signed request recorded; awaiting a judge.");}}>
        <label className="field"><span>Approved educational challenge</span><select value={challenge} onChange={e=>setChallenge(e.target.value)} required>
          <option value="">Select challenge</option>{candidates.map(c=><option key={c.id} value={c.id}>{c.title} ({c.id})</option>)}
        </select></label>
        {!candidates.length&&<p>No live approved challenge for this fixture scope.</p>}
        <label className="field"><span>Fresh authenticator code</span><input value={code} onChange={e=>setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required/></label>
        <button className="primary" disabled={busy||!challenge}>Request signed preflight approval</button>
      </form>}
      {data.runtime_pin&&me.role==="judge"&&<form onSubmit={e=>{e.preventDefault();if(active)void act("approve",{id:active.id,request_sha256:active.request_sha256,mfa_code:code},"Signed authorization recorded. Execution remains disabled.");}}>
        <label className="field"><span>Pending tenant request</span><select value={review} onChange={e=>setReview(e.target.value)} required>
          <option value="">Select request</option>{data.requests.filter(r=>r.state==="pending").map(r=><option key={r.id} value={r.id}>{r.id}</option>)}
        </select></label>
        {active&&active.state==="pending"&&<><p>Review exact request digest: <code style={{overflowWrap:"anywhere"}}>{active.request_sha256}</code></p>
          <pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(active.request,null,2)}</pre>
          <label className="field"><span>Fresh authenticator code</span><input value={code} onChange={e=>setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required/></label>
          <button className="primary" disabled={busy}>Approve reviewed request</button></>}
      </form>}
      <h3>Tenant approval records</h3>
      {!data.requests.length&&<p>No authorization requests recorded.</p>}
      <ul>{data.requests.map(r=><li key={r.id}><b>{r.state}</b> · <code style={{overflowWrap:"anywhere"}}>{r.id}</code>
        <details><summary>Signed record and scope</summary><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(r,null,2)}</pre></details>
        {r.state==="approved"&&r.receipt&&<button disabled={busy} onClick={()=>void act("validate",{id:r.id,receipt_sha256:r.receipt!.sha256},"Current authorization verified; no execution authorized.")}>Verify current approval</button>}
        {["pending","approved"].includes(r.state)&&["sponsor","judge"].includes(me.role)&&<button disabled={busy} onClick={()=>void act("revoke",{id:r.id},"Local approval revoked.")}>Revoke preflight approval</button>}
      </li>)}</ul>
    </>}
  </section>;
}
