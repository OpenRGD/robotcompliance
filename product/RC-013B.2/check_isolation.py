#!/usr/bin/env python3
"""Check that the experimental B.2 contract is not shipped with either released surface."""
import argparse
import hashlib
import json
from pathlib import Path

MARKERS = (b"rc-evidence-envelope-v1", b"RC_EVIDENCE_RECORD_SHA256_V1",
           b"UNVERIFIED_DOCUMENTARY_EVIDENCE_ONLY",
           b"rc-evidence-vector-receipt-v1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-output", type=Path, required=True)
    parser.add_argument("--offline-html", type=Path, required=True)
    args = parser.parse_args()
    files = sorted(p for p in args.public_output.rglob("*") if p.is_file())
    if not files or not (args.public_output / "sitemap.xml").is_file():
        raise SystemExit("PUBLIC_OUTPUT_MISSING")
    for path in files + [args.offline_html]:
        data = path.read_bytes()
        if any(marker in data for marker in MARKERS):
            raise SystemExit("EXPERIMENTAL_CONTRACT_IN_RELEASE_OUTPUT: " + path.name)
    print("RC-013B.2 ISOLATION", json.dumps({
        "status": "PASS", "public_files_checked": len(files),
        "offline_html_sha256": hashlib.sha256(args.offline_html.read_bytes()).hexdigest(),
        "meaning": "EXPERIMENTAL_CONTRACT_NOT_IN_GENERATED_RELEASE_OUTPUT"
    }))


if __name__ == "__main__":
    main()
