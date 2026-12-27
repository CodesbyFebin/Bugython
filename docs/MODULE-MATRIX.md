# 60-module wiring matrix

Legend: **wired** = a real server-side workflow exists and is exercised by a test.
**partial** = real server-backed functionality exists, but some reference capabilities or external integrations remain outstanding.
**not implemented** = the route exists and says so; nothing is simulated.

Database tables: `users`, `sessions`, `challenges`, `joins`, `submissions`, `ledger`,
`decisions`, `events`, `authorizations`, `audit`, `meta`, `rate`.

## Bugython Arena — Competition OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Arena | `#/arena` | `GET /challenges`, `POST /join` | challenges, joins, authorizations, events | hunter (live, in-window, authorized) | wired | `test_read_api`, e2e |
| 2 | ChallengeHub | `#/challengehub` | `POST /challenges` | challenges, audit | sponsor, admin | wired | `test_security` |
| 3 | BugSubmit | `#/bugsubmit` | `POST /submit` | submissions, events, audit | hunter, joined, in scope | wired | `test_app`, `test_workflow` |
| 4 | Leaderboard | `#/leaderboard` | `GET /leaderboard` | ledger, users | public | wired | `test_app` |
| 5 | TeamSpace | `#/teamspace` | `GET /teams`, `POST /teams`, `POST /teams/invite`, `POST /teams/accept` | teams, team_members, team_invites | owner invites, invitee accepts | wired | `test_extensions` |

## Bugython Guard — Governance OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | ScopeGuard | `#/scopeguard` | `GET /scopeguard`, `POST /scopeguard/policy`, `/scopeguard/approve`, `/scopeguard/revoke` | challenges, authorizations, scope_policies | propose: sponsor/admin; approve/revoke: admin | wired — a scope change puts the challenge back to pending | `test_extensions4` |
| 7 | ComplianceCenter | `#/compliancecenter` | `GET /compliance` | challenges, decisions, ledger, audit, keyring | sponsor, judge, admin | wired | `test_extensions` |
| 8 | AdminControl | `#/admincontrol` | `GET /admin/users`, `POST /admin/role`, `/admin/disable`, `GET /audit` | users, user_flags, audit | admin only (aliases, never emails) | wired — role change, disable/enable (kills sessions), audit | `test_extensions4` |
| 9 | DisclosureCenter | `#/disclosurecenter` | `GET/POST /disclosures`, `POST /disclosures/advance` | disclosures, submissions | sponsor/admin create; tenant read | wired | `test_extensions` |
| 10 | DisputeCourt | `#/disputecourt` | `GET/POST /disputes`, `POST /disputes/decide` | disputes, decisions | hunter files own; judge who did not decide | wired | `test_extensions` |

## Bugython Proof — Evidence OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | ProofVault | `#/proofvault` | `GET/POST /vault`, `POST /vault/reveal` | vault | owner or tenant staff | wired | `test_extensions` |
| 12 | ProofVerify | `#/proofverify` | `POST /verify` | keyring | any signed-in user | wired | `test_read_api`, e2e |
| 13 | ReplayLab | `#/replaylab` | `GET /replay`, `POST /replay/package`, `POST /replay/verify` | replay_packages | sponsor, judge, admin | wired — no code executed | `test_extensions` |
| 14 | ReceiptRegistry | `#/receipts` | `GET /events` | events | sponsor, judge, admin (tenant) | wired | `test_read_api` |
| 15 | TrustGraph | `#/trustgraph` | `GET /trust`, `POST /trust/revoke` | keyring, events | read: any; revoke: admin | wired | `test_extensions` |

