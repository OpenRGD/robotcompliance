# RC-013B.7.2 — Lineage & Trust Contract Reconciliation

**Experimental successor candidate; final v0.8 freeze/admission remains HOLD.** Original technical candidate `494d66bd147c8a8bcb7d5a6c2336a6004b0d0ddb` and B.1–B.6 baseline `0233659dc8f673ee92af76189089d61ad5e682ef` remain historical and reproducible. No silent update of the original B.7 freeze manifest, original evidence IDs, record/attestation bytes, signatures or digest domains. No application, production, hosted, robot or actual source admission. All fixtures synthetic.

## Exchange successor

Use the existing B.2 envelope v1 and B.4 attestation v1. The existing B.6 descriptor, exchange batch and receipt v1 remain available through sdk.py. The optional successor uses [adapter-v2.schema.json](../RC-013B.6/adapter-v2.schema.json) and [sdk_v2.py](../RC-013B.6/sdk_v2.py). Descriptor v1 is unchanged; a software or normalization update produces a different descriptor digest. The new batch accepts an exact independently pinned set of those descriptors and binds each record to its own descriptor. A policy entry still names an exact producer/normalizer version and subject; the descriptor is not a permission grant.

`rc-adapter-exchange-batch-v2`: scope, subject, descriptor_digests (unique sorted ASCII list), items (1–16, each record/attestation plus descriptor_digest and identity_profile), digest. All descriptors must share kind, namespace, generation and producer_id. All pinned descriptors must be used, no extras. Each record must exactly match its descriptor's versioned source and capabilities; the caller provides descriptors and expected digests separately from batch. Counts/byte limits apply per referenced descriptor and across the batch. Order by evidence ID then numeric revision, with full B.2 lineages from genesis; no cursor. Signed-event order is independent.

`rc-adapter-exchange-receipt-v2`: scope/subject, exact descriptor set, explicit legacy_genesis_pins, batch/context/policy digest, each record digest and its descriptor/identity profile plus the existing B.4 receipt. Sequence not_evaluated, intake not_admitted, custody not_established, review not_evaluated. Receipts are derived local output, not proof of durable intake or actual authority. Recompute from the original independent pins and inputs.

Digest profiles `RC_ADAPTER_EXCHANGE_BATCH_SHA256_V2` and `RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V2` use the existing canonical UTF-8 encoding of {profile,batch} or {profile,receipt}, excluding only the corresponding digest. Descriptor profile remains v1. Bounds: metadata 1 MiB / 20,000 nodes, 16 records and descriptors, per-object/array/depth limits inherited from B.6. Each supplied raw source or artifact is at most 8 MiB and the whole supplied payload at most 16 MiB, plus each descriptor's smaller actual-transfer bounds.

## Identity and version evolution

For new lineages, `identity_profile = RC_ADAPTER_EVIDENCE_ID_SHA256_V2`:
```text
evidence_id = "ad-" + first 56 hex characters of SHA256(canonical({
  profile: "RC_ADAPTER_EVIDENCE_ID_SHA256_V2",
  identity: {
    scope, subject,
    source: {kind, namespace, generation, producer_id},
    record_id, kind, observation_class
  }
}))
```
Here source.kind and record.kind have distinct meanings. Both kind and observation_class (record.observation.class) are part of stable lineage classification. Producer and normalization versions are not. Preserve exact Unicode scalars and original record_revision string; no time inference.

A change in kind or observation class creates a new lineage, not a correction of the old one. A source-record revision must be unique within the declared stable source and subject across classifications. A reclassification must use a distinct source.record_revision. Only one lineage per record ID/classification is allowed within the supplied batch, and no duplicate record digest. B.4 sequence and B.5 supplemental grouping use the same classification partition, keeping their existing source revision replay checks.

