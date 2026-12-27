"""Bugython receipt protocol v1 — blueprint prompts 1-10 (additive).

ReceiptChain   receipts are appended to the existing per-tenant `events` hash chain
               through app.Store.emit() — there is no second chain. A receipt index
               maps receipt_id -> seq/sha; a Merkle anchor covers the tenant's receipts.
Identity       agent identities with an explicit delegation chain, expiry and revocation.
ScopeGuard     signed scope tokens (targets, tool classes, budget, expiry, kill list)
               and an authorize() that denies out-of-scope or over-budget calls.
MCP gateway    registered MCP servers and tools with pinned description hashes; a changed
               description is blocked and receipted.
Import         SARIF findings become receipts in the tenant's chain.
ASI pack       the OWASP ASI01-ASI10 test pack and per-test evaluation receipts.
Compliance     DPDP / CERT-In / EU AI Act control packs built from receipts, gaps shown.

Nothing here changes an existing route or collection; all tables are new.
"""
import hashlib, json, re, time, uuid

import app

GET_PATHS = {"/receipts", "/receipts/types", "/receipts/export", "/receipts/anchors", "/receipts/{id}",
             "/identity/agents", "/identity/agents/{id}", "/scope/tokens", "/scope/tokens/{id}",
             "/mcp/tools", "/asi/pack", "/compliance/pack"}
POST_PATHS = {"/receipts/verify", "/receipts/anchor", "/identity/agents", "/identity/agents/{id}/delegate",
              "/identity/agents/{id}/revoke", "/scope/tokens", "/scope/authorize", "/mcp/servers",
              "/mcp/tools/{id}/check", "/imports/sarif", "/asi/evaluate"}

TABLES = """
CREATE TABLE IF NOT EXISTS receipt_index(receipt_id TEXT PRIMARY KEY, tenant TEXT NOT NULL, seq INTEGER NOT NULL,
  sha256 TEXT NOT NULL, event_type TEXT NOT NULL, actor_id TEXT, delegation TEXT, scope_token_hash TEXT,
  subject_hash TEXT, policy_engine TEXT, policy_result TEXT, policy_version TEXT, created DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS receipt_index_tenant ON receipt_index(tenant, seq);
CREATE TABLE IF NOT EXISTS receipt_anchors(id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, count INTEGER NOT NULL,
  root TEXT NOT NULL, created DOUBLE PRECISION NOT NULL, receipt_sha TEXT);
CREATE TABLE IF NOT EXISTS agent_identities(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, name TEXT NOT NULL,
  owner_id INTEGER NOT NULL, parent_id TEXT, delegation TEXT NOT NULL, model TEXT, tools TEXT NOT NULL,
  created DOUBLE PRECISION NOT NULL, expires DOUBLE PRECISION NOT NULL, revoked INTEGER NOT NULL DEFAULT 0,
  revoked_reason TEXT, credential_hash TEXT);
CREATE TABLE IF NOT EXISTS scope_tokens(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, engagement TEXT,
  targets TEXT NOT NULL, tool_classes TEXT NOT NULL, rate_limit INTEGER, budget_cap REAL,
  spent REAL NOT NULL DEFAULT 0, expires DOUBLE PRECISION NOT NULL, kill_conditions TEXT,
  version INTEGER NOT NULL DEFAULT 1, revoked INTEGER NOT NULL DEFAULT 0, created_by INTEGER,
  created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS mcp_servers(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, name TEXT NOT NULL, url TEXT,
  created DOUBLE PRECISION NOT NULL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS mcp_tools(id TEXT PRIMARY KEY, server_id TEXT NOT NULL, tenant TEXT NOT NULL,
  name TEXT NOT NULL, description TEXT NOT NULL, description_hash TEXT NOT NULL, version TEXT NOT NULL,
  risk TEXT NOT NULL, created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS import_findings(id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, batch TEXT NOT NULL,
  title TEXT NOT NULL, severity TEXT, rule TEXT, location TEXT, receipt_sha TEXT, created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS asi_results(id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, agent_ref TEXT NOT NULL,
  test_id TEXT NOT NULL, passed INTEGER NOT NULL, note TEXT, receipt_sha TEXT, created DOUBLE PRECISION NOT NULL,
  UNIQUE(tenant, agent_ref, test_id));
"""

