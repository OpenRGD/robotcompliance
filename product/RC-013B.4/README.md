# RC-013B.4 — Provenance & Integrity

**Experimental source-code candidate · 22 December 2026.** Baseline B.3 merge `387053fbd36dbb0a52ccf6fc14f1565a2f4be8b7`. Keep the accepted v0.7 application, Workspace v4, B.2 envelope and B.3 graph unchanged. No source owner, real key, robot runtime, IAM, hosted intake, durable evidence storage, legal or production admission. The separate A.8 release decision is unchanged.

## 1. Separate dimensions of verification

| Dimension | Qualified operation | What it does not establish |
| --- | --- | --- |
| Structure/context | Actual B.2 reader and explicit B.1 documentary context | Physical identity, authorized tenant or original truth |
| Raw source / artifact | Hash explicitly supplied bytes and compare reported SHA-256 and length independently | Authenticated acquisition or durable custody |
| Signature | Ed25519 over exact domain-separated record claim | Truth, freshness, complete history or legal acceptance |
| Policy | Explicit caller-pinned policy digest; exact active key/source/subject/scope | A real owner authorized this policy |
| Ordering | Classify a candidate against supplied full signed prefix | Durable replay fencing, trusted time or global completeness |
| Review/freshness | Explicit not_evaluated / unknown | Never import or infer approval |

The incoming B.2 envelope remains unverified. A separate local verification receipt records dimensions. A valid signature may accompany mismatched or unavailable bytes, a revoked key or an unadmitted source; preserve each outcome. Never produce a combined compliance score or unconditional `verified` flag.

## 2. Wire contracts and cryptography

[provenance.schema.json](provenance.schema.json) is a closed Draft 2020-12 schema; resolve the B.2 URN locally. [reference.py](reference.py) uses the actual B.2 validator/canonical codec and [verify_signature.cjs](verify_signature.cjs) uses Node's built-in Ed25519 verifier. The reference uses the pinned PyNaCl/libsodium point-admission checks before the Node verification backend. No custom signature algorithm or network lookup. The reference entry points take local data explicitly; source references are not paths or URLs to fetch.

- `rc-provenance-policy-v1`: exact expected local scope, policy ID/revision, up to 32 key admissions; the caller must pin the expected policy digest independently of the untrusted envelope. Keys are fixed Ed25519 SubjectPublicKeyInfo DER (44 bytes, lowercase hex; exact OID/encoding). Key ID is SHA-256 of those DER bytes, prefixed sha256:. A key is admitted once per policy for evidence_attestation, one exact B.2 adapter source tuple (kind, namespace, generation, producer ID/version, normalization ID/version), one exact B.1 subject (instance, revision ID/digest), and active/revoked state. Manual/legacy metadata can be checked for integrity, not elevated to an admitted adapter source. This restrictive fixture policy avoids wildcard grants. No live key enrollment or trust roots.
- `rc-evidence-attestation-v1`: scope, exact B.2 record digest, key fingerprint, contiguous local sequence 1–64, previous attestation digest (null only at genesis), 64-byte Ed25519 signature encoded as 128 lowercase hex characters, own digest. Signature input is canonical UTF-8 of `{profile:"RC_EVIDENCE_ATTESTATION_ED25519_V1",attestation:body}` excluding signature_hex and attestation_digest. No algorithm selection, unsigned fallback or implicit policy from the signer.
- `rc-provenance-verification-receipt-v1`: exact record, local context, policy and attestation commitments, independent bytes/signature/policy results, explicit unqualified ordering/review/freshness. It is an unsigned derived local receipt, reproducible by the verifier, not a server receipt or an authorization credential.
- `rc-attestation-sequence-result-v1`: pure classification against an explicitly supplied full prefix and pinned current policy, separate from byte verification. No storage mutation.

Digest domains use B.2's exact canonical UTF-8 encoding, with the respective commitment removed only:
- `RC_PROVENANCE_POLICY_SHA256_V1`: {profile,policy} excluding policy_digest.
- `RC_EVIDENCE_ATTESTATION_SHA256_V1`: {profile,attestation} excluding attestation_digest (includes signature).
- `RC_PROVENANCE_CONTEXT_SHA256_V1`: {profile,context} with caller-provided B.1 documentary context.
- `RC_PROVENANCE_RECEIPT_SHA256_V1`: {profile,receipt} excluding receipt_digest.
- `RC_ATTESTATION_SEQUENCE_RESULT_SHA256_V1`: {profile,result} excluding result_digest.

