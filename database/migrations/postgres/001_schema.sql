-- Bugython Ultimate 4.0 MAX PRO — PostgreSQL schema
-- Mirrors the SQLite store exactly (same tables, same column order for the
-- positional INSERTs). Idempotent: safe to run on every start.

CREATE TABLE IF NOT EXISTS users(
  id SERIAL PRIMARY KEY, email TEXT UNIQUE, pw TEXT, role TEXT, tenant TEXT);

CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, user_id INTEGER, expires DOUBLE PRECISION);

CREATE TABLE IF NOT EXISTS challenges(
  id TEXT PRIMARY KEY, tenant TEXT, sponsor TEXT, title TEXT, track TEXT, scope TEXT,
  pool_inr INTEGER, deadline DOUBLE PRECISION, status TEXT);

CREATE TABLE IF NOT EXISTS joins(
  user_id INTEGER, challenge_id TEXT, UNIQUE(user_id, challenge_id));

CREATE TABLE IF NOT EXISTS submissions(
  id SERIAL PRIMARY KEY, challenge_id TEXT, tenant TEXT, hunter_id INTEGER, title TEXT,
  vtype TEXT, endpoint TEXT, target TEXT, score DOUBLE PRECISION, vector TEXT,
  status TEXT, receipt TEXT, created DOUBLE PRECISION);

CREATE TABLE IF NOT EXISTS ledger(
  id SERIAL PRIMARY KEY,
  submission_id INTEGER UNIQUE NOT NULL REFERENCES submissions(id),
  hunter_id INTEGER, points INTEGER, amount_inr INTEGER CHECK(amount_inr>=0),
  created DOUBLE PRECISION);

CREATE TABLE IF NOT EXISTS audit(
  id SERIAL PRIMARY KEY, actor TEXT, action TEXT, detail TEXT, created DOUBLE PRECISION);

