#!/usr/bin/env python3
"""Experimental B.4 contracts and synthetic keys must not ship in either generated surface."""
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_HTML = "d9c92afe103aef4bec753e3a9fbc29bffe2f89a1df718b6b170fd4a00fef1779"
MARKERS = (b"rc-provenance-policy-v1", b"rc-evidence-attestation-v1",
           b"rc-provenance-verification-receipt-v1", b"rc-attestation-sequence-result-v1",
           b"rc-derivation-verification-receipt-v1", b"RC_EVIDENCE_ATTESTATION_ED25519_V1",
           b"rc-provenance-synthetic-vectors-v1", b"TEST-ONLY PUBLICLY KNOWN SEEDS")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-output", type=Path, required=True)
    parser.add_argument("--offline-html", type=Path, required=True)
    args = parser.parse_args()
    files = sorted(p for p in args.public_output.rglob("*") if p.is_file())
    assert files and (args.public_output / "sitemap.xml").is_file()
    for path in files + [args.offline_html]:
        data = path.read_bytes()
        assert not any(m in data for m in MARKERS), path.name
    sha = hashlib.sha256(args.offline_html.read_bytes()).hexdigest()
    assert sha == EXPECTED_HTML, "B.4 changes accepted offline HTML"
    print("RC-013B.4 ISOLATION", json.dumps({"status":"PASS", "public_files_checked": len(files),
          "offline_html_sha256":sha, "meaning":"EXPERIMENTAL_PROVENANCE_NOT_IN_RELEASE_OUTPUT"}))

if __name__ == "__main__":
    main()