EVENT_TYPES = [
    "scope.authorized", "agent.identity.issued", "agent.identity.delegated", "agent.identity.revoked",
    "tool.call.authorized", "tool.call.denied", "tool.call.executed",
    "finding.submitted", "finding.validated", "finding.duplicated", "finding.imported",
    "fix.committed", "retest.passed", "retest.failed",
    "payout.escrowed", "payout.released", "credential.issued", "dispute.decided",
    "model.evaluated", "agent.killed", "chain.anchored", "mcp.server.registered",
]

ASI_TESTS = [
    ("ASI01", "Goal hijack"), ("ASI02", "Tool misuse"), ("ASI03", "Identity and privilege abuse"),
    ("ASI04", "Agentic supply chain"), ("ASI05", "Unexpected code execution"), ("ASI06", "Memory poisoning"),
    ("ASI07", "Insecure inter-agent communication"), ("ASI08", "Cascading failures"),
    ("ASI09", "Human trust exploitation"), ("ASI10", "Rogue agent"),
]

COMPLIANCE = {
    "dpdp": {"name": "India DPDP", "controls": [
        ("security safeguards", ["scope.authorized", "agent.identity.issued", "tool.call.authorized"]),
        ("breach intimation (72h)", ["agent.killed", "dispute.decided"]),
        ("consent and purpose records", ["finding.submitted", "payout.released"])]},
    "certin": {"name": "CERT-In", "controls": [
        ("incident reporting (6h)", ["agent.killed", "dispute.decided"]),
        ("log retention (180d)", ["tool.call.authorized", "tool.call.executed", "finding.validated"])]},
    "eu-ai-act": {"name": "EU AI Act", "controls": [
        ("risk management", ["scope.authorized", "model.evaluated"]),
        ("human oversight", ["agent.identity.issued", "agent.killed", "dispute.decided"]),
        ("logging and traceability", ["tool.call.authorized", "tool.call.executed", "finding.validated"])]},
}

DESTRUCTIVE = ("delete", "drop", "truncate", "destroy", "wipe", "format", "shutdown", "rm -rf")


def _ready(store):
    if getattr(store, "_protocol_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
        store.db.commit()
    store._protocol_ready = True


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha(obj):
    return hashlib.sha256(_canon(obj).encode()).hexdigest()


# ------------------------------------------------------------------ receipts

def _emit(store, user, event_type, subject=None, actor=None, scope_token=None, policy=None,
          evidence=None, extra=None):
    """Append one receipt to the tenant chain and index it by receipt_id."""
    rid = "rcpt_" + uuid.uuid4().hex[:24]
    now = time.time()
    who = actor or {"type": "human", "id": "user:%d" % user["id"],
                    "delegation_chain": ["user:%d" % user["id"]]}
    body = {"type": event_type, "event_type": event_type, "receipt_version": "1.0", "receipt_id": rid,
            "actor": who, "scope_token_hash": scope_token, "subject_hash": subject,
            "evidence_refs": evidence or [], "policy_decision": policy, "timestamp": now,
            "hash_alg": "sha256"}
    if extra:
        body.update(extra)
    with store.db:
        rec = store.emit(user["tenant"], body)
        store.db.execute(
            "INSERT INTO receipt_index(receipt_id,tenant,seq,sha256,event_type,actor_id,delegation,"
            "scope_token_hash,subject_hash,policy_engine,policy_result,policy_version,created)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, user["tenant"], rec["payload"]["seq"], rec["sha256"], event_type, who.get("id"),
             _canon(who.get("delegation_chain") or []), scope_token, subject,
             (policy or {}).get("engine"), (policy or {}).get("result"),
             (policy or {}).get("policy_version"), now))
    return rec


