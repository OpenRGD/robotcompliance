# RC-003A.1 — Architecture & Safety Boundary Reconciliation

As of 2026-12-11; baseline Robot Compliance `bf80b05a0fe0e86ee19d9291725fd668645a5876`. Non-normative internal review, owner adoption and all operational/physical/editorial gates HOLD.

## Result
31 observed public files, five complete default-branch inventories, 26 open PR metadata snapshots; 12 RC-ARCH reconciliations, nine grouped review findings (five P0) and five handoffs to existing owners. These are review findings, not nine diagnosed physical defects. [Machine-readable report](reconciliation.json) contains exact source/blob and PR-head references, scope and unexecuted acceptance scenarios.

## Priority findings

### RC-GAP-01 — Unqualified safety assertions (P0)

Core/Operation: classify standards/PL/category and generic threshold claims in existing draft-content review; preserve history and prevent unqualified adoption.

Acceptance: Exact source locators, product context and qualified evidence or explicit unknown; do not infer safety from domain maturity.

Evidence: [D01](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/manifest.jsonc), [D04](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/02_operation/safety_critical.jsonc), [D16](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/docs/reconciliation/SPEC_CONTENT_HYGIENE.json).

### RC-GAP-02 — Failure-policy ambiguity (P0)

Continue CORE-CAL #24, not a second evaluator. Static conflict handling remains separate from real response.

Acceptance: Owner resolves local/global semantics; conflicts and missing facts never grant operation.

