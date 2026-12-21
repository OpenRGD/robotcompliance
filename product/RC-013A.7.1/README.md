# RC-013A.7.1 — Compatibility & Data Custody Hardening

**Offline acceptance candidate; release remains HOLD.** Baseline `13f0cb3381e7e2e8bdcc644724ac4e0ec8f5107d`. No new workspace wire version or registry; v1–v4 canonical encoding/commitments remain unchanged. No production, IAM, CMS, runtime, robot or database changes.

## Compatibility

The product uses the exact pinned legacy v1 model and its paired normalization sources under `product/RC-013B.1D/legacy-v1`, separate from the public Navigator. A builder/CI guard checks all four original Git blobs. A future admitted legacy contract must receive an explicit version and compatibility procedure. Older files containing no model digest cannot prove semantics of an unannounced change to the same public legacy wire version. This is a freeze of the existing contract, not arbitrary future model compatibility.

Golden vectors were produced with the exact accepted A.7 HTML from artifact 17430726890 (HTML SHA-256 `2f3248a3caab5554e089bfe076329969e63dc9034c01ca0502998020edae56b2`). The new tests reproduce their v1–v4 bytes and restore them; in a disposable checkout, changed public model/normalizer files must not change the product HTML or historical compatibility. Tampering with the frozen package must block the build.

## Local custody

The app requests persistent storage on the first successful explicit save of a session when not already granted, if the browser supports it; status is reported separately from save success. This is best effort, not a durability guarantee. The same full-slot IndexedDB CAS remains authoritative. Local scope is tied to browser profile and origin (host + port). A separate advisory last-export-request receipt records scope, digest and local-clock date. It does not attest that a file was downloaded or retained, does not alter the workspace commitment and is not an authoritative audit record. The UI recommends a backup when the current snapshot differs. Export backups externally; no real industrial data.

## Capacity

Existing aggregate 4 MiB encoding and node/array/core limits remain. Documentary registers now have independent chain-head caps and total-version caps; heads include chains attached to previous configurations and withdrawn links. Versions are retained; no implicit deletion, compaction, or carry-forward. Limits (heads / all versions):

| Register | Heads | Versions |
| --- | ---: | ---: |
| Requirements, evidence, hazards, documents (each) | 400 | 1000 |
| Requirement links, risk estimates, mitigations, mitigation links (each) | 600 | 1000 |

The project page shows usage and warning at 80% of these limits or encoded-byte budget. Shared complexity, core and encoding limits may be reached sooner; remaining per-register counts are not guaranteed capacity. The 900-version/300-chain scenario over 10 revisions is a synthetic qualification, not an industrial workload benchmark. Larger v4 exports may exceed old application readers' smaller limits; use an upgraded reader. Previous v4 exports remain supported. Export a complete archive before starting a new project; no automatic split or cross-project merge. Formal archive/retention/carry-forward work remains separate.

## Technical index

The derived index alone advances to `rc-technical-index-v2` and `RC_TECHNICAL_INDEX_SHA256_V2`. Each index records the selected revision, documentary stream position, immediate successor and stream head. Supersession is scoped to the same robot instance and observation class, not a physical or legal-state decision. A superseded index requires explicit confirmation. Existing index v1 is a historical projection, not an import format; complete portable workspace v4 is unchanged.

## Acceptance

Run `python3 product/RC-013A.7.1/verify_legacy.py` and `node product/RC-013A.7.1/test_custody.cjs`. Existing model, browser, cross-runtime and deterministic artifact checks remain, with added storage outcome branches, persisted advisory receipt, capacity and historical index UI checks. Actual persistence permission varies; simulated API outcomes test UI fallback paths, not browser eviction behavior. Exact CI, independent retest and actual operator walkthrough remain release gates. No independent review or production approval is implied by implementation or CI.
