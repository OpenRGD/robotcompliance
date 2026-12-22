#!/usr/bin/env python3
"""Verify no experimental passport in either released output; preserve v0.7 HTML."""
import argparse
import hashlib
import json
from pathlib import Path
MARKERS=(b"rc-robot-digital-passport-v1",b"DOCUMENTARY_PASSPORT_NOT_CONFORMITY",
         b"RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1",b"PRIVATE_PASSPORT_FIXTURE_NOTE",
         b"rc-passport-local-source-view-v1")
EXPECTED="d9c92afe103aef4bec753e3a9fbc29bffe2f89a1df718b6b170fd4a00fef1779"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--public-output",type=Path,required=True)
    p.add_argument("--offline-html",type=Path,required=True)
    a=p.parse_args()
    files=sorted(x for x in a.public_output.rglob("*") if x.is_file())
    assert files and (a.public_output/"sitemap.xml").is_file()
    for path in files+[a.offline_html]:
        data=path.read_bytes()
        assert not any(m in data for m in MARKERS),path.name
    sha=hashlib.sha256(a.offline_html.read_bytes()).hexdigest()
    assert sha==EXPECTED,"B.5 changes accepted offline HTML"
    print("RC-013B.5 ISOLATION",json.dumps({"status":"PASS","public_files_checked":len(files),"offline_html_sha256":sha,
          "meaning":"EXPERIMENTAL_PASSPORT_NOT_IN_RELEASE_OUTPUT"}))
if __name__=="__main__":
    main()
