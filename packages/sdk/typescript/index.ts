/* Bugython Ultimate 4.0 MAX PRO - TypeScript client.
 * Generated from docs/openapi.json (spec sha256: 0c74c5f68348583c3a193b6269f0b14b9b42de22be461f15f243b8b1e0cec094).
 * Do not edit by hand: python3 scripts/gen_sdk.py regenerates this file.
 */
export const SPEC_SHA256 = "0c74c5f68348583c3a193b6269f0b14b9b42de22be461f15f243b8b1e0cec094";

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
  async postRegister(email: any, password: any, role?: any): Promise<any> {
    const out = await this.request("POST", "/register", { "email": email, "password": password, "role": role });
    return out;
  }
  /** Sign in (POST /login) */
  async postLogin(email: any, password: any): Promise<any> {
    const out = await this.request("POST", "/login", { "email": email, "password": password });
    if (out && out.token) this.token = out.token;
    return out;
  }
  /** Verify a receipt (POST /verify) */
  async postVerify(receipt: any): Promise<any> {
    const out = await this.request("POST", "/verify", { "receipt": receipt });
    return out;
  }
  /** Current user (GET /me) */
  async getMe(): Promise<any> {
    const out = await this.request("GET", "/me");
    return out;
  }
  /** Sign out (POST /logout) */
  async postLogout(): Promise<any> {
    const out = await this.request("POST", "/logout", {  });
    this.token = undefined;
    return out;
  }
  /** List challenges (GET /challenges) */
  async getChallenges(): Promise<any> {
    const out = await this.request("GET", "/challenges");
    return out;
  }
  /** Create a challenge (POST /challenges) */
  async postChallenges(cid: any, title: any, track: any, scope: any, pool_inr: any, hours?: any): Promise<any> {
    const out = await this.request("POST", "/challenges", { "cid": cid, "title": title, "track": track, "scope": scope, "pool_inr": pool_inr, "hours": hours });
    return out;
  }
  /** Join a challenge (POST /join) */
  async postJoin(challenge_id: any): Promise<any> {
    const out = await this.request("POST", "/join", { "challenge_id": challenge_id });
    return out;
  }
  /** List reports (GET /submissions) */
  async getSubmissions(): Promise<any> {
    const out = await this.request("GET", "/submissions");
    return out;
  }
  /** Submit a report (POST /submit) */
  async postSubmit(cid: any, title: any, vtype: any, endpoint: any, target: any, metrics: any): Promise<any> {
    const out = await this.request("POST", "/submit", { "cid": cid, "title": title, "vtype": vtype, "endpoint": endpoint, "target": target, "metrics": metrics });
    return out;
  }
  /** Record a judge decision (POST /triage) */
  async postTriage(submission_id: any, decision: any, amount_inr?: any): Promise<any> {
    const out = await this.request("POST", "/triage", { "submission_id": submission_id, "decision": decision, "amount_inr": amount_inr });
    return out;
  }
  /** Record a remediation commit (POST /fix) */
  async postFix(submission_id: any, commit: any): Promise<any> {
    const out = await this.request("POST", "/fix", { "submission_id": submission_id, "commit": commit });
    return out;
  }
  /** Attest a retest (POST /retest) */
  async postRetest(submission_id: any, passed: any): Promise<any> {
    const out = await this.request("POST", "/retest", { "submission_id": submission_id, "passed": passed });
    return out;
  }
  /** Issue an achievement credential (POST /credential) */
  async postCredential(submission_id: any): Promise<any> {
    const out = await this.request("POST", "/credential", { "submission_id": submission_id });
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
  async postTeams(name: any): Promise<any> {
    const out = await this.request("POST", "/teams", { "name": name });
    return out;
  }
  /** Invite to a team (POST /teams/invite) */
  async postTeamsInvite(team_id: any, email: any): Promise<any> {
    const out = await this.request("POST", "/teams/invite", { "team_id": team_id, "email": email });
    return out;
  }
  /** Accept a team invite (POST /teams/accept) */
  async postTeamsAccept(code: any): Promise<any> {
    const out = await this.request("POST", "/teams/accept", { "code": code });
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
  async postDisclosures(submission_id: any, advisory?: any): Promise<any> {
    const out = await this.request("POST", "/disclosures", { "submission_id": submission_id, "advisory": advisory });
    return out;
  }
  /** Advance a disclosure state (POST /disclosures/advance) */
  async postDisclosuresAdvance(id: any): Promise<any> {
    const out = await this.request("POST", "/disclosures/advance", { "id": id });
    return out;
  }
  /** Appeals (GET /disputes) */
  async getDisputes(): Promise<any> {
    const out = await this.request("GET", "/disputes");
    return out;
  }
  /** File an appeal (POST /disputes) */
  async postDisputes(submission_id: any, reason: any): Promise<any> {
    const out = await this.request("POST", "/disputes", { "submission_id": submission_id, "reason": reason });
    return out;
  }
  /** Decide an appeal (POST /disputes/decide) */
  async postDisputesDecide(id: any, outcome: any): Promise<any> {
    const out = await this.request("POST", "/disputes/decide", { "id": id, "outcome": outcome });
    return out;
  }
  /** Vault metadata (GET /vault) */
  async getVault(): Promise<any> {
    const out = await this.request("GET", "/vault");
    return out;
  }
  /** Store encrypted evidence (POST /vault) */
  async postVault(submission_id: any, content: any, name?: any): Promise<any> {
    const out = await this.request("POST", "/vault", { "submission_id": submission_id, "content": content, "name": name });
    return out;
  }
  /** Decrypt evidence (POST /vault/reveal) */
  async postVaultReveal(id: any): Promise<any> {
    const out = await this.request("POST", "/vault/reveal", { "id": id });
    return out;
  }
  /** Replay packages (GET /replay) */
  async getReplay(): Promise<any> {
    const out = await this.request("GET", "/replay");
    return out;
  }
  /** Build a replay package (POST /replay/package) */
  async postReplayPackage(submission_id: any): Promise<any> {
    const out = await this.request("POST", "/replay/package", { "submission_id": submission_id });
    return out;
  }
  /** Verify a replay package (POST /replay/verify) */
  async postReplayVerify(package_: any): Promise<any> {
    const out = await this.request("POST", "/replay/verify", { "package": package_ });
    return out;
  }
  /** Issuer keys and revocation state (GET /trust) */
  async getTrust(): Promise<any> {
    const out = await this.request("GET", "/trust");
    return out;
  }
  /** Revoke a key (POST /trust/revoke) */
  async postTrustRevoke(kid: any): Promise<any> {
    const out = await this.request("POST", "/trust/revoke", { "kid": kid });
    return out;
  }
  /** Recent report assessments (GET /hackbot) */
  async getHackbot(): Promise<any> {
    const out = await this.request("GET", "/hackbot");
    return out;
  }
  /** Assess a report (rule baseline) (POST /hackbot/assess) */
  async postHackbotAssess(submission_id: any): Promise<any> {
    const out = await this.request("POST", "/hackbot/assess", { "submission_id": submission_id });
    return out;
  }
  /** Arena runs (GET /arena) */
  async getArena(): Promise<any> {
    const out = await this.request("GET", "/arena");
    return out;
  }
  /** Evaluate the baseline against human decisions (POST /arena/run) */
  async postArenaRun(): Promise<any> {
    const out = await this.request("POST", "/arena/run", {  });
    return out;
  }
  /** Benchmark runs and dataset info (GET /bench) */
  async getBench(): Promise<any> {
    const out = await this.request("GET", "/bench");
    return out;
  }
  /** Run the frozen 200-case benchmark (POST /bench/run) */
  async postBenchRun(): Promise<any> {
    const out = await this.request("POST", "/bench/run", {  });
    return out;
  }
  /** Agent action approvals (GET /agents) */
  async getAgents(): Promise<any> {
    const out = await this.request("GET", "/agents");
    return out;
  }
  /** Request an agent action approval (POST /agents/request) */
  async postAgentsRequest(action: any, agent?: any, subject?: any, note?: any): Promise<any> {
    const out = await this.request("POST", "/agents/request", { "action": action, "agent": agent, "subject": subject, "note": note });
    return out;
  }
  /** Approve or reject an agent action (POST /agents/decide) */
  async postAgentsDecide(id: any, decision: any): Promise<any> {
    const out = await this.request("POST", "/agents/decide", { "id": id, "decision": decision });
    return out;
  }
  /** Courses, lessons and progress (GET /academy) */
  async getAcademy(): Promise<any> {
    const out = await this.request("GET", "/academy");
    return out;
  }
  /** Mark a lesson complete (POST /academy/complete) */
  async postAcademyComplete(lesson_id: any): Promise<any> {
    const out = await this.request("POST", "/academy/complete", { "lesson_id": lesson_id });
    return out;
  }
  /** Lab catalog and sessions (GET /labs) */
  async getLabs(): Promise<any> {
    const out = await this.request("GET", "/labs");
    return out;
  }
  /** Start an authorized lab session (POST /labs/start) */
  async postLabsStart(lab_id: any, challenge_id: any): Promise<any> {
    const out = await this.request("POST", "/labs/start", { "lab_id": lab_id, "challenge_id": challenge_id });
    return out;
  }
  /** End a lab session (POST /labs/end) */
  async postLabsEnd(session_id: any): Promise<any> {
    const out = await this.request("POST", "/labs/end", { "session_id": session_id });
    return out;
  }
  /** Institutions and standings (GET /campus) */
  async getCampus(): Promise<any> {
    const out = await this.request("GET", "/campus");
    return out;
  }
  /** Create an institution (POST /campus/institution) */
  async postCampusInstitution(name: any, code: any): Promise<any> {
    const out = await this.request("POST", "/campus/institution", { "name": name, "code": code });
    return out;
  }
  /** Join an institution (POST /campus/join) */
  async postCampusJoin(code: any): Promise<any> {
    const out = await this.request("POST", "/campus/join", { "code": code });
    return out;
  }
  /** Researcher profiles (GET /talent) */
  async getTalent(): Promise<any> {
    const out = await this.request("GET", "/talent");
    return out;
  }
  /** Save my profile (POST /talent/profile) */
  async postTalentProfile(headline?: any, skills?: any, consent?: any): Promise<any> {
    const out = await this.request("POST", "/talent/profile", { "headline": headline, "skills": skills, "consent": consent });
    return out;
  }
  /** Sponsor organisation profile (GET /sponsorhub) */
  async getSponsorhub(): Promise<any> {
    const out = await this.request("GET", "/sponsorhub");
    return out;
  }
  /** Save the organisation profile (POST /sponsorhub/profile) */
  async postSponsorhubProfile(org_name: any, contact?: any): Promise<any> {
    const out = await this.request("POST", "/sponsorhub/profile", { "org_name": org_name, "contact": contact });
    return out;
  }
  /** Verify a sponsor organisation (POST /sponsorhub/verify) */
  async postSponsorhubVerify(tenant: any): Promise<any> {
    const out = await this.request("POST", "/sponsorhub/verify", { "tenant": tenant });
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
  async postContracts(title: any, body: any): Promise<any> {
    const out = await this.request("POST", "/contracts", { "title": title, "body": body });
    return out;
  }
  /** Accept a contract (POST /contracts/accept) */
  async postContractsAccept(contract_id: any): Promise<any> {
    const out = await this.request("POST", "/contracts/accept", { "contract_id": contract_id });
    return out;
  }
  /** Budgets and allocations (GET /funding) */
  async getFunding(): Promise<any> {
    const out = await this.request("GET", "/funding");
    return out;
  }
  /** Record an allocation (POST /funding/allocate) */
  async postFundingAllocate(challenge_id: any, amount_inr: any, note?: any): Promise<any> {
    const out = await this.request("POST", "/funding/allocate", { "challenge_id": challenge_id, "amount_inr": amount_inr, "note": note });
    return out;
  }
  /** Repository links (GET /devsecops) */
  async getDevsecops(): Promise<any> {
    const out = await this.request("GET", "/devsecops");
    return out;
  }
  /** Link a repository to a challenge (POST /devsecops/link) */
  async postDevsecopsLink(challenge_id: any, repo: any, branch?: any): Promise<any> {
    const out = await this.request("POST", "/devsecops/link", { "challenge_id": challenge_id, "repo": repo, "branch": branch });
    return out;
  }
  /** Knowledge graph (GET /graph) */
  async getGraph(): Promise<any> {
    const out = await this.request("GET", "/graph");
    return out;
  }
  /** Search the graph (POST /graph/query) */
  async postGraphQuery(q: any): Promise<any> {
    const out = await this.request("POST", "/graph/query", { "q": q });
    return out;
  }
  /** Indicators and matches (GET /threatintel) */
  async getThreatintel(): Promise<any> {
    const out = await this.request("GET", "/threatintel");
    return out;
  }
  /** Record an indicator (POST /threatintel) */
  async postThreatintel(kind: any, value: any, confidence?: any, source?: any, license?: any): Promise<any> {
    const out = await this.request("POST", "/threatintel", { "kind": kind, "value": value, "confidence": confidence, "source": source, "license": license });
    return out;
  }
  /** Benchmark reports and runs (GET /benchmarkhub) */
  async getBenchmarkhub(): Promise<any> {
    const out = await this.request("GET", "/benchmarkhub");
    return out;
  }
  /** Publish a benchmark report (POST /benchmarkhub) */
  async postBenchmarkhub(title: any, run_id: any): Promise<any> {
    const out = await this.request("POST", "/benchmarkhub", { "title": title, "run_id": run_id });
    return out;
  }
  /** Reproduce a benchmark report (POST /benchmarkhub/verify) */
  async postBenchmarkhubVerify(id: any): Promise<any> {
    const out = await this.request("POST", "/benchmarkhub/verify", { "id": id });
    return out;
  }
  /** Peers and imports (GET /federation) */
  async getFederation(): Promise<any> {
    const out = await this.request("GET", "/federation");
    return out;
  }
  /** Add a federation peer (POST /federation/peer) */
  async postFederationPeer(name: any, endpoint: any, pubkey: any): Promise<any> {
    const out = await this.request("POST", "/federation/peer", { "name": name, "endpoint": endpoint, "pubkey": pubkey });
    return out;
  }
  /** Verify an imported receipt (POST /federation/verify) */
  async postFederationVerify(peer_id: any, receipt: any): Promise<any> {
    const out = await this.request("POST", "/federation/verify", { "peer_id": peer_id, "receipt": receipt });
    return out;
  }
  /** Export a portable tenant bundle (POST /federation/export) */
  async postFederationExport(): Promise<any> {
    const out = await this.request("POST", "/federation/export", {  });
    return out;
  }
  /** Scope policies and authorization state (GET /scopeguard) */
  async getScopeguard(): Promise<any> {
    const out = await this.request("GET", "/scopeguard");
    return out;
  }
  /** Propose a scope policy (POST /scopeguard/policy) */
  async postScopeguardPolicy(challenge_id: any, scope: any, note?: any): Promise<any> {
    const out = await this.request("POST", "/scopeguard/policy", { "challenge_id": challenge_id, "scope": scope, "note": note });
    return out;
  }
  /** Approve a scope policy (signs the authorization) (POST /scopeguard/approve) */
  async postScopeguardApprove(challenge_id: any): Promise<any> {
    const out = await this.request("POST", "/scopeguard/approve", { "challenge_id": challenge_id });
    return out;
  }
  /** Revoke a scope policy (POST /scopeguard/revoke) */
  async postScopeguardRevoke(challenge_id: any): Promise<any> {
    const out = await this.request("POST", "/scopeguard/revoke", { "challenge_id": challenge_id });
    return out;
  }
  /** Users (aliases only) (GET /admin/users) */
  async getAdminUsers(): Promise<any> {
    const out = await this.request("GET", "/admin/users");
    return out;
  }
  /** Change a user's role (POST /admin/role) */
  async postAdminRole(user_id: any, role: any): Promise<any> {
    const out = await this.request("POST", "/admin/role", { "user_id": user_id, "role": role });
    return out;
  }
  /** Disable or enable a user (POST /admin/disable) */
  async postAdminDisable(user_id: any, disabled: any): Promise<any> {
    const out = await this.request("POST", "/admin/disable", { "user_id": user_id, "disabled": disabled });
    return out;
  }
  /** Recent duplicate assessments (GET /duplicateiq) */
  async getDuplicateiq(): Promise<any> {
    const out = await this.request("GET", "/duplicateiq");
    return out;
  }
  /** Assess duplicates for a report (POST /duplicateiq/assess) */
  async postDuplicateiqAssess(submission_id: any): Promise<any> {
    const out = await this.request("POST", "/duplicateiq/assess", { "submission_id": submission_id });
    return out;
  }
  /** Regression evidence records (GET /regressionguard) */
  async getRegressionguard(): Promise<any> {
    const out = await this.request("GET", "/regressionguard");
    return out;
  }
  /** Record regression evidence (human-attested) (POST /regressionguard/record) */
  async postRegressionguardRecord(submission_id: any, commit: any, test_id: any, result: any): Promise<any> {
    const out = await this.request("POST", "/regressionguard/record", { "submission_id": submission_id, "commit": commit, "test_id": test_id, "result": result });
    return out;
  }
  /** MFA status (GET /mfa) */
  async getMfa(): Promise<any> {
    const out = await this.request("GET", "/mfa");
    return out;
  }
  /** Start TOTP enrolment (POST /mfa/enroll) */
  async postMfaEnroll(): Promise<any> {
    const out = await this.request("POST", "/mfa/enroll", {  });
    return out;
  }
  /** Activate TOTP with a code (POST /mfa/activate) */
  async postMfaActivate(code: any): Promise<any> {
    const out = await this.request("POST", "/mfa/activate", { "code": code });
    return out;
  }
  /** Disable MFA (POST /mfa/disable) */
  async postMfaDisable(code: any): Promise<any> {
    const out = await this.request("POST", "/mfa/disable", { "code": code });
    return out;
  }
  /** Exchange an mfa_token + TOTP code for a session (POST /login/mfa) */
  async postLoginMfa(mfa_token: any, code: any): Promise<any> {
    const out = await this.request("POST", "/login/mfa", { "mfa_token": mfa_token, "code": code });
    return out;
  }
  /** Exchange an mfa_token + recovery code for a session (POST /mfa/recovery) */
  async postMfaRecovery(mfa_token: any, code: any): Promise<any> {
    const out = await this.request("POST", "/mfa/recovery", { "mfa_token": mfa_token, "code": code });
    return out;
  }
  /** My sessions (GET /sessions) */
  async getSessions(): Promise<any> {
    const out = await this.request("GET", "/sessions");
    return out;
  }
  /** Revoke all my sessions (POST /sessions/revoke-all) */
  async postSessionsRevokeAll(): Promise<any> {
    const out = await this.request("POST", "/sessions/revoke-all", {  });
    return out;
  }
  /** Rotate my session token (POST /sessions/rotate) */
  async postSessionsRotate(): Promise<any> {
    const out = await this.request("POST", "/sessions/rotate", {  });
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
  async postVerifyEmail(token: any): Promise<any> {
    const out = await this.request("POST", "/verify-email", { "token": token });
    return out;
  }
  /** Resend the verification token (POST /verify-email/resend) */
  async postVerifyEmailResend(email: any): Promise<any> {
    const out = await this.request("POST", "/verify-email/resend", { "email": email });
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
  async postOidcCallback(code: any, state: any): Promise<any> {
    const out = await this.request("POST", "/oidc/callback", { "code": code, "state": state });
    return out;
  }
  /** Request a password reset token by email (POST /password-reset/request) */
  async postPasswordResetRequest(email: any): Promise<any> {
    const out = await this.request("POST", "/password-reset/request", { "email": email });
    return out;
  }
  /** Set a new password with a reset token (POST /password-reset/confirm) */
  async postPasswordResetConfirm(token: any, password: any): Promise<any> {
    const out = await this.request("POST", "/password-reset/confirm", { "token": token, "password": password });
    return out;
  }
  /** Tenant educational catalog and approval records (preflight only) (GET /execution-authorization) */
  async getExecutionAuthorization(): Promise<any> {
    const out = await this.request("GET", "/execution-authorization");
    return out;
  }
  /** Sponsor requests exact pinned workload approval with fresh MFA (POST /execution-authorization/request) */
  async postExecutionAuthorizationRequest(challenge_id: any, workload_id: any, catalog_sha256: any, source_digest: any, execution_policy_sha256: any, mfa_code: any): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/request", { "challenge_id": challenge_id, "workload_id": workload_id, "catalog_sha256": catalog_sha256, "source_digest": source_digest, "execution_policy_sha256": execution_policy_sha256, "mfa_code": mfa_code });
    return out;
  }
  /** Independent judge signs exact request with fresh MFA (POST /execution-authorization/approve) */
  async postExecutionAuthorizationApprove(id: any, request_sha256: any, mfa_code: any): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/approve", { "id": id, "request_sha256": request_sha256, "mfa_code": mfa_code });
    return out;
  }
  /** Check current preflight approval, never submit workload (POST /execution-authorization/validate) */
  async postExecutionAuthorizationValidate(id: any, receipt_sha256: any): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/validate", { "id": id, "receipt_sha256": receipt_sha256 });
    return out;
  }
  /** Revoke local preflight approval (POST /execution-authorization/revoke) */
  async postExecutionAuthorizationRevoke(id: any): Promise<any> {
    const out = await this.request("POST", "/execution-authorization/revoke", { "id": id });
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
  async postExecJobs(challenge_id: any, repository: any, commit: any, submission_id?: any, module?: any, capabilities?: any, budgetSeconds?: any, execution?: any, prompt?: any): Promise<any> {
    const out = await this.request("POST", "/exec/jobs", { "challenge_id": challenge_id, "repository": repository, "commit": commit, "submission_id": submission_id, "module": module, "capabilities": capabilities, "budgetSeconds": budgetSeconds, "execution": execution, "prompt": prompt });
    return out;
  }
  /** One historical execution record (no runtime sync) (GET /exec/jobs/{id}) */
  async getExecJobsId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/exec/jobs/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Legacy cancellation route: disabled (POST /exec/jobs/{id}/cancel) */
  async postExecJobsIdCancel(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/cancel".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Legacy approval route: disabled (POST /exec/jobs/{id}/approve) */
  async postExecJobsIdApprove(path_id: string | number, decision: any): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/approve".replace("{id}", encodeURIComponent(String(path_id))), { "decision": decision });
    return out;
  }
  /** Legacy export route: disabled (POST /exec/jobs/{id}/export) */
  async postExecJobsIdExport(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/export".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Check historical OSRP signature and binding (not full execution verification) (POST /exec/jobs/{id}/verify) */
  async postExecJobsIdVerify(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/exec/jobs/{id}/verify".replace("{id}", encodeURIComponent(String(path_id))), {  });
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
  async getExecutionAdmissionId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/execution-admission/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Exact catalog bytes to stage for this admission (GET /execution-admission/{id}/staging) */
  async getExecutionAdmissionIdStaging(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/execution-admission/{id}/staging".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Admit a signed approval once and take a lease (POST /execution-admission/admit) */
  async postExecutionAdmissionAdmit(approval_id: any, receipt_sha256: any, idempotency_key: any): Promise<any> {
    const out = await this.request("POST", "/execution-admission/admit", { "approval_id": approval_id, "receipt_sha256": receipt_sha256, "idempotency_key": idempotency_key });
    return out;
  }
  /** Renew a live lease (POST /execution-admission/{id}/renew) */
  async postExecutionAdmissionIdRenew(path_id: string | number, lease_token: any): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/renew".replace("{id}", encodeURIComponent(String(path_id))), { "lease_token": lease_token });
    return out;
  }
  /** Complete an admission with its lease (POST /execution-admission/{id}/complete) */
  async postExecutionAdmissionIdComplete(path_id: string | number, lease_token: any, outcome: any): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/complete".replace("{id}", encodeURIComponent(String(path_id))), { "lease_token": lease_token, "outcome": outcome });
    return out;
  }
  /** Cancel an admission (POST /execution-admission/{id}/cancel) */
  async postExecutionAdmissionIdCancel(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/cancel".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Re-lease an expired admission (epoch + 1) (POST /execution-admission/{id}/reclaim) */
  async postExecutionAdmissionIdReclaim(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/execution-admission/{id}/reclaim".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Expire leases past their time (POST /execution-admission/sweep) */
  async postExecutionAdmissionSweep(): Promise<any> {
    const out = await this.request("POST", "/execution-admission/sweep", {  });
    return out;
  }
  /** Signed checkpoints of my tenant (GET /checkpoints) */
  async getCheckpoints(): Promise<any> {
    const out = await this.request("GET", "/checkpoints");
    return out;
  }
  /** Create and sign a checkpoint for the current chain head (POST /checkpoints) */
  async postCheckpoints(): Promise<any> {
    const out = await this.request("POST", "/checkpoints", {  });
    return out;
  }
  /** Verify a checkpoint against the live chain (rollback / rewrite detection) (POST /checkpoints/{id}/verify) */
  async postCheckpointsIdVerify(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/checkpoints/{id}/verify".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** List my tenant's boards (GET /blackboard/boards) */
  async getBlackboardBoards(): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards");
    return out;
  }
  /** Create a tenant-scoped board (POST /blackboard/boards) */
  async postBlackboardBoards(name: any, description?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards", { "name": name, "description": description });
    return out;
  }
  /** List board members (GET /blackboard/boards/{id}/members) */
  async getBlackboardBoardsIdMembers(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/members".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Add or update a same-tenant board member (POST /blackboard/boards/{id}/members) */
  async postBlackboardBoardsIdMembers(path_id: string | number, email: any, role: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/members".replace("{id}", encodeURIComponent(String(path_id))), { "email": email, "role": role });
    return out;
  }
  /** List regions visible under board and region ACLs (GET /blackboard/boards/{id}/regions) */
  async getBlackboardBoardsIdRegions(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/regions".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Create a knowledge region (POST /blackboard/boards/{id}/regions) */
  async postBlackboardBoardsIdRegions(path_id: string | number, name: any, premise: any, acl?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/regions".replace("{id}", encodeURIComponent(String(path_id))), { "name": name, "premise": premise, "acl": acl });
    return out;
  }
  /** List ACL-visible contributions (GET /blackboard/boards/{id}/contributions) */
  async getBlackboardBoardsIdContributions(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/contributions".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Create a contribution (suspicious instruction content is quarantined) (POST /blackboard/boards/{id}/contributions) */
  async postBlackboardBoardsIdContributions(path_id: string | number, region_id: any, content: any, agent?: any, source?: any, model?: any, tokens?: any, cost_usd?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/contributions".replace("{id}", encodeURIComponent(String(path_id))), { "region_id": region_id, "content": content, "agent": agent, "source": source, "model": model, "tokens": tokens, "cost_usd": cost_usd });
    return out;
  }
  /** Record a human contribution decision (POST /blackboard/boards/{id}/contributions/{contribution_id}/decision) */
  async postBlackboardBoardsIdContributionsContributionIdDecision(path_id: string | number, path_contribution_id: string | number, state: any, reason?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/contributions/{contribution_id}/decision".replace("{id}", encodeURIComponent(String(path_id))).replace("{contribution_id}", encodeURIComponent(String(path_contribution_id))), { "state": state, "reason": reason });
    return out;
  }
  /** Search active ACL-visible contributions (POST /blackboard/boards/{id}/search) */
  async postBlackboardBoardsIdSearch(path_id: string | number, query: any, limit?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/search".replace("{id}", encodeURIComponent(String(path_id))), { "query": query, "limit": limit });
    return out;
  }
  /** List board tasks (GET /blackboard/boards/{id}/tasks) */
  async getBlackboardBoardsIdTasks(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/tasks".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Create a board task (POST /blackboard/boards/{id}/tasks) */
  async postBlackboardBoardsIdTasks(path_id: string | number, title: any, description?: any, assignee?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks".replace("{id}", encodeURIComponent(String(path_id))), { "title": title, "description": description, "assignee": assignee });
    return out;
  }
  /** Update a task's non-completion state (POST /blackboard/boards/{id}/tasks/{task_id}/state) */
  async postBlackboardBoardsIdTasksTaskIdState(path_id: string | number, path_task_id: string | number, state: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/state".replace("{id}", encodeURIComponent(String(path_id))).replace("{task_id}", encodeURIComponent(String(path_task_id))), { "state": state });
    return out;
  }
  /** Acquire a fenced expiring task lease (POST /blackboard/boards/{id}/tasks/{task_id}/claim) */
  async postBlackboardBoardsIdTasksTaskIdClaim(path_id: string | number, path_task_id: string | number, lease_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/claim".replace("{id}", encodeURIComponent(String(path_id))).replace("{task_id}", encodeURIComponent(String(path_task_id))), { "lease_seconds": lease_seconds });
    return out;
  }
  /** Renew a task lease (POST /blackboard/boards/{id}/tasks/{task_id}/renew) */
  async postBlackboardBoardsIdTasksTaskIdRenew(path_id: string | number, path_task_id: string | number, lease_token: any, lease_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/renew".replace("{id}", encodeURIComponent(String(path_id))).replace("{task_id}", encodeURIComponent(String(path_task_id))), { "lease_token": lease_token, "lease_seconds": lease_seconds });
    return out;
  }
  /** Complete a task using its lease token (POST /blackboard/boards/{id}/tasks/{task_id}/complete) */
  async postBlackboardBoardsIdTasksTaskIdComplete(path_id: string | number, path_task_id: string | number, lease_token: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tasks/{task_id}/complete".replace("{id}", encodeURIComponent(String(path_id))).replace("{task_id}", encodeURIComponent(String(path_task_id))), { "lease_token": lease_token });
    return out;
  }
  /** List immutable board snapshots (GET /blackboard/boards/{id}/snapshots) */
  async getBlackboardBoardsIdSnapshots(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/snapshots".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Create a SHA-256 board snapshot (POST /blackboard/boards/{id}/snapshots) */
  async postBlackboardBoardsIdSnapshots(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/snapshots".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Verify a board snapshot digest (GET /blackboard/boards/{id}/snapshots/{snapshot_id}) */
  async getBlackboardBoardsIdSnapshotsSnapshotId(path_id: string | number, path_snapshot_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/snapshots/{snapshot_id}".replace("{id}", encodeURIComponent(String(path_id))).replace("{snapshot_id}", encodeURIComponent(String(path_snapshot_id))));
    return out;
  }
  /** List board event chain (GET /blackboard/boards/{id}/events) */
  async getBlackboardBoardsIdEvents(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/events".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Verify local board chain (owner) (GET /blackboard/boards/{id}/events/verify) */
  async getBlackboardBoardsIdEventsVerify(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/events/verify".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Declared agent metadata only (GET /blackboard/boards/{id}/agents) */
  async getBlackboardBoardsIdAgents(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/agents".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Register agent metadata; no action execution (POST /blackboard/boards/{id}/agents) */
  async postBlackboardBoardsIdAgents(path_id: string | number, name: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/agents".replace("{id}", encodeURIComponent(String(path_id))), { "name": name });
    return out;
  }
  /** Declared tool metadata only (GET /blackboard/boards/{id}/tools) */
  async getBlackboardBoardsIdTools(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/tools".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Propose tool metadata; no invocation (POST /blackboard/boards/{id}/tools) */
  async postBlackboardBoardsIdTools(path_id: string | number, name: any, description: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tools".replace("{id}", encodeURIComponent(String(path_id))), { "name": name, "description": description });
    return out;
  }
  /** Human tool metadata decision (POST /blackboard/boards/{id}/tools/{tool_id}/decision) */
  async postBlackboardBoardsIdToolsToolIdDecision(path_id: string | number, path_tool_id: string | number, state: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/tools/{tool_id}/decision".replace("{id}", encodeURIComponent(String(path_id))).replace("{tool_id}", encodeURIComponent(String(path_tool_id))), { "state": state });
    return out;
  }
  /** List data-only handoff records (GET /blackboard/boards/{id}/handoffs) */
  async getBlackboardBoardsIdHandoffs(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/blackboard/boards/{id}/handoffs".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Propose data-only handoff (POST /blackboard/boards/{id}/handoffs) */
  async postBlackboardBoardsIdHandoffs(path_id: string | number, from_agent: any, to_agent: any, message: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/handoffs".replace("{id}", encodeURIComponent(String(path_id))), { "from_agent": from_agent, "to_agent": to_agent, "message": message });
    return out;
  }
  /** Human handoff state transition (POST /blackboard/boards/{id}/handoffs/{handoff_id}/decision) */
  async postBlackboardBoardsIdHandoffsHandoffIdDecision(path_id: string | number, path_handoff_id: string | number, state: any): Promise<any> {
    const out = await this.request("POST", "/blackboard/boards/{id}/handoffs/{handoff_id}/decision".replace("{id}", encodeURIComponent(String(path_id))).replace("{handoff_id}", encodeURIComponent(String(path_handoff_id))), { "state": state });
    return out;
  }
  /** Export source-only, unexecuted notebook package (POST /notebooks/{id}/external-export) */
  async postNotebooksIdExternalExport(path_id: string | number, provider: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/external-export".replace("{id}", encodeURIComponent(String(path_id))), { "provider": provider });
    return out;
  }
  /** List tenant-local Git repositories (GET /agentgit/repos) */
  async getAgentgitRepos(): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos");
    return out;
  }
  /** Create a tenant-private local bare Git repository (POST /agentgit/repos) */
  async postAgentgitRepos(name: any, description?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos", { "name": name, "description": description });
    return out;
  }
  /** List local Git branches (GET /agentgit/repos/{id}/branches) */
  async getAgentgitReposIdBranches(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/branches".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Create a local Git branch (POST /agentgit/repos/{id}/branches) */
  async postAgentgitReposIdBranches(path_id: string | number, name: any, from_?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/branches".replace("{id}", encodeURIComponent(String(path_id))), { "name": name, "from": from_ });
    return out;
  }
  /** List Git commit history (GET /agentgit/repos/{id}/commits) */
  async getAgentgitReposIdCommits(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/commits".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** List files in a Git branch (GET /agentgit/repos/{id}/files/{branch}) */
  async getAgentgitReposIdFilesBranch(path_id: string | number, path_branch: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/files/{branch}".replace("{id}", encodeURIComponent(String(path_id))).replace("{branch}", encodeURIComponent(String(path_branch))));
    return out;
  }
  /** Read a text file from a Git branch (GET /agentgit/repos/{id}/file/{branch}/{path}) */
  async getAgentgitReposIdFileBranchPath(path_id: string | number, path_branch: string | number, path_path: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/file/{branch}/{path}".replace("{id}", encodeURIComponent(String(path_id))).replace("{branch}", encodeURIComponent(String(path_branch))).replace("{path}", encodeURIComponent(String(path_path))));
    return out;
  }
  /** Write a file and create a real Git commit (default branch protected) (POST /agentgit/repos/{id}/files) */
  async postAgentgitReposIdFiles(path_id: string | number, branch: any, path: any, content: any, message?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/files".replace("{id}", encodeURIComponent(String(path_id))), { "branch": branch, "path": path, "content": content, "message": message });
    return out;
  }
  /** List local pull requests and reviews (GET /agentgit/repos/{id}/pulls) */
  async getAgentgitReposIdPulls(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/pulls".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Open a pull request between local branches (POST /agentgit/repos/{id}/pulls) */
  async postAgentgitReposIdPulls(path_id: string | number, title: any, source_branch: any, target_branch?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls".replace("{id}", encodeURIComponent(String(path_id))), { "title": title, "source_branch": source_branch, "target_branch": target_branch });
    return out;
  }
  /** Read a bounded local Git pull-request diff (GET /agentgit/repos/{id}/pulls/{pull_id}/diff) */
  async getAgentgitReposIdPullsPullIdDiff(path_id: string | number, path_pull_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/pulls/{pull_id}/diff".replace("{id}", encodeURIComponent(String(path_id))).replace("{pull_id}", encodeURIComponent(String(path_pull_id))));
    return out;
  }
  /** Record an independent pull-request review (POST /agentgit/repos/{id}/pulls/{pull_id}/review) */
  async postAgentgitReposIdPullsPullIdReview(path_id: string | number, path_pull_id: string | number, decision: any, comment?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls/{pull_id}/review".replace("{id}", encodeURIComponent(String(path_id))).replace("{pull_id}", encodeURIComponent(String(path_pull_id))), { "decision": decision, "comment": comment });
    return out;
  }
  /** Merge an approved pull request into the protected target branch (POST /agentgit/repos/{id}/pulls/{pull_id}/merge) */
  async postAgentgitReposIdPullsPullIdMerge(path_id: string | number, path_pull_id: string | number, strategy?: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls/{pull_id}/merge".replace("{id}", encodeURIComponent(String(path_id))).replace("{pull_id}", encodeURIComponent(String(path_pull_id))), { "strategy": strategy });
    return out;
  }
  /** Local Git opt-in status (GET /agentgit/status) */
  async getAgentgitStatus(): Promise<any> {
    const out = await this.request("GET", "/agentgit/status");
    return out;
  }
  /** List repository members (GET /agentgit/repos/{id}/members) */
  async getAgentgitReposIdMembers(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/members".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Grant a same-tenant repository role (POST /agentgit/repos/{id}/members) */
  async postAgentgitReposIdMembers(path_id: string | number, email: any, role: any): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/members".replace("{id}", encodeURIComponent(String(path_id))), { "email": email, "role": role });
    return out;
  }
  /** Revoke repository membership (POST /agentgit/repos/{id}/members/{user_id}/remove) */
  async postAgentgitReposIdMembersUserIdRemove(path_id: string | number, path_user_id: string | number): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/members/{user_id}/remove".replace("{id}", encodeURIComponent(String(path_id))).replace("{user_id}", encodeURIComponent(String(path_user_id))), {  });
    return out;
  }
  /** Export local Git bundle (no remote) (GET /agentgit/repos/{id}/bundle) */
  async getAgentgitReposIdBundle(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/bundle".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** List local repository audit records (GET /agentgit/repos/{id}/events) */
  async getAgentgitReposIdEvents(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/events".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Verify local repository hash chain (GET /agentgit/repos/{id}/events/verify) */
  async getAgentgitReposIdEventsVerify(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/agentgit/repos/{id}/events/verify".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Refresh exact local branch snapshot and invalidate reviews (POST /agentgit/repos/{id}/pulls/{pull_id}/refresh) */
  async postAgentgitReposIdPullsPullIdRefresh(path_id: string | number, path_pull_id: string | number): Promise<any> {
    const out = await this.request("POST", "/agentgit/repos/{id}/pulls/{pull_id}/refresh".replace("{id}", encodeURIComponent(String(path_id))).replace("{pull_id}", encodeURIComponent(String(path_pull_id))), {  });
    return out;
  }
  /** Notebooks of my tenant (GET /notebooks) */
  async getNotebooks(): Promise<any> {
    const out = await this.request("GET", "/notebooks");
    return out;
  }
  /** Create a notebook (POST /notebooks) */
  async postNotebooks(title?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks", { "title": title });
    return out;
  }
  /** Runtimes, datasets and models (educational samples) (GET /notebooks/catalog) */
  async getNotebooksCatalog(): Promise<any> {
    const out = await this.request("GET", "/notebooks/catalog");
    return out;
  }
  /** One notebook with its cells (GET /notebooks/{id}) */
  async getNotebooksId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Add a cell (POST /notebooks/{id}/cells) */
  async postNotebooksIdCells(path_id: string | number, kind: any, source: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells".replace("{id}", encodeURIComponent(String(path_id))), { "kind": kind, "source": source });
    return out;
  }
  /** Edit a cell's source (POST /notebooks/{id}/cells/{cid}) */
  async postNotebooksIdCellsCid(path_id: string | number, path_cid: string | number, source: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}".replace("{id}", encodeURIComponent(String(path_id))).replace("{cid}", encodeURIComponent(String(path_cid))), { "source": source });
    return out;
  }
  /** Delete a cell (POST /notebooks/{id}/cells/{cid}/delete) */
  async postNotebooksIdCellsCidDelete(path_id: string | number, path_cid: string | number): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}/delete".replace("{id}", encodeURIComponent(String(path_id))).replace("{cid}", encodeURIComponent(String(path_cid))), {  });
    return out;
  }
  /** Run one code cell (simulated kernel) (POST /notebooks/{id}/cells/{cid}/run) */
  async postNotebooksIdCellsCidRun(path_id: string | number, path_cid: string | number, score?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/cells/{cid}/run".replace("{id}", encodeURIComponent(String(path_id))).replace("{cid}", encodeURIComponent(String(path_cid))), { "score": score });
    return out;
  }
  /** Run every code cell (simulated kernel) (POST /notebooks/{id}/run) */
  async postNotebooksIdRun(path_id: string | number, score?: any): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/run".replace("{id}", encodeURIComponent(String(path_id))), { "score": score });
    return out;
  }
  /** Export the notebook as nbformat 4.5 (.ipynb) (GET /notebooks/{id}/export) */
  async getNotebooksIdExport(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}/export".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Restart the simulated kernel (clears outputs) (POST /notebooks/{id}/restart) */
  async postNotebooksIdRestart(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/notebooks/{id}/restart".replace("{id}", encodeURIComponent(String(path_id))), {  });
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
  async getReceiptsId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/receipts/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Export my tenant's receipts as a verifiable bundle (GET /receipts/export) */
  async getReceiptsExport(): Promise<any> {
    const out = await this.request("GET", "/receipts/export");
    return out;
  }
  /** Verify a receipt bundle offline-style (signatures + links) (POST /receipts/verify) */
  async postReceiptsVerify(bundle: any, expected?: any): Promise<any> {
    const out = await this.request("POST", "/receipts/verify", { "bundle": bundle, "expected": expected });
    return out;
  }
  /** Compute and store a Merkle anchor over my receipts (POST /receipts/anchor) */
  async postReceiptsAnchor(): Promise<any> {
    const out = await this.request("POST", "/receipts/anchor", {  });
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
  async postIdentityAgents(name: any, model?: any, tools?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents", { "name": name, "model": model, "tools": tools, "expires_in_seconds": expires_in_seconds });
    return out;
  }
  /** One agent identity (GET /identity/agents/{id}) */
  async getIdentityAgentsId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/identity/agents/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Delegate a child agent identity (POST /identity/agents/{id}/delegate) */
  async postIdentityAgentsIdDelegate(path_id: string | number, name: any, tools?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents/{id}/delegate".replace("{id}", encodeURIComponent(String(path_id))), { "name": name, "tools": tools, "expires_in_seconds": expires_in_seconds });
    return out;
  }
  /** Revoke an agent identity (POST /identity/agents/{id}/revoke) */
  async postIdentityAgentsIdRevoke(path_id: string | number, reason?: any): Promise<any> {
    const out = await this.request("POST", "/identity/agents/{id}/revoke".replace("{id}", encodeURIComponent(String(path_id))), { "reason": reason });
    return out;
  }
  /** Scope tokens of my tenant (GET /scope/tokens) */
  async getScopeTokens(): Promise<any> {
    const out = await this.request("GET", "/scope/tokens");
    return out;
  }
  /** Issue a signed scope token (POST /scope/tokens) */
  async postScopeTokens(targets: any, tool_classes?: any, budget_cap?: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/scope/tokens", { "targets": targets, "tool_classes": tool_classes, "budget_cap": budget_cap, "expires_in_seconds": expires_in_seconds });
    return out;
  }
  /** One scope token (GET /scope/tokens/{id}) */
  async getScopeTokensId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/scope/tokens/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Authorize a tool call against a scope token (POST /scope/authorize) */
  async postScopeAuthorize(token_id: any, target: any, tool: any, cost?: any): Promise<any> {
    const out = await this.request("POST", "/scope/authorize", { "token_id": token_id, "target": target, "tool": tool, "cost": cost });
    return out;
  }
  /** Register an MCP server with pinned tool descriptions (POST /mcp/servers) */
  async postMcpServers(name: any, tools: any, url?: any): Promise<any> {
    const out = await this.request("POST", "/mcp/servers", { "name": name, "tools": tools, "url": url });
    return out;
  }
  /** Registered MCP tools (GET /mcp/tools) */
  async getMcpTools(): Promise<any> {
    const out = await this.request("GET", "/mcp/tools");
    return out;
  }
  /** Check a tool description against its pinned hash (POST /mcp/tools/{id}/check) */
  async postMcpToolsIdCheck(path_id: string | number, description: any): Promise<any> {
    const out = await this.request("POST", "/mcp/tools/{id}/check".replace("{id}", encodeURIComponent(String(path_id))), { "description": description });
    return out;
  }
  /** Import SARIF findings as receipts (POST /imports/sarif) */
  async postImportsSarif(sarif: any): Promise<any> {
    const out = await this.request("POST", "/imports/sarif", { "sarif": sarif });
    return out;
  }
  /** OWASP ASI01-ASI10 test pack (GET /asi/pack) */
  async getAsiPack(): Promise<any> {
    const out = await this.request("GET", "/asi/pack");
    return out;
  }
  /** Record an ASI test result and score (POST /asi/evaluate) */
  async postAsiEvaluate(agent_ref: any, test_id: any, passed: any): Promise<any> {
    const out = await this.request("POST", "/asi/evaluate", { "agent_ref": agent_ref, "test_id": test_id, "passed": passed });
    return out;
  }
  /** Compliance evidence pack (dpdp, certin, eu-ai-act) (GET /compliance/pack) */
  async getCompliancePack(): Promise<any> {
    const out = await this.request("GET", "/compliance/pack");
    return out;
  }
  /** Guardian kill: revoke an agent identity and its delegates (POST /guardian/kill) */
  async postGuardianKill(identity_id: any, reason?: any): Promise<any> {
    const out = await this.request("POST", "/guardian/kill", { "identity_id": identity_id, "reason": reason });
    return out;
  }
  /** Retest records of my tenant (GET /retests) */
  async getRetests(): Promise<any> {
    const out = await this.request("GET", "/retests");
    return out;
  }
  /** Record a retest result (passed or failed) (POST /retests) */
  async postRetests(submission_id: any, result: any, commit?: any): Promise<any> {
    const out = await this.request("POST", "/retests", { "submission_id": submission_id, "result": result, "commit": commit });
    return out;
  }
  /** Escrows of my tenant (GET /escrows) */
  async getEscrows(): Promise<any> {
    const out = await this.request("GET", "/escrows");
    return out;
  }
  /** Fund a bounty escrow (POST /escrows) */
  async postEscrows(subject: any, amount: any, condition?: any): Promise<any> {
    const out = await this.request("POST", "/escrows", { "subject": subject, "amount": amount, "condition": condition });
    return out;
  }
  /** Release an escrow only when its condition receipt exists (POST /escrows/{id}/release) */
  async postEscrowsIdRelease(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/escrows/{id}/release".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Issue a signed credential (SkillPassport) (POST /credentials) */
  async postCredentials(subject: any, claims: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/credentials", { "subject": subject, "claims": claims, "expires_in_seconds": expires_in_seconds });
    return out;
  }
  /** One credential with its signed receipt (GET /credentials/{id}) */
  async getCredentialsId(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/credentials/{id}".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
  /** Verify a credential signature, expiry and revocation (POST /credentials/{id}/verify) */
  async postCredentialsIdVerify(path_id: string | number): Promise<any> {
    const out = await this.request("POST", "/credentials/{id}/verify".replace("{id}", encodeURIComponent(String(path_id))), {  });
    return out;
  }
  /** Revoke a credential (POST /credentials/{id}/revoke) */
  async postCredentialsIdRevoke(path_id: string | number, reason?: any): Promise<any> {
    const out = await this.request("POST", "/credentials/{id}/revoke".replace("{id}", encodeURIComponent(String(path_id))), { "reason": reason });
    return out;
  }
  /** Egress allowlist derived from a scope token (GET /sandbox/egress) */
  async getSandboxEgress(): Promise<any> {
    const out = await this.request("GET", "/sandbox/egress");
    return out;
  }
  /** Check whether a sandbox host is inside the scope token's allowlist (POST /sandbox/egress) */
  async postSandboxEgress(token_id: any, host: any): Promise<any> {
    const out = await this.request("POST", "/sandbox/egress", { "token_id": token_id, "host": host });
    return out;
  }
  /** Public BenchmarkLab: published benchmark reports with receipts (GET /benchmarklab) */
  async getBenchmarklab(): Promise<any> {
    const out = await this.request("GET", "/benchmarklab");
    return out;
  }
  /** Publish a benchmark report to the public BenchmarkLab (POST /benchmarklab/publish) */
  async postBenchmarklabPublish(report_id: any): Promise<any> {
    const out = await this.request("POST", "/benchmarklab/publish", { "report_id": report_id });
    return out;
  }
  /** Model routing per task for my tenant (GET /models/routing) */
  async getModelsRouting(): Promise<any> {
    const out = await this.request("GET", "/models/routing");
    return out;
  }
  /** Route a task to a model by configuration (frontier, open, local) (POST /models/routing) */
  async postModelsRouting(task: any, model: any, provider: any): Promise<any> {
    const out = await this.request("POST", "/models/routing", { "task": task, "model": model, "provider": provider });
    return out;
  }
  /** Secret handles of my tenant (no values) (GET /secrets/broker) */
  async getSecretsBroker(): Promise<any> {
    const out = await this.request("GET", "/secrets/broker");
    return out;
  }
  /** Broker a secret: encrypted at rest, the value is never returned (POST /secrets/broker) */
  async postSecretsBroker(name: any, value: any, expires_in_seconds?: any): Promise<any> {
    const out = await this.request("POST", "/secrets/broker", { "name": name, "value": value, "expires_in_seconds": expires_in_seconds });
    return out;
  }
  /** Inject a brokered secret into a sandbox target (POST /secrets/broker/{id}/inject) */
  async postSecretsBrokerIdInject(path_id: string | number, target: any): Promise<any> {
    const out = await this.request("POST", "/secrets/broker/{id}/inject".replace("{id}", encodeURIComponent(String(path_id))), { "target": target });
    return out;
  }
  /** Revoke a secret handle (POST /secrets/broker/{id}/revoke) */
  async postSecretsBrokerIdRevoke(path_id: string | number, reason?: any): Promise<any> {
    const out = await this.request("POST", "/secrets/broker/{id}/revoke".replace("{id}", encodeURIComponent(String(path_id))), { "reason": reason });
    return out;
  }
  /** Deployment facts: region label, storage, execution state, version (GET /deployment) */
  async getDeployment(): Promise<any> {
    const out = await this.request("GET", "/deployment");
    return out;
  }
  /** Hash-chained receipts of the notebook (GET /notebooks/{id}/receipts) */
  async getNotebooksIdReceipts(path_id: string | number): Promise<any> {
    const out = await this.request("GET", "/notebooks/{id}/receipts".replace("{id}", encodeURIComponent(String(path_id))));
    return out;
  }
}
