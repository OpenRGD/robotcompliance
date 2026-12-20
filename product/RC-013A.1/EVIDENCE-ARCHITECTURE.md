# RC-013A.1 — Evidence architecture

**Design candidate only.** Logical model, not an installed schema, public API, standardized format or authority grant. Implementations and physical data locations require owner approval. IDs below are conceptual opaque identifiers; no mapping to live identities is asserted.

## Resource model

| Resource | Identity and ownership | Required separation |
| --- | --- | --- |
| Organisation | Existing shared organisation identity, if qualified | Identity, membership and role assignment are owner-controlled. Never trust a client-supplied actor or tenant. |
| Project | Organisation-scoped immutable ID | Explicit project membership/role; purpose, lifecycle and revision. |
| Robot model / instance | Project-scoped identity; external reference optional | Model versus instance; declared identity versus verified identity; no automatic identity equivalence across projects. |
| Configuration revision | Robot instance/model + immutable revision | Component/firmware/software/configuration references, capture method, time basis; unknown fields remain unknown. |
| Declaration context | Versioned answers, intended use and operating context | Changes preserve original context and require re-review where relevant. |
| Requirement reference | Exact source/version/locator plus scope | Applicability is an explicit reviewed decision, not inferred from a search result or task label. |
| Risk record | Hazard, context, method and revision | Estimation, mitigation, verification and residual risk decisions are distinct; qualified human responsibility. |
| Document / artifact revision | Immutable bytes commitment or metadata-only reference | Source custody, owner, media type, length, sensitivity, access and retention; a reference is not proof of possession. |
| Evidence observation | Opaque ID and revision, producer, method, subject and context | Assertion versus observation, integrity result, review and freshness separate. |
| Evidence association | Exact evidence revision + exact requirement/risk/configuration revision | Reason, reviewer decision and scope; many-to-many; association is not satisfaction. |
| Review record | Reviewer authority, exact subject/revision, decision, rationale and date | Append new decisions; preserve history; re-check current authorization. |
| Dossier/passport snapshot | Versioned manifest of references | Derived from explicitly selected source versions; no independent source of truth; never a legal certificate. |

No universal robot ID or source identifier becomes an authorization token. Tenant identity is resolved on the server from the existing authority. Every read, mutation, export and asset reference must be checked against the exact organisation, project and operation, including relationship traversal. Private workspace memberships must not be inferred from editorial memberships or public site access.

## Candidate envelope

This is illustrative JSON (not yet a JSON Schema or an admitted ABI). All identifiers and data are synthetic.

```json
{
  "schema_version": "rc-evidence-candidate-v0",
  "evidence_id": "fixture-evidence-001",
  "revision": 1,
  "subject": {
    "robot_id": "fixture-robot-001",
    "configuration_revision_id": "fixture-config-001",
    "declaration_revision_id": "fixture-context-001"
  },
  "producer": {
    "kind": "manual",
    "source_ref": "fixture-register",
    "method": "user-declared metadata"
  },
  "observation": {
    "kind": "assertion",
    "observed_at": null,
    "time_basis": "unknown",
    "received_at": "2026-12-20T00:00:00Z"
  },
  "artifact": {
    "kind": "reference_only",
    "reference": "fixture-document-001",
    "sha256": null,
    "byte_length": null
  },
  "collection_state": "reported_collected",
  "integrity_state": "not_checked",
  "review_state": "unreviewed",
  "freshness_state": "unknown"
}
```

Server-owned receipt time, identity, authorization, integrity verification and review must not be writable merely by presenting an import envelope. A.2 must settle authoritative storage and scope enforcement. B.2 will define closed schemas, limits, canonical encoding/digest rules, exact identifier namespaces, unknown handling, producer capabilities and compatibility. Use typed references and explicit time basis; distinguish acquisition, ingestion, review and applicability dates. A timestamp, signature, digest or source pointer is not a legal or physical truth claim. Missing bytes cannot have a verified artifact hash.

Proposed orthogonal state dimensions:

