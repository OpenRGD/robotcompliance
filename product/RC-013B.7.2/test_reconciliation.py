#!/usr/bin/env python3
"""Synthetic successor contract qualification. No source-owner or release admission."""
import argparse
import copy
import importlib.util
import json
import subprocess
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location("rc_sdk_v2",HERE.parent/"RC-013B.6"/"sdk_v2.py")
X=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(X)
S,E,V,P=X.S,X.E,X.V,X.P
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
FIX={}
RAW=b"synthetic versioned exporter record\n"

def change(obj,fn):
    out=copy.deepcopy(obj);fn(out);return out

def digest_receipt(receipt):
    receipt["receipt_digest"]=V.digest(V.RECEIPT,"receipt",V.without(receipt,"receipt_digest"))
    return receipt

def outer_digest(obj,profile,field,key):
    obj[key]=S.hash_object(profile,field,V.without(obj,key));return obj

def sign_message(message,selector):
    return json.loads(subprocess.run(["node",str(HERE.parent/"RC-013B.4"/"test_keys.cjs"),selector],
                        input=message,check=True,capture_output=True,timeout=10).stdout)

def public_entry(descriptor,subject,selector):
    pub=sign_message(b"",selector)["public_key_spki_hex"]
    return {"key_id":V.key_fingerprint(pub),"public_key_spki_hex":pub,"purpose":"evidence_attestation",
            "state":"active","source":descriptor["source"],"subject":subject}

def seal_policy(keys):
    body={"version":V.VERSIONS["policy"],"meaning":"CALLER_PINNED_LOCAL_POLICY_ONLY","scope":SCOPE,
          "policy_id":"fixture-successor-policy","revision":1,"keys":keys}
    return {**body,"policy_digest":V.digest(V.POLICY,"policy",body)}

def sign(record,key,selector,sequence=1,previous=None):
    _,message=S.signing_request(record,key["key_id"],sequence,previous)
    return S.attach_signature(record,key["public_key_spki_hex"],sequence,previous,sign_message(message,selector)["signature_hex"])

def item(record,d,profile=X.IDENTITY_V2,attestation=None):
    return {"record":record,"descriptor_digest":d["descriptor_digest"],"identity_profile":profile,"attestation":attestation}

def pins(ds):
    return sorted(d["descriptor_digest"] for d in ds)

class SuccessorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.req,cls.old_vector=FIX["workspace"],FIX["request"],FIX["v1"]
        cls.view=P.source_view(cls.raw,SCOPE,cls.req);cls.subject=cls.view["subject"];cls.ctx=cls.view["context"]
        src={"kind":"external_adapter","namespace":"fixture-successor","generation":"generation-a",
             "producer_id":"fixture-exporter","producer_version":"1.0.0",
             "normalization":{"id":"fixture-normalization","version":"1"}}
        caps={"envelope_version":E.VERSION,"evidence_kinds":["event_report","reported_test"],
              "observation_classes":["assertion","reported_observation"],"signing":"optional_ed25519",
              "raw_source_bytes":True,"artifact_bytes":True,"max_records":4,
              "max_payload_bytes":65536,"max_aggregate_payload_bytes":131072}
        cls.d1=S.make_descriptor(src,caps)
        cls.d2=S.make_descriptor({**src,"producer_version":"1.1.0","normalization":{"id":"fixture-normalization","version":"2"}},caps)
        cls.ds=[cls.d1,cls.d2];cls.pins=pins(cls.ds)
        cls.meta={"record_id":"fixture-source-record","record_revision":"r1","kind":"reported_test",
                  "title":"Synthetic evidence","notes":None,
                  "observation":{"class":"reported_observation","method":"Synthetic report",
                                 "time":{"basis":"unknown","value":None,"uncertainty_ms":None}},
                  "raw_source_bytes":RAW,"collection_state":"reported_collected"}
        cls.r1=X.make_record(cls.d1,cls.d1["descriptor_digest"],SCOPE,cls.subject,cls.ctx,**cls.meta)
        cls.r2=X.make_record(cls.d2,cls.d2["descriptor_digest"],SCOPE,cls.subject,cls.ctx,
                            previous=cls.r1,**{**cls.meta,"record_revision":"r2"})
        cls.k1=public_entry(cls.d1,cls.subject,"fixture-a")
        cls.k2=public_entry(cls.d2,cls.subject,"fixture-b")
        cls.policy=seal_policy([cls.k1,cls.k2]);cls.policy_pin=cls.policy["policy_digest"]
        cls.a1=sign(cls.r1,cls.k1,"fixture-a")
        cls.a2=sign(cls.r2,cls.k2,"fixture-b")
        cls.items=[item(cls.r1,cls.d1,attestation=cls.a1),item(cls.r2,cls.d2,attestation=cls.a2)]
        cls.batch=X.make_batch(cls.ds,cls.pins,SCOPE,cls.subject,cls.ctx,cls.items)
        cls.payloads={r["record_digest"]:{"raw_source_bytes":RAW,"artifact_bytes":None} for r in (cls.r1,cls.r2)}
        cls.receipt,_=X.verify_exchange(cls.batch,cls.ds,cls.pins,SCOPE,cls.subject,cls.ctx,payloads=cls.payloads,
                                       policy=cls.policy,expected_policy_digest=cls.policy_pin)

    def reject(self,code,fn,*args,**kw):
        with self.assertRaises(E.EvidenceError) as cm:fn(*args,**kw)
        self.assertEqual(str(cm.exception),code)

    def make(self,d,previous=None,**meta):
        return X.make_record(d,d["descriptor_digest"],SCOPE,self.subject,self.ctx,previous=previous,
                             **{**self.meta,**meta})

    def batch_of(self,items,descriptors=None,**kw):
        ds=self.ds if descriptors is None else descriptors
        return X.make_batch(ds,pins(ds),SCOPE,self.subject,self.ctx,items,**kw)

    def verify(self,batch=None,descriptors=None,**kw):
        ds=self.ds if descriptors is None else descriptors
        return X.verify_exchange(self.batch if batch is None else batch,ds,pins(ds),SCOPE,self.subject,self.ctx,**kw)

    def test_revision_across_producer_and_normalizer_versions(self):
        self.assertEqual(self.r1["evidence_id"],self.r2["evidence_id"])
        self.assertEqual(self.r2["previous_revision_digest"],self.r1["record_digest"])
        self.assertEqual(E.classify_revision([self.r1],self.r2,SCOPE,self.ctx),"append_candidate")
        self.assertEqual(self.receipt["records"][0]["verification"]["provenance_state"],"local_policy_match")
        self.assertEqual(self.receipt["records"][1]["verification"]["provenance_state"],"local_policy_match")
        self.assertEqual(self.receipt["sequence_state"],"not_evaluated")
        self.assertEqual(self.receipt["intake_state"],"not_admitted")
        self.assertEqual(self.batch,self.batch_of(self.items[::-1],self.ds[::-1]))

    def test_versions_do_not_inherit_signing_authority(self):
        old_signature=sign(self.r2,self.k1,"fixture-a",2,self.a1["attestation_digest"])
        b=self.batch_of([self.items[0],item(self.r2,self.d2,attestation=old_signature)])
        r,_=self.verify(b,policy=self.policy,expected_policy_digest=self.policy_pin)
        self.assertEqual(r["records"][1]["verification"]["signature_state"],"valid")
        self.assertEqual(r["records"][1]["verification"]["policy_state"],"source_mismatch")
        self.assertEqual(r["records"][1]["verification"]["provenance_state"],"rejected")
        # A new key stream does not automatically acquire an old evidence lineage.
        self.assertEqual(V.classify_sequence([],{"record":self.r2,"attestation":self.a2},SCOPE,self.ctx,
                         self.policy,self.policy_pin)["state"],"conflict")

    def test_independent_descriptor_pins_and_exact_source(self):
        self.reject("SDK_DESCRIPTOR_PIN_MISMATCH",X.validate_batch,self.batch,self.ds,
                    sorted([self.d1["descriptor_digest"],"sha256:"+"0"*64]),SCOPE,self.subject,self.ctx)
        wrong=change(self.items,lambda a:a[1].update(descriptor_digest=self.d1["descriptor_digest"]))
        self.reject("SDK_DESCRIPTOR_USAGE_MISMATCH",self.batch_of,wrong)
        self.reject("SDK_SOURCE_DESCRIPTOR_MISMATCH",self.batch_of,wrong,[self.d1])
        d=S.make_descriptor({**self.d2["source"],"generation":"other-generation"},self.d2["capabilities"])
        self.reject("SDK_STABLE_SOURCE_MISMATCH",X.descriptor_index,[self.d1,d],pins([self.d1,d]))

    def test_capability_is_evaluated_per_record(self):
        d=S.make_descriptor(self.d2["source"],{**self.d2["capabilities"],"evidence_kinds":["event_report"]})
        self.reject("SDK_CAPABILITY_MISMATCH",self.batch_of,[self.items[0],item(self.r2,d)],[self.d1,d])

    def test_class_and_kind_create_distinct_lineages(self):
        assertion=self.make(self.d1,record_revision="r2",observation={**self.meta["observation"],"class":"assertion"})
        other_kind=self.make(self.d1,record_revision="r3",kind="event_report")
        self.assertEqual(len({x["evidence_id"] for x in (self.r1,assertion,other_kind)}),3)
        self.assertTrue(all(x["revision"]==1 for x in (assertion,other_kind)))
        self.reject("SDK_PREVIOUS_RECORD_MISMATCH",self.make,self.d1,self.r1,
                    record_revision="r4",observation={**self.meta["observation"],"class":"assertion"})
        b=self.batch_of([item(x,self.d1) for x in (self.r1,assertion,other_kind)],[self.d1])
        result=X.project_passport(self.raw,SCOPE,self.req,b,[self.d1],pins([self.d1]))
        self.assertEqual(result["passport"]["inventory"],P.build_passport(self.raw,SCOPE,self.req)["inventory"])
        self.assertEqual(len([e for e in result["passport"]["evidence"] if e["source_record_id"] is None]),3)

    def test_reclassification_requires_unique_source_revision(self):
        r=self.make(self.d1,observation={**self.meta["observation"],"class":"assertion"})
        self.reject("SDK_SOURCE_REPLAY",self.batch_of,[item(r,self.d1),item(self.r1,self.d1)],[self.d1])

    def test_sequence_can_distinguish_new_classification(self):
        r=self.make(self.d1,record_revision="r2",observation={**self.meta["observation"],"class":"assertion"})
        a=sign(r,self.k1,"fixture-a",2,self.a1["attestation_digest"])
        self.assertEqual(V.classify_sequence([{"record":self.r1,"attestation":self.a1}],
                    {"record":r,"attestation":a},SCOPE,self.ctx,self.policy,self.policy_pin)["state"],"append_candidate")

    def test_legacy_genesis_pinned_continuation(self):
        d1=self.old_vector["descriptor"]
        d2=S.make_descriptor({**d1["source"],"producer_version":"2.0.0","normalization":{"id":"vendor-test-report","version":"2"}},d1["capabilities"])
        old_items=self.old_vector["batch"]["items"]
        old=old_items[-1]["record"]
        correction=X.make_record(d2,d2["descriptor_digest"],SCOPE,self.subject,self.ctx,previous=old,
            identity_profile=X.IDENTITY_V1,record_id=old["source"]["record_id"],record_revision="3",
            kind=old["kind"],title=old["title"],notes="New synthetic correction",observation=old["observation"])
        self.assertEqual(correction["evidence_id"],old["evidence_id"])
        self.assertEqual(correction["previous_revision_digest"],old["record_digest"])
        items=[item(x["record"],d1,X.IDENTITY_V1,x["attestation"]) for x in old_items]+[item(correction,d2,X.IDENTITY_V1)]
        anchors={old_items[0]["record"]["evidence_id"]:old_items[0]["record"]["record_digest"]}
        self.reject("SDK_LEGACY_GENESIS_PIN_REQUIRED",self.batch_of,items,[d1,d2])
        b=self.batch_of(items,[d1,d2],legacy_genesis_pins=anchors)
        r,cases=self.verify(b,[d1,d2],legacy_genesis_pins=anchors)
        self.assertEqual(len(cases),3);self.assertEqual(r["legacy_genesis_pins"],X.anchor_rows(anchors))
        self.assertEqual([x["record"] for x in b["items"]][:2],[x["record"] for x in old_items])
        self.reject("SDK_LEGACY_GENESIS_PIN_REQUIRED",self.batch_of,items,[d1,d2],legacy_genesis_pins={k:"sha256:"+"0"*64 for k in anchors})
        self.reject("SDK_LEGACY_GENESIS_NOT_ALLOWED",X.make_record,d2,d2["descriptor_digest"],SCOPE,self.subject,self.ctx,
                    identity_profile=X.IDENTITY_V1,**self.meta)

    def test_v1_v2_parallel_same_classification_rejected(self):
        legacy=S.make_record(self.d1,self.d1["descriptor_digest"],SCOPE,self.subject,self.ctx,**self.meta)
        newer=self.make(self.d1,record_revision="r2")
        anchors={legacy["evidence_id"]:legacy["record_digest"]}
        self.reject("SDK_CLASSIFICATION_LINEAGE_COLLISION",self.batch_of,
                    [item(legacy,self.d1,X.IDENTITY_V1),item(newer,self.d1)],[self.d1],legacy_genesis_pins=anchors)

    def test_missing_history_and_duplicate_rejected(self):
        self.reject("SDK_LINEAGE_INVALID",self.batch_of,[self.items[1]],[self.d2])
        self.reject("SDK_SOURCE_REPLAY",self.batch_of,[self.items[0]]*2,[self.d1])

    def test_reported_length_is_not_transferred_length(self):
        commitment={"profile":"RC_RAW_BYTES_SHA256_V1","digest":"sha256:"+"a"*64,"byte_length":5_000_000_000}
        r=self.make(self.d1,raw_source_bytes=None,reported_raw_commitment=commitment)
        b=self.batch_of([item(r,self.d1)],[self.d1])
        receipt,_=self.verify(b,[self.d1])
        state=receipt["records"][0]["verification"]["raw_source"]
        self.assertEqual(state["reported_byte_length"],5_000_000_000)
        self.assertEqual(state["state"],"not_supplied")
        actual={r["record_digest"]:{"raw_source_bytes":b"x","artifact_bytes":None}}
        receipt,_=self.verify(b,[self.d1],payloads=actual)
        self.assertEqual(receipt["records"][0]["verification"]["raw_source"]["state"],"mismatch")
        actual[r["record_digest"]]["raw_source_bytes"]=b"x"*65537
        self.reject("SDK_PAYLOAD_LIMIT",self.verify,b,[self.d1],payloads=actual)

    def test_actual_payload_aggregate_limits(self):
        d=S.make_descriptor(self.d1["source"],{**self.d1["capabilities"],"max_aggregate_payload_bytes":65536})
        a=self.make(d);b=self.make(d,a,record_revision="r2")
        batch=self.batch_of([item(a,d),item(b,d)],[d])
        payloads={x["record_digest"]:{"raw_source_bytes":b"x"*40000,"artifact_bytes":None} for x in (a,b)}
        self.reject("SDK_AGGREGATE_PAYLOAD_LIMIT",self.verify,batch,[d],payloads=payloads)

    def test_receipt_digest_and_state_coherence(self):
        r=self.receipt["records"][0]["verification"]
        self.assertEqual(V.decode_document(E.canonical(r),"receipt"),r)
        bad=change(r,lambda x:x.update(receipt_digest="sha256:"+"0"*64))
        self.reject("PROVENANCE_RECEIPT_DIGEST_MISMATCH",V.decode_document,E.canonical(bad),"receipt")
        for patch in ({"signature_state":"invalid"},{"policy_state":"key_revoked"},{"attestation_digest":None}):
            bad=digest_receipt(change(r,lambda x:x.update(patch)))
            code="PROVENANCE_ATTESTATION_REFERENCE_INCONSISTENT" if "attestation_digest" in patch else "PROVENANCE_STATES_INCONSISTENT"
            self.reject(code,V.decode_document,E.canonical(bad),"receipt")
        bad=digest_receipt(change(r,lambda x:x["raw_source"].update(length_state="mismatch")))
        self.reject("PROVENANCE_BYTES_INCONSISTENT",V.decode_document,E.canonical(bad),"receipt")

    def test_nested_receipts_are_checked_in_all_readers(self):
        bad=copy.deepcopy(self.receipt);v=bad["records"][0]["verification"]
        v["signature_state"]="invalid";digest_receipt(v)
        outer_digest(bad,X.PROFILES["receipt"],"receipt","receipt_digest")
        self.reject("PROVENANCE_STATES_INCONSISTENT",X.decode,S.canonical(bad),"receipt")
        v1=copy.deepcopy(self.old_vector["exchange_receipt"])
        v=v1["records"][0]["verification"];v["raw_source"]["length_state"]="mismatch";digest_receipt(v)
        outer_digest(v1,S.RECEIPT,"receipt","receipt_digest")
        self.reject("PROVENANCE_BYTES_INCONSISTENT",S.decode,S.canonical(v1),"receipt")
        passport=copy.deepcopy(self.old_vector["passport"]);v=passport["evidence"][0]["verification"]
        v["provenance_state"]="local_policy_match";digest_receipt(v)
        passport["passport_digest"]=P.hash_object(P.PROFILE,"passport",V.without(passport,"passport_digest"))
        self.reject("PROVENANCE_STATES_INCONSISTENT",P.decode_manifest,P.canonical(passport))

    def test_recompute_rejects_consistent_but_different_receipt(self):
        bad=copy.deepcopy(self.receipt);v=bad["records"][0]["verification"]
        v["raw_source"]["observed_digest"]="sha256:"+"0"*64;v["raw_source"]["state"]="mismatch";digest_receipt(v)
        outer_digest(bad,X.PROFILES["receipt"],"receipt","receipt_digest")
        X.decode(S.canonical(bad),"receipt")
        self.reject("SDK_RECEIPT_RECOMPUTATION_MISMATCH",X.verify_receipt,bad,self.batch,self.ds,self.pins,
                    SCOPE,self.subject,self.ctx,payloads=self.payloads,policy=self.policy,expected_policy_digest=self.policy_pin)

    def test_key_and_signature_profile(self):
        self.assertTrue(V.strict_ed25519_point(V.public_key_bytes(self.k1["public_key_spki_hex"])))
        for point in (bytes(32),b"\x01"+bytes(31),b"\xff"*32):
            self.assertFalse(V.strict_ed25519_point(point))
        entry=copy.deepcopy(self.k1);entry["public_key_spki_hex"]="302a300506032b6570032100"+("01"+"00"*31)
        entry["key_id"]=V.key_fingerprint(entry["public_key_spki_hex"])
        policy=seal_policy([entry])
        self.reject("PUBLIC_KEY_POINT_INVALID",V.validate_policy,policy,SCOPE,V.validate_context(self.ctx,SCOPE),policy["policy_digest"])
        self.assertFalse(V.verify_ed25519(self.k1["public_key_spki_hex"],V.signing_bytes(self.a1),"00"*64))
        sig=self.a1["signature_hex"][:64]+V.ED25519_L.to_bytes(32,"little").hex()
        self.assertFalse(V.verify_ed25519(self.k1["public_key_spki_hex"],V.signing_bytes(self.a1),sig))

    def test_date_domain_is_runtime_independent(self):
        self.assertFalse(E.utc_milliseconds("2026-12-20T24:00:00.000Z"))
        self.assertFalse(E.utc_milliseconds("2026-12-20T23:60:00.000Z"))
        self.assertTrue(E.utc_milliseconds("2026-12-20T23:59:59.999Z"))

    def test_v1_exchange_and_passport_vectors_are_unchanged(self):
        old=self.old_vector
        d,b=old["descriptor"],old["batch"]
        payloads={k:{f:bytes.fromhex(v) if v is not None else None for f,v in val.items()} for k,val in old["payloads"].items()}
        out=S.project_passport(self.raw,SCOPE,self.req,b,d,old["descriptor_pin"],payloads=payloads,
                               policy=old["policy"],expected_policy_digest=old["policy_pin"])
        self.assertEqual(out["exchange_receipt"],old["exchange_receipt"])
        self.assertEqual(out["passport"],old["passport"])
        self.assertEqual(b["batch_digest"],"sha256:52bbe9df6e93a2343e9dd433d042064fb3dce3a88ebd91f861b039b921866535")
        self.assertEqual(out["exchange_receipt"]["receipt_digest"],"sha256:90541cfa7a5409f68c665afba71a005a68402d25357d61cbd06027baa1d35c8b")
        self.assertEqual(out["passport"]["passport_digest"],"sha256:ca05e8b3111224ff95ffea7e3f6ee30bf5b54c46e3d83ab7532faaa631c16884")

    def test_closed_successor_wire_and_scope(self):
        self.reject("DUPLICATE_KEY",X.decode,b'{"a":1,"\\u0061":2}',"batch")
        self.reject("SDK_VERSION_INVALID",X.decode,S.canonical(self.old_vector["batch"]),"batch")
        bad=change(self.batch,lambda x:x.update(approved=True))
        outer_digest(bad,X.PROFILES["batch"],"batch","batch_digest")
        self.reject("SDK_V2_SCHEMA_INVALID",X.decode,S.canonical(bad),"batch")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b5",type=Path,required=True)
    parser.add_argument("--b6",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    FIX.update(workspace=E.read_bounded(a.b5/"adapter-workspace.json",P.MAX_WORKSPACE),
               request=json.loads(E.read_bounded(a.b5/"signed-request.json",E.MAX_BYTES)),
               v1=E.parse_raw(E.read_bounded(a.b6/"vendor-vector.json",S.MAX_BYTES),limit=S.MAX_BYTES,max_nodes=S.MAX_NODES,max_items=128))
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SuccessorTest)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():raise SystemExit(1)
    c=SuccessorTest
    out=X.project_passport(c.raw,SCOPE,c.req,c.batch,c.ds,c.pins,payloads=c.payloads,policy=c.policy,expected_policy_digest=c.policy_pin)
    a.out.mkdir(exist_ok=False)
    for name,value in (("batch",c.batch),("descriptor-set",c.ds),("exchange-receipt",out["exchange_receipt"]),("passport",out["passport"])):
        (a.out/(name+".json")).write_bytes(S.canonical(value))
    receipt={"status":"PASS","meaning":"SYNTHETIC_SUCCESSOR_ACCEPTANCE_ONLY","checks":result.testsRun,
             "batch_digest":c.batch["batch_digest"],"receipt_digest":out["exchange_receipt"]["receipt_digest"],
             "passport_digest":out["passport"]["passport_digest"],"independent_retest":"NOT_EXECUTED"}
    (a.out/"receipt.json").write_bytes(S.canonical(receipt))
    print("RC-013B.7.2 QUALIFICATION",json.dumps(receipt))

if __name__=="__main__":main()
