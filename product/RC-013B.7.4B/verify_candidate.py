#!/usr/bin/env python3
"""Verify the frozen successor plus its explicit single-source amendment."""
import hashlib
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE="085a7e17b4c003dbb85cc51f24f65ce836a44957"
def git(*args):
    return subprocess.run(["git",*args],cwd=ROOT,check=True,capture_output=True,timeout=20).stdout
def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def main():
    oldpath="product/RC-013B.7.2/RECONCILIATION-MANIFEST.json"
    oldraw=git("show",BASE+":"+oldpath)
    assert (ROOT/oldpath).read_bytes()==oldraw
    old=json.loads(oldraw)
    assert (ROOT/"product/RC-013B.7/FREEZE-MANIFEST.json").read_bytes()==git("show",BASE+":product/RC-013B.7/FREEZE-MANIFEST.json")
    m=json.loads((HERE/"AMENDMENT.json").read_bytes())
    assert m["baseline_commit"]==BASE and m["status"]=="RECONCILED_CANDIDATE_HOLD"
    rows={r["path"]:r for r in old["files"]}
    assert len(rows)==len(old["files"])==85
    tracked=set(git("ls-files","-z").decode().split("\0"))
    selected={p for p in tracked if any(p.startswith("product/RC-013B."+str(i)) for i in range(1,7)) or p in rows}
    assert selected==set(rows)
    assert len(m["amendments"])==1
    amendment=m["amendments"][0]
    assert amendment["path"]=="product/RC-013B.5/passport.py"
    assert git("rev-parse",m["amended_source_commit"]+"^{tree}").decode().strip()==m["amended_source_tree"]
    for path,row in rows.items():
        historical=git("show",BASE+":"+path)
        assert blob(historical)==row["git_blob_sha1"] and len(historical)==row["bytes"],path
        f=ROOT/path
        assert f.is_file() and not f.is_symlink()
        raw=f.read_bytes()
        if path==amendment["path"]:
            assert amendment["previous_git_blob_sha1"]==row["git_blob_sha1"]
            assert raw==git("show",m["amended_source_commit"]+":"+path)
            assert blob(raw)==amendment["git_blob_sha1"] and len(raw)==amendment["bytes"]
            # Exact scope of the change, no other edit to the source file.
            assert raw==historical.replace(b'    body = V.without(passport, "passport_digest")\n    need(passport["passport_digest"]',b'    E.check_text(passport)\n    body = V.without(passport, "passport_digest")\n    need(passport["passport_digest"]',1)
        else:
            assert raw==historical,path
    print("RC-013B.7.4B CUSTODY",json.dumps({"status":"PASS","historical_files":len(rows),"explicit_amendments":1,"meaning":"CANDIDATE_CUSTODY_ONLY"}))
if __name__=="__main__":main()
