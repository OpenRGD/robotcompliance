# RC-013B.3 — Requirements-to-Evidence Graph

**Experimental source-code candidate · 22 December 2026.** Based on B.2 consolidation `abe79e57f6ec5be9765de08cdae80b1a1dbb1347`; workspace v4 and index v2 remain unchanged. No operational, regulatory, hosted, database or production admission. A.8 remains separate. All fixtures synthetic.

## Graph contract

`graph.cjs` projects a validated workspace v4 into a closed `rc-requirements-evidence-graph-v1` snapshot. Its graph schema references the existing B.2 evidence-envelope URN (local resolver; no remote fetching). A graph is not a new ledger or a source of truth. Verification regenerates the projection from the exact validated workspace with an independently supplied expected scope and compares the entire canonical graph. Schema/digest alone cannot prove correspondence or authority.

Seven node kinds: configuration, requirement, evidence, hazard, assessment, mitigation, document. Every node has its exact source record ID, configuration ID/digest, canonical source-row commitment, chain position and configuration stream position. Dependent mitigation/assessment history and document target-review flags are separate; historical configurations are not asserted to be physically superseded. No invented global event order.

Nine relation kinds: bound_to_configuration, previous_configuration, previous_record, requirement_evidence, assessment_of_hazard, mitigation_of_hazard, assessment_assumes_mitigation, mitigation_evidence, document_references. All original association events are retained, including withdrawn and superseded events. `proposed_candidate` means the association event is the pair's head, is proposed, and both endpoint record versions are nonhistorical; configuration history is shown separately. It does not mean legal applicability, satisfaction or effectiveness. Cross-configuration structural edges are restricted to actual B.1 predecessors. Exact version references cannot silently follow a corrected record.

`requirementSummary` returns the inventory of head requirement versions for an exact configuration, proposed evidence IDs and historical/withdrawn event counts. `NO_CURRENT_PROPOSED_LINK` is a documentary inventory condition, not an actual evidence absence, compliance gap or compliance percentage.

## B.2 projection and digest domains

Each A.4 evidence chain maps to a B.2 lineage with the chain-root ID, original version ID as source.record_revision, contiguous revision and predecessor envelope digest. The producer/normalization names identify this projection, not an authenticated producer. Every v4 metadata item is an assertion, including reported tests; v4 supplies no qualified observation clock or live source authority. Preserve title, notes, reference and collection state. Existing reported_digest may have unknown scope and is **not** turned into a raw-byte commitment. Raw source and artifact commitments are null. Original rows and their hashes remain in the workspace; legacy references resolve the actual archived content digest, decoded-source-text digest and record ID through the existing v4 validators. No reclassification of the legacy digest as original bytes.

The graph contains projected B.2 envelopes; each evidence node references its exact envelope digest. All generated test envelopes are validated by the actual B.2 Python reader and B.1 context projection, not an independently invented schema. The JS projector constructs the restricted subset from validated v4 rows; it is not a general B.2 validator or live adapter. New B.2 external sources are not ingested by this milestone.

Canonical encoding reuses the bounded v4 codec, sorted ASCII property names, exact Unicode, UTF-8. Nodes ordered by ID; edges by edge digest; envelopes by lineage ID and numeric revision. Profiles:
- `RC_GRAPH_SOURCE_RECORD_SHA256_V1`: hash canonical {profile,scope,kind,configuration_digest,record} with the exact original row.
- `RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1`: hash canonical {profile,scope,edge} excluding edge_digest.
- `RC_DOCUMENTARY_GRAPH_SHA256_V1`: hash canonical {profile,graph} excluding graph_digest.
- B.2 envelope digest retains its existing profile. All hash values have the sha256: prefix. These are internal commitments, not signatures.

Bounded prototype: at most 1,000 nodes, 1,000 edges and 1,000 projected envelopes; 4 MiB canonical aggregate plus existing codec node/depth limits; at most 128 revisions per projected evidence lineage (B.2). Some valid larger v4 workspaces cannot be projected; fail closed, never truncate or silently drop history. A future scalable export/batching design must preserve explicit completeness boundaries.

## Carry-forward: explicit candidate derivation

`carry_forward.cjs` implements a preview and confirm operation without persistent writes. A request names the exact source and target configuration revisions, 1–64 unique typed source record IDs, and a reason. The target must be a later descendant and head of the same B.1 instance/observation stream. Only chain-head requirements, evidence metadata, hazards, nonhistorical mitigations and documents can be selected. A selected mitigation requires selection of its exact parent hazard. No implicit dependency expansion. Assessments and associations cannot be selected.

New records use deterministic fresh IDs bound to the exact source row and target configuration, previous_id null (new lineage). Duplicate derivation/ID collision is rejected. Requirements reset to needs_scope_review; evidence becomes a new collection request (document_reference or manual_note), to_collect / needs_review, no inherited digest, archive ref or notes. Hazards copy descriptive fields as unreviewed candidates, no inherited legacy ref/notes. Mitigations reset to planned/needs_review. Document references reset to to_collect/needs_review, no date/edition/digest/legacy ref/links/notes. Prior reference/title text may guide the new review; it is not new collection, effectiveness or legal acceptance.

The plan binds the source/target workspace and graph digests, exact configuration digests, explicit reason and every source/target record commitment, plus candidate record data and REASSESS_REQUIRED. Confirm recomputes the plan against the exact base and compares canonical bytes. Cancel yields unchanged validated workspace. Changed base, changed plan, changed selection, unsupported records or exceeded capacity fail without mutation. Confirm returns a **staged candidate workspace and separate derivation manifest**, not a write, receipt, durable replay fence or authenticated transition. Keep both together; importing the staged v4 file alone would lose the explicit derivation mapping and is not an admitted application workflow. No automatic import into the frozen beta. Persisting provenance atomically and admitting v5/carry-forward UI require a later versioned architecture decision (B.4/hosted).

## Acceptance

- `node product/RC-013B.3/test_graph.cjs <fresh-output-directory>` exercises actual v4 validators, historical golden vectors, B.2 projection, typed graph queries and candidate derivation.
- `python3 product/RC-013B.3/verify_vectors.py <output-directory>` uses the B.2 reference reader, closed graph schema and independent digest reproduction.
- The CI checks the new experimental schema and markers do not enter either generated release surface, and preserves synthetic evidence only.

B.4 must define source-owner admission, signed/trusted provenance, artifact bytes, review/freshness receipts, global replay and ordering policy. No actual legal or physical qualification follows from a graph, hash, link count or carry-forward candidate.
