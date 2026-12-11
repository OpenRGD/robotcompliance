# RC-003A — Architecture research handoff

Status: CANDIDATE, non-normative. Date: 2026-12-11.

## Architecture principle

Use standards as research inputs for design decisions, not as an online permission service. Keep the canonical OpenRGD standard and independent embodied runtime separate. Preserve the existing seven-domain model and candidate execution chain. Do not create a compliance microservice, duplicate canonical identity/evidence registries, force cross-project deployment coupling, or use Robot Compliance as authority to actuate. WAM remains independently interoperable. Existing contracts must be reconciled before any new schema names are adopted.

```text
Canonical robot/profile + risk and function specification
                    | versioned references
CognitionProposal -> ActionIntent -> Somatic Translator -> CapabilityPlan
                    | candidate operational admission
          Operation Safety Gate -> DecisionTrace -> Body Adapter -> Hardware
                    | observation / decision evidence
        Existing RI / Calibration / Chronon / EVOL evidence references

Risk-derived local protective functions and physical safe-state response
        must remain effective without cognition, cloud, CMS or evidence writes.
```

The documented chain above is candidate and not a demonstrated safety integrity architecture. DecisionTrace must not introduce a blocking persistence dependency into any protective action. The exact real safety architecture (including independent channels, common-cause analysis, power and braking behavior) must be selected by qualified engineers using product-specific risk assessment and licensed standards; no generic PL/SIL values, force limits, or actuation sequences are supplied.

## Decisions for reconciliation

### RC-ARCH-01 — Context-bound product and operating envelope

Proposed owners: Canonical Core / product profile owner.

Use existing canonical profile, configuration and risk references. Distinguish intended use, foreseeable misuse, environment, persons exposed, limits and product/assembly boundary. Unknown classification cannot grant operation.

Acceptance question / negative control: Negative: same physical body in industrial cell and public hotel must not inherit the same assessment or authorisation.

Registry references: RC-STD-001, RC-STD-002, RC-STD-003, RC-STD-004, RC-STD-006, RC-STD-019, RC-STD-021, RC-STD-026, RC-STD-032. Candidate EHSR references: RC-EHSR-010, RC-EHSR-016, RC-EHSR-D002. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-02 — Risk-derived safety-function specification

Proposed owners: Operation / qualified safety engineering.

Each candidate safety function has hazard links, triggering conditions, safe state/response, operating modes, fault assumptions, timing, dependencies, assessment method and validation evidence. Required and achieved PL/SIL separate and unknown until assessed. Do not prescribe numerical limits from metadata.

Acceptance question / negative control: Negative: a generic boolean safety_ok or a software unit test cannot establish PL/SIL or authorise a function.

Registry references: RC-STD-001, RC-STD-007, RC-STD-008, RC-STD-009, RC-STD-011, RC-STD-012. Candidate EHSR references: RC-EHSR-010, RC-EHSR-016, RC-EHSR-024, RC-EHSR-D023, RC-EHSR-D031. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-03 — Cognition proposes; local safety and execution decide

Proposed owners: Cognition / embodied runtime / Body Adapter / local safety system.

Preserve CognitionProposal -> ActionIntent -> Somatic Translator -> CapabilityPlan -> Operation Safety Gate -> DecisionTrace -> Body Adapter. Gate is a candidate operational boundary, not a certified safety controller. Risk-derived protective functions must not be bypassed by planner, cloud, UI, middleware or administrative permission. Ensure local protective response does not wait for evidence persistence or remote authorization.

Acceptance question / negative control: Negative: stale/invalid plan or loss of remote service cannot open an actuation path; absence of logging must not block necessary protective response.

Registry references: RC-STD-007, RC-STD-009, RC-STD-032. Candidate EHSR references: RC-EHSR-024, RC-EHSR-D021, RC-EHSR-D023, RC-EHSR-D026, RC-EHSR-D028, RC-EHSR-D035. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-04 — Physical safe state and dynamic stability

Proposed owners: Hardware / Body Adapter / qualified safety engineering.