Evidence: [D05](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/02_operation/runtime_validation.jsonc), [D17](https://github.com/OpenRGD/openrgd/blob/06fd57f37b7dd810734873608e694e105258e0e0/contracts/foundation-consistency/v0.1.0/README.md), [P05](https://github.com/OpenRGD/openrgd/pull/24).

### RC-GAP-03 — External runtime ownership unresolved (P0)

Inventory actual runtime and Body Adapter implementations with owners; no duplicate repository or adoption based on a placeholder.

Acceptance: Exact implementation repository, version, roles and independent protective boundary established before commissioning.

Evidence: [D06](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/docs/reconciliation/RUNTIME_BOUNDARY.md), [D07](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/src/openrgd/commands/run.py), [D08](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/tools/validate_runtime_boundary.py), [D09](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/STATUS.json), [T01](https://github.com/OpenRGD/rgd-core/tree/60ecef5f73de0419168afb383881bd7f7951130d), [T02](https://github.com/OpenRGD/rgd-runtime/tree/0b01ece66a1451f221222d0712f645647f8b28b9), [T03](https://github.com/OpenRGD/rgd-cognition/tree/39af2501bb94ce50921b0ed2ea1359fd82d3bcaa).

### RC-GAP-04 — Action record is not execution permission (P0)

Reconcile Core-B/C and COG proposal/admission/effect lifecycle. No separate safety gate in Robot Compliance.

Acceptance: Typed record, ALLOW, signature and stale grant cannot by themselves confer execution; local protective behavior remains independent.

Evidence: [D09](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/STATUS.json), [D10](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/schemas/cognition-proposal.schema.json), [D11](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/schemas/capability-plan.schema.json), [D12](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/schemas/decision-trace.schema.json), [D13](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/contracts/02_SOMATIC_TRANSLATION_CONTRACT.md), [P01](https://github.com/OpenRGD/openrgd/pull/11), [P02](https://github.com/OpenRGD/openrgd/pull/13), [P10](https://github.com/OpenRGD/openrgd/pull/45), [P12](https://github.com/OpenRGD/openrgd/pull/49), [P17](https://github.com/OpenRGD/rgd-cognition/pull/21), [P18](https://github.com/OpenRGD/rgd-cognition/pull/22).

### RC-GAP-05 — Physical safe state not established (P0)

Operation and qualified physical safety owners: define risk-derived safe response for actual machine, including gravity/load, stability and retained energy. No generic stop sequence or limits.

Acceptance: Product-specific risk assessment and independently qualified response/restart behavior; no physical operation from this review.

Evidence: [D03](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/01_foundation/description.jsonc), [D04](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/02_operation/safety_critical.jsonc), [D05](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/02_operation/runtime_validation.jsonc), [D06](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/docs/reconciliation/RUNTIME_BOUNDARY.md), [D07](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/src/openrgd/commands/run.py).

### RC-GAP-06 — Observation admission and metrology (P1)

Reuse CAL/RI/PERIPH/PROP native evidence and negative-conformance work; do not create another acquisition, store or transform.

Acceptance: Exact producer, original/normalized binding, units/frame, time, uncertainty, applicable calibration and owner admission distinguished; missing or stale stays unresolved.

Evidence: [D18](https://github.com/OpenRGD/rgd-periph/blob/a36c2d7c42b0bb3f4b2e4c78b42b999be0fac6cd/crates/periph-core/src/lib.rs), [D19](https://github.com/OpenRGD/rgd-periph/blob/a36c2d7c42b0bb3f4b2e4c78b42b999be0fac6cd/docs/CONFORMANCE.md), [D20](https://github.com/OpenRGD/rgd-reality-ingress/blob/c5b65948414bdd650d4e5ac36b3a59106664a00e/src/reality_ingress/model.py), [D21](https://github.com/OpenRGD/rgd-calibration/blob/609fac5a833e17df52e5fbe9a7fad39143f8d956/contracts/position-observation.v0.1.schema.json), [D22](https://github.com/OpenRGD/rgd-calibration/blob/609fac5a833e17df52e5fbe9a7fad39143f8d956/tools/joint_model/passive_reference.py), [D23](https://github.com/OpenRGD/rgd-proprioception/blob/348f86fd97fa19fd911e0ca4a6bc82079416e16a/src/rgd_proprioception/body_state.py), [D24](https://github.com/OpenRGD/rgd-proprioception/blob/348f86fd97fa19fd911e0ca4a6bc82079416e16a/docs/PROP-01D5-2A-EVIDENCE-BOUNDARY.md), [P09](https://github.com/OpenRGD/openrgd/pull/44), [P21](https://github.com/OpenRGD/rgd-periph/pull/12), [P22](https://github.com/OpenRGD/rgd-reality-ingress/pull/20), [P23](https://github.com/OpenRGD/rgd-reality-ingress/pull/21), [P24](https://github.com/OpenRGD/rgd-calibration/pull/31).

### RC-GAP-07 — Mutation identity and evidence scope (P1)

Continue EVOL/Core existing work. Legacy percentage rule is not legal identity or substantial-modification test; preserve historical bytes.

Acceptance: Separate model, as-built revision, custody and regulatory product events; no automatic evidence transfer or inference that unvisited dependencies are unaffected.

Evidence: [D14](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/05_evolution/hardware_mutation.jsonc), [D16](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/docs/reconciliation/SPEC_CONTENT_HYGIENE.json), [P02](https://github.com/OpenRGD/openrgd/pull/13), [P04](https://github.com/OpenRGD/openrgd/pull/16), [P06](https://github.com/OpenRGD/openrgd/pull/31), [P07](https://github.com/OpenRGD/openrgd/pull/34), [P10](https://github.com/OpenRGD/openrgd/pull/45), [P11](https://github.com/OpenRGD/openrgd/pull/46), [P13](https://github.com/OpenRGD/openrgd/pull/53).

### RC-GAP-08 — Evidence and authority lifecycle (P1)

Use existing Chronon/EVOL/Core/RI work; no parallel ledger, consent service or required witness dependency. Protective action must not wait for evidence persistence.

Acceptance: Source/receipt/knowledge time, history/current authority, access and retention distinguished; integrity alone no permission or proof.

Evidence: [D12](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/schemas/decision-trace.schema.json), [D15](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/contracts/03_CHRONON_MEMORY_CONTRACT.md), [D20](https://github.com/OpenRGD/rgd-reality-ingress/blob/c5b65948414bdd650d4e5ac36b3a59106664a00e/src/reality_ingress/model.py), [D22](https://github.com/OpenRGD/rgd-calibration/blob/609fac5a833e17df52e5fbe9a7fad39143f8d956/tools/joint_model/passive_reference.py), [P03](https://github.com/OpenRGD/openrgd/pull/14), [P09](https://github.com/OpenRGD/openrgd/pull/44), [P12](https://github.com/OpenRGD/openrgd/pull/49), [P13](https://github.com/OpenRGD/openrgd/pull/53), [P14](https://github.com/OpenRGD/openrgd/pull/54), [P15](https://github.com/OpenRGD/openrgd/pull/62), [P16](https://github.com/OpenRGD/openrgd/pull/65), [P20](https://github.com/OpenRGD/rgd-memory/pull/31), [P22](https://github.com/OpenRGD/rgd-reality-ingress/pull/20).

### RC-GAP-09 — Installation, HMI and model are not authority (P1)

Continue EXT/Manager and Console work; keep WAM and regulatory registry independent. Safety-related HMI requires own qualification.

Acceptance: Module installation, READY status, display, speech, model evaluation and catalogue publication cannot become operational permission.

Evidence: [D25](https://github.com/OpenRGD/rgd-console/blob/b331dd32415eeda0d107676920a6dea91170cc4f/README.md), [D26](https://github.com/OpenRGD/rgd-voice/blob/ccfb4a434e60bc97ecdd0777d59f0c84fe0d2bdd/README.md), [D27](https://github.com/OpenRGD/rgd-visual-feedback/blob/b359add664a00ab738d571015a07066964ea30f0/README.md), [D28](https://github.com/OpenRGD/rgd-pulse/blob/bb28e208302cd666952fa28147f2f12f26f500ee/README.md), [D29](https://github.com/OpenRGD/rgd-modules/blob/0268b3748042d04fd3561553616388368881e04a/docs/SECURITY.md), [D30](https://github.com/OpenRGD/actuators-registry/blob/e1bce20b3092c2e7225a849ea07d33c565af2b15/README.md), [D31](https://github.com/OpenRGD/wam.run/blob/9459928f22a25bed919442b4d64af3b307fae6dd/docs/ARCHITECTURE.md), [T05](https://github.com/OpenRGD/rgd-module-manager/tree/6e03972a9e027b68a6d1a745e93cbf7332fbea98), [P08](https://github.com/OpenRGD/openrgd/pull/36), [P25](https://github.com/OpenRGD/rgd-module-manager/pull/5), [P26](https://github.com/OpenRGD/rgd-console/pull/24).

## Authority architecture (candidate)

| Responsibility | Existing destination | Boundary |
|---|---|---|
| Canonical model/profile identity | OpenRGD/openrgd | Non-actuating source/tooling; design != actual instance. |
| Product risk context and safety-function requirements | Existing Operation and qualified safety owner | Context-bound; no generic rating or limits. |
| Cognitive proposals/Work/effect records | Existing Core-B/C and Cognition | No direct motor authority; record != grant. |
| Operational admission and protective behavior | Reconciled external runtime, Body Adapter and product-specific safety system | Operational gate distinct from qualified protective functions; runtime owner unresolved. |
| Observation, acquisition and metrology | PERIPH, RI, CAL, PROP | Preserve sole acquisition and owner-scoped evidence; no inferred physical truth. |
| Lifecycle, chronology and trust | Existing EVOL, Chronon, Chronograf and Core identity work | Separate time, access, integrity, evidence and authority; no parallel ledger. |
| HMI and deployment | Console, Voice, Visual, PULSE, EXT and Manager | Informational/installation scopes; not protective devices by default. |
| Regulatory and model research | Robot Compliance, WAM | Optional pinned documentary references; standalone lifecycle and no online control authority. |

The operation gate is not automatically a qualified safety controller. The actual protective architecture must be selected by qualified engineers against product-specific risk assessment, with protection effective independently of cognition, cloud and evidence writes. No universal thresholds, stop sequences or achieved PL/SIL specified here.

## Limits

Source inspection and PR descriptions are not independent re-execution. Public default branches are scoped observations, not proof of absence of local/private/candidate implementations. The 12 proposed acceptance scenarios are NOT executed physical or runtime tests. The new offline validator checks structure, cross-references, candidate states and tamper cases only. All earlier legal and standards records remain HOLD. No standard full text, fresh legal claim, normative change, hardware, runtime, CMS or portal release. See [owner handoff](OWNER_HANDOFF.md).
