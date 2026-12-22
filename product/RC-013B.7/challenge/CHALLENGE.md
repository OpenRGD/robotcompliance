# B.7 — Documentation-only producer challenge

**Independent result: NOT EXECUTED.** The inputs describe synthetic test reports, not a robot or industrial evidence. The producer's implementation must use only this challenge and the frozen documentation/schema package. Do not copy, import, invoke or inspect the reference SDK, examples, validator implementations, first-party expected outputs, tests or consumer harness before producing the independent outputs. The consumer may use the reference implementation after producer outputs have been fixed. Record code hash, language/toolchain, dependencies, exact input hashes and output hashes before running consumer acceptance. Report any ambiguity; do not silently infer behavior from reference code.

## Inputs

- `challenge.json`: explicit local scope, exact B.1 subject, source descriptor fields, capabilities and three ordered synthetic source events.
- `thermal-r1.json`, `encoder-r1.json`, `thermal-r2.json`: original bytes (UTF-8, preserve whitespace/newline and Unicode). Do not reconstruct or normalize them before hashing.
- `encoder-artifact.txt`: exact synthetic artifact bytes.
- The package contains independently generated consumer pins, context and synthetic workspace from the prior B.5 fixture. These are inputs, not producer outputs or credentials.
- `synthetic_signer.seed_hex` is a publicly known 32-byte TEST-ONLY Ed25519 seed, identical to the existing fixture-b signer. Never use as a real key. Derive the public key with a standard library and encode exact 44-byte SPKI DER as described by B.4. Key fingerprint is SHA-256 of DER. No secret material in output.

## Exact mapping for the independent producer

1. Construct descriptor body from challenge.source and capabilities, version rc-adapter-descriptor-v1, meaning DECLARED_EXPORT_CAPABILITIES_ONLY, mode read_only_evidence_export. Use B.6 digest. Scope and subject come only from the provided challenge, never the source report.
2. Process events in given order. Source.record_id = test_id; record_revision = record_revision as a string. Derive evidence_id using the B.6 exact source tuple formula. The thermal reports form one B.2 lineage with revisions 1 and 2, the encoder report its own revision 1. Predecessor digest null for genesis. No trusted cross-lineage time or order inferred from the timestamps.
3. B.2 kind reported_test; title = title; notes = "Reported reading: " + base-10 measurement_milliunits + " milliunits. " + comment. Source raw commitment is exact file SHA-256 and actual byte count (including newline). Observation class reported_observation; method "Synthetic independent test export"; time basis source_reported_utc, value reported_at, uncertainty_ms exactly as supplied (null is unknown; zero is a declared zero). Collection state reported_collected. For the encoder record use artifact reference "Synthetic encoder artifact", media_type text/plain and the exact file commitment; otherwise artifact null. Do not add verification or approval.
4. Sign each record with the supplied TEST-ONLY key using B.4: sequence 1, 2, 3 in input order, previous_attestation_digest from previous signed attestation (null at genesis). Compute record, signature preimage, attestation and digest with existing domain profiles. Signed sequence order is not batch sort order.
5. Compose batch with the B.6 meaning/version, explicit scope/subject, descriptor digest, items each {record,attestation}, sorted by evidence_id (ASCII) and numeric revision. Canonical UTF-8 compact JSON, sorted ASCII object keys, no BOM/newline in canonical outputs, preserve exact Unicode scalar strings including decomposed accent, no escaping non-ASCII. No additional fields or duplicate keys. Keep source/artifact bytes outside batch.

## Deliverables

Return `descriptor.json`, `batch.json` (canonical), producer source, build/run instructions, toolchain versions, and a private report recording exact input/output SHA-256 and design ambiguities. No policy creation from incoming claims: consumer uses a separately pinned fixture policy. The reference consumer will compare the exact expected descriptor, all field mappings, raw/length commitments, signatures, independent policy pin, B.2 lineages, B.4 supplied sequence, B.6 receipt and B.5 passport without injecting associations. Missing bytes, tampering, scope mismatch, stale pins, replay, revocation and alternative inputs must remain separate negative results. No public release or live use.

## Decision criteria

A genuine independent producer implementation must be reproducible with no reference-code dependency; its outputs must pass the pinned consumer and negative controls. A first-party reproduction or copied vector is not independent acceptance. A reviewer must also assess bounded readers, documented canonicalization, versioning, integrity vs authority, migration, privacy and limitations. A.8 remains separate. No legal, hosted, source-owner or physical readiness judgment.