Represent stored energy, gravity/load, stability and power dependence in risk-derived scenarios. Separate normal stop, protective stop, emergency stop and isolation; response and reset behavior require validation on the actual body. No universal cut-power instruction or stop trajectory.

Acceptance question / negative control: Negative: zero command or de-energized actuator is not automatically a physically safe state for a balancing machine. Never test a hazardous assumption on a free-standing robot.

Registry references: RC-STD-001, RC-STD-010, RC-STD-011, RC-STD-012, RC-STD-032. Candidate EHSR references: RC-EHSR-029, RC-EHSR-032, RC-EHSR-033, RC-EHSR-067, RC-EHSR-D047, RC-EHSR-D052. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-05 — Perception and calibration evidence quality

Proposed owners: PERIPH / Reality Ingress / Perception / Calibration / Proprioception.

Preserve acquisition ownership, source identity, calibration reference, units, clock domain, freshness and uncertainty; separate raw, derived, simulated and measured observations. Sensor identity or nominal calibration does not establish safety-rated perception. Risk-critical observation failure invokes defined local protective behavior.

Acceptance question / negative control: Negative: mismatched calibration, stale frame, unknown clock or simulated observation cannot silently satisfy a physical safety evidence requirement.

Registry references: RC-STD-007, RC-STD-008, RC-STD-020, RC-STD-022, RC-STD-032. Candidate EHSR references: RC-EHSR-023, RC-EHSR-024, RC-EHSR-039, RC-EHSR-D021, RC-EHSR-D026, RC-EHSR-D027. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-06 — Modular compatibility and integration responsibility

Proposed owners: PERIPH / Module Manager / Actuator Registry / integrator.

Versioned module declarations include interface, physical units, limits, dependencies, failure modes, ownership and compatibility evidence. Consume existing contracts rather than create a parallel registry. Module availability and a compatible API do not prove safety of assembled robot.

Acceptance question / negative control: Negative: interchangeable module name or connector cannot carry over integration or safety evidence after substitution.

Registry references: RC-STD-003, RC-STD-020, RC-STD-029, RC-STD-016. Candidate EHSR references: RC-EHSR-010, RC-EHSR-023, RC-EHSR-D003, RC-EHSR-D034. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-07 — Cybersecurity zones and safety interaction

Proposed owners: Core trust / PERIPH / runtime / release owners.

Treat identity, least privilege, update authenticity and fault containment as distinct from safety integrity. Map trust zones and communication paths; preserve local protective action when network/authentication/logging is unavailable. Do not conflate security SL with functional safety SIL.

Acceptance question / negative control: Negative: authenticated software, encrypted bus or valid signature cannot alone grant motion or demonstrate safe behavior.

Registry references: RC-STD-013, RC-STD-014, RC-STD-015, RC-STD-016. Candidate EHSR references: RC-EHSR-023, RC-EHSR-D014, RC-EHSR-D015, RC-EHSR-D017, RC-EHSR-D019. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-08 — Configuration-bound change and release evidence

Proposed owners: EVOL / Core / Calibration / evidence owners.

Reference actual hardware, firmware, AI model, calibration, control configuration and risk revision. Reuse evidence only as candidate after impact assessment with unresolved dependencies explicit. Keep Article 17, Article 18, type review and AI routes separate. No silent inheritance across bodies.

Acceptance question / negative control: Negative: identical model name or passing software replay after actuator replacement does not prove equivalence.

Registry references: RC-STD-001, RC-STD-007, RC-STD-008, RC-STD-009, RC-STD-015, RC-STD-023. Candidate EHSR references: RC-EHSR-D002, RC-EHSR-D019, RC-EHSR-D025, RC-EHSR-D030. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-09 — Evidence plane independent of protection

Proposed owners: Chronograf / Chronon / Reality Ingress / evidence owners.

Use existing provenance/time/evidence references, not a parallel ledger. Distinguish observation time, receipt time, clock uncertainty, source and configuration. Separate statutory log classes and access/retention policy from all telemetry. Evidence pipeline cannot hold up an immediate protective response.