## Bugython AI — AI Security OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 16 | Hackbot AI | `#/hackbot` | `POST /hackbot/assess`, `GET /hackbot` | hackbot_assessments | sponsor, judge, admin | wired — deterministic rule baseline, `llm: false` | `test_extensions` |
| 17 | DuplicateIQ | `#/duplicateiq` | `POST /duplicateiq/assess`, `GET /duplicateiq` | duplicate_assessments, submissions | sponsor/judge/admin | wired — scored candidates, aliases only, stored | `test_extensions4` |
| 18 | AI Security Arena | `#/aisecurityarena` | `GET /arena`, `POST /arena/run` | bench_runs | sponsor, judge, admin | wired — baseline vs human decisions | `test_extensions` |
| 19 | ModelBench | `#/modelbench` | `GET /bench`, `POST /bench/run` | bench_runs | any signed-in user | wired — frozen 20-case set | `test_extensions` |
| 20 | AgentGovernance | `#/agentgovernance` | `GET /agents`, `POST /agents/request`, `POST /agents/decide` | agent_actions | request: any; decide: judge, admin | wired — signed decision receipt | `test_extensions2` |

## Bugython Academy — Cyber Talent OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | CyberAcademy | `#/cyberacademy` | `GET /academy`, `POST /academy/complete` | academy_courses, academy_lessons, academy_progress | any signed-in user | wired | `test_extensions2` |
| 22 | SkillPassport | `#/passport` | `POST /credential` | events, submissions | hunter (own validated report) | wired | `test_workflow`, e2e |
| 23 | CyberLab | `#/cyberlab` | `GET /labs`, `POST /labs/start`, `POST /labs/end` | labs, lab_sessions | hunter with a joined, authorized challenge | wired — execution disabled | `test_extensions2` |
| 24 | CampusLeague | `#/campusleague` | `GET /campus`, `POST /campus/institution`, `POST /campus/join` | institutions, institution_members | any signed-in user | wired — standings from the ledger | `test_extensions2` |
| 25 | TalentHub | `#/talenthub` | `GET /talent`, `POST /talent/profile` | talent_profiles | any; listed only with consent | wired — alias only | `test_extensions2` |

## Bugython Rewards — Commerce OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | SponsorHub | `#/sponsorhub` | `GET /sponsorhub`, `POST /sponsorhub/profile`, `POST /sponsorhub/verify` | sponsor_profiles | sponsor edits; admin verifies | wired | `test_extensions2` |
| 27 | RewardLedger | `#/rewardledger` | `GET /ledger` | ledger | tenant-scoped; hunter own | wired | `test_read_api` |
| 28 | ProgramMarketplace | `#/programmarketplace` | `GET /marketplace`, `POST /join` | challenges, authorizations, sponsor_profiles | any signed-in user | wired — authorized live programs only | `test_extensions2` |
| 29 | ResearcherContracts | `#/researchercontracts` | `GET /contracts`, `POST /contracts`, `POST /contracts/accept` | contracts, contract_acceptances | sponsor/admin publish; hunter accepts | wired | `test_extensions2` |
| 30 | FundingCenter | `#/fundingcenter` | `GET /funding`, `POST /funding/allocate` | funding_allocations, ledger, challenges | sponsor, judge, admin | wired — records only | `test_extensions2` |

## Bugython Remediate — Remediation OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 31 | TriageCenter | `#/triage` | `POST /triage` | submissions, decisions, ledger, events | judge, admin | wired | `test_security`, `test_workflow` |
| 32 | CVSS Studio | `#/cvssstudio` | client builder; score recomputed by `POST /submit` | — | any signed-in user | wired | `test_app` (official CVSS vectors) |
| 33 | RemediationHub | `#/remediation` | `POST /fix`, `POST /retest` | events | sponsor records fix; judge attests retest | wired | `test_workflow`, e2e |
| 34 | DevSecOps Connect | `#/devsecopsconnect` | `GET /devsecops`, `POST /devsecops/link` | repo_links | sponsor, judge, admin | wired — no repository contacted | `test_extensions2` |
| 35 | RegressionGuard | `#/regressionguard` | `POST /regressionguard/record`, `GET /regressionguard` | regression_records, submissions | judge/admin | wired — evidence bound to commit + test id, **human_attested** (`verified: false`) | `test_extensions4` |

