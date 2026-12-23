# RC-013B.7.4B — Residual Reconciliation

Candidate supplement to the retest prepared at `085a7e17b4c003dbb85cc51f24f65ce836a44957`. No new functionality, wire versions, policy authority, hosted state, robot interface or release admission. Clarify the existing producer/consumer specification and inspection result contract. Retain the old freeze manifests and independent challenge baseline. The new candidate's explicit source amendment changes only the passport inspector's text-domain validation; no accepted wire bytes or digest profile change.

- [Final clarifications](../RC-013B.7.3/FINAL-CLARIFICATIONS.md) specify verification outcomes, diagnostic comparison, full-string domains, private manifest limitations and bounded qualification.
- The historical B.7.4 artifacts are tied to the exact original commit; regenerated documentation is separately versioned by source commit and hashes.
- All acceptance checks are synthetic. No external submissions or private reports are included. The local CI does not establish independent authorship or source reproduction.
- Final specification freeze and any release require separate acceptance. A.8, source-owner/IAM, durable custody and C.1 remain separate.

Qualification: run the existing B.1–B.7.4 suites and the targeted inspection/outcome checks in this directory. Compare outputs on the unchanged challenge data. Preserve historic pins; refuse source drift beyond the single explicit amendment.
