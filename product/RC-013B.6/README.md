# RC-013B.6 — Universal Adapter SDK

**Experimental source-code candidate · 22 December 2026.** B.5 baseline `6c1ecf1263bb8c1192a889fa174df62a1dc7921b`. This is a local exchange/verification SDK, not a hosted ingestion service, robot operation API, official standard, or source-owner admission. It leaves the accepted v0.7 HTML, v4 workspace, B.1–B.5 and A.8 release decision unchanged.

## Versioned exchange successor

This document describes the original v1 exchange API. [B.7.2 reconciliation](../RC-013B.7.2/README.md) specifies the experimental v2 batch and receipt, per-record descriptor selection, v2 lineage identity and explicit v1 genesis pins. v1 retains its original single-descriptor and reported-size constraints. Both profiles preserve B.2/B.4 wire records and use coherent local verification results; no actual authority is inherited.

## 1. Architecture-neutral contract

A producer can implement the wire contract independently in any language. The Python reference SDK reuses the actual B.2 envelope validation, B.4 local verification and B.5 passport projection. The standalone Node vendor example imports only standard-library modules; it does not depend on OpenRGD, the SDK, a robot runtime or proprietary services. It is an independently coded fixture producer within this repository, **not an external independent qualification or a real vendor integration**.

Three closed Draft 2020-12 contracts in [adapter.schema.json](adapter.schema.json), locally resolving the existing B.2/B.4 URNs:

| Contract | Meaning |
| --- | --- |
| rc-adapter-descriptor-v1 | Declared source tuple, normalization version, supported evidence/observation kinds, optional signing, byte capabilities and explicit bounds. Only read_only_evidence_export. Not a permission grant. |
| rc-adapter-exchange-batch-v1 | Exact scope, B.1 subject, descriptor digest, full B.2 record lineages from genesis and optional existing B.4 attestations. No payload bytes, authority, receipt or operation instructions. |
| rc-adapter-exchange-receipt-v1 | Recomputed B.4 results per record, exact batch/context/descriptor/policy commitments, sequence not_evaluated, intake not_admitted, custody not_established and review not_evaluated. Unsigned local result, not a durable acceptance receipt. |

The consumer independently pins expected scope, exact robot/configuration (ID and digest), descriptor digest and, when used, the B.4 policy digest. The passport additionally requires the exact v4 workspace digest. A self-declared kind or descriptor cannot authenticate an adapter. No source path, URL, endpoint, credential or command is fetched/executed from data. No runtime connector is implemented.

## 2. Producer SDK

See [sdk.py](sdk.py):

- make_descriptor(source, capabilities): closed declared source tuple (external_adapter or openrgd_adapter), generation, producer version, normalization ID/version, sorted unique supported kinds/classes and bounds.
- make_record(...): construct an exact B.2 envelope with explicit subject/context, declared metadata, optional original source/artifact bytes and optional previous record. Raw commitments are SHA-256 plus actual byte length; absence remains null. Artifact references are opaque. No automatic observation or review claim.
- signing_request(record, key_id, sequence, predecessor) and attach_signature(...): prepare the existing B.4 domain-separated Ed25519 statement for an external signer; attach and mathematically verify its signature. Private keys never enter this SDK. A valid signature is not policy admission.
- make_batch(...): sort by evidence ID and revision, validate full lineages from genesis, scope, exact source tuple, allowed capabilities and optional attestation shape/binding. No auto-merge, implicit correction, or sequence inference.

This bounded producer profile defines a deterministic scoped evidence_id: `"ad-" + first 56 hex characters of SHA256(canonical({profile:"RC_ADAPTER_EVIDENCE_ID_SHA256_V1",identity:{scope,subject,source:{kind,namespace,generation,producer_id},record_id}}))`. The ID is stable across revisions of the same record in the same declared context, not a global ID or an authority token. Changing subject or source generation opens a new lineage. B.2 itself is unchanged; exchange via this SDK profile requires its ID rule. Other valid B.2 IDs may still be handled by the B.2/B.5 APIs separately. The source-record revision remains an opaque string, not a clock.

## 3. Consumer SDK and CLI

verify_exchange validates the descriptor and explicit pins, rejects source/capability/subject mismatch, duplicate or conflicting source revisions and incomplete histories, and independently recomputes B.4 receipt dimensions. Optional explicitly supplied bytes are keyed by exact record_digest and passed separately as raw_source_bytes / artifact_bytes (bytes or null). Unknown/duplicate references or unsupported byte capabilities fail closed. No URL resolution. A declared payload size above the admitted capability bound is rejected even if the bytes are missing. Actual aggregate supplied bytes are bounded. Missing, mismatched and unsigned data remain visible, never promoted. A revoked key may have a valid mathematical signature and rejected provenance.

