# RC-013B.1C — Immutable Configuration Revisions & Integrity Model

**Offline functional candidate, 20 December 2026.** On accepted B.1B, main `4cbe63f369d9dfe339cdf13fc4c408748703f8f5`. Reuse the existing identity model without mutation. No database, IAM, robot/runtime access, upload or production feature.

## Model

`configuration.js` is a dependency-free UMD library using platform Web Crypto (Node's webcrypto or browser secure context; fails closed when unavailable). `configuration.schema.json` is the closed structural schema; always use the async semantic validator as well. Existing identity scope/link/source schema definitions are embedded exactly and checked for parity in CI. The synthetic fixture uses B.1B identities and four configuration revisions.

Each immutable documentary record commits its local revision ID, exact instance/model binding, declared instance kind, observation class, predecessor ID and digest, reported capture time (canonical UTC milliseconds or null), opaque capture reference, coverage, typed external commitments and copies of explicitly selected B.1B source references. Model links can contextualize a unit; links to other units/models are refused. Reported observation or simulation needs a source link for the exact instance, but does **not** verify the source, observation or hardware. Unknown instances may have declared records; physical observations cannot be attached to a simulated/unknown instance. An explicit selected revision per instance is a mutable documentary pointer, never runtime activation. Adding a revision does not move it.

Three independent append-only streams per instance: declared instance, reported physical observation, simulation (allowed according to declared instance kind). Each stream starts with null predecessor and extends the exact preceding ID + digest. No silent branching, overwrite or deletion in this API. Conflicting declarations and observations remain available; comparison reports per-category coverage changes, differing/missing values and changed source context as review candidates only. It never determines truth, risk, conformity or physical state. A historical selection is not a robot rollback.

Six coverage categories: hardware, software, firmware, parameters, bindings/calibration, context/sources. `known` means values supplied in the selected documentary inventory, **not completeness or verification**; `partial` allows unknown values; `unknown` and `not_collected` have no entries. Text values remain as reported, not normalized measurement quantities or a full configuration DSL. Keys unique within category. Source references are opaque, not fetched.

## Typed integrity commitments

| Kind | Interpretation |
| --- | --- |
| archive_sha256 | Reported hash of exact original archive bytes |
| openrgd_source_tree_sha256_v1 | Reported OpenRGD canonical source-tree root under its existing profile |
| artifact_sha256 | Reported hash of named external artifact bytes |
| source_receipt_sha256 | Reported hash of named source receipt bytes |
| snapshot_digest | Locally recomputed RC documentary snapshot hash (not an external commitment type) |

External digests can be null; no external bytes are fetched or validated, and a matching digest string across different kinds never implies equivalence. No hash constitutes a signature, approval or identity proof. Existing source revision and archive/tree digest semantics stay with their owners.

Snapshot profile `RC_CONFIG_SNAPSHOT_SHA256_V1`: SHA-256 of compact UTF-8 JSON with recursively sorted object keys (fixed ASCII field names), ordered arrays, exact JSON string escaping, nulls, no numbers/booleans in digest preimage, no Unicode normalization, and invalid Unicode/control text refused. Envelope contains profile, version, meaning, exact local scope and revision body **excluding only snapshot_digest**. The parent digest is included. Result is lowercase `sha256:<64 hex>`. Selection pointers are outside revision commitments. The fixed fixture is independently reproduced in Python using hashlib and sorted compact JSON; Node tests compare the Web Crypto hash to node:crypto. B.1B labels may change without invalidating revisions; a changed bound model/kind or source-link content fails closed against current B.1B state. B.1B does not yet support link reassignment or revocation; later owner-qualified historical retention must distinguish recorded source copies from current access.

## Limits and authority

200 revisions, 32 entries per category/revision, 16 source references and 32 external commitments per revision, 200 selections, 1 MiB compact canonical UTF-8 state. Operations validate a fresh normalized snapshot and recompute previous revision commitments, return new state and do not mutate inputs. This is application-level append-only behavior and corruption detection, **not** tamper-proof storage: a party controlling the entire file can rewrite and rehash history or omit an unselected tail/stream. No durable external anchor, trusted clock, signing, concurrency persistence or authorization here. Parsed local JSON only; raw import, receipt/replay, atomic persistence and portability are separate gates.

## Tests

```sh
node product/RC-013B.1C/test_configuration.cjs
python -m unittest discover -s product/RC-013B.1C -p 'test_schema.py' -v
```

Tests cover CFG-01–06 in the bounded offline scope, chain linkage, digest/coverage rules, conflicting observations, exact local source references, selection and copy semantics, negative bounds and golden vectors. Not tests of real robot identity or installed firmware, safety, RLS or regulatory approval. B.1D will handle portable versioned envelopes, legacy import, preview/confirmation, idempotency, collision and raw parser limits. B.1E and A.3A remain dependent on actual acceptance; A.2/A.3B and source-owner admission are required for hosted persistence or live native links.
