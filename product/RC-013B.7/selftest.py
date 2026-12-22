#!/usr/bin/env python3
"""First-party challenge rehearsal and negative controls. Not independent acceptance."""
import argparse
import copy
import json
import subprocess
import tempfile
from pathlib import Path
import freeze as F
import consume_challenge as C

S,E,V,P=F.S,F.E,F.V,F.P
HERE=Path(__file__).resolve().parent

def sign(record,sequence,previous):
    _,message=S.signing_request(record,F.KEY_ID,sequence,previous)
    signer=json.loads(subprocess.run(["node",str(HERE.parent/"RC-013B.4"/"test_keys.cjs"),"fixture-b"],
        input=message,check=True,capture_output=True,timeout=10).stdout)
    assert signer["public_key_spki_hex"]==F.PUBLIC_KEY
    return S.attach_signature(record,F.PUBLIC_KEY,sequence,previous,signer["signature_hex"])

def reference_outputs(b5):
    challenge,workspace,request,context,descriptor,policy,pins=F.inputs(b5)
    heads={};items=[];previous=None
    for sequence,(report,raw,artifact) in enumerate(C.cases_from_inputs(challenge),1):
        record=S.make_record(descriptor,pins["descriptor_digest"],challenge["scope"],challenge["subject"],context,
            record_id=report["test_id"],record_revision=report["record_revision"],kind="reported_test",
            title=report["title"],notes="Reported reading: "+str(report["measurement_milliunits"])+" milliunits. "+report["comment"],
            observation={"class":"reported_observation","method":"Synthetic independent test export",
                         "time":{"basis":"source_reported_utc","value":report["reported_at"],"uncertainty_ms":report["uncertainty_ms"]}},
            artifact_reference="Synthetic encoder artifact" if artifact is not None else None,
            media_type="text/plain" if artifact is not None else None,raw_source_bytes=raw,artifact_bytes=artifact,
            previous=heads.get(report["test_id"]),collection_state="reported_collected")
        a=sign(record,sequence,previous)
        heads[report["test_id"]]=record;previous=a["attestation_digest"]
        items.append({"record":record,"attestation":a})
    batch=S.make_batch(descriptor,pins["descriptor_digest"],challenge["scope"],challenge["subject"],context,items)
    return descriptor,batch

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--challenge-pack",type=Path,required=True)
    a=parser.parse_args()
    challenge,workspace,request,context,expected,policy,pins=F.inputs(a.b5)
    scope,subject=challenge["scope"],challenge["subject"]
    descriptor,batch=reference_outputs(a.b5)
    checks=[]
    def check(name,fn):
        fn();checks.append(name);print("PASS",name)
    def reject(code,fn):
        try:fn()
        except E.EvidenceError as exc:
            assert str(exc)==code,(code,str(exc))
        else:raise AssertionError("Expected "+code)
    with tempfile.TemporaryDirectory(prefix="rc-b7-rehearsal-") as tmp:
        submission=Path(tmp)
        def write(d=descriptor,b=batch):
            (submission/"descriptor.json").write_bytes(S.canonical(d))
            (submission/"batch.json").write_bytes(S.canonical(b))
        def reseal(kind,obj):return S.seal(kind,V.without(obj,S.DIGEST_FIELDS[kind]))
        write()
        result=C.consume(a.b5,submission)
        def baseline():
            assert result["sequence"]["state"]=="append_candidate"
            assert result["sequence"]["head_sequence"]==2
            assert len(result["batch"]["items"])==3
            assert len(result["passport"]["evidence"])==4
            assert result["exchange_receipt"]["intake_state"]=="not_admitted"
            assert result["exchange_receipt"]["sequence_state"]=="not_evaluated"
            assert sum(x["verification"]["artifact"]["state"]=="matched_reported_commitment" for x in result["exchange_receipt"]["records"])==1
            assert all(x["verification"]["signature_state"]=="valid" for x in result["exchange_receipt"]["records"])
        check("First-party producer accepted through actual challenge consumer",baseline)
        def distinct_order():
            seq=[x["attestation"]["sequence"] for x in batch["items"]]
            assert seq!=[1,2,3],seq
            assert sorted(seq)==[1,2,3]
        check("Canonical transport order differs from signed event sequence",distinct_order)
        def pack():
            manifest=F.frozen()
            sums={}
            for line in (a.challenge_pack/"SHA256SUMS.txt").read_text().splitlines():
                digest,name=line.split("  ",1);sums[name]=digest
            files={p.relative_to(a.challenge_pack).as_posix() for p in a.challenge_pack.rglob("*") if p.is_file()}
            assert set(sums)==files-{"SHA256SUMS.txt"}
            assert all(F.sha((a.challenge_pack/name).read_bytes())==digest for name,digest in sums.items())
            specs=[name for name in sums if name.startswith("specifications/")]
            assert len(specs)==len(manifest["specification_paths"])
            assert all(name.endswith((".md",".schema.json")) for name in specs)
            assert not any(name.endswith((".js",".cjs",".py")) for name in files)
            assert not any("vector" in name or "receipt" in name or "expected-output" in name for name in files)
        check("Documentation-only pack exact checksums; no reference code or output vectors",pack)
        def noncanonical():
            (submission/"batch.json").write_bytes(S.canonical(batch)+b"\n")
            reject("CHALLENGE_NONCANONICAL_OUTPUT",lambda:C.consume(a.b5,submission))
            write()
        check("Noncanonical submission rejected",noncanonical)
        def altered_descriptor():
            d=copy.deepcopy(descriptor);d["capabilities"]["max_records"]=3
            write(reseal("descriptor",d))
            reject("CHALLENGE_DESCRIPTOR_MISMATCH",lambda:C.consume(a.b5,submission));write()
        check("Changed descriptor with valid digest rejected by consumer pin",altered_descriptor)
        def missing_event():
            # Removing the last thermal revision leaves a valid shorter batch.
            b=copy.deepcopy(batch);b["items"]=[i for i in b["items"] if i["record"]["source"]["record_revision"]!="r2"]
            write(b=reseal("batch",b));reject("CHALLENGE_EVENT_COUNT",lambda:C.consume(a.b5,submission));write()
        check("Valid shorter batch cannot represent complete challenge input",missing_event)
        def rehashed_mapping():
            b=copy.deepcopy(batch)
            item=next(i for i in b["items"] if i["attestation"]["sequence"]==3)
            r=item["record"];body=copy.deepcopy(V.without(r,"record_digest"));body["notes"]="Fabricated reading"
            new=E.seal(body);item["record"]=new;item["attestation"]=sign(new,3,item["attestation"]["previous_attestation_digest"])
            write(b=reseal("batch",b));reject("CHALLENGE_SOURCE_MAPPING_MISMATCH",lambda:C.consume(a.b5,submission));write()
        check("Valid re-signed fabricated source mapping rejected",rehashed_mapping)
        def bad_signature():
            b=copy.deepcopy(batch);item=next(i for i in b["items"] if i["attestation"]["sequence"]==3)
            att=item["attestation"];att["signature_hex"]="0"*128
            att["attestation_digest"]=V.digest(V.ATTESTATION,"attestation",V.without(att,"attestation_digest"))
            write(b=reseal("batch",b));reject("CHALLENGE_VERIFICATION_NOT_MATCHED",lambda:C.consume(a.b5,submission));write()
        check("Rehashed invalid last signature rejected",bad_signature)
        def wrong_scope():
            b=copy.deepcopy(batch);b["scope"]["project_id"]="foreign"
            write(b=reseal("batch",b));reject("SCOPE_MISMATCH",lambda:C.consume(a.b5,submission));write()
        check("Foreign batch scope rejected",wrong_scope)
        def replay():
            b=copy.deepcopy(batch);b["items"].insert(0,copy.deepcopy(b["items"][0]))
            write(b=reseal("batch",b));reject("SDK_SOURCE_REPLAY",lambda:C.consume(a.b5,submission));write()
        check("Duplicate source revision rejected",replay)
        def revocation():
            p=copy.deepcopy(policy);p["keys"][0]["state"]="revoked";p["revision"]=2
            p["policy_digest"]=V.digest(V.POLICY,"policy",V.without(p,"policy_digest"))
            reject("CHALLENGE_VERIFICATION_NOT_MATCHED",lambda:C.consume(a.b5,submission,allow_policy=p))
        check("Revoked test key cannot pass challenge despite valid math",revocation)
        def byte_mismatch():
            item=next(i for i in batch["items"] if i["attestation"]["sequence"]==2)
            receipt,_=S.verify_exchange(batch,descriptor,pins["descriptor_digest"],scope,subject,context,
                payloads={item["record"]["record_digest"]:{"raw_source_bytes":b"changed","artifact_bytes":None}},
                policy=policy,expected_policy_digest=pins["policy_digest"])
            r=next(x["verification"] for x in receipt["records"] if x["record_digest"]==item["record"]["record_digest"])
            assert r["signature_state"]=="valid" and r["raw_source"]["state"]=="mismatch"
            assert r["artifact"]["state"]=="not_supplied" and receipt["intake_state"]=="not_admitted"
        check("Mismatched or missing bytes never hidden by valid signature",byte_mismatch)
        def stale_pin():
            reject("SDK_DESCRIPTOR_PIN_MISMATCH",lambda:S.verify_exchange(batch,descriptor,"sha256:"+"0"*64,scope,subject,context))
            reject("POLICY_PIN_MISMATCH",lambda:S.verify_exchange(batch,descriptor,pins["descriptor_digest"],scope,subject,context,
                policy=policy,expected_policy_digest="sha256:"+"0"*64))
        check("Stale descriptor and policy pins rejected",stale_pin)
        def sequence():
            ordered=sorted(batch["items"],key=lambda i:i["attestation"]["sequence"])
            assert V.classify_sequence(ordered,ordered[-1],scope,context,policy,pins["policy_digest"])["state"]=="duplicate"
            assert V.classify_sequence([],ordered[-1],scope,context,policy,pins["policy_digest"])["state"]=="gap"
        check("Full signed prefix detects replay and missing sequence",sequence)
    a.out.mkdir(exist_ok=False)
    for name,value in (("descriptor",descriptor),("batch",batch),("exchange-receipt",result["exchange_receipt"]),
                       ("passport",result["passport"]),("sequence",result["sequence"])):
        (a.out/(name+".json")).write_bytes(S.canonical(value))
    receipt={"status":"PASS","meaning":"FIRST_PARTY_CHALLENGE_REHEARSAL_ONLY","independent_acceptance":"NOT_EXECUTED",
             "checks":checks,"records":3,"lineages":2,"signed_records":3,"artifact_matches":1,
             "descriptor_digest":descriptor["descriptor_digest"],"batch_digest":batch["batch_digest"],
             "passport_digest":result["passport"]["passport_digest"],"exchange_receipt_digest":result["exchange_receipt"]["receipt_digest"],
             "input_files":result["input_files"],"output_files":result["output_files"]}
    (a.out/"rehearsal-receipt.json").write_bytes(S.canonical(receipt))
    print("RC-013B.7 REHEARSAL",json.dumps(receipt))

if __name__=="__main__":main()