Existing v1 lineages are supported with identity_profile RC_ADAPTER_EVIDENCE_ID_SHA256_V1 **only when the verifier independently pins the exact original genesis record digest by evidence_id**. Provide the full history and exact descriptor for each version, including old ones. Legacy pins are a map (evidence_id → genesis record_digest) external to the batch. Reject missing/unused/wrong pins, profile changes mid-lineage and competing v1/v2 identities for the same classification. The receipt contains sorted {evidence_id,genesis_record_digest} entries. The SDK v2 producer will not create a new v1 genesis. A v1 genesis pin does not imply ownership or signing authority.

An update can continue the B.2 documentary chain and be carried in v2 without implying continuity of the signed B.4 stream. B.4 retains exact key/source/version/subject admission. A new key or source admission must qualify separately; no inherited signing permission, no inferred ordering across versions/streams, no imported authority. A qualified signed-stream handoff remains a future contract.

## Transfer versus reported size

In v2, reported byte_length is a metadata commitment, null or a B.2 safe nonnegative integer. It is not a request to transfer that many bytes and is not constrained by actual-transfer caps. Commitment presence still requires the corresponding declared byte capability. Actual supplied bytes are bounded per payload, per descriptor aggregate and overall; do not allocate, fetch, or read based on reported size. Mismatch or absence remains visible in B.4 results. Legacy v1's reported-size rule is retained for compatibility. No bytes in the batch; no URL resolution.

## Receipt inspection and trust profile

The reference inspector now checks B.4 receipt digest, binding and semantic coherence, including nested receipts in B.5, B.6 v1 and v2. These rules restrict impossible states; internally coherent fabricated output still requires exact source recomputation.

| Attestation | Policy | Key / signature | Provenance |
| --- | --- | --- | --- |
| Absent (key absent) | any or absent | not_supplied / not_evaluated | not_established |
| Present (key present) | absent | key_unavailable / not_supplied | not_established |
| Present | supplied | key_unavailable / key_unknown | rejected |
| Present | supplied | valid / matched | local_policy_match |
| Present | supplied | invalid / matched | rejected |
| Present | supplied | valid or invalid / key_revoked, source_mismatch or subject_mismatch | rejected |

Raw source and artifact independently:
- Observed digest and length are both null or both present; missing reported digest implies missing reported length.
- No supplied bytes: state not_supplied; length not_reported if no reported length, otherwise not_checked.
- Supplied bytes with no reported digest: uncommitted_bytes, length not_reported.
- Supplied bytes with a reported commitment: matched_reported_commitment iff digest matches and reported length is absent or matches. Otherwise mismatch. Length state is not_reported, matched or mismatch according to the actual fields.
- Nested record/context/scope/policy references and digests must match their enclosing receipt. B.5 local projected evidence remains unadmitted and without byte/signature verification.

Ed25519 is Pure Ed25519 as defined in RFC 8032 §5.1; the protocol's application policy is stricter: canonical non-identity prime-order points for public key and signature R, scalar S < group order, exact canonical SPKI DER and message bytes. The reference checks point admission using PyNaCl/libsodium group operations including the documented (L-1)P + P membership check; Node's built-in verifier verifies the signature. The low-level Node bridge is not a standalone trust verifier. Fail closed if required backend is unavailable. No custom signature algorithm. Existing valid signatures/digests unchanged. No real key enrollment or signing authority. References: https://www.rfc-editor.org/rfc/rfc8032 and https://doc.libsodium.org/advanced/point-arithmetic .

B.2 canonical UTC milliseconds explicitly enforces hour 00–23 rather than depending on runtime ISO extensions. The same date domain is tested under Python 3.14 and the default CI interpreter.

## Qualification

Run the historical B.7 challenge against the exact old checkout; the original manifest remains historical. Current candidate regression tests preserve v1 vectors and exercise v2 evolution, legacy anchoring, separate classifications, verification states, actual payload limits and passport projection. This is a new candidate, not an independent retest or final specification. B.7.3 completes the documentation-only consumer contract, additional conformance vectors and governance; B.7.4 requires a new independent producer and consumer retest. No new private data, license grant, hosted or public release.
