# RC-013A.5 — Risk Assessment Workspace

**Offline functional candidate, 21 December 2026.** Extends A.4 accepted on `9d9642ce31c07e6621dee8ac2c408dfcf198aafd` (CI 50766617824: 20 model and 31 Chromium cases PASS). Reuses A.4 requirements/evidence, B.1 identity/configuration and original legacy readers. No IAM, database, external service, regulatory decision or public deployment.

## Risk documentation

Hazards are versioned against one exact documentary configuration revision, with user-entered category, situation/task, exposed persons, potential harm and optional legacy risk-register lineage. Categories are organizational aids, not an exhaustive standardized hazard taxonomy. No claim of identifying every hazard. Estimates record an explicit user-selected method/edition/scale, descriptive severity, likelihood, exposure and estimate (null when unknown), assumptions and an unreviewed/needs-review state. No built-in scoring or acceptance thresholds. Residual candidates must refer to at least one exact mitigation version and represent a prospective user-declared estimate; they do not prove risk reduction or accepted residual risk, even if a measure is reported implemented.

Mitigation measures describe design/protective/information or other candidate measures, independent reported implementation and review states. Explicit proposed/withdrawn links reuse existing A.4 evidence versions on the same configuration. Corrections append a successor; previous hazard/measure/evidence links and dependent estimates remain historical and are not transferred automatically. Corrected hazards require explicit new assessments/measures; the interface does not claim that a newer configuration invalidates or validates all prior hazards. Scope and historical/current labels describe documentary records only. Review authority, qualified methodology, physical testing, effectiveness verification and legal/safety decisions remain outside this offline contract.

## Persistence and portability

The v3 envelope retains exact v2 manager commitment and v1 core commitment plus a separate closed risk ledger, under RC_PORTABLE_WORKSPACE_SHA256_V3. v1/v2 exports and saved slots migrate after original digest verification; explicit local Save is required. Compatible older imports preserve both existing documentary ledgers; divergent snapshots conflict. Current core and ledger changes reuse existing validators and retain the risk ledger. Same local slot, same transactional CAS, original archived data remains exportable. Limits: 150 hazard versions, 300 assessment versions, 300 mitigation versions, 500 mitigation link events within existing 4 MiB aggregate bound. Hashes are local content commitments, not signatures or tamper-proof independent audit records.

## Reproduce

`node product/RC-013A.5/test_risk.cjs`

Build via the existing `product/RC-013A.3A/build.py` and run the existing Chromium acceptance extended for Risk assessment, explicit residual assumptions, exact configuration evidence scope, historical correction/withdrawal, full v3 roundtrip and v2 local migration. Existing A.4 and B.1 tests remain. No real industrial inputs or automatic uploads. Public portal builder and frozen corpus are unchanged. CI and operator acceptance required before extending.
