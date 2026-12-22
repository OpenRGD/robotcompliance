#!/usr/bin/env python3
"""Pinned reference consumer for fixed synthetic B.7 challenge outputs.

Does not execute the submitted producer. Successful consumption alone does not
prove independent authorship, source-owner admission or release authorization.
"""
import json
from pathlib import Path
import freeze as F

S,E,V,P=F.S,F.E,F.V,F.P
HERE=Path(__file__).resolve().parent

def cases_from_inputs(challenge):
    events=[]
    for event in challenge["events"]:
        raw=(HERE/"challenge"/event["file"]).read_bytes()
        report=json.loads(raw)
        artifact=(HERE/"challenge"/event["artifact"]).read_bytes() if event["artifact"] else None
        events.append((report,raw,artifact))
    return events

def consume(b5,submission,*,allow_policy=None):
    challenge,workspace,request,context,expected,policy,pins=F.inputs(b5)
    scope,subject=challenge["scope"],challenge["subject"]
    descriptor_raw=E.read_bounded(submission/"descriptor.json",S.MAX_BYTES)
    batch_raw=E.read_bounded(submission/"batch.json",S.MAX_BYTES)
    descriptor=S.decode(descriptor_raw,"descriptor");batch=S.decode(batch_raw,"batch")
    E.need(descriptor_raw==S.canonical(descriptor) and batch_raw==S.canonical(batch),"CHALLENGE_NONCANONICAL_OUTPUT")
    E.need(S.canonical(descriptor)==S.canonical(expected),"CHALLENGE_DESCRIPTOR_MISMATCH")
    S.validate_batch(batch,descriptor,pins["descriptor_digest"],scope,subject,context)
    E.need(len(batch["items"])==len(challenge["events"]),"CHALLENGE_EVENT_COUNT")
    by_source={(i["record"]["source"]["record_id"],i["record"]["source"]["record_revision"]):i for i in batch["items"]}
    events=cases_from_inputs(challenge);payloads={};ordered=[];previous=None;heads={}
    for sequence,(report,raw,artifact) in enumerate(events,1):
        key=(report["test_id"],report["record_revision"])
        item=by_source.get(key)
        E.need(item is not None,"CHALLENGE_SOURCE_EVENT_MISSING")
        r=item["record"];a=item["attestation"];prior=heads.get(report["test_id"])
        # Compare actual source-field mapping, not a producer-supplied expected digest.
        source={**challenge["source"],"record_id":key[0],"record_revision":key[1],
                "raw_commitment":{"profile":"RC_RAW_BYTES_SHA256_V1","digest":E.hash_bytes(raw),"byte_length":len(raw)}}
        observation={"class":"reported_observation","method":"Synthetic independent test export",
                     "time":{"basis":"source_reported_utc","value":report["reported_at"],"uncertainty_ms":report["uncertainty_ms"]}}
        expected_artifact=None if artifact is None else {"reference":"Synthetic encoder artifact","media_type":"text/plain",
                 "reported_commitment":{"profile":"RC_RAW_BYTES_SHA256_V1","digest":E.hash_bytes(artifact),"byte_length":len(artifact)}}
        E.need(r["source"]==source and r["kind"]=="reported_test" and r["title"]==report["title"] and
               r["notes"]=="Reported reading: "+str(report["measurement_milliunits"])+" milliunits. "+report["comment"] and
               r["observation"]==observation and r["artifact"]==expected_artifact and r["collection_state"]=="reported_collected",
               "CHALLENGE_SOURCE_MAPPING_MISMATCH")
        E.need(r["revision"]==(prior["revision"]+1 if prior else 1) and
               r["previous_revision_digest"]==(prior["record_digest"] if prior else None),"CHALLENGE_LINEAGE_MISMATCH")
        E.need(a is not None and a["key_id"]==pins["key_id"] and a["sequence"]==sequence and
               a["previous_attestation_digest"]==previous,"CHALLENGE_SIGNED_ORDER_MISMATCH")
        heads[report["test_id"]]=r
        previous=a["attestation_digest"];ordered.append(item)
        payloads[r["record_digest"]]={"raw_source_bytes":raw,"artifact_bytes":artifact}
    # Policy is generated from fixed consumer expectations, never from submission.
    actual_policy=policy if allow_policy is None else allow_policy
    actual_pin=actual_policy["policy_digest"]
    result=S.project_passport(workspace,scope,request,batch,descriptor,pins["descriptor_digest"],
                              payloads=payloads,policy=actual_policy,expected_policy_digest=actual_pin)
    for entry in result["exchange_receipt"]["records"]:
        v=entry["verification"]
        E.need(v["raw_source"]["state"]=="matched_reported_commitment" and
               v["signature_state"]=="valid" and v["provenance_state"]=="local_policy_match",
               "CHALLENGE_VERIFICATION_NOT_MATCHED")
        supplied=payloads[entry["record_digest"]]
        raw,artifact=supplied["raw_source_bytes"],supplied["artifact_bytes"]
        E.need(v["raw_source"]["observed_digest"]==E.hash_bytes(raw) and v["raw_source"]["observed_byte_length"]==len(raw)
               and v["raw_source"]["length_state"]=="matched","CHALLENGE_RAW_RECEIPT_MISMATCH")
        E.need(v["artifact"]["state"]==("not_supplied" if artifact is None else "matched_reported_commitment"),
               "CHALLENGE_ARTIFACT_MISMATCH")
        if artifact is not None:
            E.need(v["artifact"]["observed_digest"]==E.hash_bytes(artifact) and
                   v["artifact"]["observed_byte_length"]==len(artifact) and v["artifact"]["length_state"]=="matched",
                   "CHALLENGE_ARTIFACT_RECEIPT_MISMATCH")
    baseline=P.build_passport(workspace,scope,request)
    passport=result["passport"]
    E.need(passport["inventory"]==baseline["inventory"] and passport["passport_id"]==baseline["passport_id"],
           "CHALLENGE_PASSPORT_INVENTORY_CHANGED")
    external=[x for x in passport["evidence"] if x["origin"]=="unassociated_exchange_candidate"]
    E.need(len(external)==3 and all(x["source_record_id"] is None for x in external),"CHALLENGE_PASSPORT_ASSOCIATION_INVALID")
    prefix=[]
    for item in ordered:
        seq=V.classify_sequence(prefix,item,scope,context,actual_policy,actual_pin)
        E.need(seq["state"]=="append_candidate","CHALLENGE_SEQUENCE_NOT_MATCHED")
        prefix.append(item)
    return {"descriptor":descriptor,"batch":batch,"policy":actual_policy,"pins":pins,
            **result,"sequence":seq,"input_files":{name:F.sha((HERE/"challenge"/name).read_bytes()) for name in
                ("challenge.json","thermal-r1.json","encoder-r1.json","thermal-r2.json","encoder-artifact.txt")},
            "output_files":{"descriptor.json":F.sha(descriptor_raw),"batch.json":F.sha(batch_raw)}}

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--submission",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    F.frozen()
    result=consume(a.b5,a.submission)
    receipt={"status":"PASS","meaning":"SYNTHETIC_REFERENCE_CONSUMER_ACCEPTANCE_ONLY",
             "independent_authorship":"NOT_EVALUATED","records":len(result["batch"]["items"]),
             "batch_digest":result["batch"]["batch_digest"],"descriptor_digest":result["descriptor"]["descriptor_digest"],
             "exchange_receipt_digest":result["exchange_receipt"]["receipt_digest"],
             "passport_digest":result["passport"]["passport_digest"],"sequence_state":result["sequence"]["state"],
             "input_files":result["input_files"],"output_files":result["output_files"]}
    a.out.mkdir(exist_ok=False)
    for name,value in (("consumer-receipt",receipt),("exchange-receipt",result["exchange_receipt"]),("passport",result["passport"]),("sequence",result["sequence"])):
        (a.out/(name+".json")).write_bytes(S.canonical(value))
    print("RC-013B.7 CONSUMER",json.dumps(receipt))

if __name__=="__main__":
    main()
