#!/usr/bin/env python3
"""Actual B.2/B.4/B.5 integration, plus a standalone synthetic vendor producer."""
import argparse
import copy
import json
import subprocess
import unittest
from pathlib import Path
import sdk as S

E,V,P=S.E,S.V,S.P
HERE=Path(__file__).resolve().parent
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
FIX={}
RAW=b"synthetic native report; not a physical observation\n"
ARTIFACT=b"synthetic artifact; no industrial data\n"

def request(raw,rev_id):
    w=json.loads(raw)
    r=next(x for x in w["configuration"]["revisions"] if x["id"]==rev_id)
    return {"instance_id":r["instance_id"],"configuration_revision_id":r["id"],
            "configuration_digest":r["snapshot_digest"],"workspace_digest":w["snapshot_digest"]}

def capabilities(**changes):
    return {"envelope_version":E.VERSION,"evidence_kinds":["event_report","reported_test"],
            "observation_classes":["assertion","reported_observation"],"signing":"optional_ed25519",
            "raw_source_bytes":True,"artifact_bytes":True,"max_records":4,
            "max_payload_bytes":65536,"max_aggregate_payload_bytes":262144,**changes}

def signer(msg,selector="fixture-a"):
    return json.loads(subprocess.run(["node",str(HERE.parent/"RC-013B.4"/"test_keys.cjs"),selector],
                                    input=msg,check=True,capture_output=True,timeout=10).stdout)

def reseal(kind,obj):
    return S.seal(kind,V.without(obj,S.DIGEST_FIELDS[kind]))

def make_policy(descriptor,subject):
    key=signer(b"")["public_key_spki_hex"]
    body={"version":V.VERSIONS["policy"],"meaning":"CALLER_PINNED_LOCAL_POLICY_ONLY",
          "scope":SCOPE,"policy_id":"fixture-sdk-policy","revision":1,
          "keys":[{"key_id":V.key_fingerprint(key),"public_key_spki_hex":key,"purpose":"evidence_attestation",
                   "state":"active","source":descriptor["source"],"subject":subject}]}
    return {**body,"policy_digest":V.digest(V.POLICY,"policy",body)}

class SDKTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace=FIX["workspace"];cls.req=request(cls.workspace,"rev-003")
        cls.view=P.source_view(cls.workspace,SCOPE,cls.req);cls.subject=cls.view["subject"];cls.ctx=cls.view["context"]
        cls.vendor=FIX["vendor"];cls.vbatch=FIX["batch"];cls.vpin=FIX["vendor_pin"]
        cls.vpayloads=FIX["payloads"]
        source={"kind":"openrgd_adapter","namespace":"fixture-native","generation":"fixture-generation",
                "producer_id":"fixture-sdk-source","producer_version":"1.0.0",
                "normalization":{"id":"fixture-normalization","version":"1"}}
        cls.descriptor=S.make_descriptor(source,capabilities())
        cls.pin=cls.descriptor["descriptor_digest"]
        cls.policy=make_policy(cls.descriptor,cls.subject);cls.policy_pin=cls.policy["policy_digest"]
        observation={"class":"reported_observation","method":"Synthetic fixture method",
                     "time":{"basis":"unknown","value":None,"uncertainty_ms":None}}
        cls.args={"record_id":"native-event-001","record_revision":"1","kind":"event_report",
                  "title":"Synthetic native report","notes":None,"observation":observation,
                  "artifact_reference":"Synthetic opaque reference","media_type":"text/plain",
                  "raw_source_bytes":RAW,"artifact_bytes":ARTIFACT,"collection_state":"reported_collected"}
        cls.r1=S.make_record(cls.descriptor,cls.pin,SCOPE,cls.subject,cls.ctx,**cls.args)
        cls.r2=S.make_record(cls.descriptor,cls.pin,SCOPE,cls.subject,cls.ctx,
                             **{**cls.args,"record_revision":"2","notes":"Synthetic correction"},previous=cls.r1)
        key=cls.policy["keys"][0]
        _,message=S.signing_request(cls.r1,key["key_id"],1,None)
        cls.a1=S.attach_signature(cls.r1,key["public_key_spki_hex"],1,None,signer(message)["signature_hex"])
        _,message=S.signing_request(cls.r2,key["key_id"],2,cls.a1["attestation_digest"])
        cls.a2=S.attach_signature(cls.r2,key["public_key_spki_hex"],2,cls.a1["attestation_digest"],signer(message)["signature_hex"])
        cls.items=[{"record":cls.r1,"attestation":cls.a1},{"record":cls.r2,"attestation":cls.a2}]
        cls.batch=S.make_batch(cls.descriptor,cls.pin,SCOPE,cls.subject,cls.ctx,cls.items)
        cls.payloads={r["record_digest"]:{"raw_source_bytes":RAW,"artifact_bytes":ARTIFACT} for r in (cls.r1,cls.r2)}

    def reject(self,code,fn,*args,**kw):
        with self.assertRaises(E.EvidenceError) as cm:fn(*args,**kw)
        self.assertEqual(str(cm.exception),code)

    def verify(self,batch=None,descriptor=None,pin=None,**kw):
        return S.verify_exchange(self.batch if batch is None else batch,self.descriptor if descriptor is None else descriptor,
             self.pin if pin is None else pin,SCOPE,self.subject,self.ctx,**kw)

    def vendor_verify(self,**kw):
        return self.verify(self.vbatch,self.vendor,self.vpin,**kw)

    def native_verify(self,**kw):
        return self.verify(policy=self.policy,expected_policy_digest=self.policy_pin,**kw)

    def test_actual_standalone_vendor_roundtrip(self):
        self.assertEqual(S.decode(S.canonical(self.vendor),"descriptor"),self.vendor)
        self.assertEqual(S.decode(S.canonical(self.vbatch),"batch"),self.vbatch)
        receipt,cases=self.vendor_verify(payloads=self.vpayloads)
        self.assertEqual(len(cases),2)
        for i,x in enumerate(cases,1):
            self.assertEqual(x["raw_source_bytes"],(HERE/"examples"/("vendor-report-r"+str(i)+".json")).read_bytes())
            self.assertEqual(x["record"]["source"]["kind"],"external_adapter")
        self.assertTrue(all(x["verification"]["raw_source"]["state"]=="matched_reported_commitment" and
                            x["verification"]["signature_state"]=="not_supplied" for x in receipt["records"]))
        self.assertEqual(receipt["intake_state"],"not_admitted")

    def test_sdk_native_signed_path(self):
        receipt,cases=self.native_verify(payloads=self.payloads)
        self.assertEqual(len(cases),2)
        self.assertTrue(all(x["verification"]["signature_state"]=="valid" and
                            x["verification"]["provenance_state"]=="local_policy_match" and
                            x["verification"]["artifact"]["state"]=="matched_reported_commitment" for x in receipt["records"]))
        self.assertEqual(receipt["sequence_state"],"not_evaluated")
        self.assertEqual(receipt["custody_state"],"not_established")

    def test_explicit_sequence_qualification_reuses_B4(self):
        result=V.classify_sequence(self.items[:1],self.items[1],SCOPE,self.ctx,self.policy,self.policy_pin)
        self.assertEqual(result["state"],"append_candidate")
        self.assertEqual(V.classify_sequence(self.items,self.items[1],SCOPE,self.ctx,self.policy,self.policy_pin)["state"],"duplicate")

    def test_scope_and_descriptor_pins(self):
        self.reject("SDK_DESCRIPTOR_PIN_MISMATCH",self.verify,pin="sha256:"+"0"*64)
        self.reject("CONTEXT_SCOPE_MISMATCH",S.validate_batch,self.batch,self.descriptor,self.pin,{**SCOPE,"project_id":"foreign"},self.subject,self.ctx)
        other=copy.deepcopy(self.subject);other["configuration_digest"]="sha256:"+"0"*64
        self.reject("SDK_SUBJECT_CONTEXT_MISMATCH",S.validate_batch,self.batch,self.descriptor,self.pin,SCOPE,other,self.ctx)

    def test_batch_and_descriptor_digest_tampering(self):
        x=copy.deepcopy(self.batch);x["scope"]["project_id"]="changed"
        self.reject("SDK_DIGEST_MISMATCH",self.verify,batch=x)
        x=copy.deepcopy(self.descriptor);x["capabilities"]["max_records"]=3
        self.reject("SDK_DIGEST_MISMATCH",self.verify,descriptor=x)

    def test_descriptor_is_not_self_admission(self):
        receipt,_=self.verify(payloads=self.payloads)
        self.assertTrue(all(r["verification"]["provenance_state"]=="not_established" for r in receipt["records"]))
        self.assertEqual(receipt["intake_state"],"not_admitted")
        self.assertEqual(receipt["review_state"],"not_evaluated")

    def test_capability_shape_and_limits(self):
        src=self.descriptor["source"]
        self.reject("SDK_CAPABILITY_ORDER_INVALID",S.make_descriptor,src,capabilities(evidence_kinds=["reported_test","event_report"]))
        self.reject("SDK_CAPABILITY_LIMIT_INVALID",S.make_descriptor,src,capabilities(max_payload_bytes=4,max_aggregate_payload_bytes=3))
        self.reject("SDK_SCHEMA_INVALID",S.make_descriptor,src,capabilities(actuation=True))
        self.reject("SDK_SCHEMA_INVALID",S.make_descriptor,src,capabilities(max_records=17))
        d=S.make_descriptor(src,capabilities(evidence_kinds=["reported_test"]))
        self.reject("SDK_CAPABILITY_MISMATCH",S.make_record,d,d["descriptor_digest"],SCOPE,self.subject,self.ctx,**self.args)

    def test_byte_and_signing_capabilities_enforced(self):
        src=self.descriptor["source"]
        d=S.make_descriptor(src,capabilities(raw_source_bytes=False))
        self.reject("SDK_BYTE_CAPABILITY_MISMATCH",S.make_record,d,d["descriptor_digest"],SCOPE,self.subject,self.ctx,**self.args)
        d=S.make_descriptor(src,capabilities(signing="unsigned_only"))
        self.reject("SDK_SIGNATURE_CAPABILITY_MISMATCH",S.make_batch,d,d["descriptor_digest"],SCOPE,self.subject,self.ctx,self.items)

    def test_payload_bounds_and_missing_reference(self):
        self.reject("SDK_PAYLOAD_LIMIT",S.make_record,self.descriptor,self.pin,SCOPE,self.subject,self.ctx,
                    **{**self.args,"raw_source_bytes":b"x"*65537})
        self.reject("SDK_ARTIFACT_REFERENCE_REQUIRED",S.make_record,self.descriptor,self.pin,SCOPE,self.subject,self.ctx,
                    **{**self.args,"artifact_reference":None})
        self.reject("SDK_PAYLOAD_REFERENCE_INVALID",self.verify,payloads={"sha256:"+"0"*64:{"raw_source_bytes":None,"artifact_bytes":None}})
        self.reject("SDK_PAYLOAD_SHAPE_INVALID",self.verify,payloads={self.r1["record_digest"]:{"artifact_bytes":ARTIFACT}})
        self.reject("SDK_PAYLOAD_LIMIT",self.verify,payloads={self.r1["record_digest"]:{"raw_source_bytes":b"x"*65537,"artifact_bytes":None}})

    def test_payload_aggregate_bound(self):
        d=S.make_descriptor(self.descriptor["source"],capabilities(max_payload_bytes=65536,max_aggregate_payload_bytes=65536))
        batch=S.make_batch(d,d["descriptor_digest"],SCOPE,self.subject,self.ctx,self.items)
        payloads={r["record_digest"]:{"raw_source_bytes":b"x"*40000,"artifact_bytes":None} for r in (self.r1,self.r2)}
        self.reject("SDK_AGGREGATE_PAYLOAD_LIMIT",self.verify,batch,d,d["descriptor_digest"],payloads=payloads)

    def test_deterministic_lineage_and_correction(self):
        self.assertEqual(self.r1["evidence_id"],self.r2["evidence_id"])
        self.assertEqual(self.r2["previous_revision_digest"],self.r1["record_digest"])
        self.assertEqual(self.batch,S.make_batch(self.descriptor,self.pin,SCOPE,self.subject,self.ctx,self.items[::-1]))
        self.reject("SDK_PREVIOUS_RECORD_MISMATCH",S.make_record,self.descriptor,self.pin,SCOPE,self.subject,self.ctx,
                    **self.args,previous=self.r1)

    def test_gap_duplicate_and_noncanonical_order(self):
        self.reject("SDK_LINEAGE_INVALID",S.make_batch,self.descriptor,self.pin,SCOPE,self.subject,self.ctx,self.items[1:])
        self.reject("SDK_SOURCE_REPLAY",S.make_batch,self.descriptor,self.pin,SCOPE,self.subject,self.ctx,[self.items[0]]*2)
        x=copy.deepcopy(self.batch);x["items"].reverse()
        self.reject("SDK_LINEAGE_INVALID",self.verify,batch=reseal("batch",x))

    def test_wrong_source_and_forged_lineage(self):
        x=copy.deepcopy(self.batch)
        r=V.without(x["items"][0]["record"],"record_digest");r["source"]["namespace"]="foreign"
        x["items"][0]={"record":E.seal(r),"attestation":None}
        self.reject("SDK_SOURCE_DESCRIPTOR_MISMATCH",self.verify,batch=reseal("batch",x))
        x=copy.deepcopy(self.batch);r=V.without(x["items"][0]["record"],"record_digest");r["evidence_id"]="forged-lineage"
        x["items"][0]={"record":E.seal(r),"attestation":None}
        self.reject("SDK_EVIDENCE_ID_MISMATCH",self.verify,batch=reseal("batch",x))

    def test_mismatch_and_absence_remain_separate(self):
        payloads={self.r1["record_digest"]:{"raw_source_bytes":b"wrong","artifact_bytes":None}}
        receipt,_=self.native_verify(payloads=payloads)
        r=receipt["records"][0]["verification"]
        self.assertEqual(r["signature_state"],"valid")
        self.assertEqual(r["raw_source"]["state"],"mismatch")
        self.assertEqual(r["artifact"]["state"],"not_supplied")
        self.assertEqual(receipt["records"][1]["verification"]["raw_source"]["state"],"not_supplied")

    def test_external_signer_math_and_policy(self):
        key=self.policy["keys"][0]
        self.reject("SDK_SIGNATURE_INVALID",S.attach_signature,self.r1,key["public_key_spki_hex"],1,None,"0"*128)
        self.reject("SDK_PREDECESSOR_INVALID",S.signing_request,self.r1,key["key_id"],2,None)
        revoked=copy.deepcopy(self.policy);revoked["keys"][0]["state"]="revoked"
        revoked["policy_digest"]=V.digest(V.POLICY,"policy",V.without(revoked,"policy_digest"))
        receipt,_=self.verify(policy=revoked,expected_policy_digest=revoked["policy_digest"])
        self.assertTrue(all(r["verification"]["signature_state"]=="valid" and r["verification"]["policy_state"]=="key_revoked"
                            and r["verification"]["provenance_state"]=="rejected" for r in receipt["records"]))
        self.reject("POLICY_PIN_MISMATCH",self.verify,policy=revoked,expected_policy_digest=self.policy_pin)

    def test_receipt_recomputed_not_authoritative(self):
        receipt,_=self.vendor_verify(payloads=self.vpayloads)
        args=(self.vbatch,self.vendor,self.vpin,SCOPE,self.subject,self.ctx)
        self.assertEqual(S.verify_receipt(receipt,*args,payloads=self.vpayloads),receipt)
        x=copy.deepcopy(receipt);v=x["records"][0]["verification"]
        v["raw_source"]["state"]="mismatch"
        v["raw_source"]["observed_digest"]="sha256:"+"0"*64
        v["receipt_digest"]=V.digest(V.RECEIPT,"receipt",V.without(v,"receipt_digest"))
        self.reject("SDK_RECEIPT_RECOMPUTATION_MISMATCH",S.verify_receipt,reseal("receipt",x),*args,payloads=self.vpayloads)

    def test_closed_wire_and_no_approval_injection(self):
        for field,value in (("approved",True),("received_at","now"),("payloads",{})):
            x=copy.deepcopy(self.batch);x[field]=value
            self.reject("SDK_SCHEMA_INVALID",reseal,"batch",x)
        x=copy.deepcopy(self.batch);x["version"]="rc-adapter-exchange-batch-v2"
        self.reject("SDK_VERSION_INVALID",reseal,"batch",x)
        self.reject("DUPLICATE_KEY",S.decode,b'{"a":1,"\\u0061":2}',"batch")
        self.reject("RAW_SIZE_LIMIT",S.decode,b" "*(S.MAX_BYTES+1),"batch")

    def test_cli_local_vendor_projection(self):
        import tempfile
        with tempfile.TemporaryDirectory(prefix="rc-b6-cli-") as tmp:
            root=Path(tmp)
            for name,value in (("descriptor.json",self.vendor),("batch.json",self.vbatch)):
                (root/name).write_bytes(S.canonical(value))
            (root/"workspace.json").write_bytes(self.workspace)
            args=["python3",str(HERE/"cli.py"),"--descriptor",str(root/"descriptor.json"),
                  "--batch",str(root/"batch.json"),"--workspace",str(root/"workspace.json"),
                  "--out",str(root/"passport-result.json"),"--descriptor-digest",self.vpin,
                  "--organization",SCOPE["organization_id"],"--project",SCOPE["project_id"],
                  "--instance",self.req["instance_id"],"--revision",self.req["configuration_revision_id"],
                  "--configuration-digest",self.req["configuration_digest"],"--workspace-digest",self.req["workspace_digest"]]
            # Use the exact interpreter running this test, including the pinned jsonschema environment.
            import sys
            args[0]=sys.executable
            for item in self.vbatch["items"]:
                r=item["record"]
                args.extend(["--raw-source",r["record_digest"],str(HERE/"examples"/("vendor-report-r"+str(r["revision"])+".json"))])
            subprocess.run(args,check=True,capture_output=True,timeout=60)
            actual=json.loads((root/"passport-result.json").read_bytes())
            expected=S.project_passport(self.workspace,SCOPE,self.req,self.vbatch,self.vendor,self.vpin,payloads=self.vpayloads)
            self.assertEqual(actual,expected)
            self.assertEqual(actual["exchange_receipt"]["intake_state"],"not_admitted")

    def test_passport_preserves_local_inventory(self):
        baseline=P.build_passport(self.workspace,SCOPE,self.req)
        for batch,desc,pin,payloads,policy,policy_pin in (
                (self.vbatch,self.vendor,self.vpin,self.vpayloads,None,None),
                (self.batch,self.descriptor,self.pin,self.payloads,self.policy,self.policy_pin)):
            out=S.project_passport(self.workspace,SCOPE,self.req,batch,desc,pin,
                                   payloads=payloads,policy=policy,expected_policy_digest=policy_pin)
            self.assertEqual(out["passport"]["inventory"],baseline["inventory"])
            self.assertEqual(out["passport"]["passport_id"],baseline["passport_id"])
            self.assertNotEqual(out["passport"]["passport_digest"],baseline["passport_digest"])
            external=[e for e in out["passport"]["evidence"] if e["origin"]=="unassociated_exchange_candidate"]
            self.assertEqual(len(external),2)
            self.assertTrue(all(e["source_record_id"] is None for e in external))
            self.assertEqual(out["passport"]["review_state"],"not_evaluated")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(exist_ok=False)
    raw=E.read_bounded(a.b5/"adapter-workspace.json",P.MAX_WORKSPACE)
    # Exact expected selection from the existing B.5 synthetic acceptance request.
    req=json.loads((a.b5/"signed-request.json").read_bytes())
    vendor_dir=a.out/"vendor"
    subprocess.run(["node",str(HERE/"examples"/"vendor_adapter.cjs"),str(vendor_dir),SCOPE["organization_id"],SCOPE["project_id"],
                    req["instance_id"],req["configuration_revision_id"],req["configuration_digest"]],check=True,timeout=30)
    vendor=S.decode(E.read_bounded(vendor_dir/"descriptor.json",S.MAX_BYTES),"descriptor")
    batch=S.decode(E.read_bounded(vendor_dir/"batch.json",S.MAX_BYTES),"batch")
    # Pin a known fixture descriptor from independently authored consumer expectations, not from batch.
    expected_source={"kind":"external_adapter","namespace":"fixture-vendor-lab","generation":"export-generation-1",
      "producer_id":"vendor-report-exporter","producer_version":"1.0.0","normalization":{"id":"vendor-test-report","version":"1"}}
    expected=S.make_descriptor(expected_source,capabilities(evidence_kinds=["reported_test"],observation_classes=["reported_observation"],
                               signing="unsigned_only",artifact_bytes=False))
    payloads={r["record_digest"]:{"raw_source_bytes":(HERE/"examples"/("vendor-report-r"+str(r["revision"])+".json")).read_bytes(),"artifact_bytes":None}
              for r in (x["record"] for x in batch["items"])}
    FIX.update(workspace=raw,vendor=vendor,batch=batch,vendor_pin=expected["descriptor_digest"],payloads=payloads)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SDKTest))
    if not result.wasSuccessful():raise SystemExit(1)
    c=SDKTest
    cases=[("vendor",c.vbatch,c.vendor,c.vpin,c.vpayloads,None,None),("native",c.batch,c.descriptor,c.pin,c.payloads,c.policy,c.policy_pin)]
    summaries=[]
    for name,batch,desc,pin,payloads,policy,policy_pin in cases:
        out=S.project_passport(raw,SCOPE,req,batch,desc,pin,payloads=payloads,policy=policy,expected_policy_digest=policy_pin)
        # Synthetic only; keep raw bytes outside the exchange batch.
        vector={"descriptor":desc,"descriptor_pin":pin,"batch":batch,"policy":policy,"policy_pin":policy_pin,
                "payloads":{k:{f:v.hex() if v is not None else None for f,v in val.items()} for k,val in payloads.items()},
                **out}
        (a.out/(name+"-vector.json")).write_bytes(S.canonical(vector))
        summaries.append({"name":name,"records":len(batch["items"]),"batch_digest":batch["batch_digest"],
                          "receipt_digest":out["exchange_receipt"]["receipt_digest"],"passport_digest":out["passport"]["passport_digest"]})
    receipt={"status":"PASS","meaning":"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY","checks":result.testsRun,
             "sources":summaries}
    (a.out/"python-receipt.json").write_bytes(S.canonical(receipt))
    print("RC-013B.6 PYTHON",json.dumps(receipt))

if __name__=="__main__":main()
