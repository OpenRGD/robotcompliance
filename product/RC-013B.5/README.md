# RC-013B.5 — Robot Digital Passport

**Experimental source-code candidate · 22 December 2026.** B.4 baseline `f25f0f7412f2cee08186c9bd49f0db8a19417c95`. This is a private documentary reference manifest, not an official product passport, certification, verified robot identity, public directory or authority. No public release, application integration, production, IAM/database or robot-runtime admission. A.8 remains separate.

## 1. Exact selection and stable local identity

The `rc-robot-digital-passport-v1` schema is a closed JSON Schema Draft 2020-12 with locally resolved B.2/B.3/B.4 definitions. No network resolution. A caller supplies the expected organization/project, instance ID, configuration revision ID and exact configuration digest, plus the expected workspace digest. There is no implicit latest/selected revision and no scope inferred from an incoming passport. The source must be a validated v4 workspace; the B.3 graph and the technical index v2 are recomputed from it.

The deterministic passport_id is a scoped local identity reference, not a global ID or authorization token. It persists across configuration snapshots within that scope/instance. The passport_digest identifies an exact manifest; no invented globally ordered passport revision, issuer time or automatic update. A new workspace snapshot, configuration or verification policy yields a separately committed manifest if its projection changes. Historical snapshots remain reproducible with their original inputs; neither a stored manifest nor a source-reported clock proves current physical state.

## 2. Contents and data minimization

| Part | Source / meaning |
| --- | --- |
| Identity | Declared instance ID/kind and optional model ID; exact original identity-record commitments. No serial numbers, model/instance names or source endpoint hints. |
| Configuration | B.1 revision ID/digest, stream class, head/superseded position, selected flag, predecessor reference/digest and six coverage states. No raw parameter values. |
| Source commitments | Exact v4 snapshot, full B.3 graph, v2 technical index, B.1 documentary context, optional independently pinned B.4 policy digest. |
| Inventory | All seven types of B.3 nodes belonging to the selected configuration and all intra-configuration edges, including historical and withdrawn events. Previous-configuration edges outside the slice are represented through the predecessor reference. Original edge reasons are omitted; edge_digest references the original, not the redacted projection. No truncation. |
| Requirement summary | Exact requirement heads and current proposed evidence IDs plus historical and withdrawal counts. No legal coverage or compliance percentage. |
| Technical index | Exact index digest, count and category counts; no document titles or original contents. |
| Evidence entries | B.2 lineage/version references, record digests, collection state, source/observation kind, historical position and recomputed B.4 verification receipt. |
| Review/freshness/completeness | not_evaluated / unknown / not_evaluated; never inferred from a hash, link, count or source kind. |

The full workspace and raw evidence bodies are not embedded. No raw artifact/source bytes, signatures, public/private keys, document references, free-text notes or association reasons are embedded. IDs, digest values, source context and metadata can nevertheless be sensitive or linkable; private by default, not anonymous or suitable for unrestricted public sharing. Export only through separately authorized custody. No portal/CMS/public discovery route.

## 3. Supplementary exchange candidates

Optional API input (not a v4 migration) supports up to 16 B.2 envelopes from external_adapter or openrgd_adapter with the exact selected subject. Each case contains the original record, optional attestation, explicitly supplied raw-source bytes and artifact bytes (or null). Caller supplies policy and independently expected policy digest separately. Validate full B.2 lineages from genesis; reject duplicate source revision, changed lineage identity, scope/configuration mismatch and collisions with existing workspace evidence lineage IDs. These checks are bounded to supplied records, not global deduplication. No durable intake.

Each supplemental record is explicitly an `unassociated_exchange_candidate`. It never adds a requirement/risk/document edge or affects the local requirement inventory. B.4 independently recomputes integrity, signature and policy outcomes; invalid/missing bytes and revoked/unknown keys remain visible as separate states. Ordering is deliberately not evaluated in B.5 (B.4 sequence qualification needs a separately admitted full stream). No reviewer authority, freshness, custody or actual source-owner authentication is inferred from local policy matching. The v4 projection remains assertion-only and never upgrades unknown legacy digest scopes.

## Successor exchange compatibility

The supplemental source-lineage partition includes record kind and observation class; distinct classifications require distinct source-record revisions. The reference inspector also checks B.4 receipt state coherence. See [B.7.2 reconciliation](../RC-013B.7.2/README.md). Existing passport wire fields and valid commitments are unchanged.

## 4. Verification

