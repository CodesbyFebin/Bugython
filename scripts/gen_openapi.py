#!/usr/bin/env python3
"""Generate docs/openapi.json from the real route table.

Every path here is a route the server actually dispatches (core + the three
module packs). `apps/api/test_openapi.py` fails if the spec and the code drift.

Usage: python3 scripts/gen_openapi.py
"""
import json, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "openapi.json")

S = "string"
I = "integer"
B = "boolean"
O = "object"
N = "number"

# (method, path, tag, summary, auth, body)   body = {field: (type, required)} or None
# auth: None = public, "auth" = any signed-in user, or a role string
E = []


def op(method, path, tag, summary, auth="auth", body=None, desc=None):
    E.append({"method": method, "path": path, "tag": tag, "summary": summary,
              "auth": auth, "body": body or {}, "desc": desc})


# ---------------------------------------------------------------- core: public
op("get", "/health", "system", "Service health", None, desc="Returns {ok, version}.")
op("get", "/pubkey", "system", "Trusted signing keys", None,
   desc="Active key and every key in the keyring with its revoked flag.")
op("get", "/leaderboard", "competition", "Verified rankings", None,
   desc="Aliased researcher rankings derived from the reward ledger.")
op("get", "/", "system", "The built single-page app", None, desc="Serves apps/web/dist/index.html.")
op("post", "/register", "auth", "Register a hunter account", None,
   {"email": (S, True), "password": (S, True), "role": (S, False)},
   "Only role=hunter can self-register; sponsor/judge/admin are provisioned by the operator CLI.")
op("post", "/login", "auth", "Sign in", None, {"email": (S, True), "password": (S, True)},
   "Returns a bearer token. Rate-limited.")
op("post", "/verify", "evidence", "Verify a receipt", None, {"receipt": (O, True)},
   "Checks the Ed25519 signature and the canonical hash against the keyring.")

# ---------------------------------------------------------------- core: signed in
op("get", "/me", "auth", "Current user", "auth")
op("post", "/logout", "auth", "Sign out", "auth", desc="Revokes the current session token.")
op("get", "/challenges", "competition", "List challenges", "auth",
   desc="Hunters: live, in-window challenges. Staff: their tenant's challenges. Includes authorized/joined flags.")
op("post", "/challenges", "competition", "Create a challenge", "sponsor",
   {"cid": (S, True), "title": (S, True), "track": (S, True), "scope": (S, True),
    "pool_inr": (I, True), "hours": (I, False)},
   "Created in status pending; the operator approves it (server.py approve ID).")
op("post", "/join", "competition", "Join a challenge", "auth", {"challenge_id": (S, True)},
   "Requires a live challenge with a valid authorization receipt.")
op("get", "/submissions", "competition", "List reports", "auth",
   desc="Hunter: own reports. Staff: tenant reports. Judge/admin see duplicate candidates.")
op("post", "/submit", "competition", "Submit a report", "hunter",
   {"cid": (S, True), "title": (S, True), "vtype": (S, True), "endpoint": (S, True),
    "target": (S, True), "metrics": (O, True)},
   "metrics = {av, ac, pr, ui, s, c, i, a} (CVSS 3.1 base metrics). Scope, deadline and join are enforced.")
op("post", "/triage", "remediation", "Record a judge decision", "judge",
   {"submission_id": (I, True), "decision": (S, True), "amount_inr": (I, False)},
   "decision: validated | duplicate | rejected | informative. A judge cannot decide their own report.")
op("post", "/fix", "remediation", "Record a remediation commit", "sponsor",
   {"submission_id": (I, True), "commit": (S, True)})
op("post", "/retest", "remediation", "Attest a retest", "judge",
   {"submission_id": (I, True), "passed": (B, True)})
op("post", "/credential", "talent", "Issue an achievement credential", "hunter",
   {"submission_id": (I, True)})
op("get", "/stats", "intelligence", "Operational counts", "auth",
   desc="Counts by submission status, challenge count, ledger totals — scoped to the caller.")
op("get", "/ledger", "commerce", "Reward ledger", "auth")
op("get", "/audit", "governance", "Audit log", "admin")
op("get", "/events", "evidence", "Tenant event log", "sponsor",
   desc="Signed, hash-chained events with count and head for independent verification.")

# ---------------------------------------------------------------- module pack 1
op("get", "/teams", "competition", "Teams and pending invites", "auth")
op("post", "/teams", "competition", "Create a team", "auth", {"name": (S, True)})
op("post", "/teams/invite", "competition", "Invite to a team", "auth", {"team_id": (I, True), "email": (S, True)})
op("post", "/teams/accept", "competition", "Accept a team invite", "auth", {"code": (S, True)})
op("get", "/compliance", "governance", "Compliance controls", "sponsor",
   desc="Six controls computed from live database and keyring state.")
