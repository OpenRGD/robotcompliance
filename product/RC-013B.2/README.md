# RC-013B.2 — Versioned Evidence Schema

**Experimental specification candidate, 2026-12-22.** B.1 identity/configuration and A.1 evidence architecture are the basis; no live adapter, workspace v5, hosted ingestion, normative standard or regulatory approval. B.2 proceeds independently of the A.8 release-admission gate. All examples are synthetic. Public source-code availability does not admit production use.

## Contract

- [evidence.schema.json](evidence.schema.json): closed JSON Schema Draft 2020-12, URN identifier, no remote resolver needed.
- [fixture-bodies.json](fixture-bodies.json): five deterministic, unsealed, synthetic input bodies, bound to the B.1 fixture. Generate sealed examples with the reference tests; the bodies are not valid wire envelopes until sealed.
- [reference.py](reference.py): bounded UTF-8/JSON decoding, schema and Gregorian date checks, canonical commitment, context binding and single-lineage classification.
- [context.cjs](context.cjs): read-only context projection from the existing B.1 validators, requiring an independently supplied expected local scope. No new robot registry.
- [cross_runtime.cjs](cross_runtime.cjs): reproduce generated canonical record bytes/digests with the existing JS codec and bind the actual B.1 fixture context.

## Identity and versioning

An envelope uses `schema_version: rc-evidence-envelope-v1`, `meaning: UNVERIFIED_DOCUMENTARY_EVIDENCE_ONLY`, local organization/project scope, stable evidence ID, positive contiguous revision (1–128 in this prototype), and exact previous record digest (null only at revision 1). The subject is a robot instance plus exact configuration revision ID and B.1 configuration digest. A new configuration or observation class requires a new evidence lineage, not implicit carry-forward. A.4 legacy evidence record IDs are not globally unique.

Producer/source identity is separate from the robot identity. Source kind, namespace, generation, producer ID and source-local record ID define a declared source tuple; all remain stable within a lineage. Producer version, source record revision and normalization ID/version identify the declared interpretation. Non-manual producers must provide generation, version, record revision and normalization metadata. A source kind or namespace is never an authority credential or proof of native integration. A legacy import is always an assertion and does not attest original archive availability; exact archive/legacy ID qualification is deferred to the workspace projection.

Observation class is `assertion`, `reported_observation` or `simulation`. Assertions can describe any bound documentary configuration; reported observations require the B.1 reported-observation stream of a declared physical instance; simulation requires the simulated stream of a declared simulated instance. No claim of physical verification or simulation-to-real transfer. Time is unknown (null value and uncertainty) or source-reported canonical UTC milliseconds with nullable reported uncertainty. No received-at, trusted ordering, freshness, latency or review is inferred. A source-reported time is not a trusted clock.

Collection states: to_collect, reported_collected, unknown, unavailable. Artifact metadata is optional. References are opaque text, never fetched, and reported raw-byte commitments may be present even when bytes are unavailable. A missing byte length is explicit null. No received/verified/approved state, signatures, bytes, access tokens, executable actions, server receipts or regulatory judgments may appear in an incoming envelope. Separate verification, custody, review, applicability and freshness outcomes are future owner-controlled resources (B.3/B.4 and hosted admission).

## Canonical encoding and bounded intake

Maximum raw/encoded envelope: 64 KiB, depth 16 (root depth 0), 2,048 value nodes, 32 fields/object, 128 items/array. The schema contains no array fields. Strict UTF-8, no BOM, no unpaired surrogate, duplicate decoded object key or prototype-sensitive key. Integers only, safe range ±(2^53−1); reject exponent/fraction spellings, negative zero and non-JSON constants. Exact Unicode scalar strings without normalization. Closed ASCII property names, sorted lexicographically, ordered arrays where used by the codec, compact JSON, UTF-8, standard JSON escaping, no ASCII escaping of non-ASCII characters. Text fields are nonempty, reject leading/trailing ASCII space (U+0020) and reject C0/C1 controls. Other Unicode scalars are preserved, not silently normalized. Date-time is actual Gregorian year 0001–9999 UTC with milliseconds, no leap seconds.

`record_digest = "sha256:" + SHA256(UTF8(canonical({"profile":"RC_EVIDENCE_RECORD_SHA256_V1","record":body})))` where body excludes only record_digest. The raw source and artifact commitment profile `RC_RAW_BYTES_SHA256_V1` refers to raw reported bytes, not this canonical record or B.1 snapshot. These digest domains are not interchangeable. The record commitment checks internal coherence, not authenticity or original-byte custody. An attacker can rehash a fabricated record.

Schema validation alone cannot prove exact context or digest. The reference validator checks both schema and commitment; context binding requires an independently supplied expected scope and B.1 context projection. The projection is local documentary data, not a verified tenant or source identity. Never accept a scope from the incoming envelope as authorization.

## Successor exchange profile

The B.2 envelope and digest are unchanged. The experimental B.6 v2 exchange profile supports versioned descriptors and separate lineage identities for kind and observation class; see [B.7.2 reconciliation](../RC-013B.7.2/README.md). Canonical UTC hours are explicitly 00–23 in all reference runtimes.

## Revision and compatibility policy

Validate the whole bounded single-lineage history from genesis. A candidate matching an existing revision exactly is duplicate; another internally valid record at the same revision is conflict; a new contiguous revision must bind the predecessor digest and preserve scope, evidence ID, exact subject, kind, observation class and source tuple. No overwrite, automatic merge, rebind or cross-lineage source deduplication. Classification is a pure operation, not a durable acceptance receipt, global replay defense or transaction. Server-side scope and multi-lineage replay controls remain required.

Readers fail closed on unknown wire version or unsupported fields. New fields or semantic changes require an explicit successor wire version and reviewed conversion; preserve the original bytes/digest and do not silently rehash a prior envelope into a new identity. No compatibility guarantee for hypothetical future versions. Workspace v1–v4 and technical-index v2 remain untouched. Existing document/risk/requirement relationships and carry-forward are B.3; trusted provenance, signature policies and intake custody are B.4. No duplicate CMS or operational registry.

See [Workspace interoperability crosswalk](WORKSPACE-CROSSWALK.md) for the future explicit projection of v4 records. No absence of a record is evidence of absence of an event. Declaration context revision binding will be specified when a versioned declaration resource exists.

## Run

```sh
python3 -m pip install -r requirements-research.txt
python3 -m unittest discover -s product/RC-013B.2 -p 'test_*.py' -v
node product/RC-013B.2/context.cjs product/RC-013B.1B/fixture.json product/RC-013B.1C/fixture.json fixture-org-a fixture-project-a > /tmp/rc-evidence-context.json
python3 product/RC-013B.2/reference.py fixtures --context /tmp/rc-evidence-context.json --out /tmp/rc-evidence-vectors.json
node product/RC-013B.2/cross_runtime.cjs /tmp/rc-evidence-vectors.json
```

All qualification is synthetic and source-code only. No official standard, legal advice, physical/operational safety or hosted authorization. Independent adapter interoperability remains a later B.6/B.7 gate.