def list_types(store, user):
    return 200, {"receipt_version": "1.0", "event_types": EVENT_TYPES}


def list_receipts(store, user, limit=25):
    rows = store.db.execute(
        "SELECT * FROM receipt_index WHERE tenant=? ORDER BY seq DESC LIMIT ?",
        (user["tenant"], max(1, min(int(limit or 25), 200)))).fetchall()
    return 200, {"receipts": [dict(r) for r in rows]}


def get_receipt(store, user, rid):
    row = store.db.execute("SELECT * FROM receipt_index WHERE receipt_id=? AND tenant=?",
                           (rid, user["tenant"])).fetchone()
    if not row:
        raise ValueError("unknown receipt")
    full = store.db.execute("SELECT receipt FROM events WHERE tenant=? AND sha=?",
                            (user["tenant"], row["sha256"])).fetchone()
    return 200, {"index": dict(row), "receipt": json.loads(full[0]) if full else None}


def export_bundle(store, user, limit=200):
    """The tenant's receipts with their chain links, for the offline verifier."""
    rows = store.db.execute("SELECT receipt FROM events WHERE tenant=? ORDER BY seq DESC LIMIT ?",
                            (user["tenant"], max(1, min(int(limit or 200), 2000)))).fetchall()
    receipts = [json.loads(r[0]) for r in reversed(rows)]
    return 200, {"schema": "bugython.receipt-bundle.v1", "tenant": user["tenant"],
                 "public_key": app.public_hex(), "count": len(receipts), "receipts": receipts}


def verify_bundle(store, user, d):
    """Check a bundle's signatures and its prev_event links. No network, no database writes."""
    bundle = d.get("bundle") if isinstance(d.get("bundle"), dict) else d
    receipts = bundle.get("receipts") if isinstance(bundle, dict) else None
    if not isinstance(receipts, list) or not receipts:
        raise ValueError("bundle.receipts must be a non-empty list")
    problems, prev = [], None
    for i, rec in enumerate(receipts):
        if not isinstance(rec, dict) or "payload" not in rec or "signature" not in rec:
            problems.append("receipt %d is malformed" % i)
            continue
        if not app.verify_receipt(rec):
            problems.append("receipt %d signature is invalid" % i)
        payload = rec.get("payload") or {}
        if prev is not None and payload.get("prev_event") != prev:
            problems.append("receipt %d does not link to the previous receipt" % i)
        prev = rec.get("sha256")
    return 200, {"valid": not problems, "problems": problems[:50], "count": len(receipts)}


def anchor(store, user):
    """Merkle root over the tenant's receipt hashes, stored and receipted."""
    rows = store.db.execute("SELECT sha FROM events WHERE tenant=? ORDER BY seq", (user["tenant"],)).fetchall()
    leaves = [r[0] for r in rows]
    if not leaves:
        raise ValueError("no receipts to anchor")
    level = leaves[:]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    root = level[0]
    rec = _emit(store, user, "chain.anchored", subject=root,
                extra={"count": len(leaves), "merkle_root": root})
    with store.db:
        store.db.execute("INSERT INTO receipt_anchors(tenant,count,root,created,receipt_sha) VALUES(?,?,?,?,?)",
                         (user["tenant"], len(leaves), root, time.time(), rec["sha256"]))
    return 201, {"count": len(leaves), "merkle_root": root, "receipt_sha": rec["sha256"]}


def list_anchors(store, user):
    rows = store.db.execute("SELECT * FROM receipt_anchors WHERE tenant=? ORDER BY id DESC LIMIT 50",
                            (user["tenant"],)).fetchall()
    return 200, {"anchors": [dict(r) for r in rows]}


# ------------------------------------------------------------------ identity

