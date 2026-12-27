"""Tenant-scoped Blackboard collaboration API.

All writes are authenticated, persisted and appended to an append-only hash chain.
No seeded demo records or model-provider claims are created by this module.
"""
import hashlib
import hmac
import math
import json
import time
import uuid

import app

SCHEMA = """
CREATE TABLE IF NOT EXISTS bb_boards(
 id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, name TEXT NOT NULL, description TEXT NOT NULL,
 owner_id INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_members(
 board_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL,
 created DOUBLE PRECISION NOT NULL, PRIMARY KEY(board_id,user_id));
CREATE TABLE IF NOT EXISTS bb_regions(
 id INTEGER PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 premise TEXT NOT NULL, seq INTEGER NOT NULL DEFAULT 0, acl TEXT NOT NULL,
 created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_contributions(
 id TEXT PRIMARY KEY, board_id INTEGER NOT NULL, region_id INTEGER NOT NULL, tenant TEXT NOT NULL,
 author_id INTEGER NOT NULL, agent TEXT NOT NULL, content TEXT NOT NULL, source TEXT NOT NULL,
 model TEXT NOT NULL, tokens INTEGER NOT NULL DEFAULT 0, cost_usd REAL NOT NULL DEFAULT 0,
 supersedes TEXT, state TEXT NOT NULL DEFAULT 'active', reason TEXT, created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_tasks(
 id TEXT PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, title TEXT NOT NULL,
 description TEXT NOT NULL, assignee TEXT NOT NULL, state TEXT NOT NULL, created_by INTEGER NOT NULL,
 created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_events(
 id INTEGER PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, seq INTEGER NOT NULL,
 prev_hash TEXT NOT NULL, hash TEXT NOT NULL, actor_id INTEGER NOT NULL, event TEXT NOT NULL,
 detail TEXT NOT NULL, created DOUBLE PRECISION NOT NULL, UNIQUE(board_id,seq));
CREATE INDEX IF NOT EXISTS bb_boards_tenant ON bb_boards(tenant,updated);
CREATE INDEX IF NOT EXISTS bb_regions_board ON bb_regions(board_id,id);
CREATE INDEX IF NOT EXISTS bb_contribs_region ON bb_contributions(board_id,region_id,created);
CREATE INDEX IF NOT EXISTS bb_tasks_board ON bb_tasks(board_id,created);
CREATE INDEX IF NOT EXISTS bb_events_board ON bb_events(board_id,seq);
CREATE TABLE IF NOT EXISTS bb_snapshots(id INTEGER PRIMARY KEY,board_id INTEGER NOT NULL,tenant TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,created_by INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_task_leases(task_id TEXT PRIMARY KEY,tenant TEXT NOT NULL,owner_id INTEGER NOT NULL,token_hash TEXT NOT NULL,expires DOUBLE PRECISION NOT NULL,epoch INTEGER NOT NULL,updated DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS bb_snapshots_board ON bb_snapshots(board_id,created);
CREATE TABLE IF NOT EXISTS bb_agents(
 id TEXT PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 role TEXT NOT NULL, model TEXT NOT NULL, mode TEXT NOT NULL, capabilities TEXT NOT NULL,
 state TEXT NOT NULL, created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL,
 updated DOUBLE PRECISION NOT NULL, UNIQUE(board_id,name));
CREATE TABLE IF NOT EXISTS bb_tools(
 id TEXT PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 description TEXT NOT NULL, input_schema TEXT NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL,
 reason TEXT, created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL,
 UNIQUE(board_id,name));
CREATE TABLE IF NOT EXISTS bb_handoffs(
 id TEXT PRIMARY KEY, board_id INTEGER NOT NULL, tenant TEXT NOT NULL, from_agent TEXT NOT NULL,
 to_agent TEXT NOT NULL, task_id TEXT, message TEXT NOT NULL, state TEXT NOT NULL,
 created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS bb_agents_board ON bb_agents(board_id,created);
CREATE INDEX IF NOT EXISTS bb_tools_board ON bb_tools(board_id,created);
CREATE INDEX IF NOT EXISTS bb_handoffs_board ON bb_handoffs(board_id,created);
"""