op("get", "/disclosures", "governance", "Disclosures", "auth")
op("post", "/disclosures", "governance", "Start a disclosure", "sponsor",
   {"submission_id": (I, True), "advisory": (S, False)})
op("post", "/disclosures/advance", "governance", "Advance a disclosure state", "sponsor", {"id": (I, True)})
op("get", "/disputes", "governance", "Appeals", "auth")
op("post", "/disputes", "governance", "File an appeal", "hunter",
   {"submission_id": (I, True), "reason": (S, True)})
op("post", "/disputes/decide", "governance", "Decide an appeal", "judge",
   {"id": (I, True), "outcome": (S, True)})
op("get", "/vault", "evidence", "Vault metadata", "auth")
op("post", "/vault", "evidence", "Store encrypted evidence", "auth",
   {"submission_id": (I, True), "name": (S, False), "content": (S, True)})
op("post", "/vault/reveal", "evidence", "Decrypt evidence", "auth", {"id": (I, True)})
op("get", "/replay", "evidence", "Replay packages", "sponsor")
op("post", "/replay/package", "evidence", "Build a replay package", "sponsor", {"submission_id": (I, True)})
op("post", "/replay/verify", "evidence", "Verify a replay package", "auth", {"package": (O, True)})
op("get", "/trust", "evidence", "Issuer keys and revocation state", "auth")
op("post", "/trust/revoke", "evidence", "Revoke a key", "admin", {"kid": (S, True)})
op("get", "/hackbot", "ai", "Recent report assessments", "sponsor")
op("post", "/hackbot/assess", "ai", "Assess a report (rule baseline)", "sponsor",
   {"submission_id": (I, True)}, "Deterministic non-LLM baseline; the response carries llm: false.")
op("get", "/arena", "ai", "Arena runs", "sponsor")
op("post", "/arena/run", "ai", "Evaluate the baseline against human decisions", "sponsor")
op("get", "/bench", "ai", "Benchmark runs and dataset info", "auth")
op("post", "/bench/run", "ai", "Run the frozen 200-case benchmark", "auth")

# ---------------------------------------------------------------- module pack 2
op("get", "/agents", "ai", "Agent action approvals", "auth")
op("post", "/agents/request", "ai", "Request an agent action approval", "auth",
   {"agent": (S, False), "action": (S, True), "subject": (S, False), "note": (S, False)})
op("post", "/agents/decide", "ai", "Approve or reject an agent action", "judge",
   {"id": (I, True), "decision": (S, True)})
op("get", "/academy", "talent", "Courses, lessons and progress", "auth")
op("post", "/academy/complete", "talent", "Mark a lesson complete", "auth", {"lesson_id": (I, True)})
op("get", "/labs", "talent", "Lab catalog and sessions", "auth")
op("post", "/labs/start", "talent", "Start an authorized lab session", "auth",
   {"lab_id": (I, True), "challenge_id": (S, True)}, "Execution is disabled in this build.")
op("post", "/labs/end", "talent", "End a lab session", "auth", {"session_id": (I, True)})
op("get", "/campus", "talent", "Institutions and standings", "auth")
op("post", "/campus/institution", "talent", "Create an institution", "auth", {"name": (S, True), "code": (S, True)})
op("post", "/campus/join", "talent", "Join an institution", "auth", {"code": (S, True)})
op("get", "/talent", "talent", "Researcher profiles", "auth")
op("post", "/talent/profile", "talent", "Save my profile", "auth",
   {"headline": (S, False), "skills": (S, False), "consent": (B, False)})
op("get", "/sponsorhub", "commerce", "Sponsor organisation profile", "sponsor")
op("post", "/sponsorhub/profile", "commerce", "Save the organisation profile", "sponsor",
   {"org_name": (S, True), "contact": (S, False)})
op("post", "/sponsorhub/verify", "commerce", "Verify a sponsor organisation", "admin", {"tenant": (S, True)})
op("get", "/marketplace", "commerce", "Authorized live programs", "auth")
op("get", "/contracts", "commerce", "Contracts and acceptance state", "auth")
op("post", "/contracts", "commerce", "Publish a contract version", "sponsor", {"title": (S, True), "body": (S, True)})
op("post", "/contracts/accept", "commerce", "Accept a contract", "auth", {"contract_id": (I, True)})
op("get", "/funding", "commerce", "Budgets and allocations", "sponsor")
op("post", "/funding/allocate", "commerce", "Record an allocation", "sponsor",
   {"challenge_id": (S, True), "amount_inr": (I, True), "note": (S, False)})