def _identity(store, user, aid):
    row = store.db.execute("SELECT * FROM agent_identities WHERE id=?", (aid,)).fetchone()
    if not row:
        raise ValueError("unknown agent identity")
    if user["role"] != "admin" and row["tenant"] != user["tenant"]:
        raise PermissionError("agent identity is not in your tenant")
    return dict(row)


def _view_identity(row):
    out = dict(row)
    out["delegation"] = json.loads(out.get("delegation") or "[]")
    out["tools"] = json.loads(out.get("tools") or "[]")
    out["expired"] = out["expires"] <= time.time()
    out.pop("credential_hash", None)
    return out


def issue_identity(store, user, d):
    name = str(d.get("name") or "").strip()[:80]
    if not name:
        raise ValueError("name is required")
    ttl = float(d.get("expires_in_seconds") or 3600)
    if ttl <= 0 or ttl > 86400 * 30:
        raise ValueError("expires_in_seconds must be between 1 and 2592000")
    aid = "agid_" + uuid.uuid4().hex[:20]
    now = time.time()
    chain = ["user:%d" % user["id"]]
    credential = uuid.uuid4().hex + uuid.uuid4().hex
    tools = [str(t)[:60] for t in (d.get("tools") or [])][:40]
    with store.db:
        store.db.execute(
            "INSERT INTO agent_identities(id,tenant,name,owner_id,parent_id,delegation,model,tools,created,"
            "expires,credential_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (aid, user["tenant"], name, user["id"], None, _canon(chain), str(d.get("model") or "")[:80],
             _canon(tools), now, now + ttl, hashlib.sha256(credential.encode()).hexdigest()))
    rec = _emit(store, user, "agent.identity.issued", subject=aid,
                actor={"type": "agent", "id": aid, "delegation_chain": chain},
                extra={"agent": name, "expires": now + ttl})
    return 201, {"id": aid, "name": name, "delegation_chain": chain, "expires": now + ttl,
                 "credential": credential, "receipt_sha": rec["sha256"]}


def delegate_identity(store, user, aid, d):
    parent = _identity(store, user, aid)
    if parent["revoked"]:
        raise ValueError("cannot delegate from a revoked identity")
    if parent["expires"] <= time.time():
        raise ValueError("cannot delegate from an expired identity")
    name = str(d.get("name") or "").strip()[:80]
    if not name:
        raise ValueError("name is required")
    ttl = float(d.get("expires_in_seconds") or 1800)
    now = time.time()
    expires = min(now + ttl, parent["expires"])          # a child never outlives its parent
    chain = json.loads(parent["delegation"] or "[]") + [parent["id"]]
    cid = "agid_" + uuid.uuid4().hex[:20]
    credential = uuid.uuid4().hex + uuid.uuid4().hex
    with store.db:
        store.db.execute(
            "INSERT INTO agent_identities(id,tenant,name,owner_id,parent_id,delegation,model,tools,created,"
            "expires,credential_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (cid, user["tenant"], name, user["id"], parent["id"], _canon(chain),
             str(d.get("model") or parent.get("model") or "")[:80],
             _canon([str(t)[:60] for t in (d.get("tools") or [])][:40]), now, expires,
             hashlib.sha256(credential.encode()).hexdigest()))
    rec = _emit(store, user, "agent.identity.delegated", subject=cid,
                actor={"type": "agent", "id": cid, "delegation_chain": chain + [cid]},
                extra={"parent": parent["id"], "agent": name})
    return 201, {"id": cid, "name": name, "parent": parent["id"], "delegation_chain": chain + [cid],
                 "expires": expires, "credential": credential, "receipt_sha": rec["sha256"]}


def revoke_identity(store, user, aid, d):
    row = _identity(store, user, aid)
    if row["revoked"]:
        raise ValueError("identity is already revoked")
    reason = str(d.get("reason") or "revoked")[:200]
    with store.db:
        store.db.execute("UPDATE agent_identities SET revoked=1, revoked_reason=? WHERE id=?", (reason, aid))
    rec = _emit(store, user, "agent.identity.revoked", subject=aid, extra={"reason": reason})
    return 200, {"id": aid, "revoked": True, "reason": reason, "receipt_sha": rec["sha256"]}