## Bugython Intel — Intelligence OS

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 36 | SecurityAnalytics | `#/analytics` | `GET /stats` | submissions, ledger, challenges | role-scoped | wired | `test_read_api` |
| 37 | SecurityKnowledgeGraph | `#/knowledgegraph` | `GET /graph`, `POST /graph/query` | submissions, challenges, ledger | staff: tenant; hunter: own reports | wired — derived from real rows | `test_extensions3` |
| 38 | ThreatIntelligence | `#/threatintelligence` | `GET /threatintel`, `POST /threatintel` | indicators, challenges, submissions | sponsor, judge, admin | wired — local store, no feed | `test_extensions3` |
| 39 | BenchmarkHub | `#/benchmarkhub` | `GET /benchmarkhub`, `POST /benchmarkhub`, `POST /benchmarkhub/verify` | benchmark_reports, bench_runs | sponsor, judge, admin | wired — reproduction re-runs the frozen set | `test_extensions3` |
| 40 | FederationHub | `#/federationhub` | `GET /federation`, `POST /federation/peer`, `POST /federation/verify`, `POST /federation/export` | federation_peers, federation_imports, events | sponsor, judge, admin | wired — pinned key, no network call | `test_extensions3` |

## Totals

- **40 wired** original Bugython modules with server-side workflows
- **20 partial** Agentsec / Blackboard / AgentGit modules with real workspace backing and explicitly documented remaining integrations
- **0 dead module routes** — all 60 routes land on a functional module or owning workspace.

## Module pack 3 — the last 4 modules

| Module | What is real | What is not |
| --- | --- | --- |
| SecurityKnowledgeGraph | graph derived from submissions, challenges, types, aliases; text search | no free-form node editing, no stored graph |
| ThreatIntelligence | local indicator store, scope/target matching, confidence, source, license | no licensed feed is connected |
| BenchmarkHub | report pinned to a bench run; "reproduce" re-runs the frozen set and compares | only the frozen-20 dataset can be re-run |
| FederationHub | pinned-key peers, import verification against the pinned key, portable tenant export | no network call to any peer |

## Module pack 2 — the next 10 modules

| Module | What is real | What is not |
| --- | --- | --- |
| AgentGovernance | approval ledger, judge/admin decision, signed receipt | no agent runtime executes anything |
| CyberAcademy | 3 courses, 7 lessons, per-user progress | no quizzes or certificates |
| CyberLab | catalog, session start gated on a joined authorized challenge, end | execution disabled — no sandbox |
| CampusLeague | institutions, join codes, ledger-based standings | no team competitions |
| TalentHub | consent flag, alias-only listing | no messaging or matching |
| SponsorHub | org profile, admin verification | no document upload |
| ProgramMarketplace | live authorized programs across tenants, join | no payment or contract flow |
| ResearcherContracts | versions, acceptance record with body digest | not a legal e-signature |
| FundingCenter | pool / spent / remaining, allocation records | no money moves |
| DevSecOps Connect | repository reference bound to a challenge | no repository is contacted |

## The 10 modules added in the second slice

| Module | What is real | What is not |
| --- | --- | --- |
| TeamSpace | teams, invite codes, membership, owner-only invite | no team-scoped submissions yet |
| ComplianceCenter | 6 controls computed from live DB rows and the keyring | not a formal audit framework |
| DisclosureCenter | disclosure record with 4-state workflow | no external publishing |
| DisputeCourt | appeals, separation-of-duties check, outcome | no evidence bundle on the appeal |
| ProofVault | AES-GCM at rest, SHA-256 integrity, reveal | no file uploads (text only, 20k chars) |
| ReplayLab | signed replay package over the evidence chain | executes nothing |
| TrustGraph | keyring view, receipt counts, admin revoke | no rotation UI (CLI only) |
| Hackbot AI | deterministic rule baseline, `llm: false` | no LLM inference at all |
| AI Security Arena | agreement of baseline with human decisions | no model evaluation |
| ModelBench | frozen 20-case set, accuracy/precision/recall | synthetic dataset, small |