op("get", "/devsecops", "remediation", "Repository links", "sponsor")
op("post", "/devsecops/link", "remediation", "Link a repository to a challenge", "sponsor",
   {"challenge_id": (S, True), "repo": (S, True), "branch": (S, False)})

# ---------------------------------------------------------------- module pack 3
op("get", "/graph", "intelligence", "Knowledge graph", "auth",
   desc="Nodes and edges derived from challenges, submissions, vulnerability types and aliases.")
op("post", "/graph/query", "intelligence", "Search the graph", "auth", {"q": (S, True)})
op("get", "/threatintel", "intelligence", "Indicators and matches", "sponsor")
op("post", "/threatintel", "intelligence", "Record an indicator", "sponsor",
   {"kind": (S, True), "value": (S, True), "confidence": (I, False), "source": (S, False), "license": (S, False)})
op("get", "/benchmarkhub", "intelligence", "Benchmark reports and runs", "sponsor")
op("post", "/benchmarkhub", "intelligence", "Publish a benchmark report", "sponsor",
   {"title": (S, True), "run_id": (I, True)})
op("post", "/benchmarkhub/verify", "intelligence", "Reproduce a benchmark report", "sponsor", {"id": (I, True)})
op("get", "/federation", "intelligence", "Peers and imports", "sponsor")
op("post", "/federation/peer", "intelligence", "Add a federation peer", "sponsor",
   {"name": (S, True), "endpoint": (S, True), "pubkey": (S, True)})
op("post", "/federation/verify", "intelligence", "Verify an imported receipt", "sponsor",
   {"peer_id": (I, True), "receipt": (O, True)})
op("post", "/federation/export", "intelligence", "Export a portable tenant bundle", "sponsor")



# ---------------------------------------------------------------- module pack 4 (the last 4 modules)
op("get", "/scopeguard", "governance", "Scope policies and authorization state", "auth")
op("post", "/scopeguard/policy", "governance", "Propose a scope policy", "sponsor",
   {"challenge_id": (S, True), "scope": (S, True), "note": (S, False)})
op("post", "/scopeguard/approve", "governance", "Approve a scope policy (signs the authorization)", "admin",
   {"challenge_id": (S, True)})
op("post", "/scopeguard/revoke", "governance", "Revoke a scope policy", "admin", {"challenge_id": (S, True)})
op("get", "/admin/users", "governance", "Users (aliases only)", "admin")
op("post", "/admin/role", "governance", "Change a user's role", "admin", {"user_id": (I, True), "role": (S, True)})
op("post", "/admin/disable", "governance", "Disable or enable a user", "admin",
   {"user_id": (I, True), "disabled": (B, True)})
op("get", "/duplicateiq", "ai", "Recent duplicate assessments", "sponsor")
op("post", "/duplicateiq/assess", "ai", "Assess duplicates for a report", "sponsor", {"submission_id": (I, True)})
op("get", "/regressionguard", "remediation", "Regression evidence records", "sponsor")
op("post", "/regressionguard/record", "remediation", "Record regression evidence (human-attested)", "judge",
   {"submission_id": (I, True), "commit": (S, True), "test_id": (S, True), "result": (S, True)})

# ---------------------------------------------------------------- MFA + sessions
op("get", "/mfa", "auth", "MFA status", "auth")
op("post", "/mfa/enroll", "auth", "Start TOTP enrolment", "auth")
op("post", "/mfa/activate", "auth", "Activate TOTP with a code", "auth", {"code": (S, True)})
op("post", "/mfa/disable", "auth", "Disable MFA", "auth", {"code": (S, True)})
op("post", "/login/mfa", "auth", "Exchange an mfa_token + TOTP code for a session", None,
   {"mfa_token": (S, True), "code": (S, True)})
op("post", "/mfa/recovery", "auth", "Exchange an mfa_token + recovery code for a session", None,
   {"mfa_token": (S, True), "code": (S, True)})
op("get", "/sessions", "auth", "My sessions", "auth")
op("post", "/sessions/revoke-all", "auth", "Revoke all my sessions", "auth")
op("post", "/sessions/rotate", "auth", "Rotate my session token", "auth")

