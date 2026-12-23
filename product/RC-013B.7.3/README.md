# RC-013B.7.3 — Consumer Specification & Licensing

Experimental documentation supplement; **candidate, not final v0.8 admission**. Technical baseline B.7.2 merge `69e36f565bc37a8e91e1c64b04250aab1df46551`. All previous valid wire bytes, IDs and commitments remain unchanged. The B.7 and B.7.2 manifests retain their original scope; this supplement is pinned separately. B.7.4 independent producer AND consumer acceptance is required.

## Reading order

1. [CANONICAL-WIRE.md](CANONICAL-WIRE.md) — normative encoding, bounds, profiles, identifier registry and version compatibility.
2. [CONSUMER.md](CONSUMER.md) — exact local context, evidence, attestation, policy, verification receipt and v1/v2 exchange verification.
3. [WORKSPACE-PROJECTION.md](WORKSPACE-PROJECTION.md) — v4 structure, semantic rules, graph, index and passport projection.
4. [DERIVATION.md](DERIVATION.md) — explicit derivation plan and bundle recomputation.
5. [PRIVATE-MANIFEST.md](PRIVATE-MANIFEST.md) — privacy boundary.
6. [CONFORMANCE.md](CONFORMANCE.md) — first-party conformance vectors and separate independent retest boundaries.
7. [FINAL-CLARIFICATIONS.md](FINAL-CLARIFICATIONS.md) — normative clarification of inspection, outcome boundaries, and qualified scope for the reconciled candidate.
8. [Repository licensing](../../LICENSE.md) — approved scoped licensing and file inventory.

The B.1–B.6 specifications and B.7.2 reconciliation remain part of the candidate. This supplement supplies missing formats and specifies consumer algorithms without requiring reference code. Where a previous example and this supplement differ, the explicit B.7.2 successor rules apply to v2 and the historical v1 profile remains available. Do not silently normalize, migrate or rehash old data.

## New structural schemas

| Contract | Schema |
| --- | --- |
| rc-evidence-context-v1 | evidence-context-v1.schema.json |
| rc-portable-workspace-v4 | workspace-v4.schema.json |
| rc-documentary-derivation-plan-v1 | derivation-plan-v1.schema.json |
| rc-technical-index-v2 | technical-index-v2.schema.json |

All four use Draft 2020-12 and local registry resolution. Shape validation is necessary but not sufficient. In particular, workspace v4 remains RobotCompliance's local application backup format, not a required producer protocol. The independent consumer target is the complete B.6 local verification receipt and B.5 passport on a pinned workspace **without legacy archives**; the derivation manifest/receipt target is documented and exercised on synthetic source and target workspaces. Legacy Navigator/dossier normalization and full historical backup import/migration are application-specific compatibility work, not a mandatory independently implemented adapter/consumer feature. For any workspace containing legacy imports, a consumer lacking that frozen normalization must reject or return NOT QUALIFIED; it must not claim complete validation from the structural schema alone. Original v4 and old fixtures continue through the existing reference reader.

## Acceptance

Local CI validates the new schemas against actual synthetic exports, validates canonical commitment preimages and tests a non-executable documentation pack separately from conformance examples. This does not constitute independent acceptance. All live authority, durable custody, trusted time, hosted use, real keys and legal/physical conformity remain outside the scope. A.8 remains separate. No runtime, web deployment, IAM or database changes. B.7.4 must use fresh inputs and phase-separated producer/consumer materials.

## Licensing and candidate package

Owner-approved original-material licenses are recorded in [LICENSE.md](../../LICENSE.md) with an exact file inventory. The docs-only distribution contains the specification/schema set and license notices, not reference implementations or expected challenge outputs. The separate first-party conformance package carries its MIT notice. See [CONFORMANCE.md](CONFORMANCE.md) for reproduction. Independent producer/consumer retest remains NOT EXECUTED.