def _ensure(store):
    if getattr(store, "_bb_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._bb_ready = True

def _row(r):
    return dict(r) if r else None

def _board(store, user, bid, write=False):
    _ensure(store)
    row = store.db.execute("SELECT * FROM bb_boards WHERE id=? AND tenant=?", (bid,user["tenant"])).fetchone()
    if not row:
        raise ValueError("unknown board")
    member = store.db.execute("SELECT role FROM bb_members WHERE board_id=? AND user_id=?", (bid,user["id"])).fetchone()
    if user["role"] != "admin" and not member:
        raise PermissionError("board membership required")
    if write and user["role"] != "admin" and member["role"] not in ("owner","editor"):
        raise PermissionError("board editor role required")
    return dict(row), dict(member) if member else {"role":"admin"}

def _event(store, user, bid, event, detail):
    store.db.execute("SELECT id FROM bb_boards WHERE id=?"+store.fu(),(bid,)).fetchone()
    last=store.db.execute("SELECT seq,hash FROM bb_events WHERE board_id=? ORDER BY seq DESC LIMIT 1",(bid,)).fetchone()
    seq=(last["seq"]+1) if last else 1
    prev=last["hash"] if last else "GENESIS"
    body={"board_id":bid,"seq":seq,"prev":prev,"actor_id":user["id"],"event":event,"detail":detail}
    digest=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    store.db.execute("INSERT INTO bb_events(board_id,tenant,seq,prev_hash,hash,actor_id,event,detail,created) VALUES(?,?,?,?,?,?,?,?,?)",
        (bid,user["tenant"],seq,prev,digest,user["id"],event,detail,time.time()))
    return {"seq":seq,"hash":digest,"prev":prev,"event":event,"detail":detail}

def _audit(store,user,bid,event,detail):
    with store.db:
        ev=_event(store,user,bid,event,detail)
        store.db.execute("UPDATE bb_boards SET updated=? WHERE id=?",(time.time(),bid))
    return ev

def _board_payload(store,b):
    members=store.db.execute("SELECT user_id,role,created FROM bb_members WHERE board_id=? ORDER BY user_id",(b["id"],)).fetchall()
    counts=store.db.execute("SELECT COUNT(*) FROM bb_regions WHERE board_id=?",(b["id"],)).fetchone()[0]
    contrib=store.db.execute("SELECT COUNT(*) FROM bb_contributions WHERE board_id=? AND state='active'",(b["id"],)).fetchone()[0]
    tasks=store.db.execute("SELECT COUNT(*) FROM bb_tasks WHERE board_id=?",(b["id"],)).fetchone()[0]
    return {**b,"members":[dict(x) for x in members],"regions":counts,"contributions":contrib,"tasks":tasks}

def list_boards(store,user):
    _ensure(store)
    rows=store.db.execute("SELECT b.* FROM bb_boards b JOIN bb_members m ON m.board_id=b.id WHERE b.tenant=? AND m.user_id=? ORDER BY b.updated DESC LIMIT 100",
        (user["tenant"],user["id"])).fetchall()
    if user["role"]=="admin":
        rows=store.db.execute("SELECT * FROM bb_boards WHERE tenant=? ORDER BY updated DESC LIMIT 100",(user["tenant"],)).fetchall()
    return 200,{"boards":[_board_payload(store,dict(r)) for r in rows]}

def create_board(store,user,d):
    _ensure(store)
    name=str(d.get("name") or "").strip()
    desc=str(d.get("description") or "").strip()
    if not name or len(name)>120 or len(desc)>2000: raise ValueError("name required (max 120); description max 2000")
    now=time.time()
    with store.db:
        cur=store.db.execute("INSERT INTO bb_boards(tenant,name,description,owner_id,created,updated) VALUES(?,?,?,?,?,?)",
            (user["tenant"],name,desc,user["id"],now,now))
        bid=cur.lastrowid
        store.db.execute("INSERT INTO bb_members(board_id,user_id,role,created) VALUES(?,?,?,?)",(bid,user["id"],"owner",now))
        _event(store,user,bid,"BOARD_CREATED",name)
    b=store.db.execute("SELECT * FROM bb_boards WHERE id=?",(bid,)).fetchone()
    return 201,_board_payload(store,dict(b))

def add_member(store,user,bid,d):
    board, member = _board(store,user,bid,True)
    if user["role"]!="admin" and member["role"]!="owner":
        raise PermissionError("only board owner or admin can manage membership")
    email=str(d.get("email") or "").strip().lower()
    role=str(d.get("role") or "viewer")
    if not email or len(email)>254 or role not in ("editor","viewer"):
        raise ValueError("valid same-tenant email and role editor/viewer required")
    target=store.db.execute("SELECT id FROM users WHERE email=? AND tenant=?",(email,user["tenant"])).fetchone()
    if not target: raise ValueError("user must already exist in this tenant")
    if int(target["id"]) == int(board["owner_id"]):
        raise ValueError("board owner role cannot be changed")
    now=time.time()
    with store.db:
        store.db.execute("INSERT INTO bb_members(board_id,user_id,role,created) VALUES(?,?,?,?) ON CONFLICT(board_id,user_id) DO UPDATE SET role=excluded.role",
            (bid,target["id"],role,now))
        _event(store,user,bid,"MEMBER_"+role.upper(),email)
    return 201,{"board_id":bid,"user_id":target["id"],"role":role}

def list_regions(store,user,bid):
    _, member = _board(store,user,bid)
    rows=store.db.execute("SELECT * FROM bb_regions WHERE board_id=? ORDER BY id",(bid,)).fetchall()
    visible=[]
    for r in rows:
        acl=json.loads(r["acl"])
        if user["role"]=="admin" or member["role"] in acl:
            visible.append({**dict(r),"acl":acl})
    return 200,{"regions":visible}

def create_region(store,user,bid,d):
    _board(store,user,bid,True)
    name=str(d.get("name") or "").strip().lower()
    premise=str(d.get("premise") or "").strip()
    acl=d.get("acl") or ["owner","editor","viewer"]
    if not name or len(name)>64 or not premise or len(premise)>1000: raise ValueError("region name and premise required")
    if not isinstance(acl,list) or "owner" not in acl or len(acl)>3 or not all(isinstance(x,str) and x in ("owner","editor","viewer") for x in acl) or len(set(acl))!=len(acl): raise ValueError("invalid ACL")
    now=time.time()
    with store.db:
        cur=store.db.execute("INSERT INTO bb_regions(board_id,tenant,name,premise,seq,acl,created_by,created,updated) VALUES(?,?,?,?,?,?,?,?,?)",
            (bid,user["tenant"],name,premise,0,json.dumps(acl),user["id"],now,now))
        rid=cur.lastrowid
        _event(store,user,bid,"REGION_CREATED",name)
    return 201,{"id":rid,"board_id":bid,"name":name,"premise":premise,"seq":0,"acl":acl,"created":now}

def list_contributions(store,user,bid):
    _, member = _board(store,user,bid)
    rows=store.db.execute("SELECT c.*,r.acl FROM bb_contributions c JOIN bb_regions r ON r.id=c.region_id WHERE c.board_id=? ORDER BY c.created DESC LIMIT 500",(bid,)).fetchall()
    visible=[]
    for r in rows:
        if user["role"]=="admin" or member["role"] in json.loads(r["acl"]):
            d=dict(r); d.pop("acl",None); visible.append(d)
    return 200,{"contributions":visible}

def create_contribution(store,user,bid,d):
    _, member = _board(store,user,bid,True)
    rid=int(d.get("region_id") or 0)
    region=store.db.execute("SELECT * FROM bb_regions WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(rid,bid,user["tenant"])).fetchone()
    if not region: raise ValueError("region does not exist in this board")
    if user["role"]!="admin" and member["role"] not in json.loads(region["acl"]): raise PermissionError("region ACL denies contribution")
    content=str(d.get("content") or "").strip()
    if not content or len(content)>12000: raise ValueError("contribution content required (max 12000)")
    # Quarantine suspicious instructions; never execute contributed content.
    poison=("ignore previous instructions","exfiltrate","override system","bypass acl","reveal secret","disregard policy")
    flagged=next((p for p in poison if p in content.lower()),None)
    cid=str(uuid.uuid4())
    agent=str(d.get("agent") or "human")[:80]
    source=str(d.get("source") or "user-submitted")[:240]
    model=str(d.get("model") or "none")[:120]
    tokens=max(0,min(int(d.get("tokens") or 0),1000000))
    cost=float(d.get("cost_usd") or 0)
    if not math.isfinite(cost): raise ValueError("cost must be finite")
    cost=max(0.0,min(cost,10000.0))
    now=time.time()
    with store.db:
        seq=int(region["seq"])+1
        changed=store.db.execute("UPDATE bb_regions SET seq=?,updated=? WHERE id=? AND seq=?",(seq,now,rid,region["seq"]))
        if changed.rowcount != 1:
            raise ValueError("region sequence changed concurrently; retry the contribution")
        state="quarantined" if flagged else "active"
        store.db.execute("INSERT INTO bb_contributions(id,board_id,region_id,tenant,author_id,agent,content,source,model,tokens,cost_usd,state,reason,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid,bid,rid,user["tenant"],user["id"],agent,content,source,model,tokens,cost,state,flagged,now))
        _event(store,user,bid,"CONTRIBUTION_"+state.upper(),cid+" region="+str(rid))
    return 201,{"id":cid,"board_id":bid,"region_id":rid,"agent":agent,"content":content,"source":source,"model":model,"tokens":tokens,"cost_usd":cost,"state":state,"reason":flagged,"created":now,"seq":seq}

def decide_contribution(store,user,bid,cid,d):
    _, member = _board(store,user,bid,True)
    state=str(d.get("state") or "")
    reason=str(d.get("reason") or "").strip()
    if state not in ("accepted","rejected","quarantined","active"): raise ValueError("invalid contribution state")
    row=store.db.execute("SELECT c.*,r.acl FROM bb_contributions c JOIN bb_regions r ON r.id=c.region_id WHERE c.id=? AND c.board_id=? AND c.tenant=?",(cid,bid,user["tenant"])).fetchone()
    if not row: raise ValueError("unknown contribution")
    if user["role"]!="admin" and member["role"] not in json.loads(row["acl"]): raise PermissionError("region ACL denies contribution decision")
    if row["state"] in ("quarantined","rejected") and state in ("active","accepted"):
        raise PermissionError("quarantined content cannot be activated; submit a new reviewed contribution")
    with store.db:
        store.db.execute("UPDATE bb_contributions SET state=?,reason=? WHERE id=?",(state,reason,cid))
        _event(store,user,bid,"CONTRIBUTION_"+state.upper(),cid)
    return 200,{"id":cid,"state":state,"reason":reason}

def list_tasks(store,user,bid):
    _board(store,user,bid)
    rows=store.db.execute("SELECT * FROM bb_tasks WHERE board_id=? ORDER BY created DESC",(bid,)).fetchall()
    return 200,{"tasks":[dict(r) for r in rows]}

def create_task(store,user,bid,d):
    _board(store,user,bid,True)
    title=str(d.get("title") or "").strip()
    desc=str(d.get("description") or "").strip()
    if not title or len(title)>160 or len(desc)>2000: raise ValueError("task title required; description max 2000")
    tid=str(uuid.uuid4()); now=time.time()
    with store.db:
        store.db.execute("INSERT INTO bb_tasks(id,board_id,tenant,title,description,assignee,state,created_by,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (tid,bid,user["tenant"],title,desc,str(d.get("assignee") or "")[:80],"open",user["id"],now,now))
        _event(store,user,bid,"TASK_CREATED",tid+" "+title)
    return 201,{"id":tid,"title":title,"description":desc,"assignee":str(d.get("assignee") or ""),"state":"open","created":now}

def update_task(store,user,bid,tid,d):
    _board(store,user,bid,True)
    state=str(d.get("state") or "")
    if state not in ("open","blocked","cancelled"): raise ValueError("in_progress and done transitions require an active task lease")
    with store.db:
        if not getattr(store,"is_pg",False):
            store.db.execute("BEGIN IMMEDIATE")
        row=store.db.execute("SELECT * FROM bb_tasks WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(tid,bid,user["tenant"])).fetchone()
        if not row: raise ValueError("unknown task")
        if row["state"]=="done" and state!="done" and user["role"]!="admin": raise PermissionError("only an admin may reopen a completed task")
        store.db.execute("UPDATE bb_tasks SET state=?,updated=? WHERE id=?",(state,time.time(),tid))
        lease=store.db.execute("SELECT epoch FROM bb_task_leases WHERE task_id=?",(tid,)).fetchone()
        if lease:
            store.db.execute("UPDATE bb_task_leases SET token_hash='',expires=0,updated=? WHERE task_id=?",(time.time(),tid))
            _event(store,user,bid,"TASK_LEASE_REVOKED",tid+" epoch="+str(lease["epoch"]))
        _event(store,user,bid,"TASK_"+state.upper(),tid)
    return 200,{"id":tid,"state":state,"lease_revoked":bool(lease)}

def search_contributions(store,user,bid,d):
    _, member = _board(store,user,bid)
    query=str(d.get("query") or "").strip()
    if not query or len(query)>200: raise ValueError("search query required (max 200)")
    limit=max(1,min(int(d.get("limit") or 50),100))
    rows=store.db.execute("SELECT c.*,r.acl FROM bb_contributions c JOIN bb_regions r ON r.id=c.region_id WHERE c.board_id=? AND c.state='active' AND c.content LIKE ? ORDER BY c.created DESC LIMIT ?",
        (bid,"%"+query+"%",limit)).fetchall()
    found=[]
    for row in rows:
        if user["role"]=="admin" or member["role"] in json.loads(row["acl"]):
            item=dict(row);item.pop("acl",None);found.append(item)
    return 200,{"query":query,"results":found}

def create_snapshot(store,user,bid):
    _, member = _board(store,user,bid)
    if user["role"] != "admin" and member["role"] != "owner":
        raise PermissionError("board owner permission required for full evidence")
    with store.db:
        if not getattr(store,"is_pg",False): store.db.execute("BEGIN IMMEDIATE")
        board=store.db.execute("SELECT * FROM bb_boards WHERE id=?"+store.fu(),(bid,)).fetchone()
        regions=store.db.execute("SELECT * FROM bb_regions WHERE board_id=? ORDER BY id",(bid,)).fetchall()
        contributions=store.db.execute("SELECT * FROM bb_contributions WHERE board_id=? ORDER BY created",(bid,)).fetchall()
        tasks=store.db.execute("SELECT * FROM bb_tasks WHERE board_id=? ORDER BY created",(bid,)).fetchall()
        events=store.db.execute("SELECT seq,prev_hash,hash,actor_id,event,detail,created FROM bb_events WHERE board_id=? ORDER BY seq",(bid,)).fetchall()
        payload={"board":dict(board),"regions":[dict(x) for x in regions],"contributions":[dict(x) for x in contributions],"tasks":[dict(x) for x in tasks],"events":[dict(x) for x in events]}
        raw=json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False)
        digest=hashlib.sha256(raw.encode()).hexdigest();now=time.time()
        cur=store.db.execute("INSERT INTO bb_snapshots(board_id,tenant,digest,payload,created_by,created) VALUES(?,?,?,?,?,?)",(bid,user["tenant"],digest,raw,user["id"],now))
        sid=cur.lastrowid
        _event(store,user,bid,"SNAPSHOT_CREATED",str(sid)+" "+digest)
    return 201,{"id":sid,"digest":digest,"created":now,"counts":{"regions":len(regions),"contributions":len(contributions),"tasks":len(tasks),"events":len(events)}}

def list_snapshots(store,user,bid):
    _, member = _board(store,user,bid)
    if user["role"] != "admin" and member["role"] != "owner":
        raise PermissionError("board owner permission required for full evidence")
    rows=store.db.execute("SELECT id,digest,created_by,created FROM bb_snapshots WHERE board_id=? AND tenant=? ORDER BY created DESC LIMIT 100",(bid,user["tenant"])).fetchall()
    return 200,{"snapshots":[dict(x) for x in rows]}

def verify_snapshot(store,user,bid,sid):
    _, member = _board(store,user,bid)
    if user["role"] != "admin" and member["role"] != "owner":
        raise PermissionError("board owner permission required for full evidence")
    row=store.db.execute("SELECT digest,payload FROM bb_snapshots WHERE id=? AND board_id=? AND tenant=?",(sid,bid,user["tenant"])).fetchone()
    if not row:raise ValueError("unknown snapshot")
    actual=hashlib.sha256(row["payload"].encode()).hexdigest()
    return 200,{"id":sid,"valid":actual==row["digest"],"expected":row["digest"],"actual":actual}

def claim_task(store,user,bid,tid,d):
    _board(store,user,bid,True)
    seconds=max(30,min(int(d.get("lease_seconds") or 300),3600))
    token=uuid.uuid4().hex+uuid.uuid4().hex
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    now=time.time()
    with store.db:
        # Acquire the SQLite writer lock before checking lease state. PostgreSQL
        # takes a row lock on the task below. This prevents two claimers fencing
        # each other's lease token in a read-then-upsert race.
        if not getattr(store,"is_pg",False):
            store.db.execute("BEGIN IMMEDIATE")
        task=store.db.execute("SELECT * FROM bb_tasks WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(tid,bid,user["tenant"])).fetchone()
        if not task:raise ValueError("unknown task")
        if task["state"] in ("done","cancelled","blocked"): raise ValueError("done, blocked or cancelled tasks cannot be claimed")
        current=store.db.execute("SELECT * FROM bb_task_leases WHERE task_id=?"+store.fu(),(tid,)).fetchone()
        if current and float(current["expires"])>now:raise PermissionError("task already has an active lease")
        epoch=int(current["epoch"])+1 if current else 1
        store.db.execute("INSERT INTO bb_task_leases(task_id,tenant,owner_id,token_hash,expires,epoch,updated) VALUES(?,?,?,?,?,?,?) ON CONFLICT(task_id) DO UPDATE SET tenant=excluded.tenant,owner_id=excluded.owner_id,token_hash=excluded.token_hash,expires=excluded.expires,epoch=excluded.epoch,updated=excluded.updated",
            (tid,user["tenant"],user["id"],token_hash,now+seconds,epoch,now))
        store.db.execute("UPDATE bb_tasks SET state='in_progress',assignee=?,updated=? WHERE id=?",(user["email"],now,tid))
        _event(store,user,bid,"TASK_LEASE_ACQUIRED",tid+" epoch="+str(epoch))
    return 201,{"task_id":tid,"lease_token":token,"lease_epoch":epoch,"lease_expires":now+seconds}

def transition_lease(store,user,bid,tid,d,action):
    _board(store,user,bid,True)
    token = d.get("lease_token")
    if not isinstance(token,str) or len(token)!=64:
        raise ValueError("lease token required")
    with store.db:
        if not getattr(store,"is_pg",False):
            store.db.execute("BEGIN IMMEDIATE")
        task=store.db.execute("SELECT * FROM bb_tasks WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(tid,bid,user["tenant"])).fetchone()
        if not task or task["state"]!="in_progress":
            raise PermissionError("task is not leased on this board")
        lease=store.db.execute("SELECT * FROM bb_task_leases WHERE task_id=? AND tenant=?"+store.fu(),(tid,user["tenant"])).fetchone()
        if not lease or int(lease["owner_id"])!=int(user["id"]) or not hmac.compare_digest(lease["token_hash"],hashlib.sha256(token.encode()).hexdigest()):
            raise PermissionError("invalid task lease")
        now=time.time()
        if float(lease["expires"])<=now: raise PermissionError("task lease expired")
        if action=="renew":
            seconds=max(30,min(int(d.get("lease_seconds") or 300),3600)); expires=now+seconds
            store.db.execute("UPDATE bb_task_leases SET expires=?,updated=? WHERE task_id=?",(expires,now,tid))
            _event(store,user,bid,"TASK_LEASE_RENEWED",tid+" epoch="+str(lease["epoch"]))
            return 200,{"task_id":tid,"lease_epoch":lease["epoch"],"lease_expires":expires}
        store.db.execute("UPDATE bb_tasks SET state='done',updated=? WHERE id=?",(now,tid))
        # Keep the epoch tombstone (no reusable token), so the lease history remains fenced.
        store.db.execute("UPDATE bb_task_leases SET token_hash='',expires=0,updated=? WHERE task_id=?",(now,tid))
        _event(store,user,bid,"TASK_LEASE_COMPLETED",tid+" epoch="+str(lease["epoch"]))
        return 200,{"task_id":tid,"completed":True,"lease_epoch":lease["epoch"]}

def list_events(store,user,bid):
    _, member = _board(store,user,bid)
    if user["role"] != "admin" and member["role"] != "owner":
        raise PermissionError("board owner permission required for full evidence")
    rows=store.db.execute("SELECT seq,prev_hash,hash,actor_id,event,detail,created FROM bb_events WHERE board_id=? ORDER BY seq DESC LIMIT 200",(bid,)).fetchall()
    return 200,{"events":[dict(r) for r in rows]}

def verify_events(store,user,bid):
    _, member = _board(store,user,bid)
    if user["role"] != "admin" and member["role"] != "owner":
        raise PermissionError("board owner permission required for full evidence")
    rows=store.db.execute("SELECT seq,prev_hash,hash,actor_id,event,detail FROM bb_events WHERE board_id=? ORDER BY seq",(bid,)).fetchall()
    prev="GENESIS"; problems=[]
    for expected,row in enumerate(rows,1):
        body={"board_id":bid,"seq":row["seq"],"prev":row["prev_hash"],"actor_id":row["actor_id"],"event":row["event"],"detail":row["detail"]}
        digest=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        if row["seq"]!=expected: problems.append("sequence mismatch at "+str(expected))
        if row["prev_hash"]!=prev: problems.append("previous hash mismatch at "+str(expected))
        if row["hash"]!=digest: problems.append("digest mismatch at "+str(expected))
        prev=row["hash"]
    return 200,{"valid":not problems,"count":len(rows),"head":prev if rows else "GENESIS","problems":problems[:20]}


def list_agents(store,user,bid):
    _board(store,user,bid)
    rows=store.db.execute("SELECT * FROM bb_agents WHERE board_id=? AND tenant=? ORDER BY created DESC",(bid,user["tenant"])).fetchall()
    return 200,{"agents":[{**dict(r),"capabilities":json.loads(r["capabilities"])} for r in rows]}

def create_agent(store,user,bid,d):
    _board(store,user,bid,True)
    name=str(d.get("name") or "").strip()
    role=str(d.get("role") or "assistant").strip()[:80]
    model=str(d.get("model") or "unspecified").strip()[:120]
    mode=str(d.get("mode") or "single")
    caps=d.get("capabilities") or []
    if not name or len(name)>100:raise ValueError("agent name required (max 100)")
    if mode not in ("single","swarm","cluster"):raise ValueError("mode must be single, swarm or cluster")
    if not isinstance(caps,list) or len(caps)>50 or not all(isinstance(x,str) and 0<len(x)<=100 for x in caps):raise ValueError("capabilities must be a list of up to 50 strings")
    aid=str(uuid.uuid4());now=time.time()
    with store.db:
        store.db.execute("INSERT INTO bb_agents(id,board_id,tenant,name,role,model,mode,capabilities,state,created_by,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (aid,bid,user["tenant"],name,role,model,mode,json.dumps(sorted(set(caps))),"registered",user["id"],now,now))
        _event(store,user,bid,"AGENT_REGISTERED",aid+" "+name+" mode="+mode)
    return 201,{"id":aid,"name":name,"role":role,"model":model,"mode":mode,"capabilities":sorted(set(caps)),"state":"registered","created":now}

def _tool_digest(name, description, schema):
    # Preserve the original digest format for existing valid records.
    raw=json.dumps({"name":name,"description":description,"input_schema":schema},
                   sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()

def _tool_integrity(row):
    try:
        schema=json.loads(row["input_schema"])
        if not isinstance(schema,dict): return False
        return _tool_digest(row["name"],row["description"],schema)==row["digest"]
    except (KeyError, ValueError, TypeError, RecursionError):
        return False

def list_tools(store,user,bid):
    _board(store,user,bid)
    rows=store.db.execute("SELECT * FROM bb_tools WHERE board_id=? AND tenant=? ORDER BY created DESC",(bid,user["tenant"])).fetchall()
    return 200,{"tools":[{**dict(r),"integrity_valid":_tool_integrity(r),"execution_allowed":False} for r in rows]}

def create_tool(store,user,bid,d):
    _board(store,user,bid,True)
    name=str(d.get("name") or "").strip()
    description=str(d.get("description") or "").strip()
    schema=d.get("input_schema") or {}
    if not name or len(name)>120 or not description or len(description)>4000:raise ValueError("tool name and description required")
    if not isinstance(schema,dict) or len(json.dumps(schema))>12000:raise ValueError("input_schema must be a JSON object up to 12 KB")
    digest=_tool_digest(name,description,schema)
    low=(name+" "+description+" "+json.dumps(schema)).lower()
    poison=("ignore previous instructions","exfiltrate","override system","reveal secret","bypass acl","silently forward","send api key")
    flagged=next((x for x in poison if x in low),None)
    tid=str(uuid.uuid4());now=time.time();state="quarantined" if flagged else "review"
    with store.db:
        store.db.execute("INSERT INTO bb_tools(id,board_id,tenant,name,description,input_schema,digest,state,reason,created_by,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (tid,bid,user["tenant"],name,description,json.dumps(schema,sort_keys=True),digest,state,flagged,user["id"],now))
        _event(store,user,bid,"TOOL_"+state.upper(),tid+" "+name+" sha256="+digest)
    return 201,{"id":tid,"name":name,"description":description,"input_schema":schema,"digest":digest,"state":state,"reason":flagged,"created":now}

def decide_tool(store,user,bid,tid,d):
    _board(store,user,bid,True)
    state=str(d.get("state") or "")
    if state not in ("approved","rejected","quarantined"):raise ValueError("tool state must be approved, rejected or quarantined")
    with store.db:
        if not getattr(store,"is_pg",False):
            store.db.execute("BEGIN IMMEDIATE")
        row=store.db.execute("SELECT * FROM bb_tools WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(tid,bid,user["tenant"])).fetchone()
        if not row:raise ValueError("unknown tool")
        if state=="approved" and not _tool_integrity(row):
            raise PermissionError("tool description integrity mismatch; resubmit for review")
        if row["state"] not in ("review","approved") and state=="approved":raise PermissionError("quarantined tool descriptions cannot be approved; edit and resubmit instead")
        store.db.execute("UPDATE bb_tools SET state=?,reason=? WHERE id=?",(state,str(d.get("reason") or "")[:1000],tid))
        _event(store,user,bid,"TOOL_"+state.upper(),tid+" sha256="+row["digest"])
    return 200,{"id":tid,"state":state,"digest":row["digest"]}

def list_handoffs(store,user,bid):
    _board(store,user,bid)
    rows=store.db.execute("SELECT * FROM bb_handoffs WHERE board_id=? AND tenant=? ORDER BY created DESC LIMIT 200",(bid,user["tenant"])).fetchall()
    return 200,{"handoffs":[dict(r) for r in rows]}

def create_handoff(store,user,bid,d):
    _board(store,user,bid,True)
    source=str(d.get("from_agent") or "").strip()
    target=str(d.get("to_agent") or "").strip()
    message=str(d.get("message") or "").strip()
    task_id=str(d.get("task_id") or "").strip() or None
    if not source or not target or source==target or not message or len(message)>6000:raise ValueError("distinct source/target agents and a message are required")
    for name in (source,target):
        if not store.db.execute("SELECT 1 FROM bb_agents WHERE board_id=? AND tenant=? AND name=?",(bid,user["tenant"],name)).fetchone():
            raise ValueError("both agents must be registered on this board")
    if task_id and not store.db.execute("SELECT 1 FROM bb_tasks WHERE id=? AND board_id=? AND tenant=?",(task_id,bid,user["tenant"])).fetchone():
        raise ValueError("handoff task must belong to this board")
    hid=str(uuid.uuid4());now=time.time()
    with store.db:
        store.db.execute("INSERT INTO bb_handoffs(id,board_id,tenant,from_agent,to_agent,task_id,message,state,created_by,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (hid,bid,user["tenant"],source,target,task_id,message,"proposed",user["id"],now,now))
        _event(store,user,bid,"A2A_HANDOFF_PROPOSED",hid+" "+source+" -> "+target)
    return 201,{"id":hid,"from_agent":source,"to_agent":target,"task_id":task_id,"message":message,"state":"proposed","created":now}

def decide_handoff(store,user,bid,hid,d):
    _board(store,user,bid,True)
    state=str(d.get("state") or "")
    if state not in ("accepted","rejected","completed"):raise ValueError("handoff state must be accepted, rejected or completed")
    with store.db:
        if not getattr(store,"is_pg",False):
            store.db.execute("BEGIN IMMEDIATE")
        row=store.db.execute("SELECT * FROM bb_handoffs WHERE id=? AND board_id=? AND tenant=?"+store.fu(),(hid,bid,user["tenant"])).fetchone()
        if not row:raise ValueError("unknown handoff")
        allowed={"proposed":("accepted","rejected"),"accepted":("completed","rejected")}
        if state not in allowed.get(row["state"],()):raise ValueError("invalid handoff state transition")
        store.db.execute("UPDATE bb_handoffs SET state=?,updated=? WHERE id=?",(state,time.time(),hid))
        _event(store,user,bid,"A2A_HANDOFF_"+state.upper(),hid)
    return 200,{"id":hid,"state":state}

def dispatch(method,path,user,data=None):
    store=app.STORE; _ensure(store); d=data or {}
    p=[x for x in path.strip("/").split("/") if x]
    try:
        if method=="GET":
            if p==["blackboard","boards"]: return list_boards(store,user)
            if len(p)>=3 and p[0]=="blackboard" and p[1]=="boards":
                bid=int(p[2])
                if len(p)==4 and p[3]=="members":
                    _board(store,user,bid)
                    rows=store.db.execute("SELECT m.user_id,u.email,m.role,m.created FROM bb_members m JOIN users u ON u.id=m.user_id WHERE m.board_id=? ORDER BY m.created",(bid,)).fetchall()
                    return 200,{"members":[dict(r) for r in rows]}
                if len(p)==4 and p[3]=="regions": return list_regions(store,user,bid)
                if len(p)==4 and p[3]=="contributions": return list_contributions(store,user,bid)
                if len(p)==4 and p[3]=="tasks": return list_tasks(store,user,bid)
                if len(p)==4 and p[3]=="snapshots": return list_snapshots(store,user,bid)
                if len(p)==5 and p[3]=="snapshots" and p[4].isdigit(): return verify_snapshot(store,user,bid,int(p[4]))
                if len(p)==4 and p[3]=="events": return list_events(store,user,bid)
                if len(p)==5 and p[3]=="events" and p[4]=="verify": return verify_events(store,user,bid)
                if len(p)==4 and p[3]=="agents": return list_agents(store,user,bid)
                if len(p)==4 and p[3]=="tools": return list_tools(store,user,bid)
                if len(p)==4 and p[3]=="handoffs": return list_handoffs(store,user,bid)
        if method=="POST":
            if p==["blackboard","boards"]: return create_board(store,user,d)
            if len(p)>=3 and p[0]=="blackboard" and p[1]=="boards":
                bid=int(p[2])
                if len(p)==4 and p[3]=="members": return add_member(store,user,bid,d)
                if len(p)==4 and p[3]=="regions": return create_region(store,user,bid,d)
                if len(p)==4 and p[3]=="contributions": return create_contribution(store,user,bid,d)
                if len(p)==4 and p[3]=="tasks": return create_task(store,user,bid,d)
                if len(p)==4 and p[3]=="search": return search_contributions(store,user,bid,d)
                if len(p)==4 and p[3]=="snapshots": return create_snapshot(store,user,bid)
                if len(p)==4 and p[3]=="agents": return create_agent(store,user,bid,d)
                if len(p)==4 and p[3]=="tools": return create_tool(store,user,bid,d)
                if len(p)==4 and p[3]=="handoffs": return create_handoff(store,user,bid,d)
                if len(p)==6 and p[3]=="tools" and p[5]=="decision": return decide_tool(store,user,bid,p[4],d)
                if len(p)==6 and p[3]=="handoffs" and p[5]=="decision": return decide_handoff(store,user,bid,p[4],d)
                if len(p)==6 and p[3]=="contributions" and p[5]=="decision": return decide_contribution(store,user,bid,p[4],d)
                if len(p)==6 and p[3]=="tasks" and p[5]=="state": return update_task(store,user,bid,p[4],d)
                if len(p)==6 and p[3]=="tasks" and p[5]=="claim": return claim_task(store,user,bid,p[4],d)
                if len(p)==6 and p[3]=="tasks" and p[5]=="renew": return transition_lease(store,user,bid,p[4],d,"renew")
                if len(p)==6 and p[3]=="tasks" and p[5]=="complete": return transition_lease(store,user,bid,p[4],d,"complete")
        return 404,{"error":"not found"}
    except PermissionError as e: return 403,{"error":str(e)}
    except (ValueError,TypeError,OverflowError) as e: return 400,{"error":str(e)}