# ---------------------------------------------------------------- email verification
op("get", "/email/status", "auth", "Is my email verified", "auth")
op("get", "/email/outbox", "auth", "Dev outbox (admin only)", "admin")
op("post", "/verify-email", "auth", "Verify an email with a token", None, {"token": (S, True)})
op("post", "/verify-email/resend", "auth", "Resend the verification token", None, {"email": (S, True)})

# ---------------------------------------------------------------- OIDC
op("get", "/oidc/status", "auth", "Is OIDC configured", None)
op("get", "/oidc/login", "auth", "Start OIDC login (returns the authorize URL)", None)
op("post", "/oidc/callback", "auth", "Finish OIDC login with code + state", None,
   {"code": (S, True), "state": (S, True)})



# ---------------------------------------------------------------- password reset
op("post", "/password-reset/request", "auth", "Request a password reset token by email", None, {"email": (S, True)})
op("post", "/password-reset/confirm", "auth", "Set a new password with a reset token", None,
   {"token": (S, True), "password": (S, True)})

# RC23 preflight approval, not runtime admission
op("get", "/execution-authorization", "execution", "Tenant educational catalog and approval records (preflight only)", "auth")
op("post", "/execution-authorization/request", "execution", "Sponsor requests exact pinned workload approval with fresh MFA", "sponsor",
   {"challenge_id": (S, True), "workload_id": (S, True), "catalog_sha256": (S, True),
    "source_digest": (S, True), "execution_policy_sha256": (S, True), "mfa_code": (S, True)},
   desc="Preflight only. Workload and policy are selected from verified local fixture bytes; no execution.")
op("post", "/execution-authorization/approve", "execution", "Independent judge signs exact request with fresh MFA", "judge",
   {"id": (S, True), "request_sha256": (S, True), "mfa_code": (S, True)})
op("post", "/execution-authorization/validate", "execution", "Check current preflight approval, never submit workload", "auth",
   {"id": (S, True), "receipt_sha256": (S, True)})
op("post", "/execution-authorization/revoke", "execution", "Revoke local preflight approval", "auth", {"id": (S, True)})

# ---------------------------------------------------------------- HackaSandbox read-only and legacy compatibility
op("get", "/execution-center", "execution", "Tenant-scoped status and independently verified evidence bytes", "sponsor")
op("get", "/exec/runtime", "execution", "Read-only tenant-bound runtime status", "auth")
op("post", "/exec/jobs", "execution", "Legacy create route: denied pending isolation and signed workload qualification", "sponsor",
   {"challenge_id": (S, True), "submission_id": (I, False), "repository": (S, True), "commit": (S, True),
    "module": (S, False), "capabilities": (S, False), "budgetSeconds": (I, False), "execution": (S, False),
    "prompt": (S, False)})
op("get", "/exec/jobs", "execution", "Execution jobs of my tenant", "auth")
op("get", "/exec/jobs/{id}", "execution", "One historical execution record (no runtime sync)", "auth")
op("post", "/exec/jobs/{id}/cancel", "execution", "Legacy cancellation route: disabled", "sponsor")
op("post", "/exec/jobs/{id}/approve", "execution", "Legacy approval route: disabled", "judge", {"decision": (S, True)})
op("post", "/exec/jobs/{id}/export", "execution", "Legacy export route: disabled", "judge")
op("post", "/exec/jobs/{id}/verify", "execution", "Check historical OSRP signature and binding (not full execution verification)", "auth")
op("get", "/exec/evidence", "execution", "OSRP execution receipts of my tenant", "auth")



# ---------------------------------------------------------------- RC24 pinned educational workload catalog
op("get", "/workloads", "execution", "The pinned educational workload catalog", "auth",
   desc="Immutable fixtures with pinned catalog and verified source digests; execution stays disabled.")


# ---------------------------------------------------------------- RC25 single-use leased admission
op("get", "/execution-admission", "execution", "Admissions of my tenant", "auth")
op("get", "/execution-admission/{id}", "execution", "One admission", "auth")
op("get", "/execution-admission/{id}/staging", "execution", "Exact catalog bytes to stage for this admission", "auth")
op("post", "/execution-admission/admit", "execution", "Admit a signed approval once and take a lease", "sponsor",
   {"approval_id": (S, True), "receipt_sha256": (S, True), "idempotency_key": (S, True)})
op("post", "/execution-admission/{id}/renew", "execution", "Renew a live lease", "sponsor", {"lease_token": (S, True)})
op("post", "/execution-admission/{id}/complete", "execution", "Complete an admission with its lease", "sponsor",
   {"lease_token": (S, True), "outcome": (S, True)})
