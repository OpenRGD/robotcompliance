# Conformance material

First-party examples, separate from independent challenge inputs. Use them to debug canonical encoding and commitment domains, not as evidence of independent implementation. The generated conformance artifact contains exact canonical preimage UTF-8 strings, expected SHA-256 and derived IDs, raw byte hex examples, Pure Ed25519 statement/key/signature, valid encoding examples and negative parser cases. Covers 28 named SHA-256 profiles from B.1–B.6/B.7.2, plus raw-byte hashes and signature verification. Source preimages come from existing synthetic CI fixtures; no real user data, private review report or new challenge solution. Model and legacy-source digests use raw/canonical SHA-256 as documented; legacy normalization is not independently qualified by this suite. Context, workspace, derivation and technical index schemas are exercised on actual exports.

Reproduce with existing research environment and synthetic B.3, B.4, B.5, B.6 and B.7.2 output directories:

```sh
python3 product/RC-013B.7.3/conformance.py --b3 /tmp/rc-b3-fixture --b4 /tmp/rc-b4-fixture --b5 /tmp/rc-b5-fixture --b6 /tmp/rc-b6-fixture --b72 /tmp/rc-b72-fixture --out /tmp/rc-b73-vectors
node product/RC-013B.7.3/cross_runtime.cjs /tmp/rc-b73-vectors/conformance-vectors.json
```

The Python and Node checks reproduce commitments and canonical bytes; they do not represent an independent consumer implementation. For B.7.4 supply fresh producer reports and expected source descriptor fields, no expected descriptor JSON, batch, policy or consumer inputs until producer outputs fixed; supply a distinct new consumer challenge with actual pinned context/workspace, descriptor/policy/legacy pins, raw bytes and produced envelopes/attestations, but no expected receipts or passport until consumer outputs fixed. Consumer must independently reproduce B.6 v2 receipt and B.5 private passport for the documented non-legacy profile, with negative cases, and return source/toolchain/input/output hashes before reference comparison. Retest both original lineage and version-evolution rules. Keep independent outputs and review private until explicitly approved. No final freeze without actual retest and owner decision.
