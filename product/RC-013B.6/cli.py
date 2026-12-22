#!/usr/bin/env python3
"""Verify a local exchange batch and project the private passport; no network or writes to the workspace."""
import argparse
import json
from pathlib import Path
import sdk as S

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("descriptor","batch","workspace","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("descriptor-digest","organization","project","instance","revision","configuration-digest","workspace-digest"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--policy",type=Path)
    parser.add_argument("--policy-digest")
    parser.add_argument("--raw-source",nargs=2,action="append",default=[],metavar=("RECORD_DIGEST","FILE"))
    parser.add_argument("--artifact",nargs=2,action="append",default=[],metavar=("RECORD_DIGEST","FILE"))
    a=parser.parse_args()
    descriptor=S.decode(S.E.read_bounded(a.descriptor,S.MAX_BYTES),"descriptor")
    S.validate_descriptor(descriptor,a.descriptor_digest)
    batch=S.decode(S.E.read_bounded(a.batch,S.MAX_BYTES),"batch")
    scope={"organization_id":a.organization,"project_id":a.project}
    request={"instance_id":a.instance,"configuration_revision_id":a.revision,
             "configuration_digest":a.configuration_digest,"workspace_digest":a.workspace_digest}
    raw=S.E.read_bounded(a.workspace,S.P.MAX_WORKSPACE)
    policy=S.V.decode_document(S.E.read_bounded(a.policy,S.E.MAX_BYTES),"policy") if a.policy is not None else None
    caps=descriptor["capabilities"]
    known={x["record"]["record_digest"] for x in batch["items"]}
    payloads={}
    total=0
    for field,items in (("raw_source_bytes",a.raw_source),("artifact_bytes",a.artifact)):
        S.need(not items or caps[field],"SDK_BYTE_CAPABILITY_MISMATCH")
        S.need(len(items)<=caps["max_records"],"SDK_PAYLOAD_REFERENCE_INVALID")
        for digest,filename in items:
            S.need(digest in known,"SDK_PAYLOAD_REFERENCE_INVALID")
            slot=payloads.setdefault(digest,{"raw_source_bytes":None,"artifact_bytes":None})
            S.need(slot[field] is None,"SDK_DUPLICATE_PAYLOAD")
            limit=min(caps["max_payload_bytes"],caps["max_aggregate_payload_bytes"]-total)
            payload=S.E.read_bounded(Path(filename),limit)
            slot[field]=payload
            total+=len(payload)
    result=S.project_passport(raw,scope,request,batch,descriptor,a.descriptor_digest,payloads=payloads,
                               policy=policy,expected_policy_digest=a.policy_digest)
    with a.out.open("xb") as f:f.write(S.P.canonical(result))
    print(json.dumps({"state":"local_projection_created","intake_state":"not_admitted",
                      "exchange_receipt_digest":result["exchange_receipt"]["receipt_digest"],
                      "passport_digest":result["passport"]["passport_digest"]}))

if __name__=="__main__":
    try:main()
    except S.E.EvidenceError as exc:raise SystemExit(str(exc))
