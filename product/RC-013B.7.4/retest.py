#!/usr/bin/env python3
"""Synthetic two-phase retest preparation and exact output comparison; never execute submissions."""
import argparse
import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location("rc_sdk_v2",HERE.parent/"RC-013B.6"/"sdk_v2.py")
X=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(X)
S,E,V,P=X.S,X.E,X.V,X.P
BASE="921a8912d011403bcf256d427b6a4318573702da"
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
SUBJECT={"instance_id":"unit-001","configuration_revision_id":"rev-003",
         "configuration_digest":"sha256:f6f1c468fc07af7a8204651b03a5a5281cf6cc119e8216f38147a285d0e29438"}
KEY_SELECTORS={"A":"fixture-a","B":"fixture-b"}
MAX_OUTPUT=2*1024*1024

def sha(raw):return hashlib.sha256(raw).hexdigest()
def write(root,name,raw):
    f=root/name;f.parent.mkdir(parents=True,exist_ok=True)
    with f.open("xb") as stream:stream.write(raw)
def jsonwrite(root,name,v):write(root,name,P.canonical(v))
def load(root,name):return json.loads(E.read_bounded(root/name,4*1024*1024))
def hashes(root):
    return {f.relative_to(root).as_posix():sha(f.read_bytes()) for f in sorted(root.rglob("*")) if f.is_file() and f!=root/"SHA256SUMS.txt"}
def checksum(root):
    m=hashes(root);write(root,"SHA256SUMS.txt","".join(d+"  "+p+"\n" for p,d in sorted(m.items())).encode())
    return m
def check_sums(root):
    lines=(root/"SHA256SUMS.txt").read_text().splitlines()
    m=dict((p,d) for d,p in (line.split("  ",1) for line in lines))
    assert len(m)==len(lines) and m==hashes(root)
    return m
def clone(v):return copy.deepcopy(v)

def sign_helper(message,which):
    return json.loads(subprocess.run(["node",str(HERE.parent/"RC-013B.4"/"test_keys.cjs"),KEY_SELECTORS[which]],
        input=message,check=True,capture_output=True,timeout=10).stdout)

def key_entry(desc,which):
    public=sign_helper(b"",which)["public_key_spki_hex"]
    return {"key_id":V.key_fingerprint(public),"public_key_spki_hex":public,"purpose":"evidence_attestation",
            "state":"active","source":desc["source"],"subject":SUBJECT}

def policy_for(entries,revision=1):
    body={"version":V.VERSIONS["policy"],"meaning":"CALLER_PINNED_LOCAL_POLICY_ONLY","scope":SCOPE,
          "policy_id":"fixture-retest-consumer","revision":revision,"keys":entries}
    return {**body,"policy_digest":V.digest(V.POLICY,"policy",body)}

def sign(record,key,which,seq,previous):
    _,message=S.signing_request(record,key["key_id"],seq,previous)
    return S.attach_signature(record,key["public_key_spki_hex"],seq,previous,sign_helper(message,which)["signature_hex"])

def reseal_batch(batch):
    return X.seal("batch",V.without(batch,"batch_digest"))

