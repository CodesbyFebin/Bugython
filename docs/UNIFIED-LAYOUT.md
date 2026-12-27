# Bugython Unified — application structure

The combined HTML5 prototype is the visual reference for the preview. The application now exposes 13 top-level views across three navigation groups and a 60-module catalog across 12 suites and seven pillars.

## Primary workspaces

### Security operations
- COMMAND — live Bugython database counters, agent roster and ASI case taxonomy.
- ATTACK — authorized challenge discovery and existing arena workflows.
- DEFEND — remediation and governance modules.
- SECURE — proof/reward modules and Agentsec's client-side MCP/tool-description scanner.
- BOUNTY — tenant submission and triage summaries.

### Agent workspaces
- BLACKBOARD — current authenticated tenant agent-action log; multi-board, region, contribution, ACL and swarm services remain integration work.
- AGENTGIT — current Bugython signed event/checkpoint view; real AgentGit Git hosting, PR and merge services remain integration work.
- LAB — tenant-scoped notebook authoring, Kaggle/Colab import/export and dataset/model templates. Bugython's kernel remains simulated.
- KALI — Agentsec tool catalogue, local-scope checklist, guarded install-review notebook and hash-chained audit receipts. Acknowledgements are not installation checks; no scan or install command executes in Bugython.
- COMPETE — official Kaggle competition links, training/validation templates, CSV writer and SUBMIT=False API guard. No mock scores or fake leaderboard is presented.

### Trust and administration
- PROOF — tenant event checkpoints and verification.
- PLATFORM — health, version and execution capability boundary.
- MODULES — all 60 modules across 12 suites and seven pillars.

## Agentsec Hacker Green additions

The uploaded Agentsec/Hacker Green source contributed:
- KALI local tooling catalogue (nmap, whatweb, nikto, sslscan, dig, curl, jq, semgrep, bandit, pip-audit and gitleaks).
- Localhost-only scope guidance and commented install-review notebook.
- MCP/tool-description scanner for instruction override, secrecy, exfiltration, credential targeting, execution directives, false authority, before-use hooks, encoded payloads and zero-width characters.
- SHA-256 description pinning and local mutation/rug-pull demonstration.
- Kaggle competition workbench with training, submission writer and guarded API-submit templates.

Safety/accuracy boundaries:
- KALI status is a user acknowledgement of a catalogue item, not proof that a binary is installed or available.
- The scanner is heuristic, client-side detection only. It does not intercept MCP calls, enforce D4 or block tool execution.
- Hash pins are browser-local; a tenant receipt records the pin action but does not make the pin server-enforced.
- COMPETE does not fabricate scores, rankings or submission results. Real training and submissions require the user's Kaggle/Colab runtime.
- Kaggle API submission templates default to `SUBMIT = False`; the CLI command remains commented out.

## LAB — Kaggle + Colab

- Create, edit and manage tenant-scoped notebooks.
- Python, JavaScript, Bash and Markdown cells.
- Import nbformat 4 and export nbformat 4.5.
- Kaggle and Colab links and target selection.
- Starter pack with runtime detection, proof-ledger, safe data-first ATTACK research, auth-log DEFEND analysis, file integrity and secrets-name hygiene.
- Dataset/model references and loader templates.
- Notebook receipts and explicit simulated-kernel metadata.

Bugython does not execute imported notebook code. Real execution happens only after export/import into the user's hosted Kaggle or Colab runtime.

## Verification status

This document describes the implemented preview scope and remaining integration boundaries; it is not a production-readiness claim. Exact-head CI, browser E2E, accessibility, database backup/restore and manual hosted Kaggle/Colab import checks must pass before the integration PR is made ready.