op("post", "/execution-admission/{id}/cancel", "execution", "Cancel an admission", "sponsor")
op("post", "/execution-admission/{id}/reclaim", "execution", "Re-lease an expired admission (epoch + 1)", "sponsor")
op("post", "/execution-admission/sweep", "execution", "Expire leases past their time", "auth")


# ---------------------------------------------------------------- RC25/RC27 signed checkpoints
op("get", "/checkpoints", "evidence", "Signed checkpoints of my tenant", "auth")
op("post", "/checkpoints", "evidence", "Create and sign a checkpoint for the current chain head", "sponsor")
op("post", "/checkpoints/{id}/verify", "evidence", "Verify a checkpoint against the live chain (rollback / rewrite detection)", "auth")


op("get", "/blackboard/boards", "collaboration", "List my tenant's boards", "auth")
op("post", "/blackboard/boards", "collaboration", "Create a tenant-scoped board", "auth",
   {"name": (S, True), "description": (S, False)})
op("get", "/blackboard/boards/{id}/members", "collaboration", "List board members", "auth")
op("post", "/blackboard/boards/{id}/members", "collaboration", "Add or update a same-tenant board member", "auth",
   {"email": (S, True), "role": (S, True)})
op("get", "/blackboard/boards/{id}/regions", "collaboration", "List regions visible under board and region ACLs", "auth")
op("post", "/blackboard/boards/{id}/regions", "collaboration", "Create a knowledge region", "auth",
   {"name": (S, True), "premise": (S, True), "acl": (O, False)})
op("get", "/blackboard/boards/{id}/contributions", "collaboration", "List ACL-visible contributions", "auth")
op("post", "/blackboard/boards/{id}/contributions", "collaboration", "Create a contribution (suspicious instruction content is quarantined)", "auth",
   {"region_id": (I, True), "content": (S, True), "agent": (S, False), "source": (S, False), "model": (S, False), "tokens": (I, False), "cost_usd": (N, False)})
op("post", "/blackboard/boards/{id}/contributions/{contribution_id}/decision", "collaboration", "Record a human contribution decision", "auth",
   {"state": (S, True), "reason": (S, False)})
op("post", "/blackboard/boards/{id}/search", "collaboration", "Search active ACL-visible contributions", "auth",
   {"query": (S, True), "limit": (I, False)})
op("get", "/blackboard/boards/{id}/tasks", "collaboration", "List board tasks", "auth")
op("post", "/blackboard/boards/{id}/tasks", "collaboration", "Create a board task", "auth",
   {"title": (S, True), "description": (S, False), "assignee": (S, False)})
op("post", "/blackboard/boards/{id}/tasks/{task_id}/state", "collaboration", "Update a task's non-completion state", "auth",
   {"state": (S, True)})
op("post", "/blackboard/boards/{id}/tasks/{task_id}/claim", "collaboration", "Acquire a fenced expiring task lease", "auth",
   {"lease_seconds": (I, False)})
op("post", "/blackboard/boards/{id}/tasks/{task_id}/renew", "collaboration", "Renew a task lease", "auth",
   {"lease_token": (S, True), "lease_seconds": (I, False)})
op("post", "/blackboard/boards/{id}/tasks/{task_id}/complete", "collaboration", "Complete a task using its lease token", "auth",
   {"lease_token": (S, True)})
op("get", "/blackboard/boards/{id}/snapshots", "collaboration", "List immutable board snapshots", "auth")
op("post", "/blackboard/boards/{id}/snapshots", "collaboration", "Create a SHA-256 board snapshot", "auth")
op("get", "/blackboard/boards/{id}/snapshots/{snapshot_id}", "collaboration", "Verify a board snapshot digest", "auth")
op("get", "/blackboard/boards/{id}/events", "collaboration", "List board event chain", "auth")


# RC31 data-only collaboration registries
op("get", "/blackboard/boards/{id}/events/verify", "collaboration", "Verify local board chain (owner)", "auth")
op("get", "/blackboard/boards/{id}/agents", "collaboration", "Declared agent metadata only", "auth")
op("post", "/blackboard/boards/{id}/agents", "collaboration", "Register agent metadata; no action execution", "auth", {"name": (S, True)})
op("get", "/blackboard/boards/{id}/tools", "collaboration", "Declared tool metadata only", "auth")
op("post", "/blackboard/boards/{id}/tools", "collaboration", "Propose tool metadata; no invocation", "auth", {"name": (S, True), "description": (S, True)})
op("post", "/blackboard/boards/{id}/tools/{tool_id}/decision", "collaboration", "Human tool metadata decision", "auth", {"state": (S, True)})
op("get", "/blackboard/boards/{id}/handoffs", "collaboration", "List data-only handoff records", "auth")
op("post", "/blackboard/boards/{id}/handoffs", "collaboration", "Propose data-only handoff", "auth", {"from_agent": (S, True), "to_agent": (S, True), "message": (S, True)})
op("post", "/blackboard/boards/{id}/handoffs/{handoff_id}/decision", "collaboration", "Human handoff state transition", "auth", {"state": (S, True)})
op("post", "/notebooks/{id}/external-export", "learning", "Export source-only, unexecuted notebook package", "auth", {"provider": (S, True)})