def make_fixture(phase,ctx):
    # Distinct fixed test-only data. No reference outputs are used as independent evidence.
    is_p=phase=="producer";tag="p" if is_p else "c"
    source={"kind":"external_adapter","namespace":"fixture-retest-"+tag,"generation":"retest-generation-1",
            "producer_id":"fixture-"+tag+"-exporter","producer_version":"2.0.0",
            "normalization":{"id":"fixture-retest-report","version":"1"}}
    sources={"A":source,"B":{**source,"producer_version":"2.1.0","normalization":{"id":"fixture-retest-report","version":"2"}}}
    caps={"envelope_version":E.VERSION,"evidence_kinds":["event_report","reported_test"],
          "observation_classes":["assertion","reported_observation"],"signing":"optional_ed25519",
          "raw_source_bytes":True,"artifact_bytes":True,"max_records":8,
          "max_payload_bytes":65536,"max_aggregate_payload_bytes":262144}
    descriptors={k:S.make_descriptor(v,caps) for k,v in sources.items()}
    keys={k:key_entry(d,k) for k,d in descriptors.items()}
    rows=[];items=[];by_event={};raws={};artifact_bytes={}
    # source revision unique across classifications; p1/c1 is an original v1 genesis.
    for i,(desc,profile,kind,obs,prev) in enumerate((
        ("A",X.IDENTITY_V1,"reported_test","reported_observation",None),
        ("B",X.IDENTITY_V1,"reported_test","reported_observation",1),
        ("B",X.IDENTITY_V2,"reported_test","assertion",None),
        ("B",X.IDENTITY_V2,"event_report","reported_observation",None),
        ("B",X.IDENTITY_V2,"reported_test","assertion",3)),1):
        event=tag+str(i)
        rfile="reports/"+event+".json"
        artifact=None
        if i==4:
            artifact={"reference":"Synthetic reported large artifact","media_type":"application/octet-stream",
                      "reported_commitment":{"profile":"RC_RAW_BYTES_SHA256_V1","digest":E.hash_bytes(b"synthetic reported-only commitment"),"byte_length":5000000000}}
        if i==5 and not is_p:
            data=b"Synthetic consumer artifact \xc3\xa8.\n";afile="payloads/consumer-artifact.txt"
            artifact_bytes[afile]=data
            artifact={"reference":"Synthetic opaque artifact","media_type":"text/plain",
                      "reported_commitment":{"profile":"RC_RAW_BYTES_SHA256_V1","digest":E.hash_bytes(data),"byte_length":len(data)}}
        report={"test_id":"fixture-"+tag+"-actuator-report","report_revision":"revision-"+str(i),
                "title":"Synthetic "+tag+" report "+str(i),"measurement_milliunits":(-125 if is_p else -240)+i*3,
                "comment":("Café 🤖." if i==1 else "Decomposed cafe\u0301 correction." if i==2 else "Fixture only; no physical observation."),
                "reported_at":"2026-12-22T10:00:0"+str(i)+".00"+str(i)+"Z","uncertainty_ms":None if i==1 else i-2,
                "artifact":artifact}
        raw=(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode()
        raws[rfile]=raw
        observation={"class":obs,"method":"Synthetic retest report export",
                     "time":{"basis":"source_reported_utc","value":report["reported_at"],"uncertainty_ms":report["uncertainty_ms"]}}
        metadata=dict(record_id=report["test_id"],record_revision=report["report_revision"],kind=kind,title=report["title"],
            notes="Reading: "+str(report["measurement_milliunits"])+" milliunits. "+report["comment"],
            observation=observation,raw_source_bytes=raw,collection_state="reported_collected")
        if artifact is not None:
            metadata.update(artifact_reference=artifact["reference"],media_type=artifact["media_type"],
                            reported_artifact_commitment=artifact["reported_commitment"])
        d=descriptors[desc]
        prior=None if prev is None else by_event[tag+str(prev)]["record"]
        if i==1:
            record=S.make_record(d,d["descriptor_digest"],SCOPE,SUBJECT,ctx,**metadata)
        else:
            record=X.make_record(d,d["descriptor_digest"],SCOPE,SUBJECT,ctx,previous=prior,identity_profile=profile,**metadata)
        # Producer fixture: independent new key sequence (no admitted continuity).
        # Consumer fixture: old-version key on revised source, negative dimensions.
        if is_p:
            signing={1:("A",1,None),2:("B",1,None),3:("B",2,2),4:(None,None,None),5:("B",3,3)}[i]
        else:
            signing={1:("A",1,None),2:("A",2,1),3:("B",1,None),4:("B",2,3),5:(None,None,None)}[i]
        which,seq,att_prev=signing
        predecessor=by_event[tag+str(att_prev)]["attestation"]["attestation_digest"] if att_prev else None
        a=None if which is None else sign(record,keys[which],which,seq,predecessor)
        if not is_p and i==4:
            # Syntactically valid attestation with an intentionally invalid test signature.
            unsigned=V.without(a,"attestation_digest")
            unsigned["signature_hex"]="00"*64
            a={**unsigned,"attestation_digest":V.digest(V.ATTESTATION,"attestation",unsigned)}
        item={"record":record,"attestation":a,"descriptor_digest":d["descriptor_digest"],"identity_profile":profile}
        by_event[event]=item;items.append(item)
        rows.append({"event":event,"descriptor":desc,"identity_profile":profile,"report":rfile,
                     "kind":kind,"observation_class":obs,"previous_event":tag+str(prev) if prev else None,
                     "signer":which,"sequence":seq,"previous_attestation_event":tag+str(att_prev) if att_prev else None})
    ds=list(descriptors.values());pins=sorted(d["descriptor_digest"] for d in ds)
    first=by_event[tag+"1"]["record"];anchors={first["evidence_id"]:first["record_digest"]}
    batch=X.make_batch(ds,pins,SCOPE,SUBJECT,ctx,items,legacy_genesis_pins=anchors)
    return {"descriptor_sources":sources,"capabilities":caps,"descriptors":ds,"pins":pins,"keys":keys,
            "anchors":anchors,"batch":batch,"events":rows,"by_event":by_event,"raws":raws,"artifact_bytes":artifact_bytes}

def copy_spec(spec,destination):
    check_sums(spec)
    assert all(f.is_file() and not f.is_symlink() and f.suffix in (".md",".json",".txt") for f in spec.rglob("*") if not f.is_dir())
    shutil.copytree(spec,destination)

def prepare(b5,spec,out):
    out.mkdir(exist_ok=False)
    producer,consumer,owner=(out/n for n in ("producer","consumer","owner-reference"))
    for d in (producer,consumer,owner):d.mkdir()
    original=E.read_bounded(b5/"adapter-workspace.json",P.MAX_WORKSPACE)
    req=load(b5,"signed-request.json")
    fresh=owner/"workspace-fixture.json"
    subprocess.run(["node",str(HERE/"workspace_fixture.cjs"),str(b5/"adapter-workspace.json"),str(fresh)],check=True,timeout=60)
    workspace=fresh.read_bytes()
    req={**req,"workspace_digest":json.loads(workspace)["snapshot_digest"]}
    view=P.source_view(workspace,SCOPE,req);ctx=view["context"]
    assert view["subject"]==SUBJECT and not json.loads(workspace)["legacy_imports"]
    copy_spec(spec,producer/"specification");copy_spec(spec,consumer/"specification")
    write(producer,"START.md",(HERE/"PRODUCER-CHALLENGE.md").read_bytes())
    write(consumer,"START.md",(HERE/"CONSUMER-CHALLENGE.md").read_bytes())

    p=make_fixture("producer",ctx)
    scenario={"version":"rc-b74-producer-input-v1","meaning":"SYNTHETIC_PRODUCER_ONLY","scope":SCOPE,"subject":SUBJECT,
              "descriptor_sources":p["descriptor_sources"],"capabilities":p["capabilities"],"events":p["events"],
              "test_only_ed25519_seeds":{"A":"11"*32,"B":"22"*32}}
    jsonwrite(producer,"scenario.json",scenario)
    for name,raw in p["raws"].items():write(producer,name,raw)
    jsonwrite(producer,"legacy-record.json",p["by_event"]["p1"]["record"])
    jsonwrite(producer,"legacy-attestation.json",p["by_event"]["p1"]["attestation"])
    # The producer's expected sealed descriptor/batch and receiver pins live only with the owner.
    jsonwrite(owner,"producer/descriptors.json",p["descriptors"])
    jsonwrite(owner,"producer/batch.json",p["batch"])
    pp=policy_for(list(p["keys"].values()))
    p_payloads={p["by_event"][e["event"]]["record"]["record_digest"]:
                {"raw_source_bytes":p["raws"][e["report"]],"artifact_bytes":None} for e in p["events"]}
    receipt,cases=X.verify_exchange(p["batch"],p["descriptors"],p["pins"],SCOPE,SUBJECT,ctx,legacy_genesis_pins=p["anchors"],
                                    payloads=p_payloads,policy=pp,expected_policy_digest=pp["policy_digest"])
    assert len(cases)==5 and sum(r["verification"]["provenance_state"]=="local_policy_match" for r in receipt["records"])==4
    jsonwrite(owner,"producer-rehearsal-receipt.json",receipt)
    jsonwrite(owner,"producer-pins.json",{"scope":SCOPE,"subject":SUBJECT,"descriptor_digests":p["pins"],"legacy_genesis_pins":p["anchors"]})
    # Explicitly test that documentary continuation does not imply B.4 signed-stream handoff.
    second=p["by_event"]["p2"]
    assert V.classify_sequence([],{"record":second["record"],"attestation":second["attestation"]},SCOPE,ctx,pp,pp["policy_digest"])["state"]=="conflict"

    c=make_fixture("consumer",ctx);ci=consumer/"input";ci.mkdir()
    for name,raw in {**c["raws"],**c["artifact_bytes"]}.items():write(ci,name,raw)
    write(ci,"workspace.json",workspace);jsonwrite(ci,"context.json",ctx);jsonwrite(ci,"request.json",req)
    jsonwrite(ci,"descriptors.json",c["descriptors"]);jsonwrite(ci,"batch.json",c["batch"])
    active=policy_for(list(c["keys"].values()))
    revoked_entries=clone(active["keys"]);revoked_entries[1]["state"]="revoked"
    revoked=policy_for(revoked_entries,2);unknown=policy_for([active["keys"][0]],3)
    for filename,val in (("policy.json",active),("policy-revoked.json",revoked),("policy-unknown.json",unknown)):jsonwrite(ci,filename,val)
    jsonwrite(ci,"pins.json",{"scope":SCOPE,"subject":SUBJECT,"workspace_digest":req["workspace_digest"],
                "legacy_model_digest":json.loads(workspace)["legacy_model_digest"],"descriptor_digests":c["pins"],
                "legacy_genesis_pins":c["anchors"],"policy_digest":active["policy_digest"]})
    write(ci,"payloads/wrong-source.txt",b"Different synthetic received bytes.\n")
    write(ci,"payloads/oversize.bin",b"x"*65537)
    payloads={}
    for e in c["events"]:
        event=e["event"];record=c["by_event"][event]["record"]
        payloads[record["record_digest"]]={"raw_source_bytes":None if event=="c3" else
            "payloads/wrong-source.txt" if event=="c2" else e["report"],
            "artifact_bytes":"payloads/consumer-artifact.txt" if event=="c5" else None}
    common={"operation":"exchange","scope":SCOPE,"subject":SUBJECT,"workspace_file":"workspace.json","context_file":"context.json",
            "request":req,"descriptor_file":"descriptors.json","expected_descriptor_digests":c["pins"],
            "batch_file":"batch.json","legacy_genesis_pins":c["anchors"],"policy_file":"policy.json",
            "expected_policy_digest":active["policy_digest"],"payloads":payloads}
    cases=[{"id":"base",**common},
           {"id":"revoked",**common,"policy_file":"policy-revoked.json","expected_policy_digest":revoked["policy_digest"]},
           {"id":"unknown-key",**common,"policy_file":"policy-unknown.json","expected_policy_digest":unknown["policy_digest"]},
           {"id":"no-policy",**common,"policy_file":None,"expected_policy_digest":None},
           {"id":"wrong-descriptor-pin",**common,"expected_descriptor_digests":sorted(["sha256:"+"0"*64,c["pins"][1]])},
           {"id":"missing-genesis-pin",**common,"legacy_genesis_pins":{}},
           {"id":"wrong-policy-pin",**common,"expected_policy_digest":"sha256:"+"0"*64},
           {"id":"wrong-workspace-pin",**common,"request":{**req,"workspace_digest":"sha256:"+"0"*64}},
           {"id":"foreign-scope",**common,"scope":{**SCOPE,"project_id":"fixture-foreign"}},
           {"id":"excess-transfer",**common,"payloads":{**payloads,c["by_event"]["c1"]["record"]["record_digest"]:
                     {"raw_source_bytes":"payloads/oversize.bin","artifact_bytes":None}}}]
    dup=clone(c["batch"]);dup["items"].insert(0,clone(dup["items"][0]))
    jsonwrite(ci,"batch-duplicate.json",reseal_batch(dup));cases.append({"id":"duplicate-source","batch_file":"batch-duplicate.json",**{k:v for k,v in common.items() if k!="batch_file"}})
    wrong=clone(c["batch"])
    row=next(i for i in wrong["items"] if i["record"]["source"]["record_revision"]=="revision-5")
    body=V.without(row["record"],"record_digest");body["previous_revision_digest"]="sha256:"+"0"*64
    row["record"]=E.seal(body)
    jsonwrite(ci,"batch-predecessor.json",reseal_batch(wrong));cases.append({"id":"wrong-predecessor",**common,"batch_file":"batch-predecessor.json","payloads":{}})
    wrong=clone(c["batch"])
    row=next(i for i in wrong["items"] if i["record"]["source"]["record_revision"]=="revision-2")
    row["descriptor_digest"]=c["by_event"]["c1"]["descriptor_digest"]
    jsonwrite(ci,"batch-descriptor.json",reseal_batch(wrong));cases.append({"id":"wrong-record-descriptor",**common,"batch_file":"batch-descriptor.json"})
    write(ci,"batch-invalid.json",b'{"version":"rc-adapter-exchange-batch-v2","version":"rc-adapter-exchange-batch-v2"}')
    cases.append({"id":"duplicate-json-key",**common,"batch_file":"batch-invalid.json"})
    bad_entries=clone(active["keys"]);bad_entries[0]["public_key_spki_hex"]="302a300506032b6570032100"+"01"+"00"*31
    bad_entries[0]["key_id"]=V.key_fingerprint(bad_entries[0]["public_key_spki_hex"])
    bad_policy=policy_for(bad_entries,4);jsonwrite(ci,"policy-invalid-key.json",bad_policy)
    cases.append({"id":"invalid-public-key",**common,"policy_file":"policy-invalid-key.json","expected_policy_digest":bad_policy["policy_digest"]})
    # Separate unrelated inspection inputs, not expected outputs for the exchange challenge.
    local=V.verify_evidence(E.fixture_records()[0],SCOPE,ctx)
    jsonwrite(ci,"inspection-receipt.json",local)
    bad=clone(local);bad["provenance_state"]="local_policy_match"
    bad["receipt_digest"]=V.digest(V.RECEIPT,"receipt",V.without(bad,"receipt_digest"))
    jsonwrite(ci,"inspection-receipt-inconsistent.json",bad)
    cases.extend([{"id":"inspect-consistent","operation":"inspect_receipt","file":"inspection-receipt.json"},
                  {"id":"inspect-contradiction","operation":"inspect_receipt","file":"inspection-receipt-inconsistent.json"}])
    old_req=load(b5,"signed-request.json")
    sample=P.build_passport(original,SCOPE,old_req)
    bad=clone(sample);v=bad["evidence"][0]["verification"];v["provenance_state"]="local_policy_match"
    v["receipt_digest"]=V.digest(V.RECEIPT,"receipt",V.without(v,"receipt_digest"))
    bad["passport_digest"]=P.hash_object(P.PROFILE,"passport",V.without(bad,"passport_digest"))
    jsonwrite(ci,"inspection-passport-inconsistent.json",bad)
    cases.append({"id":"inspect-nested-contradiction","operation":"inspect_passport","file":"inspection-passport-inconsistent.json"})
    jsonwrite(ci,"cases.json",{"version":"rc-b74-consumer-input-v1","meaning":"SYNTHETIC_CONSUMER_ONLY","cases":cases})
    baseline=P.build_passport(workspace,SCOPE,req)
    results={}
    for case in cases:
        result=execute_case(ci,case)
        results[case["id"]]=result
        jsonwrite(owner,"consumer/"+case["id"]+".json",result)
        if result["status"]=="computed":
            m=result["passport"];assert m["inventory"]==baseline["inventory"]
            assert len([e for e in m["evidence"] if e["origin"]=="unassociated_exchange_candidate"])==5
            assert m["review_state"]=="not_evaluated"
    expected_computed={"base","revoked","unknown-key","no-policy"}
    assert {k for k,v in results.items() if v["status"]=="computed"}==expected_computed,results
    assert {k for k,v in results.items() if v["status"]=="inspected"}=={"inspect-consistent"}
    by_digest={r["record_digest"]:r["verification"] for r in results["base"]["exchange_receipt"]["records"]}
    def vr(event):return by_digest[c["by_event"][event]["record"]["record_digest"]]
    assert vr("c1")["provenance_state"]=="local_policy_match"
    assert vr("c2")["signature_state"]=="valid" and vr("c2")["policy_state"]=="source_mismatch" and vr("c2")["raw_source"]["state"]=="mismatch"
    assert vr("c3")["signature_state"]=="valid" and vr("c3")["raw_source"]["state"]=="not_supplied"
    assert vr("c4")["signature_state"]=="invalid" and vr("c4")["artifact"]["reported_byte_length"]==5000000000
    assert vr("c5")["signature_state"]=="not_supplied" and vr("c5")["artifact"]["state"]=="matched_reported_commitment"
    # Phase separation: allow only explicit phase-specific input files outside the shared specification.
    assert {x.relative_to(producer).as_posix() for x in producer.rglob("*") if x.is_file() and not x.relative_to(producer).as_posix().startswith("specification/")}=={"START.md","scenario.json","legacy-record.json","legacy-attestation.json",*p["raws"]}
    assert not any("seed" in f.name.lower() or "private_key" in f.name.lower() for f in consumer.rglob("*") if f.is_file())
    assert all("test_only_ed25519_seeds" not in f.read_text(errors="ignore") for f in ci.glob("*.json"))
    pm,cm=checksum(producer),checksum(consumer)
    check_sums(producer);check_sums(consumer)
    comparison=compare(out,owner/"producer",owner/"consumer")
    assert comparison["status"]=="PASS" and comparison["consumer_computed"]==4
    # Exercise exact comparison rejection without exposing any owner output in input packs.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="rc-b74-negative-comparison-") as tmp:
        wrong=Path(tmp)/"producer";shutil.copytree(owner/"producer",wrong)
        (wrong/"batch.json").write_bytes((wrong/"batch.json").read_bytes()+b"\n")
        try:compare(out,wrong,owner/"consumer")
        except E.EvidenceError as exc:assert str(exc)=="RETEST_PRODUCER_OUTPUT_MISMATCH"
        else:raise AssertionError("altered producer output accepted")
        wrong_consumer=Path(tmp)/"consumer";shutil.copytree(owner/"consumer",wrong_consumer)
        changed=load(wrong_consumer,"base.json");changed["passport"]["freshness_state"]="current"
        (wrong_consumer/"base.json").write_bytes(P.canonical(changed))
        try:compare(out,owner/"producer",wrong_consumer)
        except E.EvidenceError as exc:assert str(exc)=="RETEST_CONSUMER_OUTPUT_MISMATCH"
        else:raise AssertionError("altered consumer output accepted")
    receipt={"status":"PASS","meaning":"FIRST_PARTY_RETEST_REHEARSAL_ONLY","baseline":BASE,
             "producer_records":5,"producer_lineages":3,"consumer_cases":len(cases),"consumer_computed":4,
             "consumer_inspected":1,"consumer_rejected":sum(v["status"]=="rejected" for v in results.values()),
             "producer_checksum_files":len(pm),"consumer_checksum_files":len(cm),"independent_producer":"NOT_EXECUTED","independent_consumer":"NOT_EXECUTED"}
    jsonwrite(owner,"rehearsal-receipt.json",receipt)
    print("RC-013B.7.4 REHEARSAL",json.dumps(receipt))

def execute_case(root,case):
    try:
        if case["operation"]=="inspect_receipt":
            V.decode_document(E.read_bounded(root/case["file"],E.MAX_BYTES),"receipt")
            return {"status":"inspected"}
        if case["operation"]=="inspect_passport":
            P.decode_manifest(E.read_bounded(root/case["file"],P.MAX_BYTES))
            return {"status":"inspected"}
        assert case["operation"]=="exchange"
        workspace=E.read_bounded(root/case["workspace_file"],P.MAX_WORKSPACE)
        view=P.source_view(workspace,case["scope"],case["request"])
        E.need(view["context"]==load(root,case["context_file"]),"RETEST_CONTEXT_MISMATCH")
        E.need(view["subject"]==case["subject"],"RETEST_SUBJECT_MISMATCH")
        b=X.decode(E.read_bounded(root/case["batch_file"],S.MAX_BYTES),"batch")
        ds=load(root,case["descriptor_file"])
        pol=None if case["policy_file"] is None else V.decode_document(E.read_bounded(root/case["policy_file"],E.MAX_BYTES),"policy")
        payloads={k:{field:None if path is None else E.read_bounded(root/path,V.MAX_BYTES)
                     for field,path in val.items()} for k,val in (case["payloads"] or {}).items()}
        result=X.project_passport(workspace,case["scope"],case["request"],b,ds,case["expected_descriptor_digests"],
                    legacy_genesis_pins=case["legacy_genesis_pins"],payloads=payloads,policy=pol,expected_policy_digest=case["expected_policy_digest"])
        return {"status":"computed",**result}
    except E.EvidenceError as exc:
        return {"status":"rejected","reason":str(exc)}

def compare(prepared,producer,consumer):
    owner=prepared/"owner-reference"
    check_sums(prepared/"producer");check_sums(prepared/"consumer")
    # Compare canonical whole-file outputs against pinned deterministic reference.
    # No execution, import or trust of submitted source.
    for name in ("descriptors.json","batch.json"):
        supplied=E.read_bounded(producer/name,MAX_OUTPUT)
        E.need(supplied==(owner/"producer"/name).read_bytes(),"RETEST_PRODUCER_OUTPUT_MISMATCH")
    expected_names={f.name for f in (owner/"consumer").glob("*.json")}
    E.need({f.name for f in consumer.iterdir()}==expected_names,"RETEST_CONSUMER_OUTPUT_SET_MISMATCH")
    computed,rejected,inspected=0,0,0
    for name in sorted(expected_names):
        expected=load(owner/"consumer",name)
        raw=E.read_bounded(consumer/name,MAX_OUTPUT)
        actual=E.parse_raw(raw,limit=MAX_OUTPUT,max_nodes=P.MAX_NODES,max_items=P.MAX_ITEMS)
        E.need(raw==P.canonical(actual),"RETEST_NONCANONICAL_OUTPUT")
        E.need(actual.get("status")==expected["status"],"RETEST_CONSUMER_DISPOSITION_MISMATCH")
        if expected["status"]=="rejected":
            E.need(E.exact(actual,("status","reason")) and type(actual["reason"]) is str and
                   1<=len(actual["reason"])<=240 and actual["reason"].strip()==actual["reason"],"RETEST_REJECTION_REPORT_INVALID")
            rejected+=1
        else:
            E.need(raw==P.canonical(expected),"RETEST_CONSUMER_OUTPUT_MISMATCH")
            if expected["status"]=="computed":computed+=1
            else:inspected+=1
    return {"status":"PASS","meaning":"EXACT_LOCAL_OUTPUT_COMPARISON_ONLY",
            "producer_files":2,"consumer_computed":computed,"consumer_rejected":rejected,"consumer_inspected":inspected,
            "independent_authorship":"NOT_EVALUATED","source_reproduction":"NOT_EXECUTED_BY_COMPARATOR"}

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("prepare")
    for name in ("b5","spec","out"):p.add_argument("--"+name,type=Path,required=True)
    c=sub.add_parser("compare")
    for name in ("prepared","producer","consumer"):c.add_argument("--"+name,type=Path,required=True)
    a=parser.parse_args()
    if a.command=="prepare":prepare(a.b5,a.spec,a.out)
    else:print(json.dumps(compare(a.prepared,a.producer,a.consumer)))
if __name__=="__main__":main()
