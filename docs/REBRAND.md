# BugBountython → Bugython — the 3.1 rebrand

**Bugython** — The Verifiable Cybersecurity OS
Discover. Verify. Defend. · Proof over Promises

| Attribute | Identity |
| --- | --- |
| Product | Bugython |
| Edition | Bugython Ultimate 3.1 MAX PRO |
| Category | Verifiable Cybersecurity OS |
| Tagline | Discover. Verify. Defend. |
| Philosophy | Proof over Promises |
| Colours | `#10B981` emerald · `#22D3EE` cyan · `#070B10` background |
| Repository | `CodesbyFebin/Bugython` |
| CLI command | `bugython` |
| Final ZIP | `Bugython-Ultimate-3.1-MAX-PRO-FINAL.zip` |

## The eight suites

| Suite | Operating suite |
| --- | --- |
| Bugython Arena | Competition OS |
| Bugython Guard | Governance OS |
| Bugython Proof | Evidence OS |
| Bugython AI | AI Security OS |
| Bugython Academy | Cyber Talent OS |
| Bugython Rewards | Commerce OS |
| Bugython Remediate | Remediation OS |
| Bugython Intel | Intelligence OS |

OSRP (Open Security Receipt Protocol) keeps its name — it is an independent
protocol, not a brand.

## What changed in this rebrand

- Product name in the SPA (login, sidebar, footer, page title), README,
  SECURITY.md, docs, the OpenAPI title, the SDK, the SBOM, the PostgreSQL schema
  comment, the Docker files and the environment template.
- The eight suite names in `apps/web/src/modules.ts` (+ `SUITE_SUBTITLE` with the
  "… OS" subtitle) and the module matrix headings.
- `hunter/bugbountython.py` → `hunter/bugython.py`, `bugbountython_sdk.py` →
  `bugython_sdk.py`, class `BugythonClient`.
- New brand assets: `apps/web/public/favicon.svg`, `manifest.webmanifest`, SEO /
  Open Graph meta, tagline in the login header and the sidebar.
- Package names: `bugython-web`, `bugython`, `bugython-osrp`.

## Backward compatibility (nothing was broken on purpose)

| Old | New | Compatibility |
| --- | --- | --- |
| `BUGBOUNTYTHON_KEY_PASS`, `_DB`, `_KEY`, `_SECRET`, `_BACKUP_PASS` | `BUGYTHON_*` | the code reads the new name first, then the old one |
| `bugbountython.db` | `bugython.db` | an existing legacy DB file is still used when the new one does not exist |
| `hunter/bugbountython.py` | `hunter/bugython.py` | the old path is a shim that runs the new CLI |
| `from bugbountython_sdk import …` | `from bugython_sdk import …` | old module re-exports the new names |
| `BugBountythonClient` | `BugythonClient` | old class name is an alias |
| `bugython` / `bugython-ultimate-max-pro` | package / SBOM component | — |

## Not changed (deliberately)

- `legacy/` and `docs/history/` — preserved original sources and audit evidence.
- Previously signed receipts, signatures, issuer keys and the event chains —
  none of them mention the brand and none were re-signed.
- Archive filenames that appear in checksum records (`bugbountython-workflow.zip`,
  `bugbountython-rc4.5-partial.zip`, `bugbountython-backup.zip`) — those are the
  names the files were uploaded under.
- The Git history: the rebrand is a new commit, the old commits stay.
