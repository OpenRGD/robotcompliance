#!/usr/bin/env python3
"""B.3 candidate isolation and unchanged accepted v0.7 HTML."""
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_HTML = "d9c92afe103aef4bec753e3a9fbc29bffe2f89a1df718b6b170fd4a00fef1779"
MARKERS = (b"rc-requirements-evidence-graph-v1", b"UNVERIFIED_DOCUMENTARY_RELATIONSHIPS_ONLY",
           b"rc-documentary-derivation-plan-v1", b"RC_DOCUMENTARY_GRAPH_SHA256_V1",
           b"RC_DOCUMENTARY_DERIVATION_SHA256_V1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-output", type=Path, required=True)
    parser.add_argument("--offline-html", type=Path, required=True)
    args = parser.parse_args()
    files = sorted(p for p in args.public_output.rglob("*") if p.is_file())
    assert files and (args.public_output / "sitemap.xml").is_file()
    for path in files + [args.offline_html]:
        assert not any(m in path.read_bytes() for m in MARKERS), path.name
    sha = hashlib.sha256(args.offline_html.read_bytes()).hexdigest()
    assert sha == EXPECTED_HTML, "B.3 changes accepted offline HTML"
    print("RC-013B.3 ISOLATION", json.dumps({"status": "PASS", "public_files_checked": len(files),
          "offline_html_sha256": sha, "meaning": "EXPERIMENTAL_GRAPH_NOT_IN_RELEASE_OUTPUT"}))


if __name__ == "__main__":
    main()
