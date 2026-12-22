# RC-013B.7 — Interoperability Acceptance & Specification Freeze

**Freeze candidate · 22 December 2026 · Independent acceptance NOT EXECUTED.**

Baseline main `0233659dc8f673ee92af76189089d61ad5e682ef`, tree `a2d2a40cb1b288528a2d2a052479a2d070392852`. B.6 PR #47 accepted by exact CI 51025521983 (19 Python checks, standalone vendor and signed fixture vectors, both jobs PASS). This milestone introduces only candidate custody, conformance challenge inputs, consumer acceptance and first-party rehearsal. No B.1–B.6 implementation or wire changes, application v5, public release, new registry, IAM/database or robot-runtime admission. A.8 remains separate.

## 1. Candidate freeze

[FREEZE-MANIFEST.json](FREEZE-MANIFEST.json) enumerates 83 exact Git blobs and byte sizes of B.1–B.6, frozen legacy contract and direct A-level documentary/test dependencies. Nineteen documentation/schema files are marked for the independent challenge pack. The manifest is not a trusted signature or a freeze of the whole repository. Preserve its exact candidate commit externally. freeze.py checks the tracked path set, raw Git blob hashes and byte counts in the current checkout; adding/removing/changing these files fails the candidate guard. If a necessary correction is identified, explicitly revise the candidate baseline and repeat affected qualification; never silently refresh the manifest to mask drift.

The existing canonical B.1–B.6 wire versions and v4 reader remain unchanged. The freeze is experimental; unknown fields/versions fail closed. Migration, version compatibility and deliberate limitations in the prior contracts remain in force. No claim of an adopted industry or normative standard.

## 2. Independent producer challenge

[challenge/CHALLENGE.md](challenge/CHALLENGE.md) defines a new source format and deterministic mapping of three synthetic reports, two evidence lineages and one exact artifact. All three records are to be signed using the publicly known fixture-b test seed and B.4's Ed25519 statement; preserve Unicode scalars, original raw byte lengths and SHA-256. Canonical batch sorting is not signed sequence order. Do not copy a reference vector or inspect our producer or implementation before creating the independent outputs.

CI produces two separate artifacts:
- rc-013b7-documentation-only-challenge: frozen specifications/schema, challenge and original inputs, pinned synthetic consumer context/descriptor/policy and workspace, SHA256SUMS.txt. No implementation or expected producer outputs.
- rc-013b7-first-party-rehearsal: reference SDK output and receipt. This is for consumer regression and evidence custody, not the independent producer's input. **Do not give this artifact to the independent producer before its outputs are fixed.**

First-party rehearsal qualifies the consumer and negative controls; it cannot establish independent authorship. The independent reviewer must provide source, reproducible commands, toolchain/dependency list and exact input/output hashes from a docs-only phase, plus a separate review report. A different language is encouraged but not mandatory. A second AI implementation is useful independent technical evidence, not independent human certification.

## 3. Pinned reference consumer

Generate the prior synthetic B.5 output using its documented procedure. Then run (existing research virtualenv, Node and checkout):

```sh
python3 product/RC-013B.7/freeze.py --b5 /tmp/rc-b5-fixture --out /tmp/rc-b7-docs-only
python3 product/RC-013B.7/selftest.py --b5 /tmp/rc-b5-fixture --challenge-pack /tmp/rc-b7-docs-only --out /tmp/rc-b7-rehearsal
python3 product/RC-013B.7/consume_challenge.py --b5 /tmp/rc-b5-fixture --submission /path/to/independent-output --out /tmp/rc-b7-independent-consumer
```

Submission directory contains only descriptor.json and batch.json required by the consumer. It never executes submitted code or follows submitted source paths. Recompute descriptor and policy from fixed independent fixture expectations; validate exact mapping, source bytes, B.2 chain and B.4 sequence, then regenerate B.6 receipts and B.5 passport without injecting links. Outputs are local synthetic artifacts. The consumer result explicitly says independent_authorship NOT_EVALUATED: the actual reviewer report and source must separately establish how the outputs were produced. Verify a fresh run and reconcile exact submitted hashes before changing gate status.

## 4. Gate matrix

| Gate | Required evidence | Current status |
| --- | --- | --- |
| B.1–B.6 technical baseline | Exact prior CI and frozen source set | Candidate pinned; B.7 CI required |
| Freeze/package custody | Full path/hash validation, docs-only pack checksums | CI required |
| Reference consumer and negative controls | Rehearsal, separate signed sequence, exact passport | CI required |
| Independent implementation | Docs-only producer source/output provenance, reproducible output and pinned consumer PASS | NOT EXECUTED |
| Specification review | Ambiguities, canonicalization, bounds, authority, replay, privacy, compatibility; classify blockers and retest | NOT EXECUTED |
| v0.8 admission | Explicit owner decision after all applicable gates | HOLD |

Hosted IAM/storage, actual source-owner/key admission, qualified time/review, industrial data, durable replay/receipt, official certification and physical safety remain unqualified. The A.8 offline beta gate remains open separately. Real native OpenRGD integration is C.1 and later; a synthetic native-shaped producer is not a live adapter. Do not publish unresolved vulnerability details or private review reports. Do not expand the frozen functionality to work around an independent test; correct only confirmed specification/implementation defects with a reviewed candidate update.

## 5. Reviewer deliverables

[INDEPENDENT-ACCEPTANCE.md](INDEPENDENT-ACCEPTANCE.md) defines the report contract. Preserve actual independent evidence outside public source unless its publication is explicitly approved. This candidate guard and CI never mark independent acceptance automatically.
