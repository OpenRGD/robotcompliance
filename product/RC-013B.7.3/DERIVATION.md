# Documentary derivation plan and bundle

The existing B.3 format is not a second store. Use derivation-plan-v1.schema.json. Start from full validated original v4 and exact expected scope. A request has source_revision_id, target_revision_id, selection (1..64 unique {kind,id}, allowed requirement,evidence,hazard,mitigation,document), reason nonempty <=600 scalars using ECMAScript trim and no controls. Sort selections by source ID ascending ASCII. Source and target must differ, same instance and observation stream, target descendant of source via actual predecessors and head of stream. Selected source node is bound to source config, own head and !dependency_historical; no implicit dependency expansion. Selected mitigation requires exact parent hazard selected. No assessments or associations selectable.

## Source reference and new IDs

For every selected graph node construct source_ref {kind,id,configuration_revision_id,configuration_digest,source_record_digest,evidence_envelope_digest}. The new ID is "cf-" + first 56 hex chars of H({profile:"RC_DOCUMENTARY_DERIVED_ID_SHA256_V1",scope,source:source_ref,target:{id:target_revision_id,digest:target_config_digest}}) after the sha256: prefix. Reject collision with any original or other staged ID. Allocate IDs for all selections before mapping parent hazards. This is deterministic staging, not authorization.

## Candidate mappings (exact fields)

Every candidate gets id=new ID, previous_id=null. All notes=null. For requirement/evidence/hazard/document set revision_id to target revision; mitigation uses new hazard_id.

| Kind | Copy unchanged | Reset |
| --- | --- | --- |
| requirement | basis,topic_id,title,reference,edition,locator | applicability needs_scope_review |
| evidence | title,reference | kind document_reference iff original document_reference else manual_note; collection_state to_collect, review_state needs_review, reported_digest null, legacy_ref null |
| hazard | title,category,scenario,persons,harm | legacy_ref null |
| mitigation | title,description,kind | hazard_id derived hazard, implementation_state planned, review_state needs_review |
| document | title,category,reference | document_revision/date null, collection_state to_collect, review_state needs_review, reported_digest/legacy_ref null, targets [] |

Append to corresponding register in sorted source-ID selection order, retain all original arrays as exact prefixes, no change to identity/configuration/legacy. Recompute target v4 commitments, validate full target and regenerate full graph. Each entry {derived_from:source_ref,candidate_kind,candidate_record,review_disposition:"REASSESS_REQUIRED",target:source_ref of derived graph node}.

Plan body {version:"rc-documentary-derivation-plan-v1",meaning:"UNREVIEWED_CANDIDATE_DERIVATION_ONLY",scope,source_workspace_digest,source_graph_digest,target_workspace_digest,target_graph_digest,source_configuration:{id,digest},target_configuration:{id,digest},reason,entries,inherited_association_count:0,inherited_assessment_count:0,inherited_verified_artifact_count:0}. plan_digest H({profile:"RC_DOCUMENTARY_DERIVATION_SHA256_V1",plan:body}). Full v4/graph limits and canonical plan limits apply.

Preview does not write. Cancel returns original validated workspace and no manifest. Confirm explicit decision and exact recomputed preview against unchanged source_workspace_digest, no automatic rebase. Verify bundle from original/staged v4, both exact regenerated graphs, plan and scope: reconstruct request from manifest's config IDs, entries' derived_from kind/ID, reason; redo preview and confirmation, exact compare all bytes including target workspace and graph pins. Reject detached target or mismatch. Output B.4 derivation receipt body version rc-derivation-verification-receipt-v1, meaning RECOMPUTED_DERIVATION_BUNDLE_ONLY, scope, source_workspace_digest,target_workspace_digest,source_graph_digest,target_graph_digest,plan_digest,derived_records count, consistency_state recomputed_match, custody_state not_established, operator_authority not_evaluated, review_state not_evaluated. Hash H({profile:"RC_DERIVATION_BUNDLE_RECEIPT_SHA256_V1",receipt:body}). No durable custody, source authentication or actual authority. Preserve the plan with the exact source and target; importing target alone does not establish derivation.