op("get", "/agentgit/repos", "source-control", "List tenant-local Git repositories", "auth")
op("post", "/agentgit/repos", "source-control", "Create a tenant-private local bare Git repository", "auth",
   {"name": (S, True), "description": (S, False)})
op("get", "/agentgit/repos/{id}/branches", "source-control", "List local Git branches", "auth")
op("post", "/agentgit/repos/{id}/branches", "source-control", "Create a local Git branch", "auth",
   {"name": (S, True), "from": (S, False)})
op("get", "/agentgit/repos/{id}/commits", "source-control", "List Git commit history", "auth")
op("get", "/agentgit/repos/{id}/files/{branch}", "source-control", "List files in a Git branch", "auth")
op("get", "/agentgit/repos/{id}/file/{branch}/{path}", "source-control", "Read a text file from a Git branch", "auth")
op("post", "/agentgit/repos/{id}/files", "source-control", "Write a file and create a real Git commit (default branch protected)", "auth",
   {"branch": (S, True), "path": (S, True), "content": (S, True), "message": (S, False)})
op("get", "/agentgit/repos/{id}/pulls", "source-control", "List local pull requests and reviews", "auth")
op("post", "/agentgit/repos/{id}/pulls", "source-control", "Open a pull request between local branches", "auth",
   {"title": (S, True), "source_branch": (S, True), "target_branch": (S, False)})
op("get", "/agentgit/repos/{id}/pulls/{pull_id}/diff", "source-control", "Read a bounded local Git pull-request diff", "auth")
op("post", "/agentgit/repos/{id}/pulls/{pull_id}/review", "source-control", "Record an independent pull-request review", "auth",
   {"decision": (S, True), "comment": (S, False)})
op("post", "/agentgit/repos/{id}/pulls/{pull_id}/merge", "source-control", "Merge an approved pull request into the protected target branch", "auth",
   {"strategy": (S, False)})

op("get", "/agentgit/status", "source-control", "Local Git opt-in status", "auth")
op("get", "/agentgit/repos/{id}/members", "source-control", "List repository members", "auth")
op("post", "/agentgit/repos/{id}/members", "source-control", "Grant a same-tenant repository role", "auth", {"email": (S, True), "role": (S, True)})
op("post", "/agentgit/repos/{id}/members/{user_id}/remove", "source-control", "Revoke repository membership", "auth")
op("get", "/agentgit/repos/{id}/bundle", "source-control", "Export local Git bundle (no remote)", "auth")
op("get", "/agentgit/repos/{id}/events", "source-control", "List local repository audit records", "auth")
op("get", "/agentgit/repos/{id}/events/verify", "source-control", "Verify local repository hash chain", "auth")
op("post", "/agentgit/repos/{id}/pulls/{pull_id}/refresh", "source-control", "Refresh exact local branch snapshot and invalidate reviews", "auth")

# ---------------------------------------------------------------- RC28 educational notebooks (simulated kernel)
op("get", "/notebooks", "learning", "Notebooks of my tenant", "auth")
op("get", "/notebooks/catalog", "learning", "Runtimes, datasets and models (educational samples)", "auth")
op("get", "/notebooks/{id}", "learning", "One notebook with its cells", "auth")
op("post", "/notebooks", "learning", "Create a notebook", "auth", {"title": (S, False)})
op("post", "/notebooks/{id}/cells", "learning", "Add a cell", "auth", {"kind": (S, True), "source": (S, True)})
op("post", "/notebooks/{id}/cells/{cid}", "learning", "Edit a cell's source", "auth", {"source": (S, True)})
op("post", "/notebooks/{id}/cells/{cid}/delete", "learning", "Delete a cell", "auth")
op("post", "/notebooks/{id}/cells/{cid}/run", "learning", "Run one code cell (simulated kernel)", "auth", {"score": (S, False)})
op("post", "/notebooks/{id}/run", "learning", "Run every code cell (simulated kernel)", "auth", {"score": (S, False)})
op("get", "/notebooks/{id}/export", "learning", "Export the notebook as nbformat 4.5 (.ipynb)", "auth")
op("post", "/notebooks/{id}/restart", "learning", "Restart the simulated kernel (clears outputs)", "auth")

