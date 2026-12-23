# Freeze custody and reproduction

The manifest pins the exact reconciled source baseline and identifies the original historical freeze, successor inventory and explicit inspector amendment. All current reference/source files in B.1–B.6, B.7–B.7.4B plus direct A-level dependencies, research requirements and the scoped licensing snapshot are included. The final admission scaffolding is bound to the exact candidate commit.

Run `python3 product/RC-013B.7.5/verify_freeze.py --spec <generated-B.7.3-docs> --out <fresh-directory>` after the existing CI generation steps. The verifier checks the original Git tree, complete frozen path set, raw Git blobs, size and current scoped license mappings. It then builds the documentation-only specification distribution from the already checked documentation inputs, including the final manifest and admission decision. No code, private evidence, real source data or conformance solution is included. Each distributed file has a SHA-256 checksum. First-party CI retains its own conformance and retest receipts separately.

No automatic product release or tag is required for this source-level admission decision. Future amendments must explicitly version the specification and reconcile the independent qualification scope; do not silently repin the manifest.
