# RC-013A.6 — Technical Documentation Manager

**Offline functional candidate, 21 December 2026.** Extends A.5 accepted on `32b805308ba2d90da242b6a3181fe670441aba4e` (CI 50770817936: 20 model and 39 Chromium cases PASS). Reuses A.4 requirements/evidence, A.5 risk, B.1 identity/configuration and original legacy readers. No IAM, database, external service, regulatory decision or public deployment.

## Technical file index

The Technical file tab adds a configuration-specific document register. Nine organisational categories cover description/design, drawings, requirements/standards, risk, software/configuration, tests, instructions, declarations and other. These are navigation aids, not an exhaustive legally required technical file checklist. Each immutable document version records an exact configuration revision, title, external reference, optional revision/edition/date and reported SHA-256, independent collection/review states, notes and optional archived dossier receipt + original record ID. No original bytes are uploaded or opened. The report can never confer legal approval, safety verification or artifact custody.

Explicit typed links reference existing exact requirement, evidence, hazard, assessment or mitigation versions on the same configuration. A document correction appends a successor; the original metadata and links remain in history. If an underlying record is corrected or becomes historical, the document displays a review flag, with no automatic transfer to its successor. A new document version can explicitly link current targets only; restoring historical data preserves its original references. No automatic mapping of a document to a legal requirement.

The separate `rc-technical-index-v1` export is a deterministic metadata projection of current document versions on a selected configuration revision. It contains category counts (including zero), target history flags, exact workspace and configuration digests and `RC_TECHNICAL_INDEX_SHA256_V1` content commitment. It is not a full evidence package, not a certificate, not a restore file and not a completeness or compliance assessment. Use the existing complete workspace export to preserve all histories and source metadata.

## Persistence and portability

The v4 envelope adds a closed documentation ledger and preserves the exact v3 risk, v2 manager and v1 core commitments. Existing saved slots and compatible exports migrate only after original digest verification; explicit local Save is required. Compatible older imports preserve existing ledgers; divergent snapshots conflict. Same local slot, same transactional CAS, original archived data remains exportable. Limits: 200 document versions, 50 typed references per version, existing 4 MiB aggregate bound. Hashes are local content commitments, not signatures or an independent tamper-proof audit trail.

## Reproduce

`node product/RC-013A.6/test_documentation.cjs`

Build via the existing `product/RC-013A.3A/build.py` and run the existing Chromium acceptance extended for the Technical file, scoped index export, historical references, explicit correction and v3 saved-slot migration. Existing A.4/A.5/B.1 tests remain. No real industrial inputs or automatic uploads. Public portal builder and frozen corpus unchanged. Exact CI and operator acceptance required before extending.
