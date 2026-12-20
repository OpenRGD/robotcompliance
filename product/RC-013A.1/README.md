# RC-013A.1 — Product Charter & Evidence Architecture

**20 December 2026 · design candidate · owner-approved strategic direction; technical and operational admission pending.**

**Compliance by Architecture. Evidence by Design.**

Robot Compliance shall evolve from a public documentary research resource and local preparation toolkit into an architecture-neutral, useful compliance workspace for robotics. OpenRGD should earn adoption by reducing demonstrable evidence-management work, not by making other architectures artificially difficult to use. Robot Compliance does not certify machines, establish legal applicability, authorize operation or replace the responsible manufacturer's and competent reviewers' decisions.

## Owner direction and design decisions

| ID | Decision | Status |
| --- | --- | --- |
| RC-D01 | Keep a useful free, architecture-neutral documentary workflow, including export and portability. No forced OpenRGD adoption. | Owner direction approved |
| RC-D02 | Disclose the relationship with the OpenRGD ecosystem, use equivalent review criteria for every producer and allow independent adapters. | Owner direction approved |
| RC-D03 | Develop an open, versioned and testable evidence format; treat the initial specification as a candidate, not an accepted international or OpenRGD standard. | Owner direction approved; contract pending |
| RC-D04 | Native OpenRGD integrations initially read-only with respect to the robot. No safety controller, actuation, runtime authorization or control-path dependency. | Owner direction approved |
| RC-D05 | AI suggestions and documentary preparation remain reviewable and attributable; no autonomous legal determination, risk acceptance or signature. | Owner direction approved |
| RC-D06 | Evaluate time, cost, completeness and provenance in an equivalent manual/native benchmark, including independent review and negative controls. | Owner direction approved; protocol candidate |
| RC-D07 | Reuse shared ecosystem identity/data governance and the Italia Robotica editorial CMS. Separate private industrial data authority from public editorial delivery. | Owner direction approved; owner admission pending |
| RC-D08 | Preserve the existing public portal, anonymous local workflow and research custody; launch the authenticated workspace only after scoped acceptance. | Technical proposal |
| RC-D09 | Document and evidence records have separate provenance, review, applicability and freshness states; collection is not verification. | Technical proposal |
| RC-D10 | No industrial uploads or data processing by an external AI provider until tenant isolation, storage, lifecycle and provider admission have been accepted. | Technical proposal |

## Product boundaries

| Surface | Scope |
| --- | --- |
| Public research portal | Existing information, dated source catalogue, standards explorer, profiles, monitor, Navigator and local preparation toolkit; no sign-in wall for these resources. |
| Free workspace | Projects and robots, declarations, requirements preparation, risk register, document/evidence inventory, revision history, basic collaboration only as qualified, portable import/export. Functional without any robot integration. |
| Optional integrations | Manual import, vendor-neutral adapters, OpenRGD native evidence acquisition. Equivalent evidence contract and review criteria. |
| Optional future services | Advanced collaboration, assisted document processing, hosting/support and industrial integration; pricing, limits and provider selection remain undecided. |

Do not impose a fee for portability, artificially require repetitive entries, gate independent review behind adoption, or use sensitive documents as lead qualification data. The free offer is subject to transparent, published operational limits; exact storage/quota/support policy is an unresolved design decision, not a promise of unlimited cloud resources. A non-OpenRGD user must be able to complete the same bounded documentary workflow. Any claim of saved time must identify the tested task and limitations.

## Existing foundations

Pinned Robot Compliance baseline: [e8dd9a2f](https://github.com/OpenRGD/robotcompliance/commit/e8dd9a2f417d07b0b2821b5f2288a58edc668a76).

- [RC-009A](../../portal/RC-009A/README.md): guided, self-declared preparation questions and task selection. Preserve unknown answers and recorded context.
- [RC-009B](../../portal/RC-009B/README.md): six local registers, versioned export/restore, existing context review and collection-status semantics. Preserve legacy compatibility; do not silently create reviewed evidence or upload data.
- [RC-005A.1](../../research/knowledge/RC-005A.1/README.md): pinned deterministic graph lookup and exact provenance; no applicability engine, no independent editable copy of legal claims.
- [RC-007B](../../research/editorial/RC-007B/README.md): three candidate manuscripts and editorial queue. Existing CMS owner admission remains a separate lane.
- [RC-012A](../../portal/RC-012A/README.md): maintain public canonical/indexing boundaries; private workspace must not enter the sitemap or discovery index.
- [OpenRGD contracts](https://github.com/OpenRGD/OpenRGD/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/README.md): cross-component specifications distinguish candidate and accepted contracts. A proposed Robot Compliance consumer envelope must not replace source contracts or grant authority.

All 91 frozen research claims retain their candidate/HOLD status. No independent specialist review, source rights clearance, new law interpretation, CMS source attestation or industrial release follows from this charter.

## Deliverables and acceptance

- [Development roadmap](ROADMAP.md) — RC-013A through RC-013G; gates are dependencies, not calendar guarantees.
- [Evidence architecture](EVIDENCE-ARCHITECTURE.md) — conceptual resources, data and authority boundaries, import reconciliation, candidate evidence envelope.
- [Public functional benchmark](COMPETITIVE-BENCHMARK.md) — public Yada observations versus existing capabilities; no authenticated product audit.
- [Comparative experimental protocol](BENCHMARK-PROTOCOL.md) — controlled manual/native comparison and claims policy.

A.1 acceptance is documentary: charter, roadmap, baseline crosswalk, conceptual resource model, authority boundaries, candidate envelope, benchmark and owner handoff. Require exact review of the candidate revision. No code, schema, credentials, tenant, CMS or runtime changes are authorized by A.1. No operational readiness asserted.

**Next: RC-013A.2 — Identity, Organisation & Project Authority Qualification.** First reconcile existing shared identity, memberships, data ownership and scoped authorization; produce an owner-approved TEST plan and negative cases before implementing authenticated persistence.
