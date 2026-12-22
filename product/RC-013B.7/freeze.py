#!/usr/bin/env python3
"""Verify the frozen source candidate and prepare documentation-only challenge inputs."""
import hashlib
import json
import subprocess
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SPEC=importlib.util.spec_from_file_location("rc_b6_sdk",HERE.parent/"RC-013B.6"/"sdk.py")
S=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)
E,V,P=S.E,S.V,S.P
BASE="0233659dc8f673ee92af76189089d61ad5e682ef"
TREE="a2d2a40cb1b288528a2d2a052479a2d070392852"
EXTRA={"product/RC-013A.4/manager.js","product/RC-013A.5/risk.js","product/RC-013A.6/documentation.js",
       "product/RC-013A.7.1/historical_vectors.cjs","product/RC-013A.7.1/test_custody.cjs","requirements-research.txt"}
PUBLIC_KEY="302a300506032b6570032100a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0"
KEY_ID="sha256:744f36cca67eb1912cb282e08e86bd2fe0d09004a28cf6e7c6bd56cdd6bf65aa"

def sha(raw):return hashlib.sha256(raw).hexdigest()

def frozen():
    manifest=json.loads((HERE/"FREEZE-MANIFEST.json").read_bytes())
    assert manifest["baseline_commit"]==BASE and manifest["baseline_tree"]==TREE
    assert manifest["qualification"]=="HOLD_INDEPENDENT_IMPLEMENTATION_AND_OWNER_DECISION"
    tracked=subprocess.run(["git","ls-files","-z"],cwd=ROOT,check=True,capture_output=True,timeout=20).stdout.decode("utf-8").split("\0")
    selected={p for p in tracked if any(p.startswith("product/RC-013B."+str(i)) for i in range(1,7)) or p in EXTRA}
    rows=manifest["files"]
    assert len(rows)==len(selected)==83 and {r["path"] for r in rows}==selected
    for row in rows:
        path=ROOT/row["path"]
        assert path.is_file() and not path.is_symlink(),row["path"]
        raw=path.read_bytes()
        assert len(raw)==row["bytes"] and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["git_blob_sha1"],row["path"]
    spec_paths=manifest["specification_paths"]
    assert len(spec_paths)==len(set(spec_paths))==19 and set(spec_paths)<=selected
    assert all(p.endswith((".md",".schema.json")) for p in spec_paths)
    return manifest

def inputs(b5):
    challenge=json.loads((HERE/"challenge/challenge.json").read_bytes())
    workspace=E.read_bounded(b5/"adapter-workspace.json",P.MAX_WORKSPACE)
    request=json.loads(E.read_bounded(b5/"signed-request.json",E.MAX_BYTES))
    scope=challenge["scope"];subject=challenge["subject"]
    view=P.source_view(workspace,scope,request)
    assert view["subject"]==subject
    descriptor=S.make_descriptor(challenge["source"],challenge["capabilities"])
    assert V.key_fingerprint(PUBLIC_KEY)==KEY_ID
    body={"version":V.VERSIONS["policy"],"meaning":"CALLER_PINNED_LOCAL_POLICY_ONLY","scope":scope,
          "policy_id":"b7-synthetic-consumer-policy","revision":1,
          "keys":[{"key_id":KEY_ID,"public_key_spki_hex":PUBLIC_KEY,"purpose":"evidence_attestation",
                   "state":"active","source":challenge["source"],"subject":subject}]}
    policy={**body,"policy_digest":V.digest(V.POLICY,"policy",body)}
    V.validate_policy(policy,scope,V.validate_context(view["context"],scope),policy["policy_digest"])
    pins={"meaning":"SYNTHETIC_INDEPENDENT_CONSUMER_EXPECTATIONS_ONLY","descriptor_digest":descriptor["descriptor_digest"],
          "policy_digest":policy["policy_digest"],"key_id":KEY_ID,"scope":scope,"subject":subject,
          "workspace_digest":request["workspace_digest"]}
    return challenge,workspace,request,view["context"],descriptor,policy,pins

def prepare(b5,out):
    manifest=frozen()
    challenge,workspace,request,context,descriptor,policy,pins=inputs(b5)
    out.mkdir(exist_ok=False)
    def write(name,data):
        dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as f:f.write(data)
    for p in manifest["specification_paths"]:
        write("specifications/"+p,(ROOT/p).read_bytes())
    for name in ("challenge.json","CHALLENGE.md","thermal-r1.json","thermal-r2.json","encoder-r1.json","encoder-artifact.txt"):
        write("challenge/"+name,(HERE/"challenge"/name).read_bytes())
    write("FREEZE-MANIFEST.json",(HERE/"FREEZE-MANIFEST.json").read_bytes())
    write("consumer-inputs/workspace.json",workspace)
    for name,val in (("request",request),("context",context),("pins",pins),("descriptor",descriptor),("policy",policy)):
        write("consumer-inputs/"+name+".json",S.canonical(val))
    write("START.md",b"# Documentation-only independent challenge\n\nRead challenge/CHALLENGE.md. Only specifications, synthetic input data and independently supplied consumer expectations are included. No reference implementation, tests, producer outputs or acceptance results. The supplied key is test-only. Record hashes before consumer testing. This is a freeze candidate, not an accepted specification or release.\n")
    files=sorted(p for p in out.rglob("*") if p.is_file())
    write("SHA256SUMS.txt","".join(sha(p.read_bytes())+"  "+p.relative_to(out).as_posix()+"\n" for p in files).encode())
    print("RC-013B.7 FREEZE",json.dumps({"status":"PASS","baseline":BASE,"tree":TREE,"frozen_files":len(manifest["files"]),
          "specification_files":len(manifest["specification_paths"]),"challenge_files":len(files),
          "meaning":"CANDIDATE_CUSTODY_ONLY","independent_acceptance":"NOT_EXECUTED"}))

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    prepare(a.b5,a.out)
