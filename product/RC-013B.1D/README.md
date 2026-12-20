# RC-013B.1D — Portable Workspace & Controlled Import/Export

**Offline functional candidate, 20 December 2026.** Reuse the B.1B identity and B.1C configuration validators, and the original RC-009A Navigator / RC-009B dossier readers. No new auth, database, network, storage service, production routes or robot access.

## Format and authority

`rc-portable-workspace-v1` is a closed JSON envelope: version, meaning, exact local scope, legacy_model_digest, identity, configuration, legacy_imports, snapshot_digest. Original component contracts remain authoritative. Legacy model digest binds the exact pinned Navigator model content. Legacy imports retain raw decoded JSON text and both its text SHA-256 and a normalized dossier SHA-256; old statuses and declarations are unchanged. No conversion into verified evidence, no automatic matching to a robot. Exact original decoded source text can be retrieved from the receipt, subject to future UI access controls. Equivalent legacy dossiers deduplicate by normalized content within this one local scope; the first original text is retained. A package digest commits selected document content, not authority, signatures or legal conformity.

`RC_PORTABLE_WORKSPACE_SHA256_V1` computes SHA-256 of UTF-8 compact recursively key-sorted JSON of `{profile,workspace}`, excluding only snapshot_digest. Ordered arrays, exact string escaping, valid Unicode, safe decimal integers (no -0, floats or exponents), booleans and null. Raw input rejects duplicate decoded keys, prototype keys, malformed JSON, unsupported numbers, invalid Unicode and excess byte/depth/item/field/node limits. API accepts decoded JSON text; file-byte UTF-8 fatal decoding and BOM policy must be applied by A.3A's UI. No automatic file upload, extraction, URL fetch or attachment processing. Export is plaintext and may contain private metadata; do not publish it or use it for telemetry.

## Import protocol

- `empty(scope)` or `assemble(scope,identity,configuration,legacyImports)` produces a sealed normalized offline state. `validate` independently validates scope, submodels, all legacy receipts, model commitment and workspace digest.
- `exportWorkspace(state,scope)` returns compact canonical JSON.
- `previewImport(current,scope,rawText)` validates raw text and current state, returns status, format, reason, before/after counts, legacy record count, input digest, base digest and candidate digest. No mutation.
- `confirmImport(current,scope,rawText,preview,"confirm")` redoes the plan and requires exact preview equality; stale/current/input drift or forged summary is rejected. `"cancel"` returns a validated unchanged state. Caller must pass the actual current state; real browser persistence must enforce a compare-and-swap before replacing it. The preview is not an authentication token.
- Native restore is accepted only when the incoming snapshot is identical or an append-only extension of every identity, revision, selection and legacy list (exact prefix preservation). A fresh empty workspace with the exact source scope can restore the full package. Same-ID divergent values, forks, removals, selection changes and scope mismatch are refused, not silently merged; explicit reconciliation or cross-project remapping is deferred. Scope labels are synthetic/documentary, not tenant authorization. Legacy files without a scope enter only the explicitly selected scope as archived self-reported source text; no cross-tenant deduplication.

Bounds: 4 MiB raw/canonical workspace including preimage, 512 KiB per original legacy text, 1 MiB cumulative legacy source bytes, eight receipts, 32 nesting levels, 250,000 values, 1,024 array items and 128 object fields per collection. Existing stricter submodel limits remain enforced. No trust promotion, operational action or new persistence implied. The immutable-revision chain and workspace digest detect inconsistent data, not a complete attacker-controlled rewrite and rehash. B.1E must qualify the integrated models; A.3A will implement user-visible preview/confirmation and atomic local state replacement. A.2/A.3B still govern actual IAM and private persistence.

## Reproduce

```sh
node product/RC-013B.1D/test_portable.cjs
```

The existing CI runs real B.1B/B.1C and legacy model composition, portable behavior checks and independent node:crypto workspace digest reproduction. Preliminary isolated behavior checks used fixture-only stubs and a noncryptographic test hash; exact integration acceptance is separate.
