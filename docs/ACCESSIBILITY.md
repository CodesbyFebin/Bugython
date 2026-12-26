# Accessibility audit

Automated audit with **axe-core 4.14.1** in Chromium (Playwright), run by
`tests/a11y_audit.py`. It starts the API server with seeded data, signs in as
hunter, sponsor, judge and admin, visits the login page, the dashboard and all
40 module routes, and runs the WCAG 2.0/2.1/2.2 A + AA rule set
(`wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`).

## Result (after the fix)

```
pages_audited: 207
rules_violated: 0
violating_nodes: 0
page_errors: []
```

207 page audits = login (light + dark) + 4 roles × 41 pages (dark) + hunter in
light (41 pages). The raw report is `docs/a11y-report.json`.

## What the audit found and what was fixed

First run: **1 rule violated — `color-contrast` (serious), 547 nodes on 165 pages.**

Cause: the light theme (`prefers-color-scheme: light`) used the brand emerald
`#10b981` and cyan `#22d3ee` as **text** on white — contrast 2.53:1 and ~1.7:1.
The dark theme was fine.

Fix (`apps/web/src/styles.css`): the accent colours are now split into a surface
colour and a text colour. Dark theme keeps `#10b981` / `#22d3ee`; the light theme
uses darker text tokens:

| token | dark | light | contrast on the light surface |
| --- | --- | --- | --- |
| `--accent-text` | `#10b981` | `#065f46` | 7.68:1 |
| `--notice-text` | `#22d3ee` | `#0e7490` | 5.36:1 |
| `--warn-text` | `#f59e0b` | `#92400e` | 7.09:1 |
| `--danger-text` | `#ef4444` | `#b91c1c` | 6.47:1 |

(ratios computed with the WCAG relative-luminance formula against `#ffffff`;
the dark-theme emerald `#10b981` on `#070b10` is 7.78:1)

After the change: 0 violations on all 207 audits.

## Also checked (in the same run)

- No page errors during the audit.
- The e2e test checks no horizontal scroll at 375 px on all module pages.
- Labels: every input has a `<label>` or `aria-label`; the sidebar toggle has an
  `aria-label`; status messages use `role="status"`; errors use `role="alert"`.
- `prefers-reduced-motion` disables transitions/animations.

## Not done — say so plainly

- **Not** a full WCAG 2.2 AA assessment. axe covers a subset of the criteria.
- No manual screen-reader pass (NVDA / VoiceOver), no zoom / reflow at 200 %,
  no keyboard-only walkthrough recorded, no captioning or audio content (there is none).
- Automated only; an independent accessibility reviewer has not signed off.