# ---------------------------------------------------------------- receipt protocol v1 (blueprint prompts 1-12)
op("get", "/receipts/types", "evidence", "Receipt event types of protocol v1", "auth")
op("get", "/receipts", "evidence", "Recent receipts of my tenant (index)", "auth")
op("get", "/receipts/{id}", "evidence", "One receipt with its signed payload", "auth")
op("get", "/receipts/export", "evidence", "Export my tenant's receipts as a verifiable bundle", "auth")
op("post", "/receipts/verify", "evidence", "Verify a receipt bundle offline-style (signatures + links)", "auth",
   {"bundle": (O, True), "expected": (O, False)})
op("post", "/receipts/anchor", "evidence", "Compute and store a Merkle anchor over my receipts", "auth")
op("get", "/receipts/anchors", "evidence", "Merkle anchors of my tenant", "auth")
op("post", "/identity/agents", "governance", "Issue an agent identity", "auth",
   {"name": (S, True), "model": (S, False), "tools": (O, False), "expires_in_seconds": (I, False)})
op("get", "/identity/agents", "governance", "Agent identities of my tenant", "auth")
op("get", "/identity/agents/{id}", "governance", "One agent identity", "auth")
op("post", "/identity/agents/{id}/delegate", "governance", "Delegate a child agent identity", "auth",
   {"name": (S, True), "tools": (O, False), "expires_in_seconds": (I, False)})
op("post", "/identity/agents/{id}/revoke", "governance", "Revoke an agent identity", "auth", {"reason": (S, False)})
op("post", "/scope/tokens", "governance", "Issue a signed scope token", "auth",
   {"targets": (O, True), "tool_classes": (O, False), "budget_cap": (N, False), "expires_in_seconds": (I, False)})
op("get", "/scope/tokens", "governance", "Scope tokens of my tenant", "auth")
op("get", "/scope/tokens/{id}", "governance", "One scope token", "auth")
op("post", "/scope/authorize", "governance", "Authorize a tool call against a scope token", "auth",
   {"token_id": (S, True), "target": (S, True), "tool": (S, True), "cost": (N, False)})
op("post", "/mcp/servers", "ai", "Register an MCP server with pinned tool descriptions", "auth",
   {"name": (S, True), "tools": (O, True), "url": (S, False)})
op("get", "/mcp/tools", "ai", "Registered MCP tools", "auth")
op("post", "/mcp/tools/{id}/check", "ai", "Check a tool description against its pinned hash", "auth",
   {"description": (S, True)})
op("post", "/imports/sarif", "remediation", "Import SARIF findings as receipts", "auth", {"sarif": (O, True)})
op("get", "/asi/pack", "ai", "OWASP ASI01-ASI10 test pack", "auth")
op("post", "/asi/evaluate", "ai", "Record an ASI test result and score", "auth",
   {"agent_ref": (S, True), "test_id": (S, True), "passed": (B, True)})
op("get", "/compliance/pack", "governance", "Compliance evidence pack (dpdp, certin, eu-ai-act)", "auth")
op("post", "/guardian/kill", "governance", "Guardian kill: revoke an agent identity and its delegates", "auth",
   {"identity_id": (S, True), "reason": (S, False)})
op("post", "/retests", "remediation", "Record a retest result (passed or failed)", "auth",
   {"submission_id": (I, True), "result": (S, True), "commit": (S, False)})
op("get", "/retests", "remediation", "Retest records of my tenant", "auth")
op("post", "/escrows", "commerce", "Fund a bounty escrow", "auth",
   {"subject": (S, True), "amount": (N, True), "condition": (S, False)})
op("get", "/escrows", "commerce", "Escrows of my tenant", "auth")
op("post", "/escrows/{id}/release", "commerce", "Release an escrow only when its condition receipt exists", "auth")
op("post", "/credentials", "talent", "Issue a signed credential (SkillPassport)", "auth",
   {"subject": (S, True), "claims": (O, True), "expires_in_seconds": (I, False)})
op("get", "/credentials/{id}", "talent", "One credential with its signed receipt", "auth")
op("post", "/credentials/{id}/verify", "talent", "Verify a credential signature, expiry and revocation", "auth")
op("post", "/credentials/{id}/revoke", "talent", "Revoke a credential", "auth", {"reason": (S, False)})
op("get", "/sandbox/egress", "governance", "Egress allowlist derived from a scope token", "auth")
op("post", "/sandbox/egress", "governance", "Check whether a sandbox host is inside the scope token's allowlist", "auth",
   {"token_id": (S, True), "host": (S, True)})
