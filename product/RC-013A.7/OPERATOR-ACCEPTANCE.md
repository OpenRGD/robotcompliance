# RC-013A.7 — Operator acceptance walkthrough

**Status: PLANNED_NOT_EXECUTED.** Use the exact successful A.7 artifact from GitHub Actions, not a live site. Use synthetic data only. Extract to a dedicated local folder, serve it at a stable dedicated loopback origin (Windows: `py -3 -m http.server 8765 --bind 127.0.0.1`), open the generated HTML, and keep that browser profile/origin for reload. Never serve a folder containing unrelated private files. Do not use the same origin for unrelated applications.

| ID | Task | Acceptance |
| --- | --- | --- |
| OP-01 | Open an empty project and navigate the ten sections | Clear entry point, one visible panel, no unexplained mandatory task |
| OP-02 | Register a model and a physical/simulated instance | Understand the distinction and retain names/IDs |
| OP-03 | Append two documentary configuration revisions and compare | Understand selected revision, historical context and reported discrepancy |
| OP-04 | Add a requirement candidate and evidence reference, then link | Understand exact revision binding and absence of legal approval |
| OP-05 | Add a hazard, an initial estimate and a planned measure | Unknown values explicit; no forced score |
| OP-06 | Add a prospective residual estimate with the measure; propose evidence link | Distinguish reported implementation from verified effectiveness |
| OP-07 | Add a document reference and export technical index | Understand metadata-only output and revision scope |
| OP-08 | Correct a linked record and inspect historical flags | Understand why re-linking is explicit |
| OP-09 | Save locally, reload, export full JSON, restore in an empty same-scope workspace | No lost history; clear distinction between index and full backup |
| OP-10 | Cancel duplicate/conflicting import and same-scope replacement | No silent overwrite; cancellation leaves prior saved data |
| OP-11 | Use mobile/keyboard navigation; report friction | Record errors, unclear labels, unnecessary steps and missing shortcuts |

Record participant role (synthetic label), artifact SHA-256, browser/version, task ID, PASS/FAIL/BLOCKED, elapsed time if measured, issue and suggested fix. Do not record industrial information or real customer identifiers. No automatic PASS from technical CI. Prioritize data-loss/incorrect-scope blockers before polish; do not add new subsystems before completing the operator review.

Release disposition: **HOLD** pending actual operator evidence and independent security disposition. Hosted beta requires the separate IAM/data admission. Owner acceptance remains explicit.