`passport.py` exposes build_passport, decode_manifest and verify_passport. The Node source-view helper calls the existing actual B.1/v4/B.3 validators and index builder; the Python projection calls the actual B.2 and B.4 reference validators. No replacement graph, schema or cryptographic algorithm. The source view is a local helper, not a trusted external ABI.

- Standalone inspection: strict bounded JSON, closed schema, internal digest, reference/lineage/inventory coherence. A fully rehashed fabrication may be internally consistent. Never report origin verification from this operation.
- Exact local reproduction: caller supplies the original workspace bytes, independent scope/config/workspace pins and identical supplemental records, bytes, attestations and policy pin. Regenerate everything and compare canonical bytes. This establishes exact local projection, not authenticity of the source, trusted receipt time or legal authority.
- B.3 derivation manifest remains a separate bundle; a passport for a staged derived workspace is not a derivation custody receipt. Use B.4 verifyBundle on the complete original and staged bundle when required.

Canonical UTF-8 sorted ASCII property names, exact Unicode scalar strings, no float/exponent/negative-zero, compact JSON. B.2 reader rules, with aggregate bounds of 2 MiB, 100,000 nodes, 1,000 items per array and existing depth/field limits. At most 256 evidence entries, 16 supplemental records, 8 MiB per supplied byte payload and 16 MiB aggregate supplied bytes. B.3 projection bounds and B.4 context bound (128 revisions) still apply; refuse excess instead of truncating. No remote lookup, storage or action.

Digest profiles:
- passport_id = SHA-256 canonical {profile:"RC_PASSPORT_LOCAL_ID_SHA256_V1",identity:{scope,instance_id}}.
- Identity record digest = SHA-256 canonical {profile:"RC_PASSPORT_IDENTITY_RECORD_SHA256_V1",scope,kind,record} of the original B.1 record.
- passport_digest = SHA-256 canonical {profile:"RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1",passport:body} excluding only passport_digest. All hashes use sha256: prefix. Prior B.2/B.3/B.4 and v4 digest profiles are unchanged.

## 5. Local commands

The CLI accepts existing v4 snapshots only; the supplemental API is qualified by synthetic fixtures, not a live importer. Use the existing requirements-research.txt virtualenv plus Node. Supply the actual explicit values of all six selection/pin arguments. Example structure:

```sh
python3 product/RC-013B.5/cli.py build --workspace ./workspace.json --organization YOUR_ORG --project YOUR_PROJECT --instance YOUR_INSTANCE --revision YOUR_REVISION --configuration-digest YOUR_CONFIG_DIGEST --workspace-digest YOUR_WORKSPACE_DIGEST --out ./passport.json
python3 product/RC-013B.5/cli.py inspect --passport ./passport.json
python3 product/RC-013B.5/cli.py verify --workspace ./workspace.json --organization YOUR_ORG --project YOUR_PROJECT --instance YOUR_INSTANCE --revision YOUR_REVISION --configuration-digest YOUR_CONFIG_DIGEST --workspace-digest YOUR_WORKSPACE_DIGEST --passport ./passport.json
```

All files local; build refuses overwrite. Keep the exact original backup and verification input bundle. The CLI's verify command cannot reproduce supplemental cases (use the explicit Python API). It does not publish or sign a passport.

## 6. Qualification and next gates

```sh
node product/RC-013B.3/test_graph.cjs /tmp/rc-b3-fixture
mkdir /tmp/rc-b4-fixture
python3 product/RC-013B.4/test_vectors.py --out /tmp/rc-b4-fixture/vectors.json
python3 product/RC-013B.5/test_passport.py --b3 /tmp/rc-b3-fixture --b4 /tmp/rc-b4-fixture --out /tmp/rc-b5-fixture
node product/RC-013B.5/cross_runtime.cjs /tmp/rc-b3-fixture /tmp/rc-b4-fixture /tmp/rc-b5-fixture
```

Acceptance covers historical and derived configuration passports, separate synthetic signed exchange evidence with a mismatch, unsigned external and simulation candidates, exact source reproduction, scope/selection/digest tampering, replay/lineage rejection, absence of inherited links, and private-field exclusion. CI preserves synthetic vectors, compares canonical bytes and verifies the unchanged v0.7 HTML/public output. No actual reviewer or industrial source qualified. B.6 must provide a neutral adapter SDK with bounded intake and explicit capabilities; B.7 independent interoperability and source-owner review remain required. Do not equate this local documentary manifest with any legally mandated digital product passport.
