# RC-013 — Development roadmap

**Strategic direction approved; technical sequencing candidate.** Version targets are indicative. A milestone can be designed in parallel but cannot bypass its acceptance dependencies.

| Lane | Objective | Release target |
| --- | --- | --- |
| RC-013A | Free Compliance Workspace | v0.7 |
| RC-013B | Digital Passport & Open Evidence Specification | v0.8 |
| RC-013C | OpenRGD Native Integration | v0.9 |
| RC-013D | AI Compliance Intelligence | v0.10 |
| RC-013E | Continuous Compliance | v0.11 |
| RC-013F | Comparative Benchmark | v1.0 release candidate |
| RC-013G | Industrial & Enterprise Adoption | v1.0 |

## A — Free workspace

A.1 Product Charter & Evidence Architecture (this candidate); A.2 identity, organisation and project authority; A.3 persistent workspace with legacy import; A.4 requirements manager; A.5 risk assessment workspace; A.6 technical documentation manager; A.7 import/export and portability; A.8 free workspace beta.

Acceptance: same bounded documentary tasks available without OpenRGD; existing local workflow still works; authentic tenant-scoped sessions, server-side authorization, concurrency, audit, restore, export and negative isolation tests; separate storage/privacy/provider admission before real documents; no public claim of compliance.

## B — Open evidence and passport

B.1 robot identity and configuration model; B.2 versioned evidence schema; B.3 requirements-to-evidence relationships; B.4 provenance and integrity; B.5 digital passport; B.6 universal adapter SDK; B.7 interoperability acceptance.

Acceptance: reviewed versioned contract and migration rules, bounded parser, exact identity/scope checks, replay/idempotency and negative conformance fixtures; distinguish asserted, observed and reviewed statements; at least one independently implemented non-native fixture/adapter. Passport is a documentary projection, not an official certificate or a public identity registry. A.3 needs a minimal stable A-level resource contract; B.1/B.2 design can be brought forward to avoid incompatible persistence, but the B release gate remains separate.

## C — Native read-only integration

C.1 native adapter contract; C.2 runtime evidence collection; C.3 simulation import; C.4 RobotChronograph integration; C.5 WAM evidence integration; C.6 versioned passport update; C.7 laboratory integration acceptance.

Acceptance: source-owner contracts reconciled by version and evidence semantics; use consumer-side projections without second ledgers; exact scope, replay, loss, clock uncertainty, stale configurations and revocation tests; read-only relative to robot execution; no inferred safety, completeness or physical readiness. Component availability is not assumed.

## D — Assisted intelligence

D.1 document extraction; D.2 source-grounded regulatory assistant; D.3 matching suggestions; D.4 missing-evidence candidates; D.5 assisted risk assessment; D.6 draft technical file; D.7 accuracy and specialist review.

Acceptance: authorized processor and data policy, hostile-document and prompt-injection tests, source/page locators, abstention when uncertain, user approval per consequential change, audit of model/version and source revisions; measure quality and false positives with qualified review. No automatic declaration, approval or risk reduction.

## E — Continuous compliance

E.1 configuration drift; E.2 evidence re-review/invalidation; E.3 regulatory-change impact candidates; E.4 ongoing evidence monitoring; E.5 versioned technical file; E.6 audit and notifications.

Acceptance: deterministic scope binding; a changed configuration/source opens affected records for review, preserves prior snapshot and avoids global false validity; gaps in observation visible; evidence/requirement changes never alter runtime controls or automatically establish conformity.

## F — Comparative benchmark

F.1 preregister protocol and fixtures before measurement; F.2 manual baseline; F.3 native adapter baseline; F.4 controlled changes; F.5 independent blind review and analysis; F.6 reproducibility and owner-approved publication.

Begin protocol design during A and the first laboratory comparison as soon as the exact A/B/C capabilities are accepted. Do not wait for all D/E features for the first bounded comparison. Use [protocol](BENCHMARK-PROTOCOL.md). Do not publish unsupported marketing figures.

## G — Industrial adoption

G.1 early adopters; G.2 independently implemented non-OpenRGD interoperability; G.3 industrial case studies; G.4 professional services; G.5 enterprise/self-hosting qualification; G.6 GA.

Acceptance: owner-approved commercial terms; usability, actual support cost and retention evidence; pilot agreements, privacy, rights, incident handling, restore and exit portability; no automatic use of industrial evidence for marketing. Enterprise/self-hosting availability is not implied by this roadmap.

## Parallel work and sequencing

RC-007B.1 remains a CMS editorial-admission lane; RC-012A.6 remains a Search Console/SEO/GEO measurement lane; regulatory research and specialist review remain independent. Existing keyword PR #24 remains a draft pending quantitative qualification. Do not change these lanes as a side effect of RC-013A.1.

The immediate work is A.2, followed by isolated synthetic qualification, not a new database project or an automatic production migration. Keep one public content authority, one shared data-governance lane and explicit domain ownership for private workspace data.
