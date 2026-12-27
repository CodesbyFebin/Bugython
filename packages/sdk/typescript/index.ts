/* Bugython Ultimate 4.0 MAX PRO - TypeScript client.
 * Generated from docs/openapi.json (spec sha256: 7d4cff0ae210eb257fcd533ebd11a54588d6fd62556ca82a9ecf8b0aefb09224).
 * Do not edit by hand: python3 scripts/gen_sdk.py regenerates this file.
 */
export const SPEC_SHA256 = "7d4cff0ae210eb257fcd533ebd11a54588d6fd62556ca82a9ecf8b0aefb09224";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(`${status}: ${message}`);
    this.status = status;
  }
}

export class BugythonClient {
  constructor(public baseUrl: string = "http://127.0.0.1:8787", public token?: string) {}

  private async request(method: string, path: string, body?: unknown): Promise<any> {
    const headers: Record<string, string> = {};
    if (this.token) headers["Authorization"] = "Bearer " + this.token;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const res = await fetch(this.baseUrl + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let data: any = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = text; }
    if (!res.ok) throw new ApiError(res.status, (data && data.error) || res.statusText);
    return data;
  }

  /** Service health (GET /health) */
  async getHealth(): Promise<any> {
    const out = await this.request("GET", "/health");
    return out;
  }
  /** Trusted signing keys (GET /pubkey) */
  async getPubkey(): Promise<any> {
    const out = await this.request("GET", "/pubkey");
    return out;
  }
  /** Verified rankings (GET /leaderboard) */
  async getLeaderboard(): Promise<any> {
    const out = await this.request("GET", "/leaderboard");
    return out;
  }
  /** The built single-page app (GET /) */
  async getRoot(): Promise<any> {
    const out = await this.request("GET", "/");
    return out;
  }
  /** Register a hunter account (POST /register) */
  async postRegister(email, password, role?: any): Promise<any> {
    const out = await this.request("POST", "/register", { email, password, role });
    return out;
  }
  /** Sign in (POST /login) */
  async postLogin(email, password): Promise<any> {
    const out = await this.request("POST", "/login", { email, password });
    if (out && out.token) this.token = out.token;
    return out;
  }
  /** Verify a receipt (POST /verify) */
  async postVerify(receipt): Promise<any> {
    const out = await this.request("POST", "/verify", { receipt });
    return out;
  }
  /** Current user (GET /me) */
  async getMe(): Promise<any> {
    const out = await this.request("GET", "/me");
    return out;
  }
  /** Sign out (POST /logout) */
  async postLogout(): Promise<any> {
    const out = await this.request("POST", "/logout", {});
    this.token = undefined;
    return out;
  }
  /** List challenges (GET /challenges) */
  async getChallenges(): Promise<any> {
    const out = await this.request("GET", "/challenges");
    return out;
  }
  /** Create a challenge (POST /challenges) */
  async postChallenges(cid, title, track, scope, pool_inr, hours?: any): Promise<any> {
    const out = await this.request("POST", "/challenges", { cid, title, track, scope, pool_inr, hours });
    return out;
  }
  /** Join a challenge (POST /join) */
  async postJoin(challenge_id): Promise<any> {
    const out = await this.request("POST", "/join", { challenge_id });
    return out;
  }
  /** List reports (GET /submissions) */
  async getSubmissions(): Promise<any> {
    const out = await this.request("GET", "/submissions");
    return out;
  }
  /** Submit a report (POST /submit) */
  async postSubmit(cid, title, vtype, endpoint, target, metrics): Promise<any> {
    const out = await this.request("POST", "/submit", { cid, title, vtype, endpoint, target, metrics });
    return out;
  }
  /** Record a judge decision (POST /triage) */
  async postTriage(submission_id, decision, amount_inr?: any): Promise<any> {
    const out = await this.request("POST", "/triage", { submission_id, decision, amount_inr });
    return out;
  }
  /** Record a remediation commit (POST /fix) */
  async postFix(submission_id, commit): Promise<any> {
    const out = await this.request("POST", "/fix", { submission_id, commit });
    return out;
  }
  /** Attest a retest (POST /retest) */
  async postRetest(submission_id, passed): Promise<any> {
    const out = await this.request("POST", "/retest", { submission_id, passed });
    return out;
  }
  /** Issue an achievement credential (POST /credential) */
  async postCredential(submission_id): Promise<any> {
    const out = await this.request("POST", "/credential", { submission_id });
    return out;
  }
  /** Operational counts (GET /stats) */
  async getStats(): Promise<any> {
    const out = await this.request("GET", "/stats");
    return out;
  }
  /** Reward ledger (GET /ledger) */
  async getLedger(): Promise<any> {
    const out = await this.request("GET", "/ledger");
    return out;
  }
  /** Audit log (GET /audit) */
  async getAudit(): Promise<any> {
    const out = await this.request("GET", "/audit");
    return out;
  }
  /** Tenant event log (GET /events) */
  async getEvents(): Promise<any> {
    const out = await this.request("GET", "/events");
    return out;
  }
  /** Teams and pending invites (GET /teams) */
  async getTeams(): Promise<any> {
    const out = await this.request("GET", "/teams");
    return out;
  }
  /** Create a team (POST /teams) */
  async postTeams(name): Promise<any> {
    const out = await this.request("POST", "/teams", { name });
    return out;
  }
  /** Invite to a team (POST /teams/invite) */
  async postTeamsInvite(team_id, email): Promise<any> {
    const out = await this.request("POST", "/teams/invite", { team_id, email });
    return out;
  }
  /** Accept a team invite (POST /teams/accept) */
  async postTeamsAccept(code): Promise<any> {
    const out = await this.request("POST", "/teams/accept", { code });
    return out;
  }
  /** Compliance controls (GET /compliance) */
  async getCompliance(): Promise<any> {
    const out = await this.request("GET", "/compliance");
    return out;
  }
  /** Disclosures (GET /disclosures) */
  async getDisclosures(): Promise<any> {
    const out = await this.request("GET", "/disclosures");
    return out;
  }
  /** Start a disclosure (POST /disclosures) */
  async postDisclosures(submission_id, advisory?: any): Promise<any> {
    const out = await this.request("POST", "/disclosures", { submission_id, advisory });
    return out;
  }
  /** Advance a disclosure state (POST /disclosures/advance) */
  async postDisclosuresAdvance(id): Promise<any> {
    const out = await this.request("POST", "/disclosures/advance", { id });
    return out;
  }
  /** Appeals (GET /disputes) */
  async getDisputes(): Promise<any> {
    const out = await this.request("GET", "/disputes");
    return out;
  }
  /** File an appeal (POST /disputes) */
  async postDisputes(submission_id, reason): Promise<any> {
    const out = await this.request("POST", "/disputes", { submission_id, reason });
    return out;
  }
  /** Decide an appeal (POST /disputes/decide) */
  async postDisputesDecide(id, outcome): Promise<any> {
    const out = await this.request("POST", "/disputes/decide", { id, outcome });
    return out;
  }
  /** Vault metadata (GET /vault) */
  async getVault(): Promise<any> {
    const out = await this.request("GET", "/vault");
    return out;
  }
  /** Store encrypted evidence (POST /vault) */
  async postVault(submission_id, content, name?: any): Promise<any> {
    const out = await this.request("POST", "/vault", { submission_id, content, name });
    return out;
  }
  /** Decrypt evidence (POST /vault/reveal) */
  async postVaultReveal(id): Promise<any> {
    const out = await this.request("POST", "/vault/reveal", { id });
    return out;
  }
  /** Replay packages (GET /replay) */
  async getReplay(): Promise<any> {
    const out = await this.request("GET", "/replay");
    return out;
  }
  /** Build a replay package (POST /replay/package) */
  async postReplayPackage(submission_id): Promise<any> {
    const out = await this.request("POST", "/replay/package", { submission_id });
    return out;
  }
  /** Verify a replay package (POST /replay/verify) */
  async postReplayVerify(package): Promise<any> {
    const out = await this.request("POST", "/replay/verify", { package });
    return out;
  }
  /** Issuer keys and revocation state (GET /trust) */
  async getTrust(): Promise<any> {
    const out = await this.request("GET", "/trust");
    return out;
  }
  /** Revoke a key (POST /trust/revoke) */
  async postTrustRevoke(kid): Promise<any> {
    const out = await this.request("POST", "/trust/revoke", { kid });
    return out;
  }
  /** Recent report assessments (GET /hackbot) */
  async getHackbot(): Promise<any> {
    const out = await this.request("GET", "/hackbot");
    return out;
  }
  /** Assess a report (rule baseline) (POST /hackbot/assess) */
  async postHackbotAssess(submission_id): Promise<any> {
    const out = await this.request("POST", "/hackbot/assess", { submission_id });
    return out;
  }
  /** Arena runs (GET /arena) */
  async getArena(): Promise<any> {
    const out = await this.request("GET", "/arena");
    return out;
  }
  /** Evaluate the baseline against human decisions (POST /arena/run) */
  async postArenaRun(): Promise<any> {
    const out = await this.request("POST", "/arena/run", {});
    return out;
  }
  /** Benchmark runs and dataset info (GET /bench) */
  async getBench(): Promise<any> {
    const out = await this.request("GET", "/bench");
    return out;
  }
  /** Run the frozen 200-case benchmark (POST /bench/run) */
  async postBenchRun(): Promise<any> {
    const out = await this.request("POST", "/bench/run", {});
    return out;
  }
  /** Agent action approvals (GET /agents) */
  async getAgents(): Promise<any> {
    const out = await this.request("GET", "/agents");
    return out;
  }
  /** Request an agent action approval (POST /agents/request) */
  async postAgentsRequest(action, agent?: any, subject?: any, note?: any): Promise<any> {
    const out = await this.request("POST", "/agents/request", { action, agent, subject, note });
    return out;
  }
  /** Approve or reject an agent action (POST /agents/decide) */
  async postAgentsDecide(id, decision): Promise<any> {
    const out = await this.request("POST", "/agents/decide", { id, decision });
    return out;
  }
  /** Courses, lessons and progress (GET /academy) */
  async getAcademy(): Promise<any> {
    const out = await this.request("GET", "/academy");
    return out;
  }
  /** Mark a lesson complete (POST /academy/complete) */
  async postAcademyComplete(lesson_id): Promise<any> {
    const out = await this.request("POST", "/academy/complete", { lesson_id });
    return out;
  }
  /** Lab catalog and sessions (GET /labs) */
  async getLabs(): Promise<any> {
    const out = await this.request("GET", "/labs");
    return out;
  }
  /** Start an authorized lab session (POST /labs/start) */
  async postLabsStart(lab_id, challenge_id): Promise<any> {
    const out = await this.request("POST", "/labs/start", { lab_id, challenge_id });
    return out;
  }
  /** End a lab session (POST /labs/end) */
  async postLabsEnd(session_id): Promise<any> {
    const out = await this.request("POST", "/labs/end", { session_id });
    return out;
  }
  /** Institutions and standings (GET /campus) */
  async getCampus(): Promise<any> {
    const out = await this.request("GET", "/campus");
    return out;
  }
  /** Create an institution (POST /campus/institution) */
  async postCampusInstitution(name, code): Promise<any> {
    const out = await this.request("POST", "/campus/institution", { name, code });
    return out;
  }
  /** Join an institution (POST /campus/join) */
  async postCampusJoin(code): Promise<any> {
    const out = await this.request("POST", "/campus/join", { code });
    return out;
  }
  /** Researcher profiles (GET /talent) */
  async getTalent(): Promise<any> {
    const out = await this.request("GET", "/talent");
    return out;
  }
  /** Save my profile (POST /talent/profile) */
  async postTalentProfile(headline?: any, skills?: any, consent?: any): Promise<any> {
    const out = await this.request("POST", "/talent/profile", { headline, skills, consent });
    return out;
  }
  /** Sponsor organisation profile (GET /sponsorhub) */
  async getSponsorhub(): Promise<any> {
    const out = await this.request("GET", "/sponsorhub");
    return out;
  }
  /** Save the organisation profile (POST /sponsorhub/profile) */
  async postSponsorhubProfile(org_name, contact?: any): Promise<any> {
    const out = await this.request("POST", "/sponsorhub/profile", { org_name, contact });
    return out;
  }
  /** Verify a sponsor organisation (POST /sponsorhub/verify) */
  async postSponsorhubVerify(tenant): Promise<any> {
    const out = await this.request("POST", "/sponsorhub/verify", { tenant });
    return out;
  }
  /** Authorized live programs (GET /marketplace) */
  async getMarketplace(): Promise<any> {
    const out = await this.request("GET", "/marketplace");
    return out;
  }
  /** Contracts and acceptance state (GET /contracts) */
  async getContracts(): Promise<any> {
    const out = await this.request("GET", "/contracts");
    return out;
  }
  /** Publish a contract version (POST /contracts) */
  async postContracts(title, body): Promise<any> {
    const out = await this.request("POST", "/contracts", { title, body });
    return out;
  }
  /** Accept a contract (POST /contracts/accept) */
  async postContractsAccept(contract_id): Promise<any> {
    const out = await this.request("POST", "/contracts/accept", { contract_id });
    return out;
  }
  /** Budgets and allocations (GET /funding) */
  async getFunding(): Promise<any> {
    const out = await this.request("GET", "/funding");
    return out;
  }
  /** Record an allocation (POST /funding/allocate) */
  async postFundingAllocate(challenge_id, amount_inr, note?: any): Promise<any> {
    const out = await this.request("POST", "/funding/allocate", { challenge_id, amount_inr, note });
    return out;
  }
  /** Repository links (GET /devsecops) */
  async getDevsecops(): Promise<any> {
    const out = await this.request("GET", "/devsecops");
    return out;
  }
  /** Link a repository to a challenge (POST /devsecops/link) */
  async postDevsecopsLink(challenge_id, repo, branch?: any): Promise<any> {
    const out = await this.request("POST", "/devsecops/link", { challenge_id, repo, branch });
    return out;
  }
  /** Knowledge graph (GET /graph) */
  async getGraph(): Promise<any> {
    const out = await this.request("GET", "/graph");
    return out;
  }
  /** Search the graph (POST /graph/query) */
  async postGraphQuery(q): Promise<any> {
    const out = await this.request("POST", "/graph/query", { q });
    return out;
  }
  /** Indicators and matches (GET /threatintel) */
  async getThreatintel(): Promise<any> {
    const out = await this.request("GET", "/threatintel");
    return out;
  }
  /** Record an indicator (POST /threatintel) */
  async postThreatintel(kind, value, confidence?: any, source?: any, license?: any): Promise<any> {
    const out = await this.request("POST", "/threatintel", { kind, value, confidence, source, license });
    return out;
  }
  /** Benchmark reports and runs (GET /benchmarkhub) */
  async getBenchmarkhub(): Promise<any> {
    const out = await this.request("GET", "/benchmarkhub");
    return out;
  }
  /** Publish a benchmark report (POST /benchmarkhub) */
  async postBenchmarkhub(title, run_id): Promise<any> {
    const out = await this.request("POST", "/benchmarkhub", { title, run_id });
    return out;
  }
  /** Reproduce a benchmark report (POST /benchmarkhub/verify) */
  async postBenchmarkhubVerify(id): Promise<any> {
    const out = await this.request("POST", "/benchmarkhub/verify", { id });
    return out;
  }
  /** Peers and imports (GET /federation) */
  async getFederation(): Promise<any> {
    const out = await this.request("GET", "/federation");
    return out;
  }
  /** Add a federation peer (POST /federation/peer) */
  async postFederationPeer(name, endpoint, pubkey): Promise<any> {
    const out = await this.request("POST", "/federation/peer", { name, endpoint, pubkey });
    return out;
  }
  /** Verify an imported receipt (POST /federation/verify) */
  async postFederationVerify(peer_id, receipt): Promise<any> {
    const out = await this.request("POST", "/federation/verify", { peer_id, receipt });
    return out;
  }
  /** Export a portable tenant bundle (POST /federation/export) */
  async postFederationExport(): Promise<any> {
    const out = await this.request("POST", "/federation/export", {});
    return out;
  }
  /** Scope policies and authorization state (GET /scopeguard) */
  async getScopeguard(): Promise<any> {
    const out = await this.request("GET", "/scopeguard");
    return out;
  }
  /** Propose a scope policy (POST /scopeguard/policy) */
  async postScopeguardPolicy(challenge_id, scope, note?: any): Promise<any> {
    const out = await this.request("POST", "/scopeguard/policy", { challenge_id, scope, note });
    return out;
  }
  /** Approve a scope policy (signs the authorization) (POST /scopeguard/approve) */
  async postScopeguardApprove(challenge_id): Promise<any> {
    const out = await this.request("POST", "/scopeguard/approve", { challenge_id });
    return out;
  }
  /** Revoke a scope policy (POST /scopeguard/revoke) */
  async postScopeguardRevoke(challenge_id): Promise<any> {
    const out = await this.request("POST", "/scopeguard/revoke", { challenge_id });
    return out;
  }
  /** Users (aliases only) (GET /admin/users) */
  async getAdminUsers(): Promise<any> {
    const out = await this.request("GET", "/admin/users");
    return out;
  }
  /** Change a user's role (POST /admin/role) */
  async postAdminRole(user_id, role): Promise<any> {
    const out = await this.request("POST", "/admin/role", { user_id, role });
    return out;
  }
  /** Disable or enable a user (POST /admin/disable) */
  async postAdminDisable(user_id, disabled): Promise<any> {
    const out = await this.request("POST", "/admin/disable", { user_id, disabled });
    return out;
  }
  /** Recent duplicate assessments (GET /duplicateiq) */
  async getDuplicateiq(): Promise<any> {
    const out = await this.request("GET", "/duplicateiq");
    return out;
  }
  /** Assess duplicates for a report (POST /duplicateiq/assess) */
  async postDuplicateiqAssess(submission_id): Promise<any> {
    const out = await this.request("POST", "/duplicateiq/assess", { submission_id });
    return out;
  }
  /** Regression evidence records (GET /regressionguard) */
  async getRegressionguard(): Promise<any> {
    const out = await this.request("GET", "/regressionguard");
    return out;
  }
  /** Record regression evidence (human-attested) (POST /regressionguard/record) */
  async postRegressionguardRecord(submission_id, commit, test_id, result): Promise<any> {
    const out = await this.request("POST", "/regressionguard/record", { submission_id, commit, test_id, result });
    return out;
  }
  /** MFA status (GET /mfa) */
  async getMfa(): Promise<any> {
    const out = await this.request("GET", "/mfa");
    return out;
  }
  /** Start TOTP enrolment (POST /mfa/enroll) */
  async postMfaEnroll(): Promise<any> {
    const out = await this.request("POST", "/mfa/enroll", {});
    return out;
  }
  /** Activate TOTP with a code (POST /mfa/activate) */
  async postMfaActivate(code): Promise<any> {
    const out = await this.request("POST", "/mfa/activate", { code });
    return out;
  }
  /** Disable MFA (POST /mfa/disable) */
  async postMfaDisable(code): Promise<any> {
    const out = await this.request("POST", "/mfa/disable", { code });
    return out;
  }
  /** Exchange an mfa_token + TOTP code for a session (POST /login/mfa) */
  async postLoginMfa(mfa_token, code): Promise<any> {
    const out = await this.request("POST", "/login/mfa", { mfa_token, code });
    return out;
  }
  /** Exchange an mfa_token + recovery code for a session (POST /mfa/recovery) */
  async postMfaRecovery(mfa_token, code): Promise<any> {
    const out = await this.request("POST", "/mfa/recovery", { mfa_token, code });
    return out;
  }
  /** My sessions (GET /sessions) */
  async getSessions(): Promise<any> {
    const out = await this.request("GET", "/sessions");
    return out;
  }
  /** Revoke all my sessions (POST /sessions/revoke-all) */
  async postSessionsRevokeAll(): Promise<any> {
    const out = await this.request("POST", "/sessions/revoke-all", {});
    return out;
  }
  /** Rotate my session token (POST /sessions/rotate) */
  async postSessionsRotate(): Promise<any> {
    const out = await this.request("POST", "/sessions/rotate", {});
    return out;
  }
  /** Is my email verified (GET /email/status) */
  async getEmailStatus(): Promise<any> {
    const out = await this.request("GET", "/email/status");
    return out;
  }
  /** Dev outbox (admin only) (GET /email/outbox) */
  async getEmailOutbox(): Promise<any> {
    const out = await this.request("GET", "/email/outbox");
    return out;
  }
  /** Verify an email with a token (POST /verify-email) */
  async postVerifyEmail(token): Promise<any> {
    const out = await this.request("POST", "/verify-email", { token });
    return out;
  }
  /** Resend the verification token (POST /verify-email/resend) */
  async postVerifyEmailResend(email): Promise<any> {
    const out = await this.request("POST", "/verify-email/resend", { email });
    return out;
  }
  /** Is OIDC configured (GET /oidc/status) */
  async getOidcStatus(): Promise<any> {
    const out = await this.request("GET", "/oidc/status");
    return out;
  }
  /** Start OIDC login (returns the authorize URL) (GET /oidc/login) */
  async getOidcLogin(): Promise<any> {
    const out = await this.request("GET", "/oidc/login");
    return out;
  }
  /** Finish OIDC login with code + state (POST /oidc/callback) */
  async postOidcCallback(code, state): Promise<any> {
    const out = await this.request("POST", "/oidc/callback", { code, state });
    return out;
  }
  /** Request a password reset token by email (POST /password-reset/request) */
  async postPasswordResetRequest(email): Promise<any> {
    const out = await this.request("POST", "/password-reset/request", { email });
    return out;
  }
  /** Set a new password with a reset token (POST /password-reset/confirm) */
  async postPasswordResetConfirm(token, password): Promise<any> {
    const out = await this.request("POST", "/password-reset/confirm", { token, password });
    return out;
  }
  /** Tenant educational catalog and approval records (preflight only) (GET /execution-authorization) */
  async getExecutionAuthorization(): Promise<any> {
    const out = await this.request("GET", "/execution-authorization");
    return out;
  }
  /** Sponsor requests exact pinned workload approval with fresh MFA (POST /execution-authorization/request) */
  async postExecutionAuthorizationRequest(challenge_id, workload_id, catalog_sha256, source_digest, execution_policy_sha256, mfa_code): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/request", { challenge_id, workload_id, catalog_sha256, source_digest, execution_policy_sha256, mfa_code });
    return out;
  }
  /** Independent judge signs exact request with fresh MFA (POST /execution-authorization/approve) */
  async postExecutionAuthorizationApprove(id, request_sha256, mfa_code): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/approve", { id, request_sha256, mfa_code });
    return out;
  }
  /** Check current preflight approval, never submit workload (POST /execution-authorization/validate) */
  async postExecutionAuthorizationValidate(id, receipt_sha256): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/validate", { id, receipt_sha256 });
    return out;
  }
  /** Revoke local preflight approval (POST /execution-authorization/revoke) */
  async postExecutionAuthorizationRevoke(id): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/revoke", { id });
    return out;
  }
  /** Tenant-scoped status and independently verified evidence bytes (GET /execution-center) */
  async getExecutionCenter(): Promise<any> {
    const out = await this.request("GET", "/execution-center");
    return out;
  }
  /** Read-only tenant-bound runtime status (GET /exec/runtime) */
  async getExecRuntime(): Promise<any> {
    const out = await this.request("GET", "/exec/runtime");
    return out;
  }
  /** Execution jobs of my tenant (GET /exec/jobs) */
  async getExecJobs(): Promise<any> {
    const out = await this.request("GET", "/exec/jobs");
    return out;
  }
  /** Legacy create route: denied pending isolation and signed workload qualification (POST /exec/jobs) */
  async postExecJobs(challenge_id, repository, commit, submission_id?: any, module?: any, capabilities?: any, budgetSeconds?: any, execution?: any, prompt?: any): Promise<any> {
    const out = await this.request("POST", "/exec/jobs", { challenge_id, repository, commit, submission_id, module, capabilities, budgetSeconds, execution, prompt });
    return out;
  }
  /** One historical execution record (no runtime sync) (GET /exec/jobs/{id}) */
  async getExecJobsId(): Promise<any> {
    const out = await this.request("GET", "/exec/jobs/{id}");
    return out;
  }
  /** Legacy cancellation route: disabled (POST /exec/jobs/{id}/cancel) */
  async postExecJobsIdCancel(): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/cancel", {});
    return out;
  }
  /** Legacy approval route: disabled (POST /exec/jobs/{id}/approve) */
  async postExecJobsIdApprove(decision): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/approve", { decision });
    return out;
  }
  /** Legacy export route: disabled (POST /exec/jobs/{id}/export) */
  async postExecJobsIdExport(): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/export", {});
    return out;
  }
  /** Check historical OSRP signature and binding (not full execution verification) (POST /exec/jobs/{id}/verify) */
  async postExecJobsIdVerify(): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/verify", {});
    return out;
  }
  /** OSRP execution receipts of my tenant (GET /exec/evidence) */
  async getExecEvidence(): Promise<any> {
    const out = await this.request("GET", "/exec/evidence");
    return out;
  }
  /** The pinned educational workload catalog (GET /workloads) */
  async getWorkloads(): Promise<any> {
    const out = await this.request("GET", "/workloads");
    return out;
  }
  /** Admissions of my tenant (GET /execution-admission) */
  async getExecutionAdmission(): Promise<any> {
    const out = await this.request("GET", "/execution-admission");
    return out;
  }
  /** One admission (GET /execution-admission/{id}) */
  async getExecutionAdmissionId(): Promise<any> {
    const out = await this.request("GET", "/execution-admission/{id}");
    return out;
  }
  /** Exact catalog bytes to stage for this admission (GET /execution-admission/{id}/staging) */
  async getExecutionAdmissionIdStaging(): Promise<any> {
    const out = await this.request("GET", "/execution-admission/{id}/staging");
    return out;
  }
  /** Admit a signed approval once and take a lease (POST /execution-admission/admit) */
  async postExecutionAdmissionAdmit(approval_id, receipt_sha256, idempotency_key): Promise<any> {
    const out = await this.request("POST", "/execution-admission/admit", { approval_id, receipt_sha256, idempotency_key });
    return out;
  }
  /** Renew a live lease (POST /execution-admission/{id}/renew) */
  async postExecutionAdmissionIdRenew(lease_token): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/renew", { lease_token });
    return out;
  }
  /** Complete an admission with its lease (POST /execution-admission/{id}/complete) */
  async postExecutionAdmissionIdComplete(lease_token, outcome): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/complete", { lease_token, outcome });
    return out;
  }
  /** Cancel an admission (POST /execution-admission/{id}/cancel) */
  async postExecutionAdmissionIdCancel(): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/cancel", {});
    return out;
  }
  /** Re-lease an expired admission (epoch + 1) (POST /execution-admission/{id}/reclaim) */
  async postExecutionAdmissionIdReclaim(): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/reclaim", {});
    return out;
  }
  /** Expire leases past their time (POST /execution-admission/sweep) */
  async postExecutionAdmissionSweep(): Promise<any> {
    const out = await this.request("POST", "/execution-admission/sweep", {});
    return out;
  }
  /** Signed checkpoints of my tenant (GET /checkpoints) */
  async getCheckpoints(): Promise<any> {
    const out = await this.request("GET", "/checkpoints");
    return out;
  }
  /** Create and sign a checkpoint for the current chain head (POST /checkpoints) */
  async postCheckpoints(): Promise<any> {
    const out = await this.request("POST", "/checkpoints", {});
    return out;
  }
  /** Verify a checkpoint against the live chain (rollback / rewrite detection) (POST /checkpoints/{id}/verify) */
  async postCheckpointsIdVerify(): Promise<any> {
    const out = await this.request("POST", "/checkpoints/{id}/verify", {});
    return out;
  }
  /** List my tenant's boards (GET /blackboard/boards) */
  async getBlackboardBoards(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards");
    return out;
  }
  /** Create a tenant-scoped board (POST /blackboard/boards) */
  async postBlackboardBoards(name, description?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards", { name, description });
    return out;
  }
  /** List board members (GET /blackboard/boards/{id}/members) */
  async getBlackboardBoardsIdMembers(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/members");
    return out;
  }
  /** Add or update a same-tenant board member (POST /blackboard/boards/{id}/members) */
  async postBlackboardBoardsIdMembers(email, role): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/members", { email, role });
    return out;
  }
  /** List regions visible under board and region ACLs (GET /blackboard/boards/{id}/regions) */
  async getBlackboardBoardsIdRegions(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/regions");
    return out;
  }
  /** Create a knowledge region (POST /blackboard/boards/{id}/regions) */
  async postBlackboardBoardsIdRegions(name, premise, acl?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/regions", { name, premise, acl });
    return out;
  }
  /** List ACL-visible contributions (GET /blackboard/boards/{id}/contributions) */
  async getBlackboardBoardsIdContributions(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/contributions");
    return out;
  }
  /** Create a contribution (suspicious instruction content is quarantined) (POST /blackboard/boards/{id}/contributions) */
  async postBlackboardBoardsIdContributions(region_id, content, agent?: any, source?: any, model?: any, tokens?: any, cost_usd?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/contributions", { region_id, content, agent, source, model, tokens, cost_usd });
    return out;
  }
  /** Record a human contribution decision (POST /blackboard/boards/{id}/contributions/{contribution_id}/decision) */
  async postBlackboardBoardsIdContributionsContributionIdDecision(state, reason?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/contributions/{contribution_id}/decision", { state, reason });
    return out;
  }
  /** Search active ACL-visible contributions (POST /blackboard/boards/{id}/search) */
  async postBlackboardBoardsIdSearch(query, limit?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/search", { query, limit });
    return out;
  }
  /** List board tasks (GET /blackboard/boards/{id}/tasks) */
  async getBlackboardBoardsIdTasks(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/tasks");
    return out;
  }
  /** Create a board task (POST /blackboard/boards/{id}/tasks) */
  async postBlackboardBoardsIdTasks(title, description?: any, assignee?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks", { title, description, assignee });
    return out;
  }
  /** Update a task's non-completion state (POST /blackboard/boards/{id}/tasks/{task_id}/state) */
  async postBlackboardBoardsIdTasksTaskIdState(state): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/state", { state });
    return out;
  }
  /** Acquire a fenced expiring task lease (POST /blackboard/boards/{id}/tasks/{task_id}/claim) */
  async postBlackboardBoardsIdTasksTaskIdClaim(lease_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/claim", { lease_seconds });
    return out;
  }
  /** Renew a task lease (POST /blackboard/boards/{id}/tasks/{task_id}/renew) */
  async postBlackboardBoardsIdTasksTaskIdRenew(lease_token, lease_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/renew", { lease_token, lease_seconds });
    return out;
  }
  /** Complete a task using its lease token (POST /blackboard/boards/{id}/tasks/{task_id}/complete) */
  async postBlackboardBoardsIdTasksTaskIdComplete(lease_token): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/complete", { lease_token });
    return out;
  }
  /** List immutable board snapshots (GET /blackboard/boards/{id}/snapshots) */
  async getBlackboardBoardsIdSnapshots(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/snapshots");
    return out;
  }
  /** Create a SHA-256 board snapshot (POST /blackboard/boards/{id}/snapshots) */
  async postBlackboardBoardsIdSnapshots(): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/snapshots", {});
    return out;
  }
  /** Verify a board snapshot digest (GET /blackboard/boards/{id}/snapshots/{snapshot_id}) */
  async getBlackboardBoardsIdSnapshotsSnapshotId(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/snapshots/{snapshot_id}");
    return out;
  }
  /** List board event chain (GET /blackboard/boards/{id}/events) */
  async getBlackboardBoardsIdEvents(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/events");
    return out;
  }
  /** List tenant-local Git repositories (GET /agentgit/repos) */
  async getAgentgitRepos(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos");
    return out;
  }
  /** Create a tenant-private local bare Git repository (POST /agentgit/repos) */
  async postAgentgitRepos(name, description?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos", { name, description });
    return out;
  }
  /** List local Git branches (GET /agentgit/repos/{id}/branches) */
  async getAgentgitReposIdBranches(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/branches");
    return out;
  }
  /** Create a local Git branch (POST /agentgit/repos/{id}/branches) */
  async postAgentgitReposIdBranches(name, from?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/branches", { name, from });
    return out;
  }
  /** List Git commit history (GET /agentgit/repos/{id}/commits) */
  async getAgentgitReposIdCommits(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/commits");
    return out;
  }
  /** List files in a Git branch (GET /agentgit/repos/{id}/files/{branch}) */
  async getAgentgitReposIdFilesBranch(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/files/{branch}");
    return out;
  }
  /** Read a text file from a Git branch (GET /agentgit/repos/{id}/file/{branch}/{path}) */
  async getAgentgitReposIdFileBranchPath(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/file/{branch}/{path}");
    return out;
  }
  /** Write a file and create a real Git commit (default branch protected) (POST /agentgit/repos/{id}/files) */
  async postAgentgitReposIdFiles(branch, path, content, message?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/files", { branch, path, content, message });
    return out;
  }
  /** List local pull requests and reviews (GET /agentgit/repos/{id}/pulls) */
  async getAgentgitReposIdPulls(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/pulls");
    return out;
  }
  /** Open a pull request between local branches (POST /agentgit/repos/{id}/pulls) */
  async postAgentgitReposIdPulls(title, source_branch, target_branch?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls", { title, source_branch, target_branch });
    return out;
  }
  /** Read a bounded local Git pull-request diff (GET /agentgit/repos/{id}/pulls/{pull_id}/diff) */
  async getAgentgitReposIdPullsPullIdDiff(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/pulls/{pull_id}/diff");
    return out;
  }
  /** Record an independent pull-request review (POST /agentgit/repos/{id}/pulls/{pull_id}/review) */
  async postAgentgitReposIdPullsPullIdReview(decision, comment?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls/{pull_id}/review", { decision, comment });
    return out;
  }
  /** Merge an approved pull request into the protected target branch (POST /agentgit/repos/{id}/pulls/{pull_id}/merge) */
  async postAgentgitReposIdPullsPullIdMerge(strategy?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls/{pull_id}/merge", { strategy });
    return out;
  }
  /** Notebooks of my tenant (GET /notebooks) */
  async getNotebooks(): Promise<any> {
    const out = await this.request("GET", "/notebooks");
    return out;
  }
  /** Create a notebook (POST /notebooks) */
  async postNotebooks(title?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks", { title });
    return out;
  }
  /** Runtimes, datasets and models (educational samples) (GET /notebooks/catalog) */
  async getNotebooksCatalog(): Promise<any> {
    const out = await this.request("GET", "/notebooks/catalog");
    return out;
  }
  /** One notebook with its cells (GET /notebooks/{id}) */
  async getNotebooksId(): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}");
    return out;
  }
  /** Add a cell (POST /notebooks/{id}/cells) */
  async postNotebooksIdCells(kind, source): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells", { kind, source });
    return out;
  }
  /** Edit a cell's source (POST /notebooks/{id}/cells/{cid}) */
  async postNotebooksIdCellsCid(source): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}", { source });
    return out;
  }
  /** Delete a cell (POST /notebooks/{id}/cells/{cid}/delete) */
  async postNotebooksIdCellsCidDelete(): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}/delete", {});
    return out;
  }
  /** Run one code cell (simulated kernel) (POST /notebooks/{id}/cells/{cid}/run) */
  async postNotebooksIdCellsCidRun(score?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}/run", { score });
    return out;
  }
  /** Run every code cell (simulated kernel) (POST /notebooks/{id}/run) */
  async postNotebooksIdRun(score?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/run", { score });
    return out;
  }
  /** Export the notebook as nbformat 4.5 (.ipynb) (GET /notebooks/{id}/export) */
  async getNotebooksIdExport(): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}/export");
    return out;
  }
  /** Restart the simulated kernel (clears outputs) (POST /notebooks/{id}/restart) */
  async postNotebooksIdRestart(): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/restart", {});
    return out;
  }
  /** Receipt event types of protocol v1 (GET /receipts/types) */
  async getReceiptsTypes(): Promise<any> {
    const out = await this.request("GET", "/receipts/types");
    return out;
  }
  /** Recent receipts of my tenant (index) (GET /receipts) */
  async getReceipts(): Promise<any> {
    const out = await this.request("GET", "/receipts");
    return out;
  }
  /** One receipt with its signed payload (GET /receipts/{id}) */
  async getReceiptsId(): Promise<any> {
    const out = await this.request("GET", "/receipts/{id}");
    return out;
  }
  /** Export my tenant's receipts as a verifiable bundle (GET /receipts/export) */
  async getReceiptsExport(): Promise<any> {
    const out = await this.request("GET", "/receipts/export");
    return out;
  }
  /** Verify a receipt bundle offline-style (signatures + links) (POST /receipts/verify) */
  async postReceiptsVerify(bundle): Promise<any> {
    const out = await this.request("POST", "/receipts/verify", { bundle });
    return out;
  }
  /** Compute and store a Merkle anchor over my receipts (POST /receipts/anchor) */
  async postReceiptsAnchor(): Promise<any> {
    const out = await this.request("POST", "/receipts/anchor", {});
    return out;
  }
  /** Merkle anchors of my tenant (GET /receipts/anchors) */
  async getReceiptsAnchors(): Promise<any> {
    const out = await this.request("GET", "/receipts/anchors");
    return out;
  }
  /** Agent identities of my tenant (GET /identity/agents) */
  async getIdentityAgents(): Promise<any> {
    const out = await this.request("GET", "/identity/agents");
    return out;
  }
  /** Issue an agent identity (POST /identity/agents) */
  async postIdentityAgents(name, model?: any, tools?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents", { name, model, tools, expires_in_seconds });
    return out;
  }
  /** One agent identity (GET /identity/agents/{id}) */
  async getIdentityAgentsId(): Promise<any> {
    const out = await this.request("GET", "/identity/agents/{id}");
    return out;
  }
  /** Delegate a child agent identity (POST /identity/agents/{id}/delegate) */
  async postIdentityAgentsIdDelegate(name, tools?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents/{id}/delegate", { name, tools, expires_in_seconds });
    return out;
  }
  /** Revoke an agent identity (POST /identity/agents/{id}/revoke) */
  async postIdentityAgentsIdRevoke(reason?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents/{id}/revoke", { reason });
    return out;
  }
  /** Scope tokens of my tenant (GET /scope/tokens) */
  async getScopeTokens(): Promise<any> {
    const out = await this.request("GET", "/scope/tokens");
    return out;
  }
  /** Issue a signed scope token (POST /scope/tokens) */
  async postScopeTokens(targets, tool_classes?: any, budget_cap?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/scope/tokens", { targets, tool_classes, budget_cap, expires_in_seconds });
    return out;
  }
  /** One scope token (GET /scope/tokens/{id}) */
  async getScopeTokensId(): Promise<any> {
    const out = await this.request("GET", "/scope/tokens/{id}");
    return out;
  }
  /** Authorize a tool call against a scope token (POST /scope/authorize) */
  async postScopeAuthorize(token_id, target, tool, cost?: any): Promise<any> {
    const out = await this.request("POST", "/scope/authorize", { token_id, target, tool, cost });
    return out;
  }
  /** Register an MCP server with pinned tool descriptions (POST /mcp/servers) */
  async postMcpServers(name, tools, url?: any): Promise<any> {
    const out = await this.request("POST", "/mcp/servers", { name, tools, url });
    return out;
  }
  /** Registered MCP tools (GET /mcp/tools) */
  async getMcpTools(): Promise<any> {
    const out = await this.request("GET", "/mcp/tools");
    return out;
  }
  /** Check a tool description against its pinned hash (POST /mcp/tools/{id}/check) */
  async postMcpToolsIdCheck(description): Promise<any> {
    const out = await this.request("POST", "/mcp/tools/{id}/check", { description });
    return out;
  }
  /** Import SARIF findings as receipts (POST /imports/sarif) */
  async postImportsSarif(sarif): Promise<any> {
    const out = await this.request("POST", "/imports/sarif", { sarif });
    return out;
  }
  /** OWASP ASI01-ASI10 test pack (GET /asi/pack) */
  async getAsiPack(): Promise<any> {
    const out = await this.request("GET", "/asi/pack");
    return out;
  }
  /** Record an ASI test result and score (POST /asi/evaluate) */
  async postAsiEvaluate(agent_ref, test_id, passed): Promise<any> {
    const out = await this.request("POST", "/asi/evaluate", { agent_ref, test_id, passed });
    return out;
  }
  /** Compliance evidence pack (dpdp, certin, eu-ai-act) (GET /compliance/pack) */
  async getCompliancePack(): Promise<any> {
    const out = await this.request("GET", "/compliance/pack");
    return out;
  }
  /** Hash-chained receipts of the notebook (GET /notebooks/{id}/receipts) */
  async getNotebooksIdReceipts(): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}/receipts");
    return out;
  }
  /** Prepare a Kaggle CLI or Google Colab upload package (POST /notebooks/{id}/external-export) */
  async postNotebooksExternalExport(provider): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/external-export", { provider });
    return out;
  }
}