CREATE TABLE IF NOT EXISTS decisions(
  submission_id INTEGER PRIMARY KEY REFERENCES submissions(id), receipt TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS rate(k TEXT, t DOUBLE PRECISION);

CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS authorizations(
  challenge_id TEXT PRIMARY KEY REFERENCES challenges(id), receipt TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS events(
  tenant TEXT, seq INTEGER, sha TEXT UNIQUE, receipt TEXT NOT NULL,
  PRIMARY KEY(tenant, seq));

-- extension pack 1
CREATE TABLE IF NOT EXISTS teams(
  id SERIAL PRIMARY KEY, name TEXT NOT NULL, owner_id INTEGER NOT NULL, tenant TEXT,
  created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS team_members(
  team_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL,
  UNIQUE(team_id, user_id));
CREATE TABLE IF NOT EXISTS team_invites(
  code TEXT PRIMARY KEY, team_id INTEGER NOT NULL, email TEXT NOT NULL,
  created DOUBLE PRECISION, accepted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS disclosures(
  id SERIAL PRIMARY KEY, submission_id INTEGER NOT NULL, tenant TEXT, state TEXT NOT NULL,
  advisory TEXT, created DOUBLE PRECISION, updated DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS disputes(
  id SERIAL PRIMARY KEY, submission_id INTEGER NOT NULL, tenant TEXT, hunter_id INTEGER NOT NULL,
  reason TEXT, state TEXT NOT NULL, outcome TEXT, judge_id INTEGER,
  created DOUBLE PRECISION, decided DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS vault(
  id SERIAL PRIMARY KEY, tenant TEXT, submission_id INTEGER, owner_id INTEGER, name TEXT,
  sha256 TEXT, ciphertext BYTEA, created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS replay_packages(
  id SERIAL PRIMARY KEY, tenant TEXT, submission_id INTEGER, package TEXT,
  created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS hackbot_assessments(
  id SERIAL PRIMARY KEY, submission_id INTEGER, tenant TEXT, assessment TEXT,
  created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS bench_runs(
  id SERIAL PRIMARY KEY, tenant TEXT, model TEXT, dataset TEXT, metrics TEXT,
  digest TEXT, created DOUBLE PRECISION);

-- extension pack 2
CREATE TABLE IF NOT EXISTS agent_actions(
  id SERIAL PRIMARY KEY, tenant TEXT, agent TEXT, action TEXT, subject TEXT, state TEXT,
  requested_by INTEGER, decided_by INTEGER, note TEXT, receipt TEXT,
  created DOUBLE PRECISION, decided DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS academy_courses(
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE, title TEXT, domain TEXT, level TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS academy_lessons(
  id SERIAL PRIMARY KEY, course_id INTEGER, ord INTEGER, title TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS academy_progress(
  user_id INTEGER, lesson_id INTEGER, at DOUBLE PRECISION, UNIQUE(user_id, lesson_id));
CREATE TABLE IF NOT EXISTS labs(
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE, title TEXT, domain TEXT, difficulty TEXT, objectives TEXT);
CREATE TABLE IF NOT EXISTS lab_sessions(
  id SERIAL PRIMARY KEY, lab_id INTEGER, user_id INTEGER, challenge_id TEXT, state TEXT,
  created DOUBLE PRECISION, ended DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS institutions(
  id SERIAL PRIMARY KEY, name TEXT UNIQUE, code TEXT UNIQUE, owner_id INTEGER,
  created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS institution_members(
  institution_id INTEGER, user_id INTEGER, role TEXT, UNIQUE(institution_id, user_id));
CREATE TABLE IF NOT EXISTS talent_profiles(
  user_id INTEGER PRIMARY KEY, headline TEXT, skills TEXT, consent INTEGER DEFAULT 0,
  updated DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS sponsor_profiles(
  tenant TEXT PRIMARY KEY, org_name TEXT, contact TEXT, verified INTEGER DEFAULT 0,
  verified_by INTEGER, verified_at DOUBLE PRECISION, updated DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS contracts(
  id SERIAL PRIMARY KEY, tenant TEXT, version INTEGER, title TEXT, body TEXT,
  created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS contract_acceptances(
  contract_id INTEGER, user_id INTEGER, accepted_at DOUBLE PRECISION, digest TEXT,
  UNIQUE(contract_id, user_id));
CREATE TABLE IF NOT EXISTS funding_allocations(
  id SERIAL PRIMARY KEY, tenant TEXT, challenge_id TEXT, amount_inr INTEGER, note TEXT,
  created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS repo_links(
  id SERIAL PRIMARY KEY, tenant TEXT, challenge_id TEXT, repo TEXT, branch TEXT,
  created DOUBLE PRECISION, created_by INTEGER);

-- extension pack 3
CREATE TABLE IF NOT EXISTS indicators(
  id SERIAL PRIMARY KEY, tenant TEXT, kind TEXT, value TEXT, confidence INTEGER,
  source TEXT, license TEXT, created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS benchmark_reports(
  id SERIAL PRIMARY KEY, tenant TEXT, title TEXT, run_id INTEGER, dataset TEXT,
  metrics TEXT, digest TEXT, created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS federation_peers(
  id SERIAL PRIMARY KEY, tenant TEXT, name TEXT, endpoint TEXT, pubkey TEXT,
  created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS federation_imports(
  id SERIAL PRIMARY KEY, tenant TEXT, peer_id INTEGER, receipt_sha256 TEXT, kind TEXT,
  verified INTEGER, created DOUBLE PRECISION);

-- indexes on the hot lookups
CREATE INDEX IF NOT EXISTS idx_submissions_tenant ON submissions(tenant);
CREATE INDEX IF NOT EXISTS idx_submissions_hunter ON submissions(hunter_id);
CREATE INDEX IF NOT EXISTS idx_events_tenant_seq ON events(tenant, seq);
CREATE INDEX IF NOT EXISTS idx_ledger_hunter ON ledger(hunter_id);

-- module pack 4 (ScopeGuard, AdminControl, DuplicateIQ, RegressionGuard) + MFA/sessions
CREATE TABLE IF NOT EXISTS scope_policies(challenge_id TEXT PRIMARY KEY, tenant TEXT, scope TEXT, note TEXT,
    state TEXT, proposed_by INTEGER, proposed_at DOUBLE PRECISION, decided_by INTEGER, decided_at DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS user_flags(user_id INTEGER PRIMARY KEY, disabled INTEGER DEFAULT 0, updated DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS duplicate_assessments(id SERIAL PRIMARY KEY, tenant TEXT, submission_id INTEGER,
    candidates TEXT, created DOUBLE PRECISION, created_by INTEGER);
CREATE TABLE IF NOT EXISTS regression_records(id SERIAL PRIMARY KEY, tenant TEXT, submission_id INTEGER,
    commit_ref TEXT, test_id TEXT, result TEXT, evidence_sha256 TEXT, kind TEXT, recorded_by INTEGER, created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS mfa(user_id INTEGER PRIMARY KEY, secret TEXT, active INTEGER DEFAULT 0, last_step INTEGER DEFAULT 0, created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS mfa_recovery(user_id INTEGER, code_hash TEXT, used INTEGER DEFAULT 0, PRIMARY KEY(user_id, code_hash));
CREATE TABLE IF NOT EXISTS session_meta(token_hash TEXT PRIMARY KEY, created DOUBLE PRECISION, last_used DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS mfa_pending(token_hash TEXT PRIMARY KEY, user_id INTEGER, expires DOUBLE PRECISION);

-- email verification + OIDC state
CREATE TABLE IF NOT EXISTS email_verified(user_id INTEGER PRIMARY KEY, verified_at DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS email_tokens(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires DOUBLE PRECISION, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS outbox(id SERIAL PRIMARY KEY, to_addr TEXT, subject TEXT, body TEXT, created DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS oidc_state(state TEXT PRIMARY KEY, nonce TEXT, created DOUBLE PRECISION, expires DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS password_reset(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires DOUBLE PRECISION, used INTEGER DEFAULT 0);

-- Legacy execution records (read-only after RC23).

CREATE TABLE IF NOT EXISTS hsx_runtime(id INTEGER PRIMARY KEY, url TEXT, name TEXT, schema TEXT, execution TEXT,
    inference TEXT, public_key_pem TEXT, public_key_sha256 TEXT, seen DOUBLE PRECISION, tasks_total INTEGER);
CREATE TABLE IF NOT EXISTS hsx_jobs(id INTEGER PRIMARY KEY, task_id TEXT, tenant TEXT, challenge_id TEXT,
    submission_id INTEGER, module TEXT, project TEXT, repository TEXT, commit_ref TEXT, capabilities TEXT,
    budget_seconds INTEGER, execution TEXT, state TEXT, created DOUBLE PRECISION, created_by INTEGER, policy_digest TEXT,
    authorization_sha256 TEXT, manifest_digest TEXT, outcome TEXT, artifacts TEXT, osrp_receipt TEXT,
    verified INTEGER, updated DOUBLE PRECISION);

-- RC23 preflight approvals: no execution or runtime mutations.
CREATE TABLE IF NOT EXISTS execution_approvals(
    id TEXT PRIMARY KEY, tenant TEXT NOT NULL, request_json TEXT NOT NULL,
    state TEXT NOT NULL, receipt TEXT, revoked_at INTEGER);
CREATE INDEX IF NOT EXISTS execution_approvals_tenant ON execution_approvals(tenant, id);

-- RC25 durable execution admission (single-use, leased, fenced)
CREATE TABLE IF NOT EXISTS execution_admissions(
    id SERIAL PRIMARY KEY, tenant TEXT, approval_id TEXT UNIQUE, receipt_sha256 TEXT,
    workload_id TEXT, state TEXT, lease_token TEXT, lease_epoch INTEGER, lease_expires DOUBLE PRECISION,
    idempotency_key TEXT UNIQUE, created DOUBLE PRECISION, updated DOUBLE PRECISION, completed_at DOUBLE PRECISION,
    outcome TEXT, cancelled_at DOUBLE PRECISION);
CREATE INDEX IF NOT EXISTS execution_admissions_tenant ON execution_admissions(tenant, id);

-- RC25/RC27 signed rollback-detection checkpoints
CREATE TABLE IF NOT EXISTS checkpoints(id SERIAL PRIMARY KEY, tenant TEXT, count INTEGER, head TEXT,
    created DOUBLE PRECISION, created_by INTEGER, receipt TEXT);
CREATE INDEX IF NOT EXISTS checkpoints_tenant ON checkpoints(tenant, id);

-- RC28 educational notebooks (simulated kernel)
CREATE TABLE IF NOT EXISTS notebooks(id SERIAL PRIMARY KEY, tenant TEXT, owner INTEGER, title TEXT,
    created DOUBLE PRECISION, updated DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS notebook_cells(id SERIAL PRIMARY KEY, notebook_id INTEGER, pos INTEGER,
    kind TEXT, source TEXT, output TEXT, runs INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS notebook_cells_nb ON notebook_cells(notebook_id, pos);

-- RC28 notebooks: cell language + hash-chained receipts
ALTER TABLE notebook_cells ADD COLUMN IF NOT EXISTS lang TEXT DEFAULT 'python';
CREATE TABLE IF NOT EXISTS notebook_receipts(id SERIAL PRIMARY KEY, notebook_id INTEGER, seq INTEGER,
    hash TEXT, prev TEXT, actor TEXT, action TEXT, detail TEXT, ts DOUBLE PRECISION);

-- RC31 tenant collaboration (metadata only).
CREATE TABLE IF NOT EXISTS bb_boards(
 id BIGSERIAL PRIMARY KEY, tenant TEXT NOT NULL, name TEXT NOT NULL, description TEXT NOT NULL,
 owner_id INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_members(
 board_id BIGINT NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL,
 created DOUBLE PRECISION NOT NULL, PRIMARY KEY(board_id,user_id));
CREATE TABLE IF NOT EXISTS bb_regions(
 id BIGSERIAL PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 premise TEXT NOT NULL, seq INTEGER NOT NULL DEFAULT 0, acl TEXT NOT NULL,
 created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_contributions(
 id TEXT PRIMARY KEY, board_id BIGINT NOT NULL, region_id BIGINT NOT NULL, tenant TEXT NOT NULL,
 author_id INTEGER NOT NULL, agent TEXT NOT NULL, content TEXT NOT NULL, source TEXT NOT NULL,
 model TEXT NOT NULL, tokens INTEGER NOT NULL DEFAULT 0, cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
 supersedes TEXT, state TEXT NOT NULL DEFAULT 'active', reason TEXT, created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_tasks(
 id TEXT PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, title TEXT NOT NULL,
 description TEXT NOT NULL, assignee TEXT NOT NULL, state TEXT NOT NULL, created_by INTEGER NOT NULL,
 created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_events(
 id BIGSERIAL PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, seq INTEGER NOT NULL,
 prev_hash TEXT NOT NULL, hash TEXT NOT NULL, actor_id INTEGER NOT NULL, event TEXT NOT NULL,
 detail TEXT NOT NULL, created DOUBLE PRECISION NOT NULL, UNIQUE(board_id,seq));
CREATE INDEX IF NOT EXISTS bb_boards_tenant ON bb_boards(tenant,updated);
CREATE INDEX IF NOT EXISTS bb_regions_board ON bb_regions(board_id,id);
CREATE INDEX IF NOT EXISTS bb_contribs_region ON bb_contributions(board_id,region_id,created);
CREATE INDEX IF NOT EXISTS bb_tasks_board ON bb_tasks(board_id,created);
CREATE INDEX IF NOT EXISTS bb_events_board ON bb_events(board_id,seq);


-- AgentGit local bare repositories, pull requests, reviews and audit chain.

CREATE TABLE IF NOT EXISTS bb_snapshots(id BIGSERIAL PRIMARY KEY,board_id BIGINT NOT NULL,tenant TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,created_by INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS bb_task_leases(task_id TEXT PRIMARY KEY,tenant TEXT NOT NULL,owner_id INTEGER NOT NULL,token_hash TEXT NOT NULL,expires DOUBLE PRECISION NOT NULL,epoch INTEGER NOT NULL,updated DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS bb_snapshots_board ON bb_snapshots(board_id,created);


-- Blackboard agent registry, MCP tool catalog and durable A2A handoff queue.
CREATE TABLE IF NOT EXISTS bb_agents(
 id TEXT PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 role TEXT NOT NULL, model TEXT NOT NULL, mode TEXT NOT NULL, capabilities TEXT NOT NULL,
 state TEXT NOT NULL, created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL,
 updated DOUBLE PRECISION NOT NULL, UNIQUE(board_id,name));
CREATE TABLE IF NOT EXISTS bb_tools(
 id TEXT PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, name TEXT NOT NULL,
 description TEXT NOT NULL, input_schema TEXT NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL,
 reason TEXT, created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL,
 UNIQUE(board_id,name));
CREATE TABLE IF NOT EXISTS bb_handoffs(
 id TEXT PRIMARY KEY, board_id BIGINT NOT NULL, tenant TEXT NOT NULL, from_agent TEXT NOT NULL,
 to_agent TEXT NOT NULL, task_id TEXT, message TEXT NOT NULL, state TEXT NOT NULL,
 created_by INTEGER NOT NULL, created DOUBLE PRECISION NOT NULL, updated DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS bb_agents_board ON bb_agents(board_id,created);
CREATE INDEX IF NOT EXISTS bb_tools_board ON bb_tools(board_id,created);
CREATE INDEX IF NOT EXISTS bb_handoffs_board ON bb_handoffs(board_id,created);

-- RC31 explicitly opt-in local Git metadata.
CREATE TABLE IF NOT EXISTS ag_repos(id TEXT PRIMARY KEY,tenant TEXT NOT NULL,name TEXT NOT NULL,description TEXT NOT NULL,owner_id INTEGER NOT NULL,path TEXT NOT NULL,default_branch TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,UNIQUE(tenant,name));
CREATE TABLE IF NOT EXISTS ag_pulls(id TEXT PRIMARY KEY,repo_id TEXT NOT NULL,tenant TEXT NOT NULL,title TEXT NOT NULL,source_branch TEXT NOT NULL,target_branch TEXT NOT NULL,state TEXT NOT NULL,created_by INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL,merged_commit TEXT);
ALTER TABLE ag_pulls ADD COLUMN IF NOT EXISTS source_sha TEXT;
ALTER TABLE ag_pulls ADD COLUMN IF NOT EXISTS target_sha TEXT;
CREATE TABLE IF NOT EXISTS ag_reviews(id BIGSERIAL PRIMARY KEY,pull_id TEXT NOT NULL,tenant TEXT NOT NULL,reviewer_id INTEGER NOT NULL,decision TEXT NOT NULL,comment TEXT NOT NULL,created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS ag_events(id BIGSERIAL PRIMARY KEY,repo_id TEXT NOT NULL,tenant TEXT NOT NULL,seq INTEGER NOT NULL,prev_hash TEXT NOT NULL,hash TEXT NOT NULL,actor_id INTEGER NOT NULL,event TEXT NOT NULL,detail TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,UNIQUE(repo_id,seq));
CREATE TABLE IF NOT EXISTS ag_members(repo_id TEXT NOT NULL,tenant TEXT NOT NULL,user_id INTEGER NOT NULL,role TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,PRIMARY KEY(repo_id,user_id));
CREATE INDEX IF NOT EXISTS ag_members_user ON ag_members(tenant,user_id);
INSERT INTO ag_members(repo_id,tenant,user_id,role,created) SELECT id,tenant,owner_id,'owner',created FROM ag_repos ON CONFLICT(repo_id,user_id) DO NOTHING;
CREATE INDEX IF NOT EXISTS ag_repos_tenant ON ag_repos(tenant,created);
CREATE INDEX IF NOT EXISTS ag_pulls_repo ON ag_pulls(repo_id,created);
CREATE INDEX IF NOT EXISTS ag_events_repo ON ag_events(repo_id,seq);


-- Blackboard snapshots and fenced task leases.

-- Receipt protocol v1 (blueprint prompts 1-12): additive tables
CREATE TABLE IF NOT EXISTS receipt_index(receipt_id TEXT PRIMARY KEY, tenant TEXT NOT NULL, seq INTEGER NOT NULL,
  sha256 TEXT NOT NULL, event_type TEXT NOT NULL, actor_id TEXT, delegation TEXT, scope_token_hash TEXT,
  subject_hash TEXT, policy_engine TEXT, policy_result TEXT, policy_version TEXT, created DOUBLE PRECISION NOT NULL);
CREATE INDEX IF NOT EXISTS receipt_index_tenant ON receipt_index(tenant, seq);
CREATE TABLE IF NOT EXISTS receipt_anchors(id SERIAL PRIMARY KEY, tenant TEXT NOT NULL, count INTEGER NOT NULL,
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
CREATE TABLE IF NOT EXISTS import_findings(id SERIAL PRIMARY KEY, tenant TEXT NOT NULL, batch TEXT NOT NULL,
  title TEXT NOT NULL, severity TEXT, rule TEXT, location TEXT, receipt_sha TEXT, created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS asi_results(id SERIAL PRIMARY KEY, tenant TEXT NOT NULL, agent_ref TEXT NOT NULL,
  test_id TEXT NOT NULL, passed INTEGER NOT NULL, note TEXT, receipt_sha TEXT, created DOUBLE PRECISION NOT NULL,
  UNIQUE(tenant, agent_ref, test_id));
CREATE TABLE IF NOT EXISTS escrows(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, subject TEXT NOT NULL,
  amount REAL NOT NULL, condition TEXT NOT NULL, state TEXT NOT NULL, created DOUBLE PRECISION NOT NULL,
  released DOUBLE PRECISION, receipt_sha TEXT);
CREATE TABLE IF NOT EXISTS retest_records(id SERIAL PRIMARY KEY, tenant TEXT NOT NULL, submission_id INTEGER NOT NULL,
  commit_ref TEXT, result TEXT NOT NULL, created DOUBLE PRECISION NOT NULL, created_by INTEGER, receipt_sha TEXT);
CREATE TABLE IF NOT EXISTS credentials(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, subject TEXT NOT NULL,
  claims TEXT NOT NULL, expires DOUBLE PRECISION NOT NULL, revoked INTEGER NOT NULL DEFAULT 0,
  created DOUBLE PRECISION NOT NULL, receipt_sha TEXT);
CREATE TABLE IF NOT EXISTS benchmark_publications(id SERIAL PRIMARY KEY, report_id INTEGER NOT NULL,
  tenant TEXT NOT NULL, title TEXT NOT NULL, dataset TEXT NOT NULL, metrics TEXT NOT NULL, digest TEXT NOT NULL,
  created DOUBLE PRECISION NOT NULL, receipt_sha TEXT);
CREATE TABLE IF NOT EXISTS model_routing(tenant TEXT NOT NULL, task TEXT NOT NULL, model TEXT NOT NULL,
  provider TEXT NOT NULL, updated DOUBLE PRECISION NOT NULL, updated_by INTEGER, PRIMARY KEY(tenant, task));
CREATE TABLE IF NOT EXISTS secret_handles(id TEXT PRIMARY KEY, tenant TEXT NOT NULL, name TEXT NOT NULL,
  ciphertext BYTEA, value_sha256 TEXT NOT NULL, expires DOUBLE PRECISION NOT NULL, revoked INTEGER NOT NULL DEFAULT 0,
  created DOUBLE PRECISION NOT NULL, created_by INTEGER);
