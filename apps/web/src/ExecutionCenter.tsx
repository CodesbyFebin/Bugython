import { useState, useEffect } from "react";
import { api, type Me } from "./api";
import {ExecutionAuthorization} from "./ExecutionAuthorization";
type Job = {id:string;state:string;commit:string;receiptStatus:string;outcome:string|null};
type HistoricalJob = {id:number; challenge_id:string; state:string; commit_ref:string; historical_verified:boolean; assurance:string};
type Status = {status:string;executionEnabled:false;tasks:Job[];assurance?:string};
export function ExecutionCenter({me}:{me:Me}) {
  const [data,setData]=useState<Status|null>(null);
  const [history,setHistory]=useState<HistoricalJob[]>([]);
  const [historyError,setHistoryError]=useState("");
  const [failure,setFailure]=useState("");
  const [busy,setBusy]=useState(false);
  async function refresh(){
    setBusy(true);setFailure("");setData(null);
    try {setData(await api<Status>("/execution-center"));}
    catch(e){setFailure(e instanceof Error?e.message:"Runtime unavailable");}
    finally{setBusy(false);}
    try {setHistory((await api<{jobs:HistoricalJob[]}>("/exec/jobs")).jobs);setHistoryError("");}
    catch(e){setHistory([]);setHistoryError(e instanceof Error?e.message:"Historical records unavailable");}
  }
  useEffect(()=>{void refresh();},[]);
  return <section>
    <h1>HackaSandbox execution center</h1>
    <p className="muted">Sovereign execution infrastructure · read-only integration</p>
    <div className="row"><button className="primary" disabled={busy} onClick={refresh}>Refresh runtime status</button></div>
    <p role="status">{busy?"Connecting…":data?.status??""}</p>
    {failure&&<p role="alert" className="error">{failure}</p>}
    <p className="notice">Execution disabled pending authorization and isolation qualification.</p>
    {data?.assurance&&<p>{data.assurance}</p>}
    {data?.status==="connected"&&<><h2>Tenant jobs</h2>{data.tasks.length===0?<p>No jobs recorded.</p>:<ul>{data.tasks.map(t=><li key={t.id}><code>{t.id}</code> · {t.state} · {t.receiptStatus} · {t.outcome?`Worker-reported: ${t.outcome}`:"No verified artifact evidence"}</li>)}</ul>}</>}
    <ExecutionAuthorization me={me}/>
    <h2>Historical execution records</h2>
    {historyError&&<p role="alert">{historyError}</p>}
    {!history.length&&!historyError&&<p>No historical jobs recorded.</p>}
    <ul>{history.map(j=><li key={j.id}>#{j.id} · {j.challenge_id} · {j.state} · {j.commit_ref} · {j.assurance}</li>)}</ul>
  </section>;
}
