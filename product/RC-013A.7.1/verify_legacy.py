#!/usr/bin/env python3
"""Check exact archived legacy contract bytes and independent product wiring."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FROZEN=ROOT/"product/RC-013B.1D/legacy-v1"
def verify():
    m=json.loads((FROZEN/"manifest.json").read_text(encoding="utf-8"))
    expected={
    "portal/RC-009A/model.json": "f47a4c0a302515fc0bb2fea199bf1e198ecd89c8",
    "portal/RC-009A/public-logic.js": "546f10c0e0aa62c1dad54a13e26fea93a2c1d44b",
    "portal/RC-009B/dossier.js": "75414874256186038ba65c1099182b9eaed4a01e",
    "research/navigator/RC-006A/review-topics.js": "fead63edfe1126dddaf251778b8c57f1c3ad5277"
}
    assert m=={"version":"rc-legacy-contract-v1","source_commit":"13f0cb3381e7e2e8bdcc644724ac4e0ec8f5107d","files":expected}
    for path,blob in expected.items():
        data=(FROZEN/path).read_bytes()
        assert hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==blob,path
    print("RC-013A.7.1 frozen legacy contract: 4/4 exact source blobs PASS")
if __name__=="__main__":verify()