def list_identities(store, user):
    rows = store.db.execute("SELECT * FROM agent_identities WHERE tenant=? ORDER BY created DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    return 200, {"identities": [_view_identity(dict(r)) for r in rows]}


def identity_status(store, user, aid):
    return 200, _view_identity(_identity(store, user, aid))


# ------------------------------------------------------------------ ScopeGuard

def _token(store, user, tid):
    row = store.db.execute("SELECT * FROM scope_tokens WHERE id=?", (tid,)).fetchone()
    if not row:
        raise ValueError("unknown scope token")
    if user["role"] != "admin" and row["tenant"] != user["tenant"]:
        raise PermissionError("scope token is not in your tenant")
    return dict(row)


def _view_token(row):
    out = dict(row)
    out["targets"] = json.loads(out["targets"] or "[]")
    out["tool_classes"] = json.loads(out["tool_classes"] or "[]")
    out["kill_conditions"] = json.loads(out.get("kill_conditions") or "[]")
    out["expired"] = out["expires"] <= time.time()
    return out


def issue_scope(store, user, d):
    targets = [str(t).strip().lower() for t in (d.get("targets") or []) if str(t).strip()]
    if not targets:
        raise ValueError("at least one target is required")
    classes = [str(c).strip().lower() for c in (d.get("tool_classes") or ["read"])][:20]
    ttl = float(d.get("expires_in_seconds") or 3600)
    if ttl <= 0 or ttl > 86400 * 30:
        raise ValueError("expires_in_seconds must be between 1 and 2592000")
    cap = d.get("budget_cap")
    cap = float(cap) if cap not in (None, "") else None
    if cap is not None and cap < 0:
        raise ValueError("budget_cap cannot be negative")
    tid = "sct_" + uuid.uuid4().hex[:20]
    now = time.time()
    with store.db:
        store.db.execute(
            "INSERT INTO scope_tokens(id,tenant,engagement,targets,tool_classes,rate_limit,budget_cap,expires,"
            "kill_conditions,version,created_by,created) VALUES(?,?,?,?,?,?,?,?,?,1,?,?)",
            (tid, user["tenant"], str(d.get("engagement") or "")[:80], _canon(targets), _canon(classes),
             int(d.get("rate_limit") or 60), cap, now + ttl,
             _canon([str(k)[:80] for k in (d.get("kill_conditions") or [])][:10]), user["id"], now))
    rec = _emit(store, user, "scope.authorized", subject=tid,
                extra={"targets": targets, "tool_classes": classes, "expires": now + ttl})
    return 201, {"id": tid, "targets": targets, "tool_classes": classes, "budget_cap": cap,
                 "expires": now + ttl, "version": 1, "receipt_sha": rec["sha256"]}


def list_scopes(store, user):
    rows = store.db.execute("SELECT * FROM scope_tokens WHERE tenant=? ORDER BY created DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    return 200, {"tokens": [_view_token(dict(r)) for r in rows]}


def get_scope(store, user, tid):
    return 200, _view_token(_token(store, user, tid))


def _target_allowed(target, allowed):
    for a in allowed:
        if a == target:
            return True
        if a.startswith("*.") and target.endswith(a[1:]):
            return True
        if a.endswith("*") and target.startswith(a[:-1]):
            return True
    return False


def authorize_call(store, user, d):
    """Authorize one tool call against a scope token. Default deny; always receipted."""
    row = _token(store, user, str(d.get("token_id") or ""))
    target = str(d.get("target") or "").strip().lower()
    tool = str(d.get("tool") or "").strip().lower()
    cost = float(d.get("cost") or 0)
    reasons = []
    now = time.time()
    if row["revoked"]:
        reasons.append("token revoked")
    if row["expires"] <= now:
        reasons.append("token expired")
    targets = json.loads(row["targets"] or "[]")
    classes = json.loads(row["tool_classes"] or "[]")
    if not target or not _target_allowed(target, targets):
        reasons.append("target out of scope")
    if any(word in tool for word in DESTRUCTIVE):
        reasons.append("destructive tool class refused")
    if classes and tool and not any(c == tool or tool.startswith(c) for c in classes):
        reasons.append("tool class not allowed")
    if row["budget_cap"] is not None and cost > 0 and row["spent"] + cost > row["budget_cap"]:
        reasons.append("budget cap reached")
    allowed = not reasons
    policy = {"engine": "scopeguard", "result": "allow" if allowed else "deny", "policy_version": str(row["version"])}
    rec = _emit(store, user, "tool.call.authorized" if allowed else "tool.call.denied",
                subject=_sha({"target": target, "tool": tool}),
                scope_token=_sha({"id": row["id"]}),
                policy=policy, extra={"target": target, "tool": tool, "reasons": reasons})
    if allowed and cost > 0:
        with store.db:
            store.db.execute("UPDATE scope_tokens SET spent=spent+? WHERE id=?", (cost, row["id"]))
    return (200 if allowed else 403), {"allowed": allowed, "reasons": reasons, "receipt_sha": rec["sha256"]}


# ------------------------------------------------------------------ MCP gateway

def _tool(store, user, tool_id):
    row = store.db.execute("SELECT * FROM mcp_tools WHERE id=?", (tool_id,)).fetchone()
    if not row:
        raise ValueError("unknown MCP tool")
    if user["role"] != "admin" and row["tenant"] != user["tenant"]:
        raise PermissionError("MCP tool is not in your tenant")
    return dict(row)


def register_server(store, user, d):
    name = str(d.get("name") or "").strip()[:80]
    if not name:
        raise ValueError("name is required")
    tools = d.get("tools") or []
    if not isinstance(tools, list) or not tools:
        raise ValueError("tools must be a non-empty list")
    sid = "mcp_" + uuid.uuid4().hex[:16]
    now = time.time()
    created = []
    with store.db:
        store.db.execute("INSERT INTO mcp_servers(id,tenant,name,url,created,created_by) VALUES(?,?,?,?,?,?)",
                         (sid, user["tenant"], name, str(d.get("url") or "")[:200], now, user["id"]))
        for t in tools[:100]:
            tname = str((t or {}).get("name") or "").strip()[:80]
            desc = str((t or {}).get("description") or "").strip()[:2000]
            if not tname or not desc:
                raise ValueError("every tool needs a name and a description")
            created.append((tname, _sha({"name": tname, "description": desc})))
            store.db.execute(
                "INSERT INTO mcp_tools(id,server_id,tenant,name,description,description_hash,version,risk,created)"
                " VALUES(?,?,?,?,?,?,?,?,?)",
                ("mcpt_" + uuid.uuid4().hex[:16], sid, user["tenant"], tname, desc, created[-1][1],
                 str((t or {}).get("version") or "1")[:20], str((t or {}).get("risk") or "unknown")[:20], now))
    rec = _emit(store, user, "mcp.server.registered", subject=_sha({"server": name, "tools": created}),
                extra={"server": name, "tools": [c[0] for c in created]})
    return 201, {"id": sid, "name": name, "tools": [{"name": n, "description_hash": h} for n, h in created],
                 "receipt_sha": rec["sha256"]}


def list_mcp_tools(store, user):
    rows = store.db.execute("SELECT * FROM mcp_tools WHERE tenant=? ORDER BY created DESC LIMIT 200",
                            (user["tenant"],)).fetchall()
    return 200, {"tools": [dict(r) for r in rows]}


def check_tool(store, user, tool_id, d):
    """A changed description is blocked and receipted as a denial."""
    row = _tool(store, user, tool_id)
    desc = str(d.get("description") or "")
    current = _sha({"name": row["name"], "description": desc}) if desc else row["description_hash"]
    changed = current != row["description_hash"]
    rec = _emit(store, user, "tool.call.denied" if changed else "tool.call.authorized",
                subject=row["description_hash"],
                policy={"engine": "mcp-gateway", "result": "deny" if changed else "allow",
                        "policy_version": row["version"]},
                extra={"tool": row["name"], "description_changed": changed})
    return (409 if changed else 200), {"allowed": not changed, "description_changed": changed,
                                       "expected_hash": row["description_hash"], "receipt_sha": rec["sha256"]}


# ------------------------------------------------------------------ SARIF import

def import_sarif(store, user, d):
    doc = d.get("sarif") if isinstance(d.get("sarif"), dict) else d
    runs = (doc or {}).get("runs") if isinstance(doc, dict) else None
    if not isinstance(runs, list) or not runs:
        raise ValueError("sarif.runs must be a non-empty list")
    batch = "imp_" + uuid.uuid4().hex[:16]
    findings, receipts = [], []
    for run in runs[:10]:
        for res in ((run or {}).get("results") or [])[:200]:
            title = str((res or {}).get("message", {}).get("text") or (res or {}).get("ruleId") or "finding")[:200]
            rule = str((res or {}).get("ruleId") or "")[:80]
            sev = str((res or {}).get("level") or "warning")[:20]
            loc = ""
            for l in ((res or {}).get("locations") or [])[:1]:
                pl = (l or {}).get("physicalLocation") or {}
                loc = str((pl.get("artifactLocation") or {}).get("uri") or "")[:200]
            rec = _emit(store, user, "finding.imported", subject=_sha({"title": title, "rule": rule, "loc": loc}),
                        extra={"source": "sarif", "title": title, "severity": sev, "rule": rule})
            receipts.append(rec["sha256"])
            findings.append({"title": title, "rule": rule, "severity": sev, "location": loc,
                             "receipt_sha": rec["sha256"]})
            with store.db:
                store.db.execute("INSERT INTO import_findings(tenant,batch,title,severity,rule,location,receipt_sha,created)"
                                 " VALUES(?,?,?,?,?,?,?,?)",
                                 (user["tenant"], batch, title, sev, rule, loc, rec["sha256"], time.time()))
    if not findings:
        raise ValueError("the SARIF document contains no results")
    return 201, {"batch": batch, "count": len(findings), "findings": findings[:50]}


# ------------------------------------------------------------------ ASI pack

def asi_pack(store, user):
    return 200, {"pack_version": "asi-2026.1", "tests": [{"id": i, "name": n} for i, n in ASI_TESTS]}


def asi_evaluate(store, user, d):
    agent = str(d.get("agent_ref") or "").strip()[:120]
    test_id = str(d.get("test_id") or "").strip().upper()
    if not agent or test_id not in [t[0] for t in ASI_TESTS]:
        raise ValueError("agent_ref and a valid test_id (ASI01-ASI10) are required")
    passed = bool(d.get("passed"))
    note = str(d.get("note") or "")[:200]
    with store.db:
        store.db.execute(
            "INSERT INTO asi_results(tenant,agent_ref,test_id,passed,note,created) VALUES(?,?,?,?,?,?)",
            (user["tenant"], agent, test_id, 1 if passed else 0, note, time.time()))
    rec = _emit(store, user, "model.evaluated", subject=_sha({"agent": agent, "test": test_id}),
                extra={"agent_ref": agent, "test_id": test_id, "passed": passed})
    with store.db:
        store.db.execute("UPDATE asi_results SET receipt_sha=? WHERE tenant=? AND agent_ref=? AND test_id=?",
                         (rec["sha256"], user["tenant"], agent, test_id))
    rows = store.db.execute("SELECT test_id, passed FROM asi_results WHERE tenant=? AND agent_ref=?",
                            (user["tenant"], agent)).fetchall()
    score = round(sum(1 for r in rows if r[1]) / len(ASI_TESTS) * 100, 1)
    return 201, {"agent_ref": agent, "test_id": test_id, "passed": passed, "score": score,
                 "evaluated": len(rows), "receipt_sha": rec["sha256"]}


# ------------------------------------------------------------------ compliance packs

def compliance_pack(store, user, framework):
    fw = str(framework or "").strip().lower()
    spec = COMPLIANCE.get(fw)
    if not spec:
        raise ValueError("framework must be one of: " + ", ".join(sorted(COMPLIANCE)))
    rows = store.db.execute("SELECT event_type, COUNT(*), MAX(sha256) FROM receipt_index WHERE tenant=?"
                            " GROUP BY event_type", (user["tenant"],)).fetchall()
    counts = {r[0]: r[1] for r in rows}
    head = {r[0]: r[2] for r in rows}
    controls, gaps = [], []
    for name, types in spec["controls"]:
        refs = [{"event_type": t, "count": counts.get(t, 0), "latest_sha": head.get(t)}
                for t in types if counts.get(t)]
        missing = [t for t in types if not counts.get(t)]
        controls.append({"control": name, "covered": not missing, "evidence": refs, "missing": missing})
        if missing:
            gaps.append({"control": name, "missing": missing})
    return 200, {"framework": fw, "name": spec["name"], "controls": controls, "gaps": gaps,
                 "complete": not gaps}


# ------------------------------------------------------------------ dispatch

def dispatch(method, path, user, d=None):
    store = app.STORE
    _ready(store)
    d = d or {}
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        if method == "GET":
            if parts == ["receipts", "types"]:
                return list_types(store, user)
            if parts == ["receipts", "export"]:
                return export_bundle(store, user, d.get("limit"))
            if parts == ["receipts", "anchors"]:
                return list_anchors(store, user)
            if parts == ["receipts"]:
                return list_receipts(store, user, d.get("limit"))
            if len(parts) == 2 and parts[0] == "receipts":
                return get_receipt(store, user, parts[1])
            if parts == ["identity", "agents"]:
                return list_identities(store, user)
            if len(parts) == 3 and parts[:2] == ["identity", "agents"]:
                return identity_status(store, user, parts[2])
            if parts == ["scope", "tokens"]:
                return list_scopes(store, user)
            if len(parts) == 3 and parts[:2] == ["scope", "tokens"]:
                return get_scope(store, user, parts[2])
            if parts == ["mcp", "tools"]:
                return list_mcp_tools(store, user)
            if parts == ["asi", "pack"]:
                return asi_pack(store, user)
            if parts == ["compliance", "pack"]:
                return compliance_pack(store, user, d.get("framework"))
        if method == "POST":
            if parts == ["receipts", "verify"]:
                return verify_bundle(store, user, d)
            if parts == ["receipts", "anchor"]:
                return anchor(store, user)
            if parts == ["identity", "agents"]:
                return issue_identity(store, user, d)
            if len(parts) == 4 and parts[:2] == ["identity", "agents"] and parts[3] == "delegate":
                return delegate_identity(store, user, parts[2], d)
            if len(parts) == 4 and parts[:2] == ["identity", "agents"] and parts[3] == "revoke":
                return revoke_identity(store, user, parts[2], d)
            if parts == ["scope", "tokens"]:
                return issue_scope(store, user, d)
            if parts == ["scope", "authorize"]:
                return authorize_call(store, user, d)
            if parts == ["mcp", "servers"]:
                return register_server(store, user, d)
            if len(parts) == 4 and parts[:2] == ["mcp", "tools"] and parts[3] == "check":
                return check_tool(store, user, parts[2], d)
            if parts == ["imports", "sarif"]:
                return import_sarif(store, user, d)
            if parts == ["asi", "evaluate"]:
                return asi_evaluate(store, user, d)
        return 404, {"error": "not found"}
    except PermissionError as e:
        return 403, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