Acceptance question / negative control: Negative: a correct hash is not an authenticated measurement, independent review, legal timestamp or permission to operate.

Registry references: RC-STD-001, RC-STD-008, RC-STD-015, RC-STD-017. Candidate EHSR references: RC-EHSR-D019, RC-EHSR-D025, RC-EHSR-D027. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-10 — Human interaction and service operation

Proposed owners: Console / Voice / Visual Feedback / service operator.

Separate communicative intent from executed action, operational supervision and independently validated protective devices. Keep service management responsibilities outside product certification. Dashboard connection and ordinary voice/visual feedback are not safety functions unless specifically qualified.

Acceptance question / negative control: Negative: reassuring message, display status or operator heartbeat cannot substitute for measured physical safety or validated supervision.

Registry references: RC-STD-004, RC-STD-005, RC-STD-019, RC-STD-026, RC-STD-034. Candidate EHSR references: RC-EHSR-020, RC-EHSR-039, RC-EHSR-104, RC-EHSR-D013, RC-EHSR-D064, RC-EHSR-D067. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-11 — AI dataset and model lifecycle

Proposed owners: WAM / Reality Ingress / Cognition / dataset owners.

Propose versioned dataset lineage, declared collection purpose and rights, provenance, train/validation/test separation and evaluation envelope, model/configuration links and known limitations. Cross-embodiment transfer triggers context/impact review. ISO/CD 26264-1 is a watch item, not an adopted constraint or dependency.

Acceptance question / negative control: Negative: model score, dataset size or successful transfer to a simulated body cannot confer real-world safety or authorisation.

Registry references: RC-STD-017, RC-STD-018, RC-STD-023, RC-STD-031, RC-STD-033. Candidate EHSR references: RC-EHSR-D002, RC-EHSR-D023, RC-EHSR-D026, RC-EHSR-D027. These are thematic research associations, not normative clause equivalences.

### RC-ARCH-12 — Regulatory registry remains offline to actuation

Proposed owners: Robot Compliance / Core interface owner.

Keep StandardsFamily/Edition, CatalogueObservation, ENAdoption, OJCitation, ApplicabilityReview and EvidenceMapping separate. Store regulatory reference with legal act, dates and exact provision; no mutable global compliant flag. Optional version-pinned import of references; no network dependency for robot operation.

Acceptance question / negative control: Negative: a new ISO publication, catalogue stage or website availability must never alter operational safety limits or grant a robot permission.

Registry references: RC-STD-001, RC-STD-021, RC-STD-025, RC-STD-028, RC-STD-034. Candidate EHSR references: RC-EHSR-010, RC-EHSR-024. These are thematic research associations, not normative clause equivalences.

## Handoff sequence

- P0: Core/Operation/Runtime — reconcile product context, safety-function identity, local protective authority and physical-state boundaries (RC-ARCH-01 through 04).
- P0: Calibration/PERIPH/Reality Ingress — verify observation and module evidence interfaces without claiming safety rating (05–06).
- P1: EVOL/Core/Chronograf — configuration identity, change impact and independent evidence plane (07–09).
- P1: Console/Voice/WAM — human interaction, dataset/model lifecycle (10–11).
- P1: Robot Compliance — separate edition/OJ/application records, no runtime dependency (12).

First deliverable in the canonical architecture workstream: reconcile existing Core/Operation and runtime contracts against these questions, with exact versions and identified owners. Do not start a parallel module. No source changes have been made outside Robot Compliance; no real machine test has been conducted.

The ISO/CD 25785-1, ISO/CD 26264-1, ISO/CD 25874 and ISO 13482 revision are particularly relevant monitoring inputs. Drafts are not adopted law, final standards, or proof of suitability. Full licensed reading is required before requirement-level mapping. No protected text is copied. The source-document blob IDs for the existing architecture are recorded in architecture-alignment.json; other named workstreams are proposed recipients, not verified implementations.
