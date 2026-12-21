# B.2 — Workspace interoperability crosswalk (design, not an installed migration)

## Existing A-level records

The workspace v4 remains the application data format. B.2 is a separate exchange envelope, not a new local ledger or a replacement for the existing application. The future projection must read an already validated workspace, use its exact configuration revision and scope, and make conversion explicit. No arbitrary cross-scope remap.

| A-level field | Candidate B.2 mapping | Constraint |
| --- | --- | --- |
| Evidence version ID / previous_id | Stable lineage ID and contiguous revision / previous_revision_digest | Resolve original chain and preserve exact version references; do not assume ID equality or trusted cross-register ordering. |
| revision_id | subject.configuration_revision_id and configuration_digest | Resolve from B.1 revision; copy instance_id, never infer from a name. |
| title, notes, reference | title, notes, artifact.reference | Preserve original metadata; no fetch/upload/byte receipt. |
| kind document_reference, reported_test, manual_note | matching kind | Metadata only. Manual legacy observations default to assertion, not a verified observation. |
| kind legacy_record, legacy_ref | kind legacy_record and declared source tuple | Resolve exact archived record and preserve archive commitment/original decoded text; no automatic promotion. B.3 projection must qualify references. |
| collection_state | unchanged | Never elevate to received or verified. |
| reported_digest | artifact.reported_commitment when its raw-byte scope is known | Unknown hash scope remains source metadata, not a newly invented raw-byte commitment. |
| review_state | separate future review resource | Unreviewed and needs_review remain local documentary context; incoming envelope cannot grant review authority. |
| source capture time | observation.time only if explicitly reported | A configuration capture timestamp is not an evidence observation or trusted receipt time. |

A correction to an existing evidence record can become a new B.2 revision only if the original subject and source lineage remain exact. A new configuration or observation class creates a new lineage; explicit derivation across revisions is B.3. Never synthesize observations from missing records. The projection is not implemented or admitted here.

## Roadmap handoff

- B.3: exact typed associations, source/target revision bindings, original ID mapping, explicit derivation/carry-forward, historical status and neutral projections from v4.
- B.4: verification receipts, provenance, authentication, signing/trust/time policy, original-byte custody and durable replay fencing. Do not equate reported commitments with verified original bytes.
- B.5: versioned passport projection over selected evidence and explicit review records, not an official certificate.
- B.6/B.7: actual source-owner adapters and independent non-native interoperability. The five producer fixtures in B.2 are synthetic, not admitted adapters.
