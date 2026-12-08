# Research programme — RC-002A

## Research questions
RQ1: How do intended use, product classification, foreseeable misuse, jurisdiction, lifecycle event and economic-operator role determine applicable obligations?
RQ2: How does the machinery directive-to-regulation transition affect an identical robot first placed on the market before versus after 20 January 2027?
RQ3: When is AI part of a safety function, and how do the AI Act, its 2026 amendment and machinery-sector rules interact? Do not equate autonomous control with high-risk classification automatically.
RQ4: How do model updates, firmware, changed actuators, sensors, end-effectors and operating environments affect the risk assessment and prior evidence? Distinguish substantial modification from routine maintenance and changes anticipated by the manufacturer.
RQ5: Which standards and editions are in scope for a given application, and what specific OJ citation, restriction, withdrawal and date supports any presumption of conformity?
RQ6: How can test results, configuration identity, software provenance, incident records and risk controls support an evidence case without claiming that a technical protocol grants legal conformity?
RQ7: Which additional obligations arise from connected products, personal data, consumer use, workplace use, or sector-specific medical or radio equipment?

## Workstreams and deliverables
| ID | Topic | Deliverable |
|---|---|---|
| R01 | EU machinery law | Directive/regulation transition matrix, article/annex inventory, economic operator obligations, conformity routes |
| R02 | AI and adaptive robots | Article 6 classification branches; Annex I/III distinction; AI Omnibus and machinery delegated acts tracker |
| R03 | Technical standards | Registry of editions, scope, revision, EN adoption and OJ references; gap analysis |
| R04 | Safety engineering | Hazard taxonomy and applicability matrix across robot classes, risk reduction and verification pathways |
| R05 | Cybersecurity and data | CRA lifecycle duties, vulnerability handling, Data Act and GDPR screening; radio equipment where relevant |
| R06 | Liability and market surveillance | Product liability transposition tracker, operator obligations, post-market changes, notified bodies and Safety Gate |
| R07 | Research methods and evidence | Versioned claim ledger, negative cases, change impact review, evidence requirements and limitations |

## Priority pilot — RC-002B
Study the Machinery Regulation in depth, including Articles 2–3, 8, 10–19, 20–25, 52–54 and Annexes I–V; confirm final article numbering and consolidated version against the OJ and amendments. Extract individual candidate obligations with subject, condition, action, exception, applicability date and provision. Map Annex III essential health and safety requirements to risk classes and evidence TYPES, not claims of achieved safety. Study Annex I category and Art 25 assessment branches without assuming external assessment is universal. Compare 2006/42/EC and Regulation 2023/1230, including transition and the July 2026 amendment. Record unresolved interpretations; have a qualified reviewer review before publishing.

## Controlled comparative scenarios
F01: Industrial arm supplied for integration in a guarded cell.
F02: Autonomous mobile warehouse robot carrying goods; assess intended industrial truck classification.
F03: Service humanoid in public-facing hospitality, connected, with foreseeable public contact.
F04: Similar humanoid in industrial setting with worker contact and controlled access.
F05: Laboratory research prototype; investigate research exclusion and conditions; do not assume any prototype is exempt.
F06: F03 after an OTA change; compare non-safety feature update vs change affecting a safety function and risk envelope.
For each: intended use, persons exposed, environment, role, placing on market/putting into service date, configuration/AI function, legal scope, explicit exclusions, hazard hypotheses, evidence gaps and review state. All examples fictional; no compliance result implied.

## Evidence model (conceptual)
LegalAct -> LegalVersion -> Provision -> RequirementClaim -> ApplicabilityCondition -> OperatorRole -> EvidenceType.
StandardEdition -> ENAdoption -> OJCitation -> covered requirements (with limitations and valid dates).
RobotProfile -> IntendedUse -> Hazard -> RiskControl -> VerificationEvidence -> ConfigurationRevision.
ChangeEvent -> potentially affected claims, controls and evidence; human review required.
Use canonical identifiers (ELI/CELEX, publisher standard identifier with edition, OJ decision) and immutable revision references. Record source date, retrieval date, legal effective date(s) and applicability dates separately. Unknown is not false. Avoid a Boolean 'CE compliant' verdict.

## Source hierarchy and editorial process
Primary: authentic OJ legal acts and amendments. Consolidated EUR-Lex versions are useful working documents, not authentic OJ texts. Official guidance, draft guidance and institutional FAQs must be labelled separately. Standards registry metadata is not the standard text; an ISO publication is not automatically an EN harmonised standard. Require the exact OJ decision and citation conditions before a presumption-of-conformity claim. Do not copy restricted full standards; use authorized access for clause-level analysis. Secondary scientific or industry sources support interpretation, never establish legal obligations on their own.
Workflow: discovery -> source capture and revision identification -> claim extraction -> applicability and exception review -> independent review -> approved publication -> monitoring -> supersession/correction. Each claim includes source, exact locator, version, legal status, limitations, review state and related claims. AI may suggest extraction; never publish an AI interpretation as law. Retain rejected and superseded claims with rationale and history. Declare conflicts of interest for OpenRGD examples. Never imply EU institutional affiliation or notified body status.

## Monitoring targets
EUR-Lex: amendments, corrigenda, delegated and implementing acts; Commission machinery page and partial guidance; Official Journal references for harmonised standards; AI Office high-risk guidelines and delegated acts; CRA implementation and reporting; ISO catalogue revisions; national liability directive transposition. Suggested cadence daily for OJ during the January transition, weekly for other sources; no automation is activated by this package. Each detected change creates a review candidate, not an automatic published conclusion.

## Release gates
A. All publishable claims have a primary source and precise locator, legal version and date; a reviewer records approval and known limitations.
B. Applicability scenarios include counterexamples and missing inputs; no universal legal conclusion from morphology alone.
C. Standards claims distinguish publication, EN adoption, OJ citation, effective dates, restrictions and withdrawals.
D. Interpretive claims clearly marked; material uncertainties escalated to qualified legal/safety review.
E. Shared CMS owner reviews mapping to existing identity/version/publication workflow; no parallel CMS or unapproved schema migration.
F. Public content uses one canonical domain and explicit independent-project disclaimer; DNS, HTTPS, redirect tests, brand review and accessibility/indexation gates must be reconciled before launch.

## First publication candidates (after review)
1. Machinery Directive vs Machinery Regulation: a lifecycle and date-aware transition guide.
2. Robot, partly completed machinery, application and operator roles: a scope guide with counterexamples.
3. AI-enabled safety functions: machinery regulation and amended AI Act boundaries.
4. From ISO edition to OJ citation: how harmonised standards actually support conformity.
5. Updating a robot after placing it on the market: a substantial-modification research framework.
6. Humanoid case comparison: industrial versus public-facing service use.

RC-002B exit target (proposed, not complete): versioned inventory of first 25–40 priority candidate claims with source pointers and exceptions, six scenario fixtures, at least one independently reviewed transition matrix, explicit unresolved list, owner mapping for shared CMS. Numbers are planning targets, not acceptance evidence today.