- Collection: not collected / reported collected / received artifact / unavailable / unknown.
- Integrity: not checked / matched committed bytes / mismatch / unavailable. A verified signature (if supported later) is a separate result and requires key/trust/time policy.
- Review: unreviewed / needs review / accepted within explicit scope / rejected / superseded.
- Applicability: unknown / candidate / reviewed applicable / reviewed not applicable, with rationale and authority. Not applicable is not inferred from missing data.
- Freshness: unknown / current relative to named revision / stale / reassessment required.

No default mapping from collected to verified or from accepted evidence to compliant robot. No aggregate compliance percentage. Display documentary coverage against the selected known inventory, identifying unknown and unreviewed items.

## Sources and adapter boundary

Manual metadata and uploaded documents, independently developed adapters and native OpenRGD adapters use the same normalized evidence contract. Each source retains its exact producer identifier, version, original reference and interpretation limits. Import raw assertions only through scoped, authenticated channels; enforce schema/size budgets, source identity, replay controls and quarantine. Preserve raw commitment, normalization version and acceptance receipt without replicating authoritative WAM, temporal or core ledgers.

OpenRGD Core/runtime configuration, WAM actions/decision records, RobotChronograph temporal records, body configuration, simulation and physical laboratory results are candidate sources. Their actual APIs, identity, temporal uncertainty, integrity and admitted evidence scope must be reconciled with each owner in RC-013B/C. Native adapters may read qualified evidence and submit scoped documentary intake; they may not command, stop, reconfigure or authorize the robot. A disconnected/late/failed adapter is an observation gap, not evidence that no event occurred.

## Authority and privacy

Separate three surfaces: (1) public static portal and immutable research corpus; (2) private operational workspace; (3) shared editorial CMS with its own publication and source-review gates. No private industrial records enter GitHub, CMS, sitemap, public robots, telemetry or public AI discovery. Editorial permissions do not authorize workspace records, and workspace users cannot publish research.

Reuse existing shared identity/database governance, with logical domain ownership and explicit least-privilege application contracts. No independent auth stack, duplicate CMS, broad service-role browser access, new database project or new public storage by default. Storage, encryption/key access, upload validation (including malware and hostile file controls), short-lived scoped download, quota, retention, deletion/hold, audit, backup and restore, membership revocation and support access are design gates. No real industrial documents or external AI transfer until these are reviewed and tested. Default private/no-store/noindex response policy; indexing controls are not access controls. No marketing telemetry derived from private document contents.

## Legacy intake crosswalk

RC-009A local exports are preparation answers and self-reported marks, not applicable-law decisions. RC-009B dossier v1 carries six registers, source context, collection status, local IDs and references; it stores no original documents. Preserve exact legacy format and import/restore behavior. New workspace import must be explicit, validate existing closed schema and bounds before staging, resolve organisation/project via server authority, show preview, require confirmation and commit atomically. Never upload local content automatically.

| Old register | New destination (candidate) |
| --- | --- |
| technical | Document metadata candidate |
| risk | User-described risk topic pending method/review |
| standards | Exact user-provided reference pending source/edition review |
| configuration | Declared configuration candidate pending identity/revision qualification |
| evidence | Evidence request or reported observation; no artifact possession/verification assumed |
| changes | Declared historical change, not trusted audit event |

Preserve original workspace context and local identifiers as lineage, not global IDs; mismatched context remains flagged. Map to_collect, collected, review_needed and not_known without increasing trust. Use explicit import receipt with source digest, tenant/project and conversion version; replay in same scope is idempotent, replay in another scope never deduplicates across tenants. Original remains exportable. Invalid/unknown/oversize imports, rejected confirmation, collisions and partial failure leave the prior workspace unchanged. No last-write-wins overwrite of reviewed records.

## A.2 admission gate

Obtain owner confirmation of canonical identity, organisation/membership lifecycle, project ownership, operation-level permissions, scoped session, revocation and data placement. Define synthetic organisations A/B, roles, project/member lifecycle and an authorization matrix; test missing/forged scope, cross-tenant IDs, stale roles, revoked sessions, absent versus unavailable results, race/concurrency, cross-reference injection and export boundaries. No new schema migration or live data mutation authorized by this document. Keep public routes and research release unchanged.