verify_receipt regenerates the receipt from exact original inputs. project_passport regenerates the B.5 source view from the actual pinned v4 workspace, verifies the exchange against that context, then uses B.5 to project unassociated exchange candidates. The original requirement/risk/documentary inventory and robot ID are unchanged. No new links or approvals; no automatic ingestion into v4.

The CLI supports this local workflow with explicit inputs:

```sh
python3 product/RC-013B.6/cli.py --descriptor ./descriptor.json --batch ./batch.json --workspace ./workspace.json --descriptor-digest YOUR_DESCRIPTOR_DIGEST --organization YOUR_ORG --project YOUR_PROJECT --instance YOUR_INSTANCE --revision YOUR_REVISION --configuration-digest YOUR_CONFIG_DIGEST --workspace-digest YOUR_WORKSPACE_DIGEST --out ./passport-result.json
```

Optional `--raw-source RECORD_DIGEST FILE` and `--artifact RECORD_DIGEST FILE` can be repeated to supply exact local bytes (not inferred paths). Optional `--policy FILE --policy-digest PIN` supplies the independent B.4 policy. Output is a new file, never overwriting the workspace. Keep original input files and verification pins. No files are uploaded.

## 4. Canonical and bounded exchange

Canonical UTF-8 compact sorted ASCII keys and exact Unicode scalar strings; same strict JSON and safe integer rules as B.2. A closed descriptor/batch/receipt is at most 1 MiB, 20,000 nodes, depth 16, 32 fields/object, 128 items/array. Maximum 16 records, 8 MiB per supplied byte payload and 16 MiB aggregate, or smaller declared capability limits. The B.1–B.5 limits remain applicable. No silent truncation. Full B.2 lineages from genesis are required; this first batch profile does not support a continuation cursor or paginated history. Batch order is a canonical transport order, not observed event order. B.4 sequence qualification is separately available with a complete signed prefix; no sequence result is inferred by the exchange or passport.

Digest profiles (sha256: prefix, SHA-256 of canonical UTF-8): RC_ADAPTER_DESCRIPTOR_SHA256_V1 over {profile,descriptor}; RC_ADAPTER_EXCHANGE_BATCH_SHA256_V1 over {profile,batch}; RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V1 over {profile,receipt}; remove only the object's corresponding digest field. B.2 and B.4 profiles are unchanged. Standalone schema/digest inspection is not authentication; even rehashed forged data may be internally consistent. Actual local reproduction requires the independent pins and originals.

## 5. Standalone vendor example

[examples/vendor_adapter.cjs](examples/vendor_adapter.cjs) reads two fixed synthetic JSON test-report files. The example uses explicit operator-supplied B.1 mapping; it does not infer a robot from the vendor label. It normalizes the source-reported readings as an unsigned B.2 lineage, preserves actual source-byte digests and keeps original payloads outside the batch. It can run from a separate directory with only Node and the two fixtures. This fixture-specific reader is not a general hostile-input vendor JSON parser. The SDK consumer uses the strict B.2/B.6 validators. No live vendor source is represented.

```sh
node product/RC-013B.6/examples/vendor_adapter.cjs /tmp/vendor-export fixture-org-a fixture-project-a unit-001 rev-003 sha256:f6f1c468fc07af7a8204651b03a5a5281cf6cc119e8216f38147a285d0e29438
```

The acceptance suite also uses SDK construction and B.4 public test-only signing keys for a second, native-shaped synthetic producer. Both are local fixture workflows. No OpenRGD runtime integration is asserted. Independently authored consumer expectations pin the vendor descriptor.

## 6. Qualification and next gates

```sh
# Use the existing requirements-research.txt virtualenv plus Node.
# Supply fresh synthetic B.5 vectors from its documented test procedure.
python3 product/RC-013B.6/test_sdk.py --b5 /tmp/rc-b5-fixture --out /tmp/rc-b6-fixture
node product/RC-013B.6/cross_runtime.cjs /tmp/rc-b5-fixture /tmp/rc-b6-fixture
```

CI exercises the actual standalone producer, signed SDK path, local CLI, negative cases, exact B.4 verification, B.5 projection and cross-runtime commitments. It preserves synthetic artifacts only and checks that the accepted v0.7 HTML and public output are unaffected. B.7 must independently qualify the specification and non-native producer interoperability, review parser/bounds, source authority, cross-system and failure behavior. Live source-owner/key admission, durable receipt/replay/storage, clock qualification, IAM and hosted operation remain separate. C.1 must qualify an actual read-only native OpenRGD adapter. Do not equate any test result with physical safety or legal conformity.