## Bugython Forge — Agentic Git workspace (partial)

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 41 | Live Forge | `#/agentgit-repositories` | `GET/POST /agentgit/repos`, `GET/POST /agentgit/repos/{id}/branches`, `POST /agentgit/repos/{id}/files`, `GET/POST /agentgit/repos/{id}/members`, `GET /bundle` | ag_repos, ag_members, bare Git | same-tenant member; owner manages access and can revoke membership | partial — local Git hosting with repository RBAC and bundle export; external GitHub sync pending | `test_agentgit` |
| 41 | Evidence | `#/agentgit-evidence` | `GET/POST /agentgit/repos/{id}/pulls, POST /pulls/{pull_id}/review, /refresh, /merge` | ag_pulls, ag_reviews, ag_events | repo member reviews; owner merges | partial — commit-SHA-pinned reviews; stale approvals rejected and cleared on refresh | `test_agentgit` |
| 42 | Merkle | `#/agentgit-merkle` | `GET /agentgit/repos/{id}/commits, /file/{branch}/{path}, /pulls/{pull_id}/diff, /events/verify` | bare Git objects, ag_events | repository member | partial — real Git objects/diffs and full repository audit-chain verification; upstream Merkle adapter pending | `test_agentgit` |
| 43 | Registry | `#/agentgit-registry` | `GET /agentgit/repos, /branches, /commits, /members` | ag_repos, ag_members, bare Git | repository member | partial — local repository and membership registry; model/snippet registry pending | `test_agentgit` |
| 44 | Keys / CLI | `#/agentgit-keys-cli` | `GET /agentgit/repos, POST /agentgit/repos/{id}/files, GET /agentgit/repos/{id}/bundle` | ag_repos, local Git storage | repository writer | partial — portable bundle export; scoped AgentGit API keys and smart-HTTP CLI remain pending | `test_agentgit` |

## Bugython Boards — collaborative blackboard (partial)

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 45 | Board | `#/blackboard-boards` | `GET/POST /blackboard/boards, /members, /regions` | bb_boards, bb_members, bb_regions | tenant owner/editor/viewer | partial — persistent multi-board CRUD and membership | `test_blackboard` |
| 46 | Control Shell | `#/blackboard-control` | `GET/POST /blackboard/boards/{id}/tasks, /claim, /renew, /complete` | bb_tasks, bb_task_leases, bb_events | tenant editor; lease owner completes | partial — deterministic task orchestration; autonomous supervisor pending | `test_blackboard` |
| 47 | MCP Playground | `#/blackboard-mcp` | `GET/POST /blackboard/boards/{id}/tools, POST /tools/{tool_id}/decision`; client-side scanner in SECURE | bb_tools, bb_events | tenant owner/editor; human review | partial — persistent MCP catalog and quarantine; no live tool invocation | `test_blackboard` |
| 48 | Memory Plane | `#/blackboard-memory` | `POST /blackboard/boards/{id}/contributions, /search` | bb_regions, bb_contributions | tenant editor; region ACL | partial — attributed knowledge and retrieval; memory tiering pending | `test_blackboard` |
| 49 | Xray Audit | `#/blackboard-audit` | `GET/POST /blackboard/boards/{id}/snapshots, /events` | bb_snapshots, bb_events | tenant member; owner creates snapshots | partial — append-only events and digest-verified snapshots | `test_blackboard` |

## Bugython Kali — tool readiness catalogue (partial)

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | Kali Readiness | `#/kali-readiness` | `GET/POST /notebooks, /notebooks/{id}/cells, /receipts` | notebooks, notebook_cells, notebook_receipts | tenant user | partial — tool catalogue acknowledgements, not binary probes | `test_notebooks` |
| 51 | Install Guard | `#/kali-install-guard` | `POST /notebooks/{id}/cells, /notebooks/{id}/receipts` | notebooks, notebook_cells, notebook_receipts | tenant user | partial — commented install-review template; no shell execution | `test_notebooks` |
| 52 | Tool Checks | `#/kali-tool-checks` | `POST /notebooks/{id}/receipts` | notebook_receipts | tenant user | partial — catalogue acknowledgements; not verified installations | `test_notebooks` |
| 53 | Scope Lock | `#/kali-scope-lock` | `POST /notebooks/{id}/cells, /notebooks/{id}/receipts` | notebooks, notebook_cells, notebook_receipts | tenant user | partial — loopback-only guidance; no live scanner | `test_notebooks` |
| 54 | Kali Log | `#/kali-audit-log` | `GET /notebooks/{id}/receipts` | notebook_receipts | tenant user | partial — hash-chained checklist history | `test_notebooks` |

