# Accessibility — manual review

Procedures a person would run by hand, scripted where a script can do it:
`tests/a11y_manual_review.py` (Chromium, 1280×900 unless noted).

| Check | Result | Note |
| --- | --- | --- |
| keyboard: Tab reaches the email field | PASS | INPUT:email: |
| keyboard: the sign-in form can be completed with the keyboard only | PASS |  |
| focus: a focused link shows a visible outline or shadow | PASS | {'outline': 'auto 1px', 'shadow': 'none'} |
| keyboard: Tab order runs through the sidebar into the main content | PASS | BUTTON Collapse sidebar / INPUT Search modules / A Dashboard / A Execution (HackaSandbox) / A Hackbot AI / A DuplicateIQ / A AI Security Arena / A ModelBench |
| keyboard: no trap — focus keeps moving (25 tabs, many distinct stops) | PASS |  |
| landmarks: main + labelled nav are present | PASS | {'main': True, 'nav': 1, 'navlabel': True, 'skip': True} |
| landmarks: a skip-to-content link exists | PASS |  |
| headings: no skipped level on the dashboard | PASS | levels: ['H2', 'H2', 'H3', 'H3'] |
| zoom: no horizontal scroll at 200% zoom on six pages | PASS | [] |
| motion: a prefers-reduced-motion rule exists | PASS |  |
| names: every button on the page has an accessible name | PASS | 0 without a name |
| contrast: muted text on the page background is >= 4.5:1 | PASS | ratio 6.0 (rgb(87, 96, 106) on rgb(246, 248, 250)) |
| errors: a live region exists for messages | PASS | 1 live regions |
| language: the document declares its language | PASS | en |

## Not tested here (needs a human / assistive technology)

- Screen-reader pass (NVDA / VoiceOver / TalkBack) — no AT in this environment.
- Cognitive-load and plain-language review by a person.
- Manual contrast sampling of every colour pair (axe-core covers the automated rules).
- Firefox and WebKit rendering (no system libraries here).

These automated checks are **not** a WCAG 2.2 AA certification.