All inputs use B.2 closed ASCII keys, strict Unicode/JSON/integer rules and bounded canonical encoding. This reference supports at most 128 configuration revisions in the supplied context; larger valid B.1 contexts require a future bounded context-slicing contract. For explicitly supplied raw source and artifact bytes the reference implementation has a separate 8 MiB maximum **per payload**, no automatic fetching, decoding or storage. Missing bytes remain not_supplied. If bytes lack a reported commitment they are uncommitted_bytes (hash calculated, no match asserted). A reported length may be null; when reported it must match as well as the digest. Source and artifact comparisons are independent. Same digest does not prove acquisition from the stated source.

## Reference inspection and verification profile

See [B.7.2 reconciliation](../RC-013B.7.2/README.md) for the closed state-coherence matrix, exact receipt digest inspection and strict RFC 8032 Pure Ed25519 point/scalar admission. The low-level Node signature bridge is not a standalone trust verifier. Internal receipt coherence is not source authentication.

## 3. Local replay, ordering, rotation and review

The sequence classifier validates every supplied signed record and B.2 lineage from genesis under the same current pinned policy. Exact sequence replay is duplicate; another record/signature at that position, reused record digest, reused source-record revision or a fork is conflict. A source record ID maps to one evidence lineage per kind and observation class within the admitted stream. A source-record revision must remain unique across those classifications. A skipped sequence is gap, not evidence that no event occurred. A candidate at the next sequence must bind the previous signed attestation digest and an admissible B.2 revision. Reject corrupt histories and mismatched scope, key, source or subject. At most 64 records per sequence. No trusted ordering between different streams, no claims about absent events, no global deduplication.

Policy is a verifier input, not a signed envelope claim. A revoked key can still have a mathematically valid signature, but current policy rejects it. A changed policy pin requires an explicit new verifier input. Historical policy evaluation is only a comparison against that supplied snapshot; without an admitted trusted clock/revocation log it cannot establish historical authority at acquisition time. Key rotation or changed exact source/subject admission requires a new separately admitted stream; no implied continuity. A new stream in this bounded prototype must also provide genesis of its B.2 evidence lineages; continuation from another stream needs a future explicitly qualified handoff. Key encoding/fingerprint and caller pin do not qualify safe real enrollment or proof of possession.

## 4. Carry-forward custody

[derivation.cjs](derivation.cjs) verifies the complete B.3 bundle: exact original and staged v4 workspaces, both regenerated graphs and the derivation manifest. It recomputes the original preview/confirmation and checks exact target bytes. Return a closed rc-derivation-verification-receipt-v1 local consistency receipt; no new graph authority, storage ledger or persistent writes. A detached target file does not establish derivation, and a forged rehash is not an authenticated transition.

## 5. Production admission remains HOLD

See [TRUST-BOUNDARIES.md](TRUST-BOUNDARIES.md) for future owner-governed admission, transaction/replay, signed review, temporal and storage requirements. Never admit keys or grant review permissions from an incoming record. Preserve raw bytes and local verification receipts only through a separately authorized custody path. The eventual Digital Passport may project these dimensions but must not claim conformity. No trusted receipt time, independent key verification, authoritative human review or freshness determination is implemented in this increment.

## Reproduce

Run the tests with the existing requirements-research.txt virtualenv:

```sh
python3 -m unittest discover -s product/RC-013B.4 -p 'test_*.py' -v
node product/RC-013B.3/test_graph.cjs /tmp/rc-b3-fixture
node product/RC-013B.4/test_derivation.cjs /tmp/rc-b3-fixture /tmp/rc-b4-derivation.json
python3 product/RC-013B.4/test_vectors.py --out /tmp/rc-b4-vectors.json
node product/RC-013B.4/cross_runtime.cjs /tmp/rc-b4-vectors.json
python3 product/RC-013B.4/verify_derivation_receipt.py /tmp/rc-b4-derivation.json
```

All signing keys in the tests are publicly known synthetic test material, never usable as production trust anchors. No real data. CI preserves synthetic receipts and verifies unchanged generated v0.7 HTML and public-output isolation. Actual independent source-owner, adapter, trust-policy and custody admission remain B.6/B.7 and hosted gates.
