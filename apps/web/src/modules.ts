export type Suite =
  | "Bugython Arena"
  | "Bugython Guard"
  | "Bugython Proof"
  | "Bugython AI"
  | "Bugython Academy"
  | "Bugython Rewards"
  | "Bugython Remediate"
  | "Bugython Intel"
  | "Bugython Forge"
  | "Bugython Boards"
  | "Bugython Kali"
  | "Bugython Compete";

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
  "Bugython Forge": "Agentic Development OS",
  "Bugython Boards": "Collaborative Intelligence OS",
  "Bugython Kali": "Security Tooling OS",
  "Bugython Compete": "ML Competition OS",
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

/** The 62 modules of the combined Bugython Unified + Agentsec reference catalog. */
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
  { id: "liveforge", name: "Live Forge", suite: "Bugython Forge", route: "agentgit-repositories", status: "partial", what: "Agentic Git workspace; local Git is opt-in; remote hosting remains disabled" },
  { id: "forgeevidence", name: "Evidence", suite: "Bugython Forge", route: "agentgit-evidence", status: "partial", what: "Commit and agent evidence views; native AgentGit receipt adapter pending" },
  { id: "merkle", name: "Merkle", suite: "Bugython Forge", route: "agentgit-merkle", status: "partial", what: "Bugython checkpoint verification; AgentGit Merkle receipt compatibility pending" },
  { id: "registry", name: "Registry", suite: "Bugython Forge", route: "agentgit-registry", status: "partial", what: "Model and snippet registry reference; live artifact registry pending" },
  { id: "keyscli", name: "Keys / CLI", suite: "Bugython Forge", route: "agentgit-keys-cli", status: "partial", what: "Scoped key and CLI integration; AgentGit key management pending" },
  { id: "boardworkspace", name: "Board", suite: "Bugython Boards", route: "blackboard-boards", status: "partial", what: "Tenant agent-action log; tenant-scoped board persistence; production qualification pending" },
  { id: "controlshell", name: "Control Shell", suite: "Bugython Boards", route: "blackboard-control", status: "partial", what: "Governed supervisor orchestration workspace pending" },
  { id: "mcpplayground", name: "MCP Playground", suite: "Bugython Boards", route: "blackboard-mcp", status: "partial", what: "MCP catalog and safe tool contract testing; live invocation integration pending" },
  { id: "memoryplane", name: "Memory Plane", suite: "Bugython Boards", route: "blackboard-memory", status: "partial", what: "Working, episodic, semantic and parametric memory workspace pending" },
  { id: "xrayaudit", name: "Xray Audit", suite: "Bugython Boards", route: "blackboard-audit", status: "partial", what: "Tenant audit receipts; quarantine and snapshot views pending" },
  { id: "agentregistry", name: "Agent Registry", suite: "Bugython Boards", route: "blackboard-agents", status: "partial", what: "Persistent tenant agent identities, roles, modes and declared capabilities" },
  { id: "a2ahandoffs", name: "A2A Handoffs", suite: "Bugython Boards", route: "blackboard-handoffs", status: "partial", what: "Persistent agent-to-agent handoff queue with human-controlled transitions" },
  { id: "kalireadiness", name: "Kali Readiness", suite: "Bugython Kali", route: "kali-readiness", status: "partial", what: "Authenticated checklist of local security tooling; not an installation probe" },
  { id: "installguard", name: "Install Guard", suite: "Bugython Kali", route: "kali-install-guard", status: "partial", what: "Commented install-review notebook; no command executes in Bugython" },
  { id: "toolchecks", name: "Tool Checks", suite: "Bugython Kali", route: "kali-tool-checks", status: "partial", what: "Tenant audit receipts for catalogue acknowledgements" },
  { id: "scopelock", name: "Scope Lock", suite: "Bugython Kali", route: "kali-scope-lock", status: "partial", what: "Localhost-only scope guidance; no network scanner is invoked" },
  { id: "kalilog", name: "Kali Log", suite: "Bugython Kali", route: "kali-audit-log", status: "partial", what: "Hash-chained notebook receipt history for checklist actions" },
  { id: "leaderboards", name: "Leaderboards", suite: "Bugython Compete", route: "compete-leaderboards", status: "partial", what: "Official Kaggle competition links; no fabricated local rankings" },
  { id: "train", name: "Train", suite: "Bugython Compete", route: "compete-training", status: "partial", what: "Notebook source export for manual review; hosted execution disabled" },
  { id: "submissionwriter", name: "Submission Writer", suite: "Bugython Compete", route: "compete-submission", status: "partial", what: "Notebook CSV writer template; requires real model predictions" },
  { id: "apisubmitguard", name: "API Submit Guard", suite: "Bugython Compete", route: "compete-api-guard", status: "partial", what: "Manual submission guidance; no external submission performed" },
  { id: "competitionlog", name: "Competition Log", suite: "Bugython Compete", route: "compete-audit-log", status: "partial", what: "Tenant audit receipts for template creation, not proof of external submission" },
];

export const SUITES: Suite[] = ["Bugython Arena", "Bugython Guard", "Bugython Proof", "Bugython AI", "Bugython Academy", "Bugython Rewards", "Bugython Remediate", "Bugython Intel", "Bugython Forge", "Bugython Boards", "Bugython Kali", "Bugython Compete"];

export const byRoute = (route: string) => MODULES.find((m) => m.route === route);

/** The four primary workspaces: AGENT, ATTACK, DEFEND, SECURE. */
export const PILLARS: { name: string; suites: Suite[] }[] = [
  { name: "AGENT", suites: ["Bugython AI", "Bugython Intel"] },
  { name: "ATTACK", suites: ["Bugython Arena", "Bugython Academy"] },
  { name: "DEFEND", suites: ["Bugython Remediate", "Bugython Guard"] },
  { name: "SECURE", suites: ["Bugython Proof", "Bugython Rewards"] },
  { name: "FORGE", suites: ["Bugython Forge"] },
  { name: "COLLAB", suites: ["Bugython Boards"] },
  { name: "TOOLING", suites: ["Bugython Kali", "Bugython Compete"] },
];