## Bugython Compete — competition workspaces (partial)

| # | Module | Route | API | Tables | Access | Status | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 55 | Leaderboards | `#/compete-leaderboards` | `GET /notebooks, external official Kaggle links` | notebooks | user's hosted Kaggle account | partial — no fabricated rankings; live Kaggle leaderboard connector pending | `test_notebooks` |
| 56 | Train | `#/compete-training` | `POST /notebooks/{id}/cells, GET /notebooks/{id}/export, POST /notebooks/{id}/external-export` | notebooks, notebook_cells, notebook_receipts | tenant user; user-owned Kaggle/Colab runtime | partial — Kaggle CLI and Colab upload packages; Bugython kernel remains simulated | `test_notebooks` |
| 57 | Submission Writer | `#/compete-submission` | `POST /notebooks/{id}/cells, GET /notebooks/{id}/export, POST /notebooks/{id}/external-export` | notebooks, notebook_cells | tenant user | partial — hosted package preparation; external submission not performed | `test_notebooks` |
| 58 | API Submit Guard | `#/compete-api-guard` | `POST /notebooks/{id}/cells` | notebooks, notebook_cells | tenant user | partial — SUBMIT=False guard; Kaggle API call not performed | `test_notebooks` |
| 59 | Competition Log | `#/compete-audit-log` | `POST /notebooks/{id}/receipts, GET /notebooks/{id}/receipts` | notebook_receipts | tenant user | partial — template intent receipts; no external submission attestation | `test_notebooks` |
| 60 | Agent Registry | `#/blackboard-agents` | `GET/POST /blackboard/boards/{id}/agents` | bb_agents, bb_events | tenant owner/editor | partial — persistent agent identity and declared capabilities; no model execution | `test_blackboard` |
| 61 | A2A Handoffs | `#/blackboard-handoffs` | `GET/POST /blackboard/boards/{id}/handoffs, POST /handoffs/{id}/decision` | bb_handoffs, bb_agents, bb_events | tenant owner/editor; human transition | partial — persistent handoff queue; no external runtime dispatch | `test_blackboard` |


Every one of the 62 has a route in `apps/web/src/modules.ts`.

The 22 added modules of the four Agentsec suites (Forge, Boards, Kali, Compete) have distinct routes and real workspace backing. Blackboard now has persistent boards, regions, members, contributions, tasks, fenced leases, search, snapshots, agent identities, MCP tool descriptions, A2A handoff records and full event-chain verification. AgentGit now uses real local bare Git repositories on the named persistent data volume, with owner-managed reader/reviewer/writer roles, branches, commits, file browsing, pull requests pinned to exact commits, independent reviews, owner-gated merges and full audit verification. A separate archive utility verifies every bare repo with `git fsck --full` and restores the Git volume without overwriting. Kaggle CLI and Colab upload packages are prepared with preview outputs removed and receipt digests; live Kaggle leaderboard reads, user-authorized Kaggle CLI push/status/output and manual Colab account/runtime qualification remain outstanding. External GitHub remote synchronization, autonomous multi-agent/MCP execution and a full external model registry remain outstanding. Kaggle CLI and Colab upload packages are now generated with preview outputs removed and workspace receipt digests; provider execution is never claimed by Bugython. KALI actions are acknowledgements and templates, not binary installation tests; no Kali commands execute in Bugython. The sidebar marks each
with a dot: emerald = wired, amber = partial, grey = not implemented.


CyberLab integration: HackaSandbox RC6D source is imported and verified by the API. This is a provenance-only integration; lab execution remains disabled. See `integrations/hackasandbox/README.md`.
