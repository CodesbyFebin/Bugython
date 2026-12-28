"""Bugython Ultimate 4.0 MAX PRO - Python client.

Generated from docs/openapi.json (spec sha256: 0c74c5f68348583c3a193b6269f0b14b9b42de22be461f15f243b8b1e0cec094).
Do not edit by hand: python3 scripts/gen_sdk.py regenerates this file.
"""
import json
import urllib.error
import urllib.request
from urllib.parse import quote

SPEC_SHA256 = "0c74c5f68348583c3a193b6269f0b14b9b42de22be461f15f243b8b1e0cec094"


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__("%s: %s" % (status, message))
        self.status = status
        self.message = message


class BugythonClient:
    def __init__(self, base_url="http://127.0.0.1:8787", token=None, timeout=30):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method, path, body=None):
        data = None
        if body is not None:
            data = json.dumps({k: v for k, v in body.items() if v is not None}).encode()
        req = urllib.request.Request(self.base_url + path, data,
                                     {"Content-Type": "application/json"} if data else {})
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read()
                try:
                    return json.loads(raw) if raw else None
                except ValueError:               # e.g. GET / returns the SPA HTML
                    return raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error", str(e))
            except Exception:
                msg = str(e)
            raise ApiError(e.code, msg) from None

    def get_health(self):
        """Service health (GET /health)"""
        out = self._request("GET", '/health')
        return out

    def get_pubkey(self):
        """Trusted signing keys (GET /pubkey)"""
        out = self._request("GET", '/pubkey')
        return out

    def get_leaderboard(self):
        """Verified rankings (GET /leaderboard)"""
        out = self._request("GET", '/leaderboard')
        return out

    def get_root(self):
        """The built single-page app (GET /)"""
        out = self._request("GET", '/')
        return out

    def post_register(self, email, password, role=None):
        """Register a hunter account (POST /register)"""
        out = self._request("POST", '/register', {'email': email, 'password': password, 'role': role})
        return out

    def post_login(self, email, password):
        """Sign in (POST /login)"""
        out = self._request("POST", '/login', {'email': email, 'password': password})
        if isinstance(out, dict) and out.get("token"):
            self.token = out["token"]
        return out

    def post_verify(self, receipt):
        """Verify a receipt (POST /verify)"""
        out = self._request("POST", '/verify', {'receipt': receipt})
        return out

    def get_me(self):
        """Current user (GET /me)"""
        out = self._request("GET", '/me')
        return out

    def post_logout(self):
        """Sign out (POST /logout)"""
        out = self._request("POST", '/logout', {})
        self.token = None
        return out

    def get_challenges(self):
        """List challenges (GET /challenges)"""
        out = self._request("GET", '/challenges')
        return out

    def post_challenges(self, cid, title, track, scope, pool_inr, hours=None):
        """Create a challenge (POST /challenges)"""
        out = self._request("POST", '/challenges', {'cid': cid, 'title': title, 'track': track, 'scope': scope, 'pool_inr': pool_inr, 'hours': hours})
        return out

    def post_join(self, challenge_id):
        """Join a challenge (POST /join)"""
        out = self._request("POST", '/join', {'challenge_id': challenge_id})
        return out

    def get_submissions(self):
        """List reports (GET /submissions)"""
        out = self._request("GET", '/submissions')
        return out

    def post_submit(self, cid, title, vtype, endpoint, target, metrics):
        """Submit a report (POST /submit)"""
        out = self._request("POST", '/submit', {'cid': cid, 'title': title, 'vtype': vtype, 'endpoint': endpoint, 'target': target, 'metrics': metrics})
        return out

    def post_triage(self, submission_id, decision, amount_inr=None):
        """Record a judge decision (POST /triage)"""
        out = self._request("POST", '/triage', {'submission_id': submission_id, 'decision': decision, 'amount_inr': amount_inr})
        return out

    def post_fix(self, submission_id, commit):
        """Record a remediation commit (POST /fix)"""
        out = self._request("POST", '/fix', {'submission_id': submission_id, 'commit': commit})
        return out

    def post_retest(self, submission_id, passed):
        """Attest a retest (POST /retest)"""
        out = self._request("POST", '/retest', {'submission_id': submission_id, 'passed': passed})
        return out

    def post_credential(self, submission_id):
        """Issue an achievement credential (POST /credential)"""
        out = self._request("POST", '/credential', {'submission_id': submission_id})
        return out

    def get_stats(self):
        """Operational counts (GET /stats)"""
        out = self._request("GET", '/stats')
        return out

    def get_ledger(self):
        """Reward ledger (GET /ledger)"""
        out = self._request("GET", '/ledger')
        return out

    def get_audit(self):
        """Audit log (GET /audit)"""
        out = self._request("GET", '/audit')
        return out

    def get_events(self):
        """Tenant event log (GET /events)"""
        out = self._request("GET", '/events')
        return out

    def get_teams(self):
        """Teams and pending invites (GET /teams)"""
        out = self._request("GET", '/teams')
        return out

    def post_teams(self, name):
        """Create a team (POST /teams)"""
        out = self._request("POST", '/teams', {'name': name})
        return out

    def post_teams_invite(self, team_id, email):
        """Invite to a team (POST /teams/invite)"""
        out = self._request("POST", '/teams/invite', {'team_id': team_id, 'email': email})
        return out

    def post_teams_accept(self, code):
        """Accept a team invite (POST /teams/accept)"""
        out = self._request("POST", '/teams/accept', {'code': code})
        return out

    def get_compliance(self):
        """Compliance controls (GET /compliance)"""
        out = self._request("GET", '/compliance')
        return out

    def get_disclosures(self):
        """Disclosures (GET /disclosures)"""
        out = self._request("GET", '/disclosures')
        return out

    def post_disclosures(self, submission_id, advisory=None):
        """Start a disclosure (POST /disclosures)"""
        out = self._request("POST", '/disclosures', {'submission_id': submission_id, 'advisory': advisory})
        return out

    def post_disclosures_advance(self, id):
        """Advance a disclosure state (POST /disclosures/advance)"""
        out = self._request("POST", '/disclosures/advance', {'id': id})
        return out

    def get_disputes(self):
        """Appeals (GET /disputes)"""
        out = self._request("GET", '/disputes')
        return out

    def post_disputes(self, submission_id, reason):
        """File an appeal (POST /disputes)"""
        out = self._request("POST", '/disputes', {'submission_id': submission_id, 'reason': reason})
        return out

    def post_disputes_decide(self, id, outcome):
        """Decide an appeal (POST /disputes/decide)"""
        out = self._request("POST", '/disputes/decide', {'id': id, 'outcome': outcome})
        return out

    def get_vault(self):
        """Vault metadata (GET /vault)"""
        out = self._request("GET", '/vault')
        return out

    def post_vault(self, submission_id, content, name=None):
        """Store encrypted evidence (POST /vault)"""
        out = self._request("POST", '/vault', {'submission_id': submission_id, 'content': content, 'name': name})
        return out

    def post_vault_reveal(self, id):
        """Decrypt evidence (POST /vault/reveal)"""
        out = self._request("POST", '/vault/reveal', {'id': id})
        return out

    def get_replay(self):
        """Replay packages (GET /replay)"""
        out = self._request("GET", '/replay')
        return out

    def post_replay_package(self, submission_id):
        """Build a replay package (POST /replay/package)"""
        out = self._request("POST", '/replay/package', {'submission_id': submission_id})
        return out

    def post_replay_verify(self, package):
        """Verify a replay package (POST /replay/verify)"""
        out = self._request("POST", '/replay/verify', {'package': package})
        return out

    def get_trust(self):
        """Issuer keys and revocation state (GET /trust)"""
        out = self._request("GET", '/trust')
        return out

    def post_trust_revoke(self, kid):
        """Revoke a key (POST /trust/revoke)"""
        out = self._request("POST", '/trust/revoke', {'kid': kid})
        return out

    def get_hackbot(self):
        """Recent report assessments (GET /hackbot)"""
        out = self._request("GET", '/hackbot')
        return out

    def post_hackbot_assess(self, submission_id):
        """Assess a report (rule baseline) (POST /hackbot/assess)"""
        out = self._request("POST", '/hackbot/assess', {'submission_id': submission_id})
        return out

    def get_arena(self):
        """Arena runs (GET /arena)"""
        out = self._request("GET", '/arena')
        return out

    def post_arena_run(self):
        """Evaluate the baseline against human decisions (POST /arena/run)"""
        out = self._request("POST", '/arena/run', {})
        return out

    def get_bench(self):
        """Benchmark runs and dataset info (GET /bench)"""
        out = self._request("GET", '/bench')
        return out

    def post_bench_run(self):
        """Run the frozen 200-case benchmark (POST /bench/run)"""
        out = self._request("POST", '/bench/run', {})
        return out

    def get_agents(self):
        """Agent action approvals (GET /agents)"""
        out = self._request("GET", '/agents')
        return out

    def post_agents_request(self, action, agent=None, subject=None, note=None):
        """Request an agent action approval (POST /agents/request)"""
        out = self._request("POST", '/agents/request', {'action': action, 'agent': agent, 'subject': subject, 'note': note})
        return out

    def post_agents_decide(self, id, decision):
        """Approve or reject an agent action (POST /agents/decide)"""
        out = self._request("POST", '/agents/decide', {'id': id, 'decision': decision})
        return out

    def get_academy(self):
        """Courses, lessons and progress (GET /academy)"""
        out = self._request("GET", '/academy')
        return out

    def post_academy_complete(self, lesson_id):
        """Mark a lesson complete (POST /academy/complete)"""
        out = self._request("POST", '/academy/complete', {'lesson_id': lesson_id})
        return out

    def get_labs(self):
        """Lab catalog and sessions (GET /labs)"""
        out = self._request("GET", '/labs')
        return out

    def post_labs_start(self, lab_id, challenge_id):
        """Start an authorized lab session (POST /labs/start)"""
        out = self._request("POST", '/labs/start', {'lab_id': lab_id, 'challenge_id': challenge_id})
        return out

    def post_labs_end(self, session_id):
        """End a lab session (POST /labs/end)"""
        out = self._request("POST", '/labs/end', {'session_id': session_id})
        return out

    def get_campus(self):
        """Institutions and standings (GET /campus)"""
        out = self._request("GET", '/campus')
        return out

    def post_campus_institution(self, name, code):
        """Create an institution (POST /campus/institution)"""
        out = self._request("POST", '/campus/institution', {'name': name, 'code': code})
        return out

    def post_campus_join(self, code):
        """Join an institution (POST /campus/join)"""
        out = self._request("POST", '/campus/join', {'code': code})
        return out

    def get_talent(self):
        """Researcher profiles (GET /talent)"""
        out = self._request("GET", '/talent')
        return out

    def post_talent_profile(self, headline=None, skills=None, consent=None):
        """Save my profile (POST /talent/profile)"""
        out = self._request("POST", '/talent/profile', {'headline': headline, 'skills': skills, 'consent': consent})
        return out

    def get_sponsorhub(self):
        """Sponsor organisation profile (GET /sponsorhub)"""
        out = self._request("GET", '/sponsorhub')
        return out

    def post_sponsorhub_profile(self, org_name, contact=None):
        """Save the organisation profile (POST /sponsorhub/profile)"""
        out = self._request("POST", '/sponsorhub/profile', {'org_name': org_name, 'contact': contact})
        return out

    def post_sponsorhub_verify(self, tenant):
        """Verify a sponsor organisation (POST /sponsorhub/verify)"""
        out = self._request("POST", '/sponsorhub/verify', {'tenant': tenant})
        return out

    def get_marketplace(self):
        """Authorized live programs (GET /marketplace)"""
        out = self._request("GET", '/marketplace')
        return out

    def get_contracts(self):
        """Contracts and acceptance state (GET /contracts)"""
        out = self._request("GET", '/contracts')
        return out

    def post_contracts(self, title, body):
        """Publish a contract version (POST /contracts)"""
        out = self._request("POST", '/contracts', {'title': title, 'body': body})
        return out

    def post_contracts_accept(self, contract_id):
        """Accept a contract (POST /contracts/accept)"""
        out = self._request("POST", '/contracts/accept', {'contract_id': contract_id})
        return out

    def get_funding(self):
        """Budgets and allocations (GET /funding)"""
        out = self._request("GET", '/funding')
        return out

    def post_funding_allocate(self, challenge_id, amount_inr, note=None):
        """Record an allocation (POST /funding/allocate)"""
        out = self._request("POST", '/funding/allocate', {'challenge_id': challenge_id, 'amount_inr': amount_inr, 'note': note})
        return out

    def get_devsecops(self):
        """Repository links (GET /devsecops)"""
        out = self._request("GET", '/devsecops')
        return out

    def post_devsecops_link(self, challenge_id, repo, branch=None):
        """Link a repository to a challenge (POST /devsecops/link)"""
        out = self._request("POST", '/devsecops/link', {'challenge_id': challenge_id, 'repo': repo, 'branch': branch})
        return out

    def get_graph(self):
        """Knowledge graph (GET /graph)"""
        out = self._request("GET", '/graph')
        return out

    def post_graph_query(self, q):
        """Search the graph (POST /graph/query)"""
        out = self._request("POST", '/graph/query', {'q': q})
        return out

    def get_threatintel(self):
        """Indicators and matches (GET /threatintel)"""
        out = self._request("GET", '/threatintel')
        return out

    def post_threatintel(self, kind, value, confidence=None, source=None, license=None):
        """Record an indicator (POST /threatintel)"""
        out = self._request("POST", '/threatintel', {'kind': kind, 'value': value, 'confidence': confidence, 'source': source, 'license': license})
        return out

    def get_benchmarkhub(self):
        """Benchmark reports and runs (GET /benchmarkhub)"""
        out = self._request("GET", '/benchmarkhub')
        return out

    def post_benchmarkhub(self, title, run_id):
        """Publish a benchmark report (POST /benchmarkhub)"""
        out = self._request("POST", '/benchmarkhub', {'title': title, 'run_id': run_id})
        return out

    def post_benchmarkhub_verify(self, id):
        """Reproduce a benchmark report (POST /benchmarkhub/verify)"""
        out = self._request("POST", '/benchmarkhub/verify', {'id': id})
        return out

    def get_federation(self):
        """Peers and imports (GET /federation)"""
        out = self._request("GET", '/federation')
        return out

    def post_federation_peer(self, name, endpoint, pubkey):
        """Add a federation peer (POST /federation/peer)"""
        out = self._request("POST", '/federation/peer', {'name': name, 'endpoint': endpoint, 'pubkey': pubkey})
        return out

    def post_federation_verify(self, peer_id, receipt):
        """Verify an imported receipt (POST /federation/verify)"""
        out = self._request("POST", '/federation/verify', {'peer_id': peer_id, 'receipt': receipt})
        return out

    def post_federation_export(self):
        """Export a portable tenant bundle (POST /federation/export)"""
        out = self._request("POST", '/federation/export', {})
        return out

    def get_scopeguard(self):
        """Scope policies and authorization state (GET /scopeguard)"""
        out = self._request("GET", '/scopeguard')
        return out

    def post_scopeguard_policy(self, challenge_id, scope, note=None):
        """Propose a scope policy (POST /scopeguard/policy)"""
        out = self._request("POST", '/scopeguard/policy', {'challenge_id': challenge_id, 'scope': scope, 'note': note})
        return out

    def post_scopeguard_approve(self, challenge_id):
        """Approve a scope policy (signs the authorization) (POST /scopeguard/approve)"""
        out = self._request("POST", '/scopeguard/approve', {'challenge_id': challenge_id})
        return out

    def post_scopeguard_revoke(self, challenge_id):
        """Revoke a scope policy (POST /scopeguard/revoke)"""
        out = self._request("POST", '/scopeguard/revoke', {'challenge_id': challenge_id})
        return out

    def get_admin_users(self):
        """Users (aliases only) (GET /admin/users)"""
        out = self._request("GET", '/admin/users')
        return out

    def post_admin_role(self, user_id, role):
        """Change a user's role (POST /admin/role)"""
        out = self._request("POST", '/admin/role', {'user_id': user_id, 'role': role})
        return out

    def post_admin_disable(self, user_id, disabled):
        """Disable or enable a user (POST /admin/disable)"""
        out = self._request("POST", '/admin/disable', {'user_id': user_id, 'disabled': disabled})
        return out

    def get_duplicateiq(self):
        """Recent duplicate assessments (GET /duplicateiq)"""
        out = self._request("GET", '/duplicateiq')
        return out

    def post_duplicateiq_assess(self, submission_id):
        """Assess duplicates for a report (POST /duplicateiq/assess)"""
        out = self._request("POST", '/duplicateiq/assess', {'submission_id': submission_id})
        return out

    def get_regressionguard(self):
        """Regression evidence records (GET /regressionguard)"""
        out = self._request("GET", '/regressionguard')
        return out

    def post_regressionguard_record(self, submission_id, commit, test_id, result):
        """Record regression evidence (human-attested) (POST /regressionguard/record)"""
        out = self._request("POST", '/regressionguard/record', {'submission_id': submission_id, 'commit': commit, 'test_id': test_id, 'result': result})
        return out

    def get_mfa(self):
        """MFA status (GET /mfa)"""
        out = self._request("GET", '/mfa')
        return out

    def post_mfa_enroll(self):
        """Start TOTP enrolment (POST /mfa/enroll)"""
        out = self._request("POST", '/mfa/enroll', {})
        return out

    def post_mfa_activate(self, code):
        """Activate TOTP with a code (POST /mfa/activate)"""
        out = self._request("POST", '/mfa/activate', {'code': code})
        return out

    def post_mfa_disable(self, code):
        """Disable MFA (POST /mfa/disable)"""
        out = self._request("POST", '/mfa/disable', {'code': code})
        return out

    def post_login_mfa(self, mfa_token, code):
        """Exchange an mfa_token + TOTP code for a session (POST /login/mfa)"""
        out = self._request("POST", '/login/mfa', {'mfa_token': mfa_token, 'code': code})
        return out

    def post_mfa_recovery(self, mfa_token, code):
        """Exchange an mfa_token + recovery code for a session (POST /mfa/recovery)"""
        out = self._request("POST", '/mfa/recovery', {'mfa_token': mfa_token, 'code': code})
        return out

    def get_sessions(self):
        """My sessions (GET /sessions)"""
        out = self._request("GET", '/sessions')
        return out

    def post_sessions_revoke_all(self):
        """Revoke all my sessions (POST /sessions/revoke-all)"""
        out = self._request("POST", '/sessions/revoke-all', {})
        return out

    def post_sessions_rotate(self):
        """Rotate my session token (POST /sessions/rotate)"""
        out = self._request("POST", '/sessions/rotate', {})
        return out

    def get_email_status(self):
        """Is my email verified (GET /email/status)"""
        out = self._request("GET", '/email/status')
        return out

    def get_email_outbox(self):
        """Dev outbox (admin only) (GET /email/outbox)"""
        out = self._request("GET", '/email/outbox')
        return out

    def post_verify_email(self, token):
        """Verify an email with a token (POST /verify-email)"""
        out = self._request("POST", '/verify-email', {'token': token})
        return out

    def post_verify_email_resend(self, email):
        """Resend the verification token (POST /verify-email/resend)"""
        out = self._request("POST", '/verify-email/resend', {'email': email})
        return out

    def get_oidc_status(self):
        """Is OIDC configured (GET /oidc/status)"""
        out = self._request("GET", '/oidc/status')
        return out

    def get_oidc_login(self):
        """Start OIDC login (returns the authorize URL) (GET /oidc/login)"""
        out = self._request("GET", '/oidc/login')
        return out

    def post_oidc_callback(self, code, state):
        """Finish OIDC login with code + state (POST /oidc/callback)"""
        out = self._request("POST", '/oidc/callback', {'code': code, 'state': state})
        return out

    def post_password_reset_request(self, email):
        """Request a password reset token by email (POST /password-reset/request)"""
        out = self._request("POST", '/password-reset/request', {'email': email})
        return out

    def post_password_reset_confirm(self, token, password):
        """Set a new password with a reset token (POST /password-reset/confirm)"""
        out = self._request("POST", '/password-reset/confirm', {'token': token, 'password': password})
        return out

    def get_execution_authorization(self):
        """Tenant educational catalog and approval records (preflight only) (GET /execution-authorization)"""
        out = self._request("GET", '/execution-authorization')
        return out

    def post_execution_authorization_request(self, challenge_id, workload_id, catalog_sha256, source_digest, execution_policy_sha256, mfa_code):
        """Sponsor requests exact pinned workload approval with fresh MFA (POST /execution-authorization/request)"""
        out = self._request("POST", '/execution-authorization/request', {'challenge_id': challenge_id, 'workload_id': workload_id, 'catalog_sha256': catalog_sha256, 'source_digest': source_digest, 'execution_policy_sha256': execution_policy_sha256, 'mfa_code': mfa_code})
        return out

    def post_execution_authorization_approve(self, id, request_sha256, mfa_code):
        """Independent judge signs exact request with fresh MFA (POST /execution-authorization/approve)"""
        out = self._request("POST", '/execution-authorization/approve', {'id': id, 'request_sha256': request_sha256, 'mfa_code': mfa_code})
        return out

    def post_execution_authorization_validate(self, id, receipt_sha256):
        """Check current preflight approval, never submit workload (POST /execution-authorization/validate)"""
        out = self._request("POST", '/execution-authorization/validate', {'id': id, 'receipt_sha256': receipt_sha256})
        return out

    def post_execution_authorization_revoke(self, id):
        """Revoke local preflight approval (POST /execution-authorization/revoke)"""
        out = self._request("POST", '/execution-authorization/revoke', {'id': id})
        return out

    def get_execution_center(self):
        """Tenant-scoped status and independently verified evidence bytes (GET /execution-center)"""
        out = self._request("GET", '/execution-center')
        return out

    def get_exec_runtime(self):
        """Read-only tenant-bound runtime status (GET /exec/runtime)"""
        out = self._request("GET", '/exec/runtime')
        return out

    def get_exec_jobs(self):
        """Execution jobs of my tenant (GET /exec/jobs)"""
        out = self._request("GET", '/exec/jobs')
        return out

    def post_exec_jobs(self, challenge_id, repository, commit, submission_id=None, module=None, capabilities=None, budgetSeconds=None, execution=None, prompt=None):
        """Legacy create route: denied pending isolation and signed workload qualification (POST /exec/jobs)"""
        out = self._request("POST", '/exec/jobs', {'challenge_id': challenge_id, 'repository': repository, 'commit': commit, 'submission_id': submission_id, 'module': module, 'capabilities': capabilities, 'budgetSeconds': budgetSeconds, 'execution': execution, 'prompt': prompt})
        return out

    def get_exec_jobs_id(self, path_id):
        """One historical execution record (no runtime sync) (GET /exec/jobs/{id})"""
        out = self._request("GET", '/exec/jobs/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_exec_jobs_id_cancel(self, path_id):
        """Legacy cancellation route: disabled (POST /exec/jobs/{id}/cancel)"""
        out = self._request("POST", '/exec/jobs/{id}/cancel'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_exec_jobs_id_approve(self, path_id, decision):
        """Legacy approval route: disabled (POST /exec/jobs/{id}/approve)"""
        out = self._request("POST", '/exec/jobs/{id}/approve'.replace('{id}', quote(str(path_id), safe='')), {'decision': decision})
        return out

    def post_exec_jobs_id_export(self, path_id):
        """Legacy export route: disabled (POST /exec/jobs/{id}/export)"""
        out = self._request("POST", '/exec/jobs/{id}/export'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_exec_jobs_id_verify(self, path_id):
        """Check historical OSRP signature and binding (not full execution verification) (POST /exec/jobs/{id}/verify)"""
        out = self._request("POST", '/exec/jobs/{id}/verify'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def get_exec_evidence(self):
        """OSRP execution receipts of my tenant (GET /exec/evidence)"""
        out = self._request("GET", '/exec/evidence')
        return out

    def get_workloads(self):
        """The pinned educational workload catalog (GET /workloads)"""
        out = self._request("GET", '/workloads')
        return out

    def get_execution_admission(self):
        """Admissions of my tenant (GET /execution-admission)"""
        out = self._request("GET", '/execution-admission')
        return out

    def get_execution_admission_id(self, path_id):
        """One admission (GET /execution-admission/{id})"""
        out = self._request("GET", '/execution-admission/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_execution_admission_id_staging(self, path_id):
        """Exact catalog bytes to stage for this admission (GET /execution-admission/{id}/staging)"""
        out = self._request("GET", '/execution-admission/{id}/staging'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_execution_admission_admit(self, approval_id, receipt_sha256, idempotency_key):
        """Admit a signed approval once and take a lease (POST /execution-admission/admit)"""
        out = self._request("POST", '/execution-admission/admit', {'approval_id': approval_id, 'receipt_sha256': receipt_sha256, 'idempotency_key': idempotency_key})
        return out

    def post_execution_admission_id_renew(self, path_id, lease_token):
        """Renew a live lease (POST /execution-admission/{id}/renew)"""
        out = self._request("POST", '/execution-admission/{id}/renew'.replace('{id}', quote(str(path_id), safe='')), {'lease_token': lease_token})
        return out

    def post_execution_admission_id_complete(self, path_id, lease_token, outcome):
        """Complete an admission with its lease (POST /execution-admission/{id}/complete)"""
        out = self._request("POST", '/execution-admission/{id}/complete'.replace('{id}', quote(str(path_id), safe='')), {'lease_token': lease_token, 'outcome': outcome})
        return out

    def post_execution_admission_id_cancel(self, path_id):
        """Cancel an admission (POST /execution-admission/{id}/cancel)"""
        out = self._request("POST", '/execution-admission/{id}/cancel'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_execution_admission_id_reclaim(self, path_id):
        """Re-lease an expired admission (epoch + 1) (POST /execution-admission/{id}/reclaim)"""
        out = self._request("POST", '/execution-admission/{id}/reclaim'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_execution_admission_sweep(self):
        """Expire leases past their time (POST /execution-admission/sweep)"""
        out = self._request("POST", '/execution-admission/sweep', {})
        return out

    def get_checkpoints(self):
        """Signed checkpoints of my tenant (GET /checkpoints)"""
        out = self._request("GET", '/checkpoints')
        return out

    def post_checkpoints(self):
        """Create and sign a checkpoint for the current chain head (POST /checkpoints)"""
        out = self._request("POST", '/checkpoints', {})
        return out

    def post_checkpoints_id_verify(self, path_id):
        """Verify a checkpoint against the live chain (rollback / rewrite detection) (POST /checkpoints/{id}/verify)"""
        out = self._request("POST", '/checkpoints/{id}/verify'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def get_blackboard_boards(self):
        """List my tenant's boards (GET /blackboard/boards)"""
        out = self._request("GET", '/blackboard/boards')
        return out

    def post_blackboard_boards(self, name, description=None):
        """Create a tenant-scoped board (POST /blackboard/boards)"""
        out = self._request("POST", '/blackboard/boards', {'name': name, 'description': description})
        return out

    def get_blackboard_boards_id_members(self, path_id):
        """List board members (GET /blackboard/boards/{id}/members)"""
        out = self._request("GET", '/blackboard/boards/{id}/members'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_members(self, path_id, email, role):
        """Add or update a same-tenant board member (POST /blackboard/boards/{id}/members)"""
        out = self._request("POST", '/blackboard/boards/{id}/members'.replace('{id}', quote(str(path_id), safe='')), {'email': email, 'role': role})
        return out

    def get_blackboard_boards_id_regions(self, path_id):
        """List regions visible under board and region ACLs (GET /blackboard/boards/{id}/regions)"""
        out = self._request("GET", '/blackboard/boards/{id}/regions'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_regions(self, path_id, name, premise, acl=None):
        """Create a knowledge region (POST /blackboard/boards/{id}/regions)"""
        out = self._request("POST", '/blackboard/boards/{id}/regions'.replace('{id}', quote(str(path_id), safe='')), {'name': name, 'premise': premise, 'acl': acl})
        return out

    def get_blackboard_boards_id_contributions(self, path_id):
        """List ACL-visible contributions (GET /blackboard/boards/{id}/contributions)"""
        out = self._request("GET", '/blackboard/boards/{id}/contributions'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_contributions(self, path_id, region_id, content, agent=None, source=None, model=None, tokens=None, cost_usd=None):
        """Create a contribution (suspicious instruction content is quarantined) (POST /blackboard/boards/{id}/contributions)"""
        out = self._request("POST", '/blackboard/boards/{id}/contributions'.replace('{id}', quote(str(path_id), safe='')), {'region_id': region_id, 'content': content, 'agent': agent, 'source': source, 'model': model, 'tokens': tokens, 'cost_usd': cost_usd})
        return out

    def post_blackboard_boards_id_contributions_contribution_id_decision(self, path_id, path_contribution_id, state, reason=None):
        """Record a human contribution decision (POST /blackboard/boards/{id}/contributions/{contribution_id}/decision)"""
        out = self._request("POST", '/blackboard/boards/{id}/contributions/{contribution_id}/decision'.replace('{id}', quote(str(path_id), safe='')).replace('{contribution_id}', quote(str(path_contribution_id), safe='')), {'state': state, 'reason': reason})
        return out

    def post_blackboard_boards_id_search(self, path_id, query, limit=None):
        """Search active ACL-visible contributions (POST /blackboard/boards/{id}/search)"""
        out = self._request("POST", '/blackboard/boards/{id}/search'.replace('{id}', quote(str(path_id), safe='')), {'query': query, 'limit': limit})
        return out

    def get_blackboard_boards_id_tasks(self, path_id):
        """List board tasks (GET /blackboard/boards/{id}/tasks)"""
        out = self._request("GET", '/blackboard/boards/{id}/tasks'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_tasks(self, path_id, title, description=None, assignee=None):
        """Create a board task (POST /blackboard/boards/{id}/tasks)"""
        out = self._request("POST", '/blackboard/boards/{id}/tasks'.replace('{id}', quote(str(path_id), safe='')), {'title': title, 'description': description, 'assignee': assignee})
        return out

    def post_blackboard_boards_id_tasks_task_id_state(self, path_id, path_task_id, state):
        """Update a task's non-completion state (POST /blackboard/boards/{id}/tasks/{task_id}/state)"""
        out = self._request("POST", '/blackboard/boards/{id}/tasks/{task_id}/state'.replace('{id}', quote(str(path_id), safe='')).replace('{task_id}', quote(str(path_task_id), safe='')), {'state': state})
        return out

    def post_blackboard_boards_id_tasks_task_id_claim(self, path_id, path_task_id, lease_seconds=None):
        """Acquire a fenced expiring task lease (POST /blackboard/boards/{id}/tasks/{task_id}/claim)"""
        out = self._request("POST", '/blackboard/boards/{id}/tasks/{task_id}/claim'.replace('{id}', quote(str(path_id), safe='')).replace('{task_id}', quote(str(path_task_id), safe='')), {'lease_seconds': lease_seconds})
        return out

    def post_blackboard_boards_id_tasks_task_id_renew(self, path_id, path_task_id, lease_token, lease_seconds=None):
        """Renew a task lease (POST /blackboard/boards/{id}/tasks/{task_id}/renew)"""
        out = self._request("POST", '/blackboard/boards/{id}/tasks/{task_id}/renew'.replace('{id}', quote(str(path_id), safe='')).replace('{task_id}', quote(str(path_task_id), safe='')), {'lease_token': lease_token, 'lease_seconds': lease_seconds})
        return out

    def post_blackboard_boards_id_tasks_task_id_complete(self, path_id, path_task_id, lease_token):
        """Complete a task using its lease token (POST /blackboard/boards/{id}/tasks/{task_id}/complete)"""
        out = self._request("POST", '/blackboard/boards/{id}/tasks/{task_id}/complete'.replace('{id}', quote(str(path_id), safe='')).replace('{task_id}', quote(str(path_task_id), safe='')), {'lease_token': lease_token})
        return out

    def get_blackboard_boards_id_snapshots(self, path_id):
        """List immutable board snapshots (GET /blackboard/boards/{id}/snapshots)"""
        out = self._request("GET", '/blackboard/boards/{id}/snapshots'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_snapshots(self, path_id):
        """Create a SHA-256 board snapshot (POST /blackboard/boards/{id}/snapshots)"""
        out = self._request("POST", '/blackboard/boards/{id}/snapshots'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def get_blackboard_boards_id_snapshots_snapshot_id(self, path_id, path_snapshot_id):
        """Verify a board snapshot digest (GET /blackboard/boards/{id}/snapshots/{snapshot_id})"""
        out = self._request("GET", '/blackboard/boards/{id}/snapshots/{snapshot_id}'.replace('{id}', quote(str(path_id), safe='')).replace('{snapshot_id}', quote(str(path_snapshot_id), safe='')))
        return out

    def get_blackboard_boards_id_events(self, path_id):
        """List board event chain (GET /blackboard/boards/{id}/events)"""
        out = self._request("GET", '/blackboard/boards/{id}/events'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_blackboard_boards_id_events_verify(self, path_id):
        """Verify local board chain (owner) (GET /blackboard/boards/{id}/events/verify)"""
        out = self._request("GET", '/blackboard/boards/{id}/events/verify'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_blackboard_boards_id_agents(self, path_id):
        """Declared agent metadata only (GET /blackboard/boards/{id}/agents)"""
        out = self._request("GET", '/blackboard/boards/{id}/agents'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_agents(self, path_id, name):
        """Register agent metadata; no action execution (POST /blackboard/boards/{id}/agents)"""
        out = self._request("POST", '/blackboard/boards/{id}/agents'.replace('{id}', quote(str(path_id), safe='')), {'name': name})
        return out

    def get_blackboard_boards_id_tools(self, path_id):
        """Declared tool metadata only (GET /blackboard/boards/{id}/tools)"""
        out = self._request("GET", '/blackboard/boards/{id}/tools'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_tools(self, path_id, name, description):
        """Propose tool metadata; no invocation (POST /blackboard/boards/{id}/tools)"""
        out = self._request("POST", '/blackboard/boards/{id}/tools'.replace('{id}', quote(str(path_id), safe='')), {'name': name, 'description': description})
        return out

    def post_blackboard_boards_id_tools_tool_id_decision(self, path_id, path_tool_id, state):
        """Human tool metadata decision (POST /blackboard/boards/{id}/tools/{tool_id}/decision)"""
        out = self._request("POST", '/blackboard/boards/{id}/tools/{tool_id}/decision'.replace('{id}', quote(str(path_id), safe='')).replace('{tool_id}', quote(str(path_tool_id), safe='')), {'state': state})
        return out

    def get_blackboard_boards_id_handoffs(self, path_id):
        """List data-only handoff records (GET /blackboard/boards/{id}/handoffs)"""
        out = self._request("GET", '/blackboard/boards/{id}/handoffs'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_blackboard_boards_id_handoffs(self, path_id, from_agent, to_agent, message):
        """Propose data-only handoff (POST /blackboard/boards/{id}/handoffs)"""
        out = self._request("POST", '/blackboard/boards/{id}/handoffs'.replace('{id}', quote(str(path_id), safe='')), {'from_agent': from_agent, 'to_agent': to_agent, 'message': message})
        return out

    def post_blackboard_boards_id_handoffs_handoff_id_decision(self, path_id, path_handoff_id, state):
        """Human handoff state transition (POST /blackboard/boards/{id}/handoffs/{handoff_id}/decision)"""
        out = self._request("POST", '/blackboard/boards/{id}/handoffs/{handoff_id}/decision'.replace('{id}', quote(str(path_id), safe='')).replace('{handoff_id}', quote(str(path_handoff_id), safe='')), {'state': state})
        return out

    def post_notebooks_id_external_export(self, path_id, provider):
        """Export source-only, unexecuted notebook package (POST /notebooks/{id}/external-export)"""
        out = self._request("POST", '/notebooks/{id}/external-export'.replace('{id}', quote(str(path_id), safe='')), {'provider': provider})
        return out

    def get_agentgit_repos(self):
        """List tenant-local Git repositories (GET /agentgit/repos)"""
        out = self._request("GET", '/agentgit/repos')
        return out

    def post_agentgit_repos(self, name, description=None):
        """Create a tenant-private local bare Git repository (POST /agentgit/repos)"""
        out = self._request("POST", '/agentgit/repos', {'name': name, 'description': description})
        return out

    def get_agentgit_repos_id_branches(self, path_id):
        """List local Git branches (GET /agentgit/repos/{id}/branches)"""
        out = self._request("GET", '/agentgit/repos/{id}/branches'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_agentgit_repos_id_branches(self, path_id, name, from_=None):
        """Create a local Git branch (POST /agentgit/repos/{id}/branches)"""
        out = self._request("POST", '/agentgit/repos/{id}/branches'.replace('{id}', quote(str(path_id), safe='')), {'name': name, 'from': from_})
        return out

    def get_agentgit_repos_id_commits(self, path_id):
        """List Git commit history (GET /agentgit/repos/{id}/commits)"""
        out = self._request("GET", '/agentgit/repos/{id}/commits'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_agentgit_repos_id_files_branch(self, path_id, path_branch):
        """List files in a Git branch (GET /agentgit/repos/{id}/files/{branch})"""
        out = self._request("GET", '/agentgit/repos/{id}/files/{branch}'.replace('{id}', quote(str(path_id), safe='')).replace('{branch}', quote(str(path_branch), safe='')))
        return out

    def get_agentgit_repos_id_file_branch_path(self, path_id, path_branch, path_path):
        """Read a text file from a Git branch (GET /agentgit/repos/{id}/file/{branch}/{path})"""
        out = self._request("GET", '/agentgit/repos/{id}/file/{branch}/{path}'.replace('{id}', quote(str(path_id), safe='')).replace('{branch}', quote(str(path_branch), safe='')).replace('{path}', quote(str(path_path), safe='')))
        return out

    def post_agentgit_repos_id_files(self, path_id, branch, path, content, message=None):
        """Write a file and create a real Git commit (default branch protected) (POST /agentgit/repos/{id}/files)"""
        out = self._request("POST", '/agentgit/repos/{id}/files'.replace('{id}', quote(str(path_id), safe='')), {'branch': branch, 'path': path, 'content': content, 'message': message})
        return out

    def get_agentgit_repos_id_pulls(self, path_id):
        """List local pull requests and reviews (GET /agentgit/repos/{id}/pulls)"""
        out = self._request("GET", '/agentgit/repos/{id}/pulls'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_agentgit_repos_id_pulls(self, path_id, title, source_branch, target_branch=None):
        """Open a pull request between local branches (POST /agentgit/repos/{id}/pulls)"""
        out = self._request("POST", '/agentgit/repos/{id}/pulls'.replace('{id}', quote(str(path_id), safe='')), {'title': title, 'source_branch': source_branch, 'target_branch': target_branch})
        return out

    def get_agentgit_repos_id_pulls_pull_id_diff(self, path_id, path_pull_id):
        """Read a bounded local Git pull-request diff (GET /agentgit/repos/{id}/pulls/{pull_id}/diff)"""
        out = self._request("GET", '/agentgit/repos/{id}/pulls/{pull_id}/diff'.replace('{id}', quote(str(path_id), safe='')).replace('{pull_id}', quote(str(path_pull_id), safe='')))
        return out

    def post_agentgit_repos_id_pulls_pull_id_review(self, path_id, path_pull_id, decision, comment=None):
        """Record an independent pull-request review (POST /agentgit/repos/{id}/pulls/{pull_id}/review)"""
        out = self._request("POST", '/agentgit/repos/{id}/pulls/{pull_id}/review'.replace('{id}', quote(str(path_id), safe='')).replace('{pull_id}', quote(str(path_pull_id), safe='')), {'decision': decision, 'comment': comment})
        return out

    def post_agentgit_repos_id_pulls_pull_id_merge(self, path_id, path_pull_id, strategy=None):
        """Merge an approved pull request into the protected target branch (POST /agentgit/repos/{id}/pulls/{pull_id}/merge)"""
        out = self._request("POST", '/agentgit/repos/{id}/pulls/{pull_id}/merge'.replace('{id}', quote(str(path_id), safe='')).replace('{pull_id}', quote(str(path_pull_id), safe='')), {'strategy': strategy})
        return out

    def get_agentgit_status(self):
        """Local Git opt-in status (GET /agentgit/status)"""
        out = self._request("GET", '/agentgit/status')
        return out

    def get_agentgit_repos_id_members(self, path_id):
        """List repository members (GET /agentgit/repos/{id}/members)"""
        out = self._request("GET", '/agentgit/repos/{id}/members'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_agentgit_repos_id_members(self, path_id, email, role):
        """Grant a same-tenant repository role (POST /agentgit/repos/{id}/members)"""
        out = self._request("POST", '/agentgit/repos/{id}/members'.replace('{id}', quote(str(path_id), safe='')), {'email': email, 'role': role})
        return out

    def post_agentgit_repos_id_members_user_id_remove(self, path_id, path_user_id):
        """Revoke repository membership (POST /agentgit/repos/{id}/members/{user_id}/remove)"""
        out = self._request("POST", '/agentgit/repos/{id}/members/{user_id}/remove'.replace('{id}', quote(str(path_id), safe='')).replace('{user_id}', quote(str(path_user_id), safe='')), {})
        return out

    def get_agentgit_repos_id_bundle(self, path_id):
        """Export local Git bundle (no remote) (GET /agentgit/repos/{id}/bundle)"""
        out = self._request("GET", '/agentgit/repos/{id}/bundle'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_agentgit_repos_id_events(self, path_id):
        """List local repository audit records (GET /agentgit/repos/{id}/events)"""
        out = self._request("GET", '/agentgit/repos/{id}/events'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_agentgit_repos_id_events_verify(self, path_id):
        """Verify local repository hash chain (GET /agentgit/repos/{id}/events/verify)"""
        out = self._request("GET", '/agentgit/repos/{id}/events/verify'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_agentgit_repos_id_pulls_pull_id_refresh(self, path_id, path_pull_id):
        """Refresh exact local branch snapshot and invalidate reviews (POST /agentgit/repos/{id}/pulls/{pull_id}/refresh)"""
        out = self._request("POST", '/agentgit/repos/{id}/pulls/{pull_id}/refresh'.replace('{id}', quote(str(path_id), safe='')).replace('{pull_id}', quote(str(path_pull_id), safe='')), {})
        return out

    def get_notebooks(self):
        """Notebooks of my tenant (GET /notebooks)"""
        out = self._request("GET", '/notebooks')
        return out

    def post_notebooks(self, title=None):
        """Create a notebook (POST /notebooks)"""
        out = self._request("POST", '/notebooks', {'title': title})
        return out

    def get_notebooks_catalog(self):
        """Runtimes, datasets and models (educational samples) (GET /notebooks/catalog)"""
        out = self._request("GET", '/notebooks/catalog')
        return out

    def get_notebooks_id(self, path_id):
        """One notebook with its cells (GET /notebooks/{id})"""
        out = self._request("GET", '/notebooks/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_notebooks_id_cells(self, path_id, kind, source):
        """Add a cell (POST /notebooks/{id}/cells)"""
        out = self._request("POST", '/notebooks/{id}/cells'.replace('{id}', quote(str(path_id), safe='')), {'kind': kind, 'source': source})
        return out

    def post_notebooks_id_cells_cid(self, path_id, path_cid, source):
        """Edit a cell's source (POST /notebooks/{id}/cells/{cid})"""
        out = self._request("POST", '/notebooks/{id}/cells/{cid}'.replace('{id}', quote(str(path_id), safe='')).replace('{cid}', quote(str(path_cid), safe='')), {'source': source})
        return out

    def post_notebooks_id_cells_cid_delete(self, path_id, path_cid):
        """Delete a cell (POST /notebooks/{id}/cells/{cid}/delete)"""
        out = self._request("POST", '/notebooks/{id}/cells/{cid}/delete'.replace('{id}', quote(str(path_id), safe='')).replace('{cid}', quote(str(path_cid), safe='')), {})
        return out

    def post_notebooks_id_cells_cid_run(self, path_id, path_cid, score=None):
        """Run one code cell (simulated kernel) (POST /notebooks/{id}/cells/{cid}/run)"""
        out = self._request("POST", '/notebooks/{id}/cells/{cid}/run'.replace('{id}', quote(str(path_id), safe='')).replace('{cid}', quote(str(path_cid), safe='')), {'score': score})
        return out

    def post_notebooks_id_run(self, path_id, score=None):
        """Run every code cell (simulated kernel) (POST /notebooks/{id}/run)"""
        out = self._request("POST", '/notebooks/{id}/run'.replace('{id}', quote(str(path_id), safe='')), {'score': score})
        return out

    def get_notebooks_id_export(self, path_id):
        """Export the notebook as nbformat 4.5 (.ipynb) (GET /notebooks/{id}/export)"""
        out = self._request("GET", '/notebooks/{id}/export'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_notebooks_id_restart(self, path_id):
        """Restart the simulated kernel (clears outputs) (POST /notebooks/{id}/restart)"""
        out = self._request("POST", '/notebooks/{id}/restart'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def get_receipts_types(self):
        """Receipt event types of protocol v1 (GET /receipts/types)"""
        out = self._request("GET", '/receipts/types')
        return out

    def get_receipts(self):
        """Recent receipts of my tenant (index) (GET /receipts)"""
        out = self._request("GET", '/receipts')
        return out

    def get_receipts_id(self, path_id):
        """One receipt with its signed payload (GET /receipts/{id})"""
        out = self._request("GET", '/receipts/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def get_receipts_export(self):
        """Export my tenant's receipts as a verifiable bundle (GET /receipts/export)"""
        out = self._request("GET", '/receipts/export')
        return out

    def post_receipts_verify(self, bundle, expected=None):
        """Verify a receipt bundle offline-style (signatures + links) (POST /receipts/verify)"""
        out = self._request("POST", '/receipts/verify', {'bundle': bundle, 'expected': expected})
        return out

    def post_receipts_anchor(self):
        """Compute and store a Merkle anchor over my receipts (POST /receipts/anchor)"""
        out = self._request("POST", '/receipts/anchor', {})
        return out

    def get_receipts_anchors(self):
        """Merkle anchors of my tenant (GET /receipts/anchors)"""
        out = self._request("GET", '/receipts/anchors')
        return out

    def get_identity_agents(self):
        """Agent identities of my tenant (GET /identity/agents)"""
        out = self._request("GET", '/identity/agents')
        return out

    def post_identity_agents(self, name, model=None, tools=None, expires_in_seconds=None):
        """Issue an agent identity (POST /identity/agents)"""
        out = self._request("POST", '/identity/agents', {'name': name, 'model': model, 'tools': tools, 'expires_in_seconds': expires_in_seconds})
        return out

    def get_identity_agents_id(self, path_id):
        """One agent identity (GET /identity/agents/{id})"""
        out = self._request("GET", '/identity/agents/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_identity_agents_id_delegate(self, path_id, name, tools=None, expires_in_seconds=None):
        """Delegate a child agent identity (POST /identity/agents/{id}/delegate)"""
        out = self._request("POST", '/identity/agents/{id}/delegate'.replace('{id}', quote(str(path_id), safe='')), {'name': name, 'tools': tools, 'expires_in_seconds': expires_in_seconds})
        return out

    def post_identity_agents_id_revoke(self, path_id, reason=None):
        """Revoke an agent identity (POST /identity/agents/{id}/revoke)"""
        out = self._request("POST", '/identity/agents/{id}/revoke'.replace('{id}', quote(str(path_id), safe='')), {'reason': reason})
        return out

    def get_scope_tokens(self):
        """Scope tokens of my tenant (GET /scope/tokens)"""
        out = self._request("GET", '/scope/tokens')
        return out

    def post_scope_tokens(self, targets, tool_classes=None, budget_cap=None, expires_in_seconds=None):
        """Issue a signed scope token (POST /scope/tokens)"""
        out = self._request("POST", '/scope/tokens', {'targets': targets, 'tool_classes': tool_classes, 'budget_cap': budget_cap, 'expires_in_seconds': expires_in_seconds})
        return out

    def get_scope_tokens_id(self, path_id):
        """One scope token (GET /scope/tokens/{id})"""
        out = self._request("GET", '/scope/tokens/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_scope_authorize(self, token_id, target, tool, cost=None):
        """Authorize a tool call against a scope token (POST /scope/authorize)"""
        out = self._request("POST", '/scope/authorize', {'token_id': token_id, 'target': target, 'tool': tool, 'cost': cost})
        return out

    def post_mcp_servers(self, name, tools, url=None):
        """Register an MCP server with pinned tool descriptions (POST /mcp/servers)"""
        out = self._request("POST", '/mcp/servers', {'name': name, 'tools': tools, 'url': url})
        return out

    def get_mcp_tools(self):
        """Registered MCP tools (GET /mcp/tools)"""
        out = self._request("GET", '/mcp/tools')
        return out

    def post_mcp_tools_id_check(self, path_id, description):
        """Check a tool description against its pinned hash (POST /mcp/tools/{id}/check)"""
        out = self._request("POST", '/mcp/tools/{id}/check'.replace('{id}', quote(str(path_id), safe='')), {'description': description})
        return out

    def post_imports_sarif(self, sarif):
        """Import SARIF findings as receipts (POST /imports/sarif)"""
        out = self._request("POST", '/imports/sarif', {'sarif': sarif})
        return out

    def get_asi_pack(self):
        """OWASP ASI01-ASI10 test pack (GET /asi/pack)"""
        out = self._request("GET", '/asi/pack')
        return out

    def post_asi_evaluate(self, agent_ref, test_id, passed):
        """Record an ASI test result and score (POST /asi/evaluate)"""
        out = self._request("POST", '/asi/evaluate', {'agent_ref': agent_ref, 'test_id': test_id, 'passed': passed})
        return out

    def get_compliance_pack(self):
        """Compliance evidence pack (dpdp, certin, eu-ai-act) (GET /compliance/pack)"""
        out = self._request("GET", '/compliance/pack')
        return out

    def post_guardian_kill(self, identity_id, reason=None):
        """Guardian kill: revoke an agent identity and its delegates (POST /guardian/kill)"""
        out = self._request("POST", '/guardian/kill', {'identity_id': identity_id, 'reason': reason})
        return out

    def get_retests(self):
        """Retest records of my tenant (GET /retests)"""
        out = self._request("GET", '/retests')
        return out

    def post_retests(self, submission_id, result, commit=None):
        """Record a retest result (passed or failed) (POST /retests)"""
        out = self._request("POST", '/retests', {'submission_id': submission_id, 'result': result, 'commit': commit})
        return out

    def get_escrows(self):
        """Escrows of my tenant (GET /escrows)"""
        out = self._request("GET", '/escrows')
        return out

    def post_escrows(self, subject, amount, condition=None):
        """Fund a bounty escrow (POST /escrows)"""
        out = self._request("POST", '/escrows', {'subject': subject, 'amount': amount, 'condition': condition})
        return out

    def post_escrows_id_release(self, path_id):
        """Release an escrow only when its condition receipt exists (POST /escrows/{id}/release)"""
        out = self._request("POST", '/escrows/{id}/release'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_credentials(self, subject, claims, expires_in_seconds=None):
        """Issue a signed credential (SkillPassport) (POST /credentials)"""
        out = self._request("POST", '/credentials', {'subject': subject, 'claims': claims, 'expires_in_seconds': expires_in_seconds})
        return out

    def get_credentials_id(self, path_id):
        """One credential with its signed receipt (GET /credentials/{id})"""
        out = self._request("GET", '/credentials/{id}'.replace('{id}', quote(str(path_id), safe='')))
        return out

    def post_credentials_id_verify(self, path_id):
        """Verify a credential signature, expiry and revocation (POST /credentials/{id}/verify)"""
        out = self._request("POST", '/credentials/{id}/verify'.replace('{id}', quote(str(path_id), safe='')), {})
        return out

    def post_credentials_id_revoke(self, path_id, reason=None):
        """Revoke a credential (POST /credentials/{id}/revoke)"""
        out = self._request("POST", '/credentials/{id}/revoke'.replace('{id}', quote(str(path_id), safe='')), {'reason': reason})
        return out

    def get_sandbox_egress(self):
        """Egress allowlist derived from a scope token (GET /sandbox/egress)"""
        out = self._request("GET", '/sandbox/egress')
        return out

    def post_sandbox_egress(self, token_id, host):
        """Check whether a sandbox host is inside the scope token's allowlist (POST /sandbox/egress)"""
        out = self._request("POST", '/sandbox/egress', {'token_id': token_id, 'host': host})
        return out

    def get_benchmarklab(self):
        """Public BenchmarkLab: published benchmark reports with receipts (GET /benchmarklab)"""
        out = self._request("GET", '/benchmarklab')
        return out

    def post_benchmarklab_publish(self, report_id):
        """Publish a benchmark report to the public BenchmarkLab (POST /benchmarklab/publish)"""
        out = self._request("POST", '/benchmarklab/publish', {'report_id': report_id})
        return out

    def get_models_routing(self):
        """Model routing per task for my tenant (GET /models/routing)"""
        out = self._request("GET", '/models/routing')
        return out

    def post_models_routing(self, task, model, provider):
        """Route a task to a model by configuration (frontier, open, local) (POST /models/routing)"""
        out = self._request("POST", '/models/routing', {'task': task, 'model': model, 'provider': provider})
        return out

    def get_secrets_broker(self):
        """Secret handles of my tenant (no values) (GET /secrets/broker)"""
        out = self._request("GET", '/secrets/broker')
        return out

    def post_secrets_broker(self, name, value, expires_in_seconds=None):
        """Broker a secret: encrypted at rest, the value is never returned (POST /secrets/broker)"""
        out = self._request("POST", '/secrets/broker', {'name': name, 'value': value, 'expires_in_seconds': expires_in_seconds})
        return out

    def post_secrets_broker_id_inject(self, path_id, target):
        """Inject a brokered secret into a sandbox target (POST /secrets/broker/{id}/inject)"""
        out = self._request("POST", '/secrets/broker/{id}/inject'.replace('{id}', quote(str(path_id), safe='')), {'target': target})
        return out

    def post_secrets_broker_id_revoke(self, path_id, reason=None):
        """Revoke a secret handle (POST /secrets/broker/{id}/revoke)"""
        out = self._request("POST", '/secrets/broker/{id}/revoke'.replace('{id}', quote(str(path_id), safe='')), {'reason': reason})
        return out

    def get_deployment(self):
        """Deployment facts: region label, storage, execution state, version (GET /deployment)"""
        out = self._request("GET", '/deployment')
        return out

    def get_notebooks_id_receipts(self, path_id):
        """Hash-chained receipts of the notebook (GET /notebooks/{id}/receipts)"""
        out = self._request("GET", '/notebooks/{id}/receipts'.replace('{id}', quote(str(path_id), safe='')))
        return out


BugBountythonClient = BugythonClient  # legacy pre-rebrand name
