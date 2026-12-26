export type Suite =
  | "Bugython Arena"
  | "Bugython Guard"
  | "Bugython Proof"
  | "Bugython AI"
  | "Bugython Academy"
  | "Bugython Rewards"
  | "Bugython Remediate"
  | "Bugython Intel";

/** The product name of each suite (its "… OS" subtitle). */
export const SUITE_SUBTITLE: Record<Suite, string> = {
  "Bugython Arena": "Competition OS",
  "Bugython Guard": "Governance OS",
  "Bugython Proof": "Evidence OS",
  "Bugython AI": "AI Security OS",
  "Bugython Academy": "Cyber Talent OS",
  "Bugython Rewards": "Commerce OS",
  "Bugython Remediate": "Remediation OS",
  "Bugython Intel": "Intelligence OS",
};

export type ModuleStatus = "wired" | "partial" | "not-implemented";

export type ModuleDef = {
  id: string;
  name: string;
  suite: Suite;
  route: string;
  status: ModuleStatus;
  what: string;
};

/** The 40 modules of the Bugython Ultimate 4.0 MAX PRO blueprint, in blueprint order. */
export const MODULES: ModuleDef[] = [
  { id: "arena", name: "Arena", suite: "Bugython Arena", route: "arena", status: "wired", what: "Live challenges a hunter can join" },
  { id: "challengehub", name: "ChallengeHub", suite: "Bugython Arena", route: "challengehub", status: "wired", what: "Sponsor creates a challenge; it stays pending until operator approval" },
  { id: "bugsubmit", name: "BugSubmit", suite: "Bugython Arena", route: "bugsubmit", status: "wired", what: "CVSS 3.1 report submission, server-scored and signed" },
  { id: "leaderboard", name: "Leaderboard", suite: "Bugython Arena", route: "leaderboard", status: "wired", what: "Persistent verified rankings from the reward ledger" },
  { id: "teamspace", name: "TeamSpace", suite: "Bugython Arena", route: "teamspace", status: "wired", what: "Teams, invitations and membership" },
  { id: "scopeguard", name: "ScopeGuard", suite: "Bugython Guard", route: "scopeguard", status: "wired", what: "Scope policies: propose, approve (signs the authorization), revoke" },
  { id: "compliancecenter", name: "ComplianceCenter", suite: "Bugython Guard", route: "compliancecenter", status: "wired", what: "Controls computed from live database and keyring state" },
  { id: "admincontrol", name: "AdminControl", suite: "Bugython Guard", route: "admincontrol", status: "wired", what: "Admin audit log view (operator CLI does provisioning)" },
  { id: "disclosurecenter", name: "DisclosureCenter", suite: "Bugython Guard", route: "disclosurecenter", status: "wired", what: "Coordinated disclosure: draft to published" },
  { id: "disputecourt", name: "DisputeCourt", suite: "Bugython Guard", route: "disputecourt", status: "wired", what: "Appeals on decided reports, ruled by a different judge" },
  { id: "proofvault", name: "ProofVault", suite: "Bugython Proof", route: "proofvault", status: "wired", what: "AES-GCM encrypted evidence with SHA-256 integrity" },
  { id: "proofverify", name: "ProofVerify", suite: "Bugython Proof", route: "proofverify", status: "wired", what: "Verify an Ed25519 receipt against the server trust store" },
  { id: "replaylab", name: "ReplayLab", suite: "Bugython Proof", route: "replaylab", status: "wired", what: "Signed replay package over the evidence chain (no code run)" },
  { id: "receiptregistry", name: "ReceiptRegistry", suite: "Bugython Proof", route: "receipts", status: "wired", what: "Tenant event log with count and head for independent verification" },
  { id: "trustgraph", name: "TrustGraph", suite: "Bugython Proof", route: "trustgraph", status: "wired", what: "Issuer keys, receipts signed, revocation state" },
  { id: "hackbot", name: "Hackbot AI", suite: "Bugython AI", route: "hackbot", status: "wired", what: "Non-LLM deterministic report-quality baseline (llm: false)" },
  { id: "duplicateiq", name: "DuplicateIQ", suite: "Bugython AI", route: "duplicateiq", status: "wired", what: "Duplicate assessment for a report (aliases only), stored" },
  { id: "aisecurityarena", name: "AI Security Arena", suite: "Bugython AI", route: "aisecurityarena", status: "wired", what: "Baseline vs human judge decisions in your tenant" },
  { id: "modelbench", name: "ModelBench", suite: "Bugython AI", route: "modelbench", status: "wired", what: "Frozen 20-case benchmark of the rule baseline" },
  { id: "agentgovernance", name: "AgentGovernance", suite: "Bugython AI", route: "agentgovernance", status: "wired", what: "Approval ledger for agent actions with signed decisions" },
  { id: "cyberacademy", name: "CyberAcademy", suite: "Bugython Academy", route: "cyberacademy", status: "wired", what: "Short lessons with stored progress" },
  { id: "skillpassport", name: "SkillPassport", suite: "Bugython Academy", route: "passport", status: "wired", what: "Signed achievement credential for a validated report" },
  { id: "cyberlab", name: "CyberLab", suite: "Bugython Academy", route: "cyberlab", status: "wired", what: "Authorized lab sessions (execution disabled)" },
  { id: "campusleague", name: "CampusLeague", suite: "Bugython Academy", route: "campusleague", status: "wired", what: "Institutions, membership and ledger-based standings" },
  { id: "talenthub", name: "TalentHub", suite: "Bugython Academy", route: "talenthub", status: "wired", what: "Consent-based researcher profiles (alias only)" },
  { id: "sponsorhub", name: "SponsorHub", suite: "Bugython Rewards", route: "sponsorhub", status: "wired", what: "Sponsor organisation profile and admin verification" },
  { id: "rewardledger", name: "RewardLedger", suite: "Bugython Rewards", route: "rewardledger", status: "wired", what: "Transactional reward ledger (records only, no money moves)" },
  { id: "programmarketplace", name: "ProgramMarketplace", suite: "Bugython Rewards", route: "programmarketplace", status: "wired", what: "Live authorized programs you can join" },
  { id: "researchercontracts", name: "ResearcherContracts", suite: "Bugython Rewards", route: "researchercontracts", status: "wired", what: "Versioned agreements with recorded acceptance" },
  { id: "fundingcenter", name: "FundingCenter", suite: "Bugython Rewards", route: "fundingcenter", status: "wired", what: "Budget and allocation records per challenge" },
  { id: "triagecenter", name: "TriageCenter", suite: "Bugython Remediate", route: "triage", status: "wired", what: "Judge adjudication of pending reports" },
  { id: "cvssstudio", name: "CVSS Studio", suite: "Bugython Remediate", route: "cvssstudio", status: "wired", what: "CVSS 3.1 vector builder used inside BugSubmit" },
  { id: "remediationhub", name: "RemediationHub", suite: "Bugython Remediate", route: "remediation", status: "wired", what: "Sponsor records a fix commit; judge attests the retest" },
  { id: "devsecopsconnect", name: "DevSecOps Connect", suite: "Bugython Remediate", route: "devsecopsconnect", status: "wired", what: "Repository references linked to challenges (no API call)" },
  { id: "regressionguard", name: "RegressionGuard", suite: "Bugython Remediate", route: "regressionguard", status: "wired", what: "Regression evidence bound to commit + test id (human-attested)" },
  { id: "securityanalytics", name: "SecurityAnalytics", suite: "Bugython Intel", route: "analytics", status: "wired", what: "Real operational counts from the database" },
  { id: "securityknowledgegraph", name: "SecurityKnowledgeGraph", suite: "Bugython Intel", route: "knowledgegraph", status: "wired", what: "Graph derived from challenges, submissions, types and researchers" },
  { id: "threatintelligence", name: "ThreatIntelligence", suite: "Bugython Intel", route: "threatintelligence", status: "wired", what: "Local indicator store matched against scopes and targets" },
  { id: "benchmarkhub", name: "BenchmarkHub", suite: "Bugython Intel", route: "benchmarkhub", status: "wired", what: "Reproducible evaluation reports pinned to a benchmark run" },
  { id: "federationhub", name: "FederationHub", suite: "Bugython Intel", route: "federationhub", status: "wired", what: "Pinned-key peers, receipt import verification, portable export" },
];

export const SUITES: Suite[] = ["Bugython Arena", "Bugython Guard", "Bugython Proof", "Bugython AI", "Bugython Academy", "Bugython Rewards", "Bugython Remediate", "Bugython Intel"];

export const byRoute = (route: string) => MODULES.find((m) => m.route === route);

/** The four primary workspaces: AGENT, ATTACK, DEFEND, SECURE. */
export const PILLARS: { name: string; suites: Suite[] }[] = [
  { name: "AGENT", suites: ["Bugython AI", "Bugython Intel"] },
  { name: "ATTACK", suites: ["Bugython Arena", "Bugython Academy"] },
  { name: "DEFEND", suites: ["Bugython Remediate", "Bugython Guard"] },
  { name: "SECURE", suites: ["Bugython Proof", "Bugython Rewards"] },
];
