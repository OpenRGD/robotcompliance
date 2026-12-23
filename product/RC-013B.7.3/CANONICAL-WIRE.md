# Canonical wire and local schema registry

Normative for the experimental document-only consumer profile; see B.7.2 for successor-specific rules. No hidden implementation dependency for the B.6 receipt profile.

## Encoding

Decode UTF-8 strictly; reject BOM, malformed bytes, unpaired surrogate, duplicate decoded object key, and any key exactly "__proto__", "constructor" or "prototype". All protocol schema field names are fixed ASCII; unknown fields fail closed. Dynamic map keys in the defined workspace/legacy subcontracts follow their own schema; the workspace codec sorts by UTF-16 code units, not locale, and never normalizes. Closed ASCII protocol fields therefore sort identically by byte. Do not normalize NFC/NFD, change case, trim, repair or rewrite accepted data.

Raw JSON whitespace permitted only space, tab, LF, CR outside tokens. Values: object, array, string, null, true, false, integer. Integer grammar -?(0|[1-9][0-9]*), reject -0, fraction, exponent, leading zeros, NaN and infinity; range -(2^53-1)..2^53-1. Booleans are not integers. Preserve arrays in order unless a specific construction rule sorts an array. Canonical encoding is compact JSON: no whitespace between tokens, no BOM, no final newline. Object keys in recursively ascending ASCII order (UTF-16 code-unit order for any legacy non-ASCII map keys). Use literal non-ASCII Unicode scalars, including supplementary-plane characters. Do not escape "/" or HTML characters; do not escape U+2028/U+2029. Escape strings exactly:

| Character | Canonical output escape |
| --- | --- |
| quote | backslash then quote |
| backslash | two backslashes |
| U+0008 | backslash + b |
| U+0009 | backslash + t |
| U+000A | backslash + n |
| U+000C | backslash + f |
| U+000D | backslash + r |
| other U+0000..001F | backslash + u00hh, lowercase hex |
| all other valid scalars | literal UTF-8 |

For an escape, use one U+005C introducer followed by the indicated character(s). Input escapes may be equivalent spellings; canonical comparison is on decoded scalars. A UTF-16 surrogate pair encoded as two JSON escapes is one scalar; a lone surrogate is invalid. No URL/HTML interpretation. Schema/date/text/ID checks are additional to the parser. Identifier and digest regexes match the entire decoded string, not a prefix or the position before a final line terminator. Use full-string semantic checks even when the schema engine has different anchor semantics. The same text restrictions apply when inspecting a detached manifest.

B.2/B.4/B.6 text fields use scalar counts, nonempty, no leading/trailing U+0020 and no C0/C1 controls or DEL (U+0000..001F and U+007F..009F); B.1 and A-level workspace text uses ECMAScript trim semantics (Unicode WhiteSpace and LineTerminator including FEFF, excluding NEL), nonempty, scalar counts, and no C0/C1 or DEL (same explicit ranges). B.2 date-time is Gregorian year 0001..9999, UTC Z, exactly milliseconds, hour 00..23, minute/second 00..59, valid day/month, no leap second. Document date starts 1900, YYYY-MM-DD. Unknown is explicit null where allowed. Display untrusted text as text, escape in UI and make direction-changing/invisible characters visible when reviewing identifiers; no implicit rewriting. Distinct NFC/NFD remain distinct.

## Bounds

Bounds apply both to raw byte input and compact/preimage output where defined. Count root at depth 0, each value (including objects/arrays) once, not keys. When a canonical commitment uses a profile wrapper, the wrapper is the root of that preimage and its values/bytes are counted within the applicable bound. Reject excess before processing. B.2/B.4 canonical 64 KiB, depth 16, 2,048 values, 32 fields, 128 items; context at most 128 rows for B.4, and same canonical preimage budget. B.6 batch/receipt 1 MiB, depth 16, 20,000 values, 32 fields, 128 items, <=16 records. B.5 2 MiB, depth 16, 100,000 values, 32 fields, 1,000 items, <=256 evidence entries, <=16 supplemental. Graph/v4 4 MiB, depth 32, 250,000 values, 128 fields, 1,024 items; graph <=1,000 nodes, edges and projected envelopes, B.2 lineage <=128. B.1 identity/configuration 512 KiB/1 MiB plus schema collection limits. No truncation. Actual byte payload <=8 MiB each, <=16 MiB aggregate and applicable descriptor caps. V2 reported byte length is metadata, not a transfer allocation. V1 retains reported length cap.

## Hash notation

H(x) = "sha256:" + lowercase SHA-256 hex of canonical UTF-8 JSON x. Raw bytes use SHA-256 directly; don't JSON-encode before hashing. H profile wrappers are objects, not string concatenations; order of keys is canonical. A digest-bearing object's body excludes only its own digest field, except the signature statement excludes both signature_hex and attestation_digest. Arrays retain order, including policy.keys (no sort: a reordering changes policy digest); descriptor_digests and legacy anchor rows sorted by explicit contract. The exact policy pin is caller-supplied. See [CONFORMANCE.md](CONFORMANCE.md) for executable-free preimages.

## Local registry

Resolve schemas entirely offline. Register each document's exact $id; for B.1 schemas without an $id register the following aliases explicitly. All documents are Draft 2020-12.
- https://robotcompliance.eu/specification/identity-v1.schema.json -> B.1B identity.schema.json
- https://robotcompliance.eu/specification/configuration-v1.schema.json -> B.1C configuration.schema.json
- https://robotcompliance.eu/specification/evidence-context-v1.schema.json, workspace-v4.schema.json, derivation-plan-v1.schema.json, technical-index-v2.schema.json -> the corresponding B.7.3 files.
- Existing B.2/B.3/B.4/B.5/B.6 and B.6 v2 $id values are retained as local identifiers. They are not claims of globally registered URN namespaces or network endpoints. Do not fetch them. New identifiers are HTTPS names under the project domain, not promises of a served endpoint.

Historical types containing OpenRGD or Console names identify reported provenance or a specific already-versioned digest domain; they grant no special verification privileges. For external systems use external_adapter and the declared namespace. Both native and external claims obey the same independent binding, descriptor, cryptographic and policy gates. No proprietary runtime dependency. Preserve old wire labels for compatibility, not vendor preference. New source-kind/identifier changes need an explicit version.

Unknown schema version or unsupported field is rejected, not stripped. v1/v2 batch and receipt profiles are distinct; B.2 record and B.4 attestation remain v1. Existing v1 lineages are never rehashed into v2 IDs; successor continuation uses exact genesis pin. No implicit migrations between wire versions, configurations or scopes.