op("get", "/benchmarklab", "intelligence", "Public BenchmarkLab: published benchmark reports with receipts", None)
op("post", "/benchmarklab/publish", "intelligence", "Publish a benchmark report to the public BenchmarkLab", "auth",
   {"report_id": (I, True)})
op("get", "/models/routing", "ai", "Model routing per task for my tenant", "auth")
op("post", "/models/routing", "ai", "Route a task to a model by configuration (frontier, open, local)", "auth",
   {"task": (S, True), "model": (S, True), "provider": (S, True)})
op("post", "/secrets/broker", "governance", "Broker a secret: encrypted at rest, the value is never returned", "auth",
   {"name": (S, True), "value": (S, True), "expires_in_seconds": (I, False)})
op("get", "/secrets/broker", "governance", "Secret handles of my tenant (no values)", "auth")
op("post", "/secrets/broker/{id}/inject", "governance", "Inject a brokered secret into a sandbox target", "auth",
   {"target": (S, True)})
op("post", "/secrets/broker/{id}/revoke", "governance", "Revoke a secret handle", "auth", {"reason": (S, False)})
op("get", "/deployment", "system", "Deployment facts: region label, storage, execution state, version", "auth")
op("get", "/notebooks/{id}/receipts", "learning", "Hash-chained receipts of the notebook", "auth")


def build():
    paths = {}
    for e in E:
        item = paths.setdefault(e["path"], {})
        o = {
            "summary": e["summary"],
            "tags": [e["tag"]],
            "operationId": e["method"] + "_" + (e["path"].strip("/").replace("/", "_").replace("-", "_")
                                                  .replace("{", "").replace("}", "") or "root"),
            "responses": {
                "200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object"}}}},
                "400": {"$ref": "#/components/responses/BadRequest"},
                "401": {"$ref": "#/components/responses/Unauthorized"},
                "403": {"$ref": "#/components/responses/Forbidden"},
            },
        }
        if e["desc"]:
            o["description"] = e["desc"]
        path_params = re.findall(r"\{([^{}]+)\}", e["path"])
        if path_params:
            o["parameters"] = [{"name": p, "in": "path", "required": True, "schema": {"type": "string"}} for p in path_params]
        if e["auth"] is None:
            o["security"] = []
        elif e["auth"] != "auth":
            o["description"] = (o.get("description", "") + " Required role: " + e["auth"] + ".").strip()
        if e["method"] == "post":
            props = {k: {"type": t} for k, (t, _) in e["body"].items()}
            req = [k for k, (_, r) in e["body"].items() if r]
            sch = {"type": "object", "properties": props}
            if req:
                sch["required"] = req
            o["requestBody"] = {"required": True, "content": {"application/json": {"schema": sch}}}
            if e["path"] in ("/register", "/login"):
                o["responses"]["201"] = {"description": "Created", "content": {"application/json": {"schema": {"type": "object"}}}}
        item[e["method"]] = o

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Bugython Ultimate 4.0 MAX PRO API",
            "version": "4.0.0-maxpro",
            "description": "The Verifiable Cybersecurity OS — authenticated JSON API for the 40 module workflows. "
                           "Auth: POST /login returns a bearer token; send it as `Authorization: Bearer <token>`.",
        },
        "servers": [{"url": "http://127.0.0.1:8787", "description": "local server"}],
        "security": [{"bearerAuth": []}],
        "tags": [{"name": t} for t in sorted({e["tag"] for e in E})],
        "paths": paths,
        "components": {
            "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer"}},
            "schemas": {
                "Error": {"type": "object", "properties": {"error": {"type": "string"}}, "required": ["error"]},
                "Receipt": {
                    "type": "object",
                    "properties": {
                        "payload": {"type": "object"},
                        "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                        "signature": {"type": "string"},
                        "signing": {"type": "string", "const": "Ed25519"},
                    },
                    "required": ["payload", "sha256", "signature"],
                },
            },
            "responses": {
                "BadRequest": {"description": "Invalid request", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                "Unauthorized": {"description": "Authentication required", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                "Forbidden": {"description": "Not permitted for this role/tenant", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
            },
        },
    }


def main():
    spec = build()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, indent=1)
        fh.write("\n")
    print("wrote", OUT, "-", len(spec["paths"]), "paths,", len(E), "operations")


if __name__ == "__main__":
    main()
