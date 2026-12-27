# Bugython LAB — Kaggle + Colab integration

## User-facing scope

The unified application exposes a dedicated LAB workspace for authoring and managing tenant-scoped Jupyter notebooks and preparing them for Kaggle Notebooks or Google Colab.

Implemented frontend workflows:
- Select Kaggle or Google Colab as the export target.
- Open the official Kaggle and Colab notebook workspaces.
- Create notebooks in the authenticated Bugython tenant.
- Load a starter notebook with platform detection, a SHA-256 proof-ledger example, safe data-first ATTACK research, authentication-log DEFEND analysis, file-integrity SECURE helpers and secrets-name hygiene.
- Add, edit, save, run and delete code/Markdown cells.
- Import Jupyter nbformat 4 notebooks; import discards untrusted prior outputs and creates fresh Bugython records.
- Export nbformat 4.5 with platform metadata and an explicit simulated-kernel marker.
- Browse educational dataset/model catalogues and insert loader templates.
- View notebook receipts from the tenant-scoped notebook receipt chain.

## Runtime truth

Bugython's current /notebooks backend uses a deterministic simulated kernel. Python, Bash and JavaScript cells do not execute in Bugython. Run results are explicitly labelled simulated. Real hosted execution is available only after exporting the notebook and importing it into Kaggle or Colab under the user's own account and runtime.

Dataset and model cards are reference templates, not assets provisioned into Kaggle or Colab. The app does not claim GPU allocation, hosted runtime connectivity, dataset entitlement or model availability.

## Security and compatibility

- Preserve Bugython authentication and tenant ownership checks on all notebook API operations.
- Keep outputs from imported notebooks untrusted; do not import them as verified evidence.
- Existing notebook receipt history remains available.
- Do not execute arbitrary imported code in the Bugython web process.
- Secrets hygiene displays variable names only; never display secret values.
- Data-first examples inspect explicitly attached files rather than probing network targets.
- Existing execution authorization and HackaSandbox execution-disabled boundaries are unchanged.

## HTML5 preview alignment

The latest uploaded Bugython Unified Platform HTML5 prototype is the visual reference. The app theme now uses its near-black canvas, terminal-green accent, monospace typography, compact bordered panels, responsive workspace navigation and matching LAB panel treatment.

## Qualification still required

- Fresh CI on the exact candidate commit.
- Browser E2E for notebook create/import/export/cell CRUD and tenant isolation.
- PostgreSQL and SQLite notebook persistence/backup/restore qualification.
- Manual Kaggle and Colab import smoke tests using user-owned accounts/runtimes.
- WCAG keyboard and screen-reader review of the new LAB controls.
