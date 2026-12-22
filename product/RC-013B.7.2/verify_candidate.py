#!/usr/bin/env python3
"""Check the explicitly reconciled source candidate; historical manifest is not rewritten."""
import hashlib
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    old=json.loads((HERE.parent/"RC-013B.7"/"FREEZE-MANIFEST.json").read_bytes())
    m=json.loads((HERE/"RECONCILIATION-MANIFEST.json").read_bytes())
    assert old["baseline_commit"]=="0233659dc8f673ee92af76189089d61ad5e682ef"
    assert m["historical_candidate"]=="494d66bd147c8a8bcb7d5a6c2336a6004b0d0ddb"
    assert m["status"]=="SUCCESSOR_CANDIDATE_HOLD"
    prev={x["path"]:x for x in old["files"]}
    current={x["path"]:x for x in m["files"]}
    assert len(current)==len(m["files"])
    tracked=subprocess.run(["git","ls-files","-z"],cwd=ROOT,check=True,capture_output=True,timeout=20).stdout.decode().split("\0")
    selected={p for p in tracked if any(p.startswith("product/RC-013B."+str(i)) for i in range(1,7)) or p in prev}
    assert set(current)==selected and set(prev)<=set(current)
    changed=sorted(p for p,r in current.items() if p not in prev or r["git_blob_sha1"]!=prev[p]["git_blob_sha1"])
    assert changed==m["changed_or_added_paths"]
    for row in m["files"]:
        path=ROOT/row["path"];assert path.is_file() and not path.is_symlink()
        raw=path.read_bytes()
        assert len(raw)==row["bytes"] and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["git_blob_sha1"],row["path"]
    print("RC-013B.7.2 CANDIDATE",json.dumps({"status":"PASS","files":len(current),"changed_or_added":len(changed),"meaning":"SUCCESSOR_CUSTODY_ONLY"}))
if __name__=="__main__":main()
