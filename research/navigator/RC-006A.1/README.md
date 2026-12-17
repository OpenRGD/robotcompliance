# RC-006A.1 — Guided Navigator Browser Acceptance & UX Refinement

Research-only offline preview. Baseline RC-006A merge `4934fcba1552bcc8ecd7615e0fa2d4e3c7568f33`. Graph and generated data projection remain unchanged.

## Refinement

A real Chromium desk check of the previous CI artifact showed a working four-step flow with inconsistent "Step 1 of 3", long initial result (hospitality example, 2,911 px desktop and 3,703 px mobile in the inspected environment), and JSON export lacking the linked task claim records and full fictional case context. The new presentation uses shorter scenario labels, three immediately visible priority questions, collapsed additional groups, consistent progress, visible export/edit/print actions, separate published/draft catalogue and additional-watch sections, expandable source links on secondary tasks, and compact responsive layout. The export enriches the existing review plan from the same projection, including linked claim details available there, missing requirement-claim IDs explicitly, and fictional analogue details. It is not a new evidence collection or CMS payload. The original plan engine, sources, graph and projection hash remain intact.

## Browser acceptance

The existing research custody workflow retains its previous jobs and adds a real Chromium browser job (Playwright pinned at 1.57.0). It builds the actual standalone HTML using the existing builder, loads the exact artifact bytes into Chromium, denies outbound requests, and exercises DOM navigation, desktop and touch viewport emulation (360 and 320 px), keyboard focus, back/edit/reset, all seven contexts, all twelve change analogues, contradictory dates, clearing incompatible fields, source disclosure, export and print lifecycle events. It emits screenshots, a synthetic hospitality JSON export and a machine-readable report. The generated preview is included in the browser artifact. The script can be rerun against the same HTML locally. Tests do not depend on a hosted site, authentication, browser storage, device or database access.

```sh
python research/navigator/RC-006A/build.py --out-dir rc-nav
python -m pip install -r research/navigator/RC-006A.1/requirements-browser.txt
python -m playwright install --with-deps chromium
python research/navigator/RC-006A.1/browser_acceptance.py rc-nav/navigator.html --out rc-browser
```

Browser emulation is not a physical phone or independent accessibility audit. Print event testing is not a printer or printed-PDF acceptance. Real representative user feedback, Safari/Firefox, assistive technology and actual hosted delivery remain separate. No new legal source review, physical validation, CMS admission, public portal, database migration or deployment. All candidate/HOLD boundaries are preserved.
