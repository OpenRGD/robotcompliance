#!/usr/bin/env python3
"""Build a documentation-only distribution, with exact file licenses and checksums."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def sha(raw):return hashlib.sha256(raw).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--vectors",type=Path,required=True)
    a=p.parse_args()
    inventory=json.loads((ROOT/"LICENSES/file-licenses.json").read_bytes())
    rows=inventory["files"]
    mapping={r["path"]:r["spdx"] for r in rows}
    assert len(mapping)==len(rows)
    tracked=set(subprocess.run(["git","ls-files","-z"],cwd=ROOT,check=True,capture_output=True,timeout=20).stdout.decode().split("\0"))
    for path,license_id in mapping.items():
        f=ROOT/path
        assert path in tracked and f.is_file() and not f.is_symlink()
        assert license_id in ("MIT","CC-BY-4.0")
        assert not path.startswith(("research/","portal/")) and "/legacy-v1/" not in path
    old=json.loads((HERE.parent/"RC-013B.7"/"FREEZE-MANIFEST.json").read_bytes())
    paths=sorted(set(old["specification_paths"])|{
        "product/RC-013B.6/adapter-v2.schema.json",
        "product/RC-013B.7.2/README.md",
        "product/RC-013A.4/README.md","product/RC-013A.5/README.md","product/RC-013A.6/README.md",
        "product/RC-013A.7.1/README.md",
        *[str(f.relative_to(ROOT)) for f in HERE.glob("*.md")],
        *[str(f.relative_to(ROOT)) for f in HERE.glob("*.schema.json")],
    })
    a.out.mkdir(exist_ok=False)
    def write(dest,raw):
        f=a.out/dest
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as stream:stream.write(raw)
    for path in paths:
        assert mapping[path]==("MIT" if path.endswith(".schema.json") else "CC-BY-4.0")
        write(path,(ROOT/path).read_bytes())
    for path in ("LICENSE.md","LICENSES/MIT.txt","LICENSES/CC-BY-4.0.md","LICENSES/file-licenses.json"):
        write(path,(ROOT/path).read_bytes())
    write("START.md",b"# RobotCompliance candidate consumer specification\n\nStart with product/RC-013B.7.3/README.md. This package contains documentation and schemas, no executable implementations, source fixtures, keys or expected challenge outputs. Read LICENSE.md and the exact path inventory. The experimental candidate is not a final specification freeze or a certificate. Conformance vectors are a separate package, not independent evidence.\n")
    files=sorted(f for f in a.out.rglob("*") if f.is_file())
    assert all(f.suffix in (".md",".json",".txt") for f in files)
    assert not any("fixture" in f.name or "vector" in f.name or "receipt" in f.name for f in files)
    write("SHA256SUMS.txt","".join(sha(f.read_bytes())+"  "+f.relative_to(a.out).as_posix()+"\n" for f in files).encode())
    for line in (a.out/"SHA256SUMS.txt").read_text().splitlines():
        digest,name=line.split("  ",1);assert sha((a.out/name).read_bytes())==digest
    # Carry license terms with first-party conformance artifacts, never with independent submissions.
    for name in ("MIT.txt","CC-BY-4.0.md"):
        (a.vectors/name).write_bytes((ROOT/"LICENSES"/name).read_bytes())
    (a.vectors/"LICENSE.md").write_text("Original synthetic conformance examples and machine-readable test vectors: MIT, see MIT.txt. This package is first-party test material only; no real user evidence or independent acceptance. Documentation is CC BY 4.0 where identified.\n",encoding="utf-8")
    print("RC-013B.7.3 PACKAGE",json.dumps({"status":"PASS","specification_files":len(paths),"checksum_files":len(files),
        "licensed_paths":len(mapping),"meaning":"SCOPED_CANDIDATE_CUSTODY_ONLY","independent_consumer":"NOT_EXECUTED"}))
if __name__=="__main__":main()
