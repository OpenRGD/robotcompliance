# RC-006A — Interactive Compliance Navigator & Guided Assessment Research

**Offline research prototype / no public release.** Parent `cd1ccdb771a0aa8dd7c4daebef35ba6017cf9202`. Knowledge snapshot 17 December 2026. Reuses RC-005A/RC-005A.1, the existing owner screening code and the six fictional scenarios plus twelve change analogues. No new normative legal interpretation.

## User experience

A single standalone English HTML file: choose the closest context or Other/Not sure, describe the supplied product/people/mobility/AI, select lifecycle event/date/possible role (and optional matching fictional change), then receive a structured review plan. Unknown is allowed. Edit answers, reset, print or export the plan locally. No accounts, text uploads, tracking, cookies, browser storage, remote calls or backend; intentional source links may open external sites. No portal deployment.

The plan prioritizes research questions, highlights contradictory or unresolved declarations, presents selected scenario-linked standards, requirements and evidence requests, and exposes versioned source provenance. Every product result is NOT_ASSESSED, authority NONE and editorial HOLD. The historical general application date is a review hint, never a regime determination. Selection of a scenario is not product classification. The actual historical owner route, role, modification, AI and certificate functions are exercised only with explicitly unreviewed inputs; no fictitious review reference or positive route is generated. Client-side logic merely selects questions and known documentary associations. It does not duplicate the legal screening algorithms, infer legal applicability from negative answers or claim coverage/completeness. Candidate EN 50742 metadata is a separate watch item; 15 earlier MD OJ observations remain scoped, no MR citation inferred.

The builder consumes the existing closed semantic query contract, including all pages of bounded queries, and pins the historical source algorithms. Source records, graph and CMS preparation unchanged. The projection preserves original node IDs and source origins; deduplication by ID is for navigation only. Selected specific document slots and explicitly linked document records are not a complete evidence inventory. Candidate claims remain HOLD, no obsolete RC-C-005 quotation. No new legal source retrieval or independent review.

## Build and validate

Existing Python research environment and Node (standard library only for JS):
```sh
python -m pip install -r requirements-research.txt
python -m unittest discover -s research/navigator/RC-006A -p 'test_*.py' -v
python research/navigator/RC-006A/build.py --out-dir rc-nav
node research/navigator/RC-006A/test_navigator.cjs rc-nav/navigator-data.json
```

Open the generated navigator.html as a disposable local browser preview. CI generates the file and JSON projection as temporary artifacts. The UI is not a hosted service; no external connector or CMS is needed. Browser acceptance and accessibility/user research are separate from Python projection and pure JS tests; do not label them as completed by CI.

## Next step

RC-006A.1 — Guided Navigator Browser Acceptance & UX Refinement: test actual multi-step navigation, keyboard/mobile usage, export, and negative scenarios with a real browser and representative engineering/editorial users. Public delivery and CMS owner review remain separate (RC-007A). No registration, migration, production credentials, runtime or deployment changes.
