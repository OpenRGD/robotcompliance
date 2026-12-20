# RC-013B.1E — Integrated Robot Identity, Configuration & Portability Acceptance

**Acceptance candidate, 20 December 2026.** Baseline: B.1D adopted on `ec50a9c29386969f660f31a91258248db7f24129`, [PR #32](https://github.com/OpenRGD/robotcompliance/pull/32), exact CI 50660736251. Existing suites: 37 identity, 40 configuration, 31 portable and 25 Python structural/vector cases PASS. The baseline count is not a new integration receipt.

## Exact scope

No new product abstraction or runtime implementation. One deterministic synthetic journey from an empty local project, using the existing libraries without mocks in Node and Chromium. Register two native-labelled physical units sharing a declared model, one ROS 2-labelled unit, one simulated unit and one unknown-kind subject. Preserve distinct local Console identities, model/instance distinction, versioned configuration streams and explicit source declarations. Exercise five revisions, including reported disagreement, external configuration and simulation. Import an original Navigator file and a six-register dossier, including earlier declaration context. Preview, confirm, replay, cancel, reject conflicts, export, restore to a fresh same-scope workspace and re-export byte-for-byte. These labels are illustrative, not tested physical machines, and no source adapters are executed.

The same `integrated.js` function is executed in both environments. Node uses existing Node/Web Crypto libraries and an independent node:crypto hash for the outer envelope. Chromium uses the browser UMD exports in a fulfilled loopback test document, secure Web Crypto, no external requests, no page errors, and checks the existing exact v0.6.3 production builder output for candidate/fixture markers and private library filenames. This is a browser model exercise, not a user-visible workspace or authentication test. CI receipts use synthetic data only. The old B.1A acceptance matrix is retained unchanged; this milestone adds execution receipts with explicit offline scope.

| B.1A cases | Qualification |
| --- | --- |
| ID-01–08 | Existing unit tests plus integrated documentary identity cases |
| CFG-01–06 | Existing unit/vector tests plus integrated revision, disagreement and nested tamper cases |
| PORT-01–03 | Existing portable tests plus full roundtrip, cancellation, conflict and independent local scope cases |
| SAFE-01–02 | Offline only: unverified source state and no physical/approval fields, no actual source/robot connection test |
| SAFE-03 | Existing public release output scan and no external browser requests; no public/private hosted authorization claim |
| AUTH-01–02 | HOLD: genuine IAM/tenant authorization, revocation and live source lifecycle require owner-qualified A.2/A.3B/C |

## Handoff to A.3A

Use these admitted-on-PASS library APIs directly, not duplicated model implementations:
- Identity: empty, addModel, addInstance, linkSource, renameSubject.
- Configuration: empty, appendRevision, selectRevision, compareRevisions.
- Portable: empty, assemble, validate, exportWorkspace, previewImport, confirmImport.

Maintain one explicit workspace scope; input selections do not grant authorization. A.3A uses synthetic or intentionally local non-sensitive data; require explicit file selection, strict UTF-8 byte decoding with an explicit BOM policy, visible preview/cancel/confirm, serialized operations and stale-state check before replacement, no auto-upload, plain-text rendering of untrusted data and local save/export. A conflict is a blocking review case, never automatic last-write-wins. No import of legacy text into a verified-evidence register. Existing Navigator/dossier compatibility and public routes remain. Full application UI, durable atomic persistence, account/tenant authority, storage policy, source-owner admission, legal review and production release are separate.

## Reproduce

```sh
node product/RC-013B.1E/test_integrated.cjs /tmp/rc-b1e-node.json
python portal/RC-012A/links_build.py --release --out /tmp/rc-b1e-public
python product/RC-013B.1E/browser_acceptance.py --out /tmp/rc-b1e-browser --public-output /tmp/rc-b1e-public
```

Use the existing pinned Playwright Chromium dependencies. Use fresh output locations. Exact CI success required before adoption; do not infer acceptance from the existence of this candidate or the preceding B.1D CI. No changes to public builder, IAM, CMS, DB, runtime or native source repositories.
