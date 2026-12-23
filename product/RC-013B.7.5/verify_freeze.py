#!/usr/bin/env python3
"""Check exact historical freeze and build documentation-only distribution."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE="e9f0729d756f04938196819c81c1c908e0623b03"
TREE="75e1573dd492f901e980ba63b93141f734179c35"

def git(*args):
    return subprocess.run(["git",*args],cwd=ROOT,check=True,capture_output=True,timeout=60).stdout
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def manifest_check():
    raw=(HERE/"FREEZE-MANIFEST.json").read_bytes()
    m=json.loads(raw)
    assert m["baseline_commit"]==BASE and m["baseline_tree"]==TREE
    assert git("rev-parse",BASE+"^{tree}").decode().strip()==TREE
    rows={r["path"]:r for r in m["files"]}
    assert len(rows)==len(m["files"])
    previous=json.loads(git("show",BASE+":product/RC-013B.7.2/RECONCILIATION-MANIFEST.json"))
    historical=set(git("ls-tree","-r","--name-only",BASE).decode().splitlines())
    selected={p for p in historical if p.startswith("product/RC-013B.")}|{r["path"] for r in previous["files"]}|{
        "product/RC-013A.4/README.md","product/RC-013A.5/README.md","product/RC-013A.6/README.md","product/RC-013A.7.1/README.md",
        "LICENSE.md","LICENSES/MIT.txt","LICENSES/CC-BY-4.0.md","LICENSES/file-licenses.json"}
    assert selected==set(rows)
    tracked=set(git("ls-files","-z").decode().split("\0"))
    assert {p for p in tracked if p.startswith("product/RC-013B.") and not p.startswith("product/RC-013B.7.5/")}=={p for p in rows if p.startswith("product/RC-013B.")}
    old_license={x["path"]:x["spdx"] for x in json.loads(git("show",BASE+":LICENSES/file-licenses.json"))["files"]}
    current_license={x["path"]:x["spdx"] for x in json.loads((ROOT/"LICENSES/file-licenses.json").read_bytes())["files"]}
    assert all(current_license.get(p)==v for p,v in old_license.items())
    for path,row in rows.items():
        historical_bytes=git("show",BASE+":"+path)
        assert len(historical_bytes)==row["bytes"] and blob(historical_bytes)==row["git_blob_sha1"],path
        f=ROOT/path
        assert f.is_file() and not f.is_symlink() and row["license"]==old_license.get(path),path
        if path!="LICENSES/file-licenses.json":assert f.read_bytes()==historical_bytes,path
    assert m["specification_paths"]==sorted(set(m["specification_paths"]))
    assert all(p in rows and old_license.get(p)==("MIT" if p.endswith(".schema.json") else "CC-BY-4.0") for p in m["specification_paths"])
    return m,raw
def build(spec,out,m,raw):
    checks={}
    for line in (spec/"SHA256SUMS.txt").read_text().splitlines():
        digest,name=line.split("  ",1);assert name not in checks
        checks[name]=digest
    supplied={f.relative_to(spec).as_posix() for f in spec.rglob("*") if f.is_file() and f!=spec/"SHA256SUMS.txt"}
    expected=set(m["specification_paths"])|{"LICENSE.md","LICENSES/MIT.txt","LICENSES/CC-BY-4.0.md","LICENSES/file-licenses.json","START.md"}
    assert supplied==set(checks)==expected
    for p,d in checks.items():
        f=spec/p;assert not f.is_symlink() and sha(f.read_bytes())==d,p
        if p!="START.md":assert f.read_bytes()==(ROOT/p).read_bytes(),p
    out.mkdir(exist_ok=False)
    def write(path,data):
        f=out/path;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as stream:stream.write(data)
    for p in sorted(supplied-{"START.md"}):write(p,(spec/p).read_bytes())
    # Historical license inventory exactly as committed in the freeze baseline.
    write("LICENSES/frozen-inventory.json",git("show",BASE+":LICENSES/file-licenses.json"))
    for name in ("README.md","CUSTODY.md"):write("product/RC-013B.7.5/"+name,(HERE/name).read_bytes())
    write("product/RC-013B.7.5/FREEZE-MANIFEST.json",raw)
    write("START.md",b"# RobotCompliance Experimental Specification v0.8.0\n\nRead product/RC-013B.7.5/README.md for the exact scope and effective admission decision, then product/RC-013B.7.3/README.md. Historical candidate documents describe their original phases. No application release, certification, public passport or real source admission. Verify SHA256SUMS.txt; see LICENSE.md and file inventory. First-party conformance examples are separate.\n")
    files=sorted(f for f in out.rglob("*") if f.is_file())
    assert all(f.suffix in (".md",".json",".txt") for f in files)
    sums="".join(sha(f.read_bytes())+"  "+f.relative_to(out).as_posix()+"\n" for f in files)
    write("SHA256SUMS.txt",sums.encode())
    for line in sums.splitlines():
        digest,p=line.split("  ",1);assert sha((out/p).read_bytes())==digest
    return len(files)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    m,raw=manifest_check();count=build(a.spec,a.out,m,raw)
    print("RC-013B.7.5 FREEZE",json.dumps({"status":"PASS","specification_version":m["specification_version"],"baseline_commit":BASE,"frozen_paths":len(m["files"]),"specification_paths":len(m["specification_paths"]),"checksum_files":count,"meaning":"SCOPED_EXPERIMENTAL_SPECIFICATION_CUSTODY_ONLY","original_toolchain":"NOT_EXECUTED","live_and_hosted":"NOT_QUALIFIED"}))
if __name__=="__main__":main()
