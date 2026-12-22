#!/usr/bin/env python3
"""Local passport export/inspection/recomputation for the existing v4 workspace."""
import argparse
import json
from pathlib import Path
import passport as P

def inputs(a):
    scope={"organization_id":a.organization,"project_id":a.project}
    request={"instance_id":a.instance,"configuration_revision_id":a.revision,
             "configuration_digest":a.configuration_digest,"workspace_digest":a.workspace_digest}
    return P.E.read_bounded(a.workspace,P.MAX_WORKSPACE),scope,request

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("build","verify"):
        p=sub.add_parser(name)
        p.add_argument("--workspace",type=Path,required=True)
        for arg in ("organization","project","instance","revision","configuration-digest","workspace-digest"):
            p.add_argument("--"+arg,required=True)
        if name=="build":
            p.add_argument("--out",type=Path,required=True)
        else:
            p.add_argument("--passport",type=Path,required=True)
    p=sub.add_parser("inspect")
    p.add_argument("--passport",type=Path,required=True)
    a=parser.parse_args()
    if a.command=="build":
        manifest=P.build_passport(*inputs(a))
        with a.out.open("xb") as f:f.write(P.canonical(manifest))
        print(json.dumps({"state":"local_manifest_created","passport_digest":manifest["passport_digest"],
                          "meaning":P.MEANING,"authority_state":"not_evaluated"}))
    elif a.command=="verify":
        print(json.dumps(P.verify_passport(P.E.read_bounded(a.passport,P.MAX_BYTES),*inputs(a))))
    else:
        m=P.decode_manifest(P.E.read_bounded(a.passport,P.MAX_BYTES))
        print(json.dumps({"state":"internal_consistency_only","meaning":P.MEANING,
                          "passport_digest":m["passport_digest"],"subject":m["subject"],
                          "nodes":len(m["inventory"]["nodes"]),"edges":len(m["inventory"]["edges"]),
                          "evidence_versions":len(m["evidence"]),"authority_state":"not_evaluated"}))

if __name__=="__main__":
    try:main()
    except P.E.EvidenceError as exc:raise SystemExit(str(exc))
