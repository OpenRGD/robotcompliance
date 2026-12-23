#!/usr/bin/env python3
"""Actual pinned RI producer projection, synthetic only; no devices or stores opened."""
import argparse
import copy
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
import adapter as A

X,S,E,P=A.X,A.S,A.E,A.P
HERE=Path(__file__).resolve().parent
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
FIX={}
def git(root,*args):
    return subprocess.run(["git",*args],cwd=root,check=True,capture_output=True,timeout=30).stdout.decode().strip()

def owner_fixture(owner):
    lock=json.loads((HERE/"SOURCE-PINS.json").read_bytes())["first_profile"]
    assert git(owner,"rev-parse","HEAD")==lock["commit"]==A.RI_COMMIT
    assert git(owner,"rev-parse","HEAD^{tree}")==lock["tree"]
    # Confirm the complete checkout is clean, not merely the selected schema file.
    assert not git(owner,"status","--porcelain","--untracked-files=no")
    for row in lock["files"]:
        path=owner/row["path"]
        assert path.is_file() and not path.is_symlink()
        raw=path.read_bytes()
        assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["git_blob_sha1"]
    sys.path.insert(0,str(owner/"src"))
    from reality_ingress import consumer_ref as R, generic as G, interop_numeric as N
    for module in (R,G,N):
        assert Path(module.__file__).resolve().is_relative_to(owner.resolve())
    row={"schema_ref_str":G.SAMPLE_SCHEMA,"producer_str":"synthetic.c1.fixture",
         "source":{"source_id_str":"source.synthetic.imu","modality_str":"imu",
                   "reference_frame_id_str":"frame.synthetic.body","sample_sequence_uint":7},
         "temporal_binding":{"received_monotonic_ns":1000000000,"received_unix_estimate_ns":1760000000000000000,
             "host_wall_pair_span_ns":100,"clock_domain_ref":{"clock_domain_id_str":"synthetic-monotonic",
             "clock_kind_enum_str":"MONOTONIC","boot_id_str":"synthetic-boot"},
             "source_time":None,"source_time_status_str":"UNKNOWN_NOT_EXPOSED_BY_SOURCE"},
         "payload":{"synthetic_fixture_only":True}}
    G.validate_sample(row)
    data=G.canonical_json(row)
    digest=hashlib.sha256(data).hexdigest()
    env=G.envelope_from_sample(row,digest,"synthetic-not-resolved",len(data))
    before=copy.deepcopy(env)
    ref=R.unverified_ref_from_envelope(env)
    N.check_ref_integer_domain(ref)
    assert env==before and ref["payload_sha256_hex"]==digest
    assert ref["observation_id"]==env["observation_id_str"]
    return G.canonical_json(ref),ref,(owner/lock["schema"]).read_bytes()

class NativeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.req,cls.reference,cls.ref,cls.schema=(FIX[k] for k in ("workspace","request","raw","ref","schema"))
        cls.sel={"source_link_id":"link-002","source_id":cls.ref["source_id"],
                 "reference_frame_id":cls.ref["reference_frame_id"],"generation":"synthetic-export-1",
                 "observation_id":cls.ref["observation_id"],"reference_digest":E.hash_bytes(cls.reference)}
        cls.desc=A.descriptor(cls.sel["generation"])
        cls.pin=cls.desc["descriptor_digest"]
        cls.result=A.project_reference(cls.raw,SCOPE,cls.req,cls.sel,cls.reference,cls.schema,expected_descriptor_digest=cls.pin)
        cls.record=cls.result["batch"]["items"][0]["record"]
    def reject(self,fn,code=None):
        with self.assertRaises(E.EvidenceError) as cm:fn()
        if code is not None:self.assertEqual(str(cm.exception),code)
    def project(self,**changes):
        args={"workspace_raw":self.raw,"scope":SCOPE,"request":self.req,"selection":self.sel,
              "raw_reference":self.reference,"owner_schema_bytes":self.schema,"expected_descriptor_digest":self.pin}
        return A.project_reference(**{**args,**changes})
    def altered_ref(self,mutate):
        ref=copy.deepcopy(self.ref);mutate(ref)
        raw=json.dumps(ref,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        return raw,{**self.sel,"reference_digest":E.hash_bytes(raw)}
    def test_exact_native_envelope(self):
        r=self.record
        self.assertEqual(r["source"]["kind"],"openrgd_adapter")
        self.assertEqual(r["source"]["record_id"],self.ref["observation_id"])
        self.assertEqual(r["source"]["record_revision"],"reference-v1")
        self.assertEqual(r["source"]["raw_commitment"]["digest"],E.hash_bytes(self.reference))
        self.assertEqual(r["source"]["raw_commitment"]["byte_length"],len(self.reference))
        self.assertEqual(r["kind"],"document_reference")
        self.assertEqual(r["observation"],{"class":"assertion","method":"RI supplied metadata projection",
                                            "time":{"basis":"unknown","value":None,"uncertainty_ms":None}})
        self.assertIsNone(r["artifact"]);self.assertEqual(r["collection_state"],"unknown")
        self.assertEqual(r["revision"],1);self.assertIsNone(r["previous_revision_digest"])
    def test_exact_determinism(self):
        self.assertEqual(self.result,self.project())
        self.assertEqual(self.desc,A.descriptor(self.sel["generation"]))
    def test_raw_reference_and_payload_domains_are_distinct(self):
        t=self.result["local_trace"];v=self.result["exchange_receipt"]["records"][0]["verification"]
        self.assertEqual(t["declared_payload_digest"],"sha256:"+self.ref["payload_sha256_hex"])
        self.assertNotEqual(t["declared_payload_digest"],t["supplied_reference_digest"])
        self.assertEqual(v["raw_source"]["state"],"matched_reported_commitment")
        self.assertEqual(v["raw_source"]["observed_digest"],t["supplied_reference_digest"])
        self.assertEqual(v["artifact"]["state"],"not_supplied")
        self.assertIsNone(v["artifact"]["reported_digest"])
    def test_no_authority_or_review_promotion(self):
        v=self.result["exchange_receipt"]["records"][0]["verification"]
        self.assertEqual(v["provenance_state"],"not_established")
        self.assertEqual(v["signature_state"],"not_supplied")
        self.assertEqual(v["freshness_state"],"unknown")
        self.assertEqual(self.result["exchange_receipt"]["sequence_state"],"not_evaluated")
        self.assertEqual(self.result["exchange_receipt"]["intake_state"],"not_admitted")
        self.assertEqual(self.result["exchange_receipt"]["custody_state"],"not_established")
        self.assertEqual(self.result["local_trace"]["owner_admission"],"hold")
    def test_passport_inventory_unchanged(self):
        baseline=P.build_passport(self.raw,SCOPE,self.req)
        p=self.result["passport"]
        self.assertEqual(p["inventory"],baseline["inventory"])
        self.assertEqual(p["passport_id"],baseline["passport_id"])
        entries=[x for x in p["evidence"] if x["origin"]=="unassociated_exchange_candidate"]
        self.assertEqual(len(entries),1);self.assertIsNone(entries[0]["source_record_id"])
        self.assertEqual(p["review_state"],"not_evaluated")
    def test_wrong_schema_pin(self):
        self.reject(lambda:self.project(owner_schema_bytes=self.schema+b"\n"),"NATIVE_OWNER_SCHEMA_PIN_MISMATCH")
    def test_wrong_reference_pin(self):
        self.reject(lambda:self.project(raw_reference=self.reference+b"\n"),"NATIVE_REFERENCE_PIN_MISMATCH")
    def test_bad_descriptor_pin(self):
        self.reject(lambda:self.project(expected_descriptor_digest="sha256:"+"0"*64),"SDK_DESCRIPTOR_PIN_MISMATCH")
    def test_wrong_workspace_and_subject(self):
        self.reject(lambda:self.project(request={**self.req,"workspace_digest":"sha256:"+"0"*64}),"PASSPORT_WORKSPACE_PIN_MISMATCH")
        self.reject(lambda:self.project(request={**self.req,"configuration_digest":"sha256:"+"0"*64}),"PASSPORT_CONFIGURATION_PIN_MISMATCH")
        self.reject(lambda:self.project(scope={**SCOPE,"project_id":"foreign"}))
    def test_no_implicit_instance_binding(self):
        for link in ("link-001","link-003","missing"):
            self.reject(lambda:self.project(selection={**self.sel,"source_link_id":link}),"NATIVE_DOCUMENTARY_LINK_MISMATCH")
    def test_exact_source_and_frame_binding(self):
        for field in ("source_id","reference_frame_id"):
            self.reject(lambda:self.project(selection={**self.sel,field:"different"}),"NATIVE_REFERENCE_SELECTION_MISMATCH")
    def test_no_supplied_authority_fields(self):
        for field in ("source_verified","robot_binding_verified","history_committed","actuation_enabled"):
            raw,sel=self.altered_ref(lambda x:x.update({field:True}))
            self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_OWNER_REFERENCE_SCHEMA_INVALID")
    def test_unknown_origin_and_metadata_only(self):
        for field,value in (("origin_status","source_claimed_physical"),("origin_status","source_declared_simulated"),
                            ("integrity_status","verified_local_hash")):
            raw,sel=self.altered_ref(lambda x:x.update({field:value}))
            self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_REFERENCE_PROFILE_UNSUPPORTED")
    def test_no_inferred_time(self):
        raw,sel=self.altered_ref(lambda x:x["time"].update(source_measurement_time="2026-12-22T00:00:00Z"))
        self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_OWNER_REFERENCE_SCHEMA_INVALID")
    def test_unsupported_modality(self):
        raw,sel=self.altered_ref(lambda x:x.update(modality="rgb",payload_media_type="image/jpeg"))
        self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_MODALITY_UNSUPPORTED")
    def test_safe_counter_domain(self):
        for value in (True,-1,1<<53):
            raw,sel=self.altered_ref(lambda x:x.update(sample_sequence=value))
            self.reject(lambda:self.project(raw_reference=raw,selection=sel))
    def test_reference_is_not_a_path_or_access_grant(self):
        raw,sel=self.altered_ref(lambda x:x.update(payload_ref="/synthetic/forbidden"))
        self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_OWNER_REFERENCE_SCHEMA_INVALID")
        self.reject(lambda:self.project(selection={**self.sel,"authorized":True}),"NATIVE_SELECTION_INVALID")
    def test_bounded_reader(self):
        raw=b"x"*(A.MAX_REFERENCE+1);sel={**self.sel,"reference_digest":E.hash_bytes(raw)}
        self.reject(lambda:self.project(raw_reference=raw,selection=sel),"NATIVE_REFERENCE_LIMIT")
        raw=b'{"observation_id":"a","observation_id":"b"}';sel={**self.sel,"reference_digest":E.hash_bytes(raw)}
        self.reject(lambda:self.project(raw_reference=raw,selection=sel),"DUPLICATE_KEY")
    def test_same_id_changed_bytes_not_new_lineage(self):
        # A changed raw reference under the same retained identity is not silently
        # converted into a correction or an independently accepted record.
        raw,sel=self.altered_ref(lambda x:x.update(payload_size_bytes=x["payload_size_bytes"]+1))
        other=self.project(raw_reference=raw,selection=sel)["batch"]["items"][0]["record"]
        self.assertEqual(other["evidence_id"],self.record["evidence_id"])
        self.assertNotEqual(other["record_digest"],self.record["record_digest"])
        view=P.source_view(self.raw,SCOPE,self.req)
        self.assertEqual(E.classify_revision([self.record],other,SCOPE,view["context"]),"conflict")
    def test_exact_raw_serialization(self):
        raw=self.reference+b"\n";sel={**self.sel,"reference_digest":E.hash_bytes(raw)}
        other=self.project(raw_reference=raw,selection=sel)["batch"]["items"][0]["record"]
        self.assertEqual(other["evidence_id"],self.record["evidence_id"])
        self.assertNotEqual(other["source"]["raw_commitment"]["digest"],self.record["source"]["raw_commitment"]["digest"])
    def test_simulation_is_separate(self):
        w=json.loads(self.raw);cfg=next(r for r in w["configuration"]["revisions"] if r["id"]=="rev-004")
        req={**self.req,"instance_id":cfg["instance_id"],"configuration_revision_id":cfg["id"],"configuration_digest":cfg["snapshot_digest"]}
        self.reject(lambda:self.project(request=req,selection={**self.sel,"source_link_id":"link-004"}),"NATIVE_DOCUMENTARY_SUBJECT_UNSUPPORTED")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner",type=Path,required=True)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    raw,ref,schema=owner_fixture(a.owner)
    FIX.update(workspace=E.read_bounded(a.b5/"adapter-workspace.json",P.MAX_WORKSPACE),
               request=json.loads((a.b5/"signed-request.json").read_bytes()),raw=raw,ref=ref,schema=schema)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NativeTest))
    if not result.wasSuccessful():raise SystemExit(1)
    a.out.mkdir(exist_ok=False)
    c=NativeTest
    for name,obj in c.result.items():
        (a.out/(name+".json")).write_bytes(P.canonical(obj))
    (a.out/"synthetic-owner-reference.json").write_bytes(raw)
    report={"status":"PASS","meaning":"SYNTHETIC_SUPPLIED_METADATA_CONTRACT_ONLY","checks":result.testsRun,
            "owner_commit":A.RI_COMMIT,"owner_schema_git_blob":A.RI_SCHEMA_BLOB,
            "batch_digest":c.result["batch"]["batch_digest"],"passport_digest":c.result["passport"]["passport_digest"],
            "owner_admission":"HOLD","live_collection":"NOT_EXECUTED"}
    (a.out/"receipt.json").write_bytes(P.canonical(report))
    print("RC-013C.1 ACCEPTANCE",json.dumps(report))
if __name__=="__main__":main()
