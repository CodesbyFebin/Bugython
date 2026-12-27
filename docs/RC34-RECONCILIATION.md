# RC34 reconciliation (draft, NO-GO)
Exact parents: PR3 8191747e378863b7c774303f703e90db198683764713d7dea0af1027cef8d395; PR4 ea22eda3e07d4cec16fb02313d2db1ce43c422f3e14ca1541f6a555c603c1b8d. Initial PR4 snapshot 0ffc3f128ada9a0e9b86f8b7e4dcde6d53cac0f8bab36bcbccf5391e0b61d5c8 advanced by one commit; its sole checksum-fixture fix is byte-identical to the independently corrected file in this integration.
Merge base: 1ef1791e6e2770d108bf156aa072df2941082e558348650d3407c81c7c0602ac.
Both source snapshots and base were materialized from exact Git blob identities and independently matched the complete Git tree hashes.

- Retained the PR3 tenant, notebook, local Git, session, admission, PostgreSQL, pinned Action and container boundaries. PR4 variants would weaken these controls.
- Preserved all 40 original declared modules and added 22 partial catalog routes. Static inventory: 62 modules, 12 suites; original reference comparison: 51 exact names, 9 reference-only, 11 product-only. Names are not evidence of functional completeness.
- Added routes reuse the safe existing local Git (opt-in only), Blackboard, catalogue and local leaderboard/notebook source export. No external tool invocation, submission, autonomous execution, or remote Git is enabled.
- Standalone template and additional prototype UI are historical design references, not served apps. Stale compiled outputs and embedded Git storage are not tracked distributions. PR4 storage backup and provider CLI helpers remain unqualified and not enabled.
- Preserve existing source release provenance as historical; it does not sign this integrated tree. Runtime-candidate integrity and independent custody are separate.
- Existing browser/session tests retained; the accessibility inventory includes hyphenated extra routes. Fresh browser, installed image, offline CI and human accessibility qualification must pass before handling release approval.
- GitHub runner assignment is external. Keep both original draft PRs open and unmerged.
