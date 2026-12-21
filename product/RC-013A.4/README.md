# RC-013A.4 — Requirements & Evidence Manager

**Offline functional candidate, 21 December 2026.** Extends the accepted A.3A offline workspace on main `75554188bd4dd19ad9598ef0cdc71774536cdb35`; post-merge CI 50693378202 PASS. Existing product identity/configuration and legacy readers remain authoritative. No new IAM, persistence service, public route or regulatory source approval.

## Documentary ledger

Two new tabs, Requirements and Evidence & links. Each requirement/evidence version has its own opaque ID, exact configuration revision reference and optional predecessor within the same subject/source lineage. A Navigator topic uses the existing model's exact title, version and topic ID, as a review prompt only. A user-supplied reference has title, source reference, optional edition/locator and a candidate review disposition. Applicability remains unassessed/candidate/needs scope review; no applicable-law determination. Evidence is metadata only (document reference, reported test, manual note or explicitly linked archived technical/evidence record). Legacy receipt digest plus original record ID preserves lineage; original source/context/status remains exportable. Collection and review state are independent; reported SHA-256 is never verified without bytes. No files are uploaded or opened.

Associations reference exact requirement and evidence versions on the same configuration revision; proposed or withdrawn with explicit rationale. Correcting a record appends a successor; older associations remain visible as historical and are not transferred automatically. Withdrawal appends history. No deletion, implicit reassignment, compliance score, evidence acceptance or physical authorization. Version history is local and can be rehashed by the file owner; not a trusted audit log. Limits: 200 requirement versions, 200 evidence versions, 500 association events, within existing 4 MiB aggregate workspace bound.

## Portability and compatibility

The v1 portable library exposes its bounded codec additively; existing v1 wire format and operations unchanged. The v2 envelope retains exact v1 core fields and core_digest, adds the closed ledger and a distinct RC_PORTABLE_WORKSPACE_SHA256_V2 outer commitment. All validation uses existing core validator plus exact ledger references/transition checks. V1 exports import into the same local scope; compatible core extension preserves existing ledger. V2 restore admits only identical or prefix-compatible histories; no overwrite of divergent edits. A.3A saved IndexedDB slot is read and verified against its original v1 digest, upgraded in memory and requires explicit save; same transactional CAS and corrupt-slot behavior remain. UI displays import counts; plaintext export remains free. This is a local candidate contract, not the final B.2 evidence standard or a hosted permission model.

## Reproduce

`node product/RC-013A.4/test_manager.cjs`

Build via the existing `product/RC-013A.3A/build.py` and run the existing Chromium acceptance, now extended for the new tabs, legacy evidence, exact revision selector, correction/withdrawal, complete roundtrip and v1 saved-slot migration. CI receipts are required for acceptance. The production portal builder and frozen corpus remain unchanged. AUTH/tenant, actual producer identity, independent regulatory review, artifact storage and formal evidence standard gates remain HOLD. No real industrial documents.
