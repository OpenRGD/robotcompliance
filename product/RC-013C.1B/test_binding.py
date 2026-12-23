#!/usr/bin/env python3
"""C.1B retained binding checks and actual upstream purpose-denial control."""
import argparse
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import binding as B

A,E,P=B.A,B.E,B.A.P
HERE=Path(__file__).resolve().parent
# Reuse C.1A's actual pinned owner source fixture, not a second RI producer.
sys.path.insert(0,str(HERE.parent/"RC-013C.1"))
from test_native import owner_fixture
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
FIX={}
PROPOSED_PURPOSE="robotcompliance"

class BindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.req,cls.reference,cls.ref,cls.schema=(FIX[k] for k in ("workspace","request","raw","ref","schema"))
        cls.sel={"source_link_id":"link-002","source_id":cls.ref["source_id"],
                 "reference_frame_id":cls.ref["reference_frame_id"],"generation":"synthetic-export-1",
                 "observation_id":cls.ref["observation_id"],"reference_digest":E.hash_bytes(cls.reference)}
        # This is fixture setup only, not a production binding issuer.
        # The independent expected link is the original pinned B.1 fixture row.
        links=json.loads((HERE.parent/"RC-013B.1B/fixture.json").read_bytes())["links"]
        cls.link=next(x for x in links if x["id"]=="link-002")
        cls.pin=A.descriptor(cls.sel["generation"])["descriptor_digest"]
        cls.expected={"scope":SCOPE,"request":cls.req,"selection":cls.sel,
                      "source_link":cls.link,"descriptor_digest":cls.pin}
        cls.result=B.project_bound_reference(cls.raw,SCOPE,cls.req,cls.sel,cls.reference,cls.schema,
                                             expected_binding=cls.expected)

    def reject(self,fn,code=None):
        with self.assertRaises(E.EvidenceError) as cm:fn()
        if code is not None:self.assertEqual(str(cm.exception),code)

    def project(self,**changes):
        args={"workspace_raw":self.raw,"scope":SCOPE,"request":self.req,"selection":self.sel,
              "raw_reference":self.reference,"owner_schema_bytes":self.schema,"expected_binding":self.expected}
        return B.project_bound_reference(**{**args,**changes})

    def test_exact_binding_preserves_original_projection(self):
        old=A.project_reference(self.raw,SCOPE,self.req,self.sel,self.reference,self.schema,expected_descriptor_digest=self.pin)
        self.assertEqual(self.result,old)
        self.assertEqual(self.result["batch"]["batch_digest"],
                         "sha256:dd3a928cf8f40df7977ac390a0295d1236bc8d828bcfc86c80325b1f42b54075")
        self.assertEqual(self.result["passport"]["passport_digest"],
                         "sha256:ef03974dfe36a010d7ba5e426ffb8d315f14bbcb84dcbc128c6e54facfcefce3")

    def test_deterministic_and_no_mutation(self):
        before=copy.deepcopy(self.expected)
        self.assertEqual(self.result,self.project())
        self.assertEqual(before,self.expected)

    def test_closed_retained_binding(self):
        for extra in ("authorized","owner_approved","purpose","access_token"):
            self.reject(lambda:self.project(expected_binding={**self.expected,extra:True}),"NATIVE_RETAINED_BINDING_INVALID")
        self.reject(lambda:self.project(expected_binding={k:v for k,v in self.expected.items() if k!="source_link"}),
                    "NATIVE_RETAINED_BINDING_INVALID")
        self.reject(lambda:self.project(expected_binding={**self.expected,"source_link":None}),"NATIVE_RETAINED_BINDING_INVALID")
        self.reject(lambda:self.project(expected_binding=None),"NATIVE_RETAINED_BINDING_INVALID")

    def test_scope_and_request_are_independent_pins(self):
        self.reject(lambda:self.project(scope={**SCOPE,"project_id":"foreign"}),"NATIVE_RETAINED_BINDING_MISMATCH")
        for field,value in (("instance_id","unit-002"),("configuration_revision_id","rev-001"),
                            ("configuration_digest","sha256:"+"0"*64),("workspace_digest","sha256:"+"0"*64)):
            self.reject(lambda:self.project(request={**self.req,field:value}),"NATIVE_RETAINED_BINDING_MISMATCH")

    def test_every_selection_field_is_pinned(self):
        for field,value in (("source_link_id","link-001"),("source_id","different"),
                            ("reference_frame_id","different"),("generation","different-generation"),
                            ("observation_id","obs_"+"0"*32),("reference_digest","sha256:"+"0"*64)):
            self.reject(lambda:self.project(selection={**self.sel,field:value}),"NATIVE_RETAINED_BINDING_MISMATCH")

    def test_complete_source_link_compared_not_only_id(self):
        for field,value in (("namespace","other-console"),("generation","other-generation"),
                            ("local_id","instance-0002"),("source_revision","changed-revision"),
                            ("provenance_ref","different-reference")):
            link=copy.deepcopy(self.link);link["source"][field]=value
            self.reject(lambda:self.project(expected_binding={**self.expected,"source_link":link}),
                        "NATIVE_SOURCE_LINK_PIN_MISMATCH")

    def test_target_link_cannot_be_substituted(self):
        for field,value in (("target_id","unit-002"),("target_kind","model"),("state","verified")):
            link={**self.link,field:value}
            self.reject(lambda:self.project(expected_binding={**self.expected,"source_link":link}),
                        "NATIVE_SOURCE_LINK_PIN_MISMATCH")

    def test_wrong_descriptor_and_reference_bytes(self):
        self.reject(lambda:self.project(expected_binding={**self.expected,"descriptor_digest":"sha256:"+"0"*64}),
                    "SDK_DESCRIPTOR_PIN_MISMATCH")
        self.reject(lambda:self.project(raw_reference=self.reference+b"\n"),"NATIVE_REFERENCE_PIN_MISMATCH")
        self.reject(lambda:self.project(owner_schema_bytes=self.schema+b"\n"),"NATIVE_OWNER_SCHEMA_PIN_MISMATCH")

    def test_consistent_supplied_mapping_still_requires_actual_reference(self):
        sel={**self.sel,"source_id":"different-source"}
        self.reject(lambda:self.project(selection=sel,expected_binding={**self.expected,"selection":sel}),
                    "NATIVE_REFERENCE_SELECTION_MISMATCH")

    def test_consistent_supplied_pin_still_requires_actual_workspace(self):
        req={**self.req,"workspace_digest":"sha256:"+"0"*64}
        self.reject(lambda:self.project(request=req,expected_binding={**self.expected,"request":req}),
                    "PASSPORT_WORKSPACE_PIN_MISMATCH")

    def test_matching_local_pins_do_not_admit_source(self):
        r=self.result;receipt=r["exchange_receipt"]
        v=receipt["records"][0]["verification"]
        self.assertEqual(receipt["intake_state"],"not_admitted")
        self.assertEqual(receipt["custody_state"],"not_established")
        self.assertEqual(receipt["sequence_state"],"not_evaluated")
        self.assertEqual(v["provenance_state"],"not_established")
        self.assertEqual(v["signature_state"],"not_supplied")
        self.assertEqual(r["local_trace"]["owner_admission"],"hold")
        self.assertEqual(r["local_trace"]["robot_binding"],"declared_unverified")
        self.assertEqual(r["local_trace"]["current_authority"],"not_evaluated")
        self.assertEqual(r["passport"]["review_state"],"not_evaluated")

    def test_actual_owner_purpose_not_admitted(self):
        from reality_ingress import evidence_access as RI
        self.assertNotIn(PROPOSED_PURPOSE,RI.PURPOSES)
        self.assertTrue(Path(RI.__file__).resolve().is_relative_to(FIX["owner"].resolve()))
        with tempfile.TemporaryDirectory(prefix="rc-c1b-empty-") as tmp:
            root=Path(tmp).resolve();owner=object()
            reader=RI.LocalEvidenceReader(root,owner=owner,clock_ns=lambda:1000000000)
            with self.assertRaises(RI.AccessError) as cm:
                reader.register_evidence(owner,self.reference,purposes=frozenset({PROPOSED_PURPOSE}),
                                         retention_seconds=60,metadata_consent=True,payload_consent=False)
            self.assertEqual(str(cm.exception),"INVALID_POLICY_SCOPE")
            with self.assertRaises(RI.AccessError) as cm:
                reader.grant(owner,self.sel["observation_id"],purpose=PROPOSED_PURPOSE,ttl_seconds=10)
            self.assertEqual(str(cm.exception),"POLICY_DENIED")
            with patch.object(reader,"_resolve",side_effect=AssertionError("unexpected evidence access")):
                result=reader.read(object(),self.sel["observation_id"],purpose=PROPOSED_PURPOSE)
            self.assertEqual(result.status,"BLOCKED")
            self.assertIsNone(result.reference_json);self.assertIsNone(result.payload_bytes)
            stats=reader.stats(owner)
            self.assertEqual(stats["metadata_releases"],0);self.assertEqual(stats["payload_releases"],0)
            self.assertEqual(list(root.iterdir()),[])

    def test_actual_owner_different_purpose_is_not_reusable(self):
        from reality_ingress import evidence_access as RI
        with tempfile.TemporaryDirectory(prefix="rc-c1b-negative-purpose-") as tmp:
            root=Path(tmp).resolve();owner=object()
            reader=RI.LocalEvidenceReader(root,owner=owner,clock_ns=lambda:1000000000)
            # Negative synthetic control only: never perform a diagnostics read.
            reader.register_evidence(owner,self.reference,purposes=frozenset({"diagnostics"}),
                                     retention_seconds=60,metadata_consent=True,payload_consent=False)
            ch=reader.grant(owner,self.sel["observation_id"],purpose="diagnostics",ttl_seconds=10)
            with patch.object(reader,"_resolve",side_effect=AssertionError("unexpected evidence access")):
                result=reader.read(ch,self.sel["observation_id"],purpose=PROPOSED_PURPOSE)
            self.assertEqual(result.status,"BLOCKED")
            self.assertIsNone(result.reference_json);self.assertIsNone(result.payload_bytes)
            stats=reader.stats(owner)
            self.assertEqual(stats["metadata_releases"],0);self.assertEqual(stats["payload_releases"],0)
            self.assertEqual(list(root.iterdir()),[])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner",type=Path,required=True)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    raw,ref,schema=owner_fixture(args.owner)
    FIX.update(owner=args.owner,workspace=E.read_bounded(args.b5/"adapter-workspace.json",P.MAX_WORKSPACE),
               request=json.loads((args.b5/"signed-request.json").read_bytes()),raw=raw,ref=ref,schema=schema)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BindingTest))
    if not result.wasSuccessful():raise SystemExit(1)
    args.out.mkdir(exist_ok=False)
    report={"status":"PASS","meaning":"SYNTHETIC_DOCUMENTARY_BINDING_AND_PURPOSE_DENIAL_ONLY",
            "checks":result.testsRun,"owner_commit":A.RI_COMMIT,
            "batch_digest":BindingTest.result["batch"]["batch_digest"],
            "passport_digest":BindingTest.result["passport"]["passport_digest"],
            "existing_projection_unchanged":True,"proposed_purpose_state":"NOT_ADMITTED",
            "owner_admission":"HOLD","live_collection":"NOT_EXECUTED"}
    (args.out/"receipt.json").write_bytes(P.canonical(report))
    print("RC-013C.1B ACCEPTANCE",json.dumps(report))
if __name__=="__main__":main()
