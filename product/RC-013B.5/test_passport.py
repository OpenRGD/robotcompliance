#!/usr/bin/env python3
"""Synthetic passport acceptance using actual B.3 and B.4 CI vectors."""
import argparse
import copy
import json
import subprocess
import unittest
from pathlib import Path
import passport as P

E, V = P.E, P.V
HERE = Path(__file__).resolve().parent
SA = {"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
SB = {"organization_id":"fixture-org-legacy","project_id":"fixture-project-legacy"}
FIXTURES = {}

def request(raw, revision_id):
    # Test fixture only. Production callers must independently choose and pin inputs.
    s = json.loads(raw)
    c = next(c for c in s["configuration"]["revisions"] if c["id"] == revision_id)
    return {"instance_id":c["instance_id"],"configuration_revision_id":revision_id,
            "configuration_digest":c["snapshot_digest"],"workspace_digest":s["snapshot_digest"]}

def case(pair, raw=None, artifact=None):
    return {"record":copy.deepcopy(pair["record"]),"attestation":copy.deepcopy(pair["attestation"]),
            "raw_source_bytes":raw,"artifact_bytes":artifact}

def reseal(x):
    x["passport_digest"] = P.hash_object(P.PROFILE,"passport",V.without(x,"passport_digest"))
    return x

class PassportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before,cls.after,cls.adapter,vec = (FIXTURES[k] for k in ("before","after","adapter","vectors"))
        cls.old_req,cls.new_req,cls.adapter_req = request(cls.before,"rev-1"),request(cls.after,"rev-3"),request(cls.adapter,"rev-003")
        cls.cases = [case(vec["pairs"][0],bytes.fromhex(vec["raw_source_hex"]),bytes.fromhex(vec["artifact_hex"])),
                     case(vec["pairs"][1],bytes.fromhex(vec["wrong_source_hex"]))]
        cls.policy,cls.pin = vec["policy"],vec["policy_pin"]
        cls.old = P.build_passport(cls.before,SB,cls.old_req)
        cls.new = P.build_passport(cls.after,SB,cls.new_req)
        cls.signed = P.build_passport(cls.adapter,SA,cls.adapter_req,supplemental=cls.cases,policy=cls.policy,expected_policy_digest=cls.pin)

    def reject(self, code, fn, *args, **kwargs):
        with self.assertRaises(E.EvidenceError) as cm:
            fn(*args, **kwargs)
        self.assertEqual(str(cm.exception),code)

    def build_adapter(self, **kw):
        return P.build_passport(self.adapter,SA,self.adapter_req,**kw)

    def test_exact_source_reproduction(self):
        for raw,req,m in ((self.before,self.old_req,self.old),(self.after,self.new_req,self.new)):
            self.assertEqual(P.decode_manifest(P.canonical(m)),m)
            result=P.verify_passport(P.canonical(m),raw,SB,req)
            self.assertEqual(result["state"],"recomputed_match")
            self.assertEqual(result["authority_state"],"not_evaluated")

    def test_stable_local_identity_different_snapshots(self):
        self.assertEqual(self.old["passport_id"],self.new["passport_id"])
        self.assertNotEqual(self.old["passport_digest"],self.new["passport_digest"])
        self.assertEqual(self.old["identity"],self.new["identity"])
        self.assertEqual(self.old["configuration"]["position"],"superseded")
        self.assertEqual(self.new["configuration"]["position"],"head_of_stream")

    def test_explicit_revision_not_latest(self):
        self.assertEqual(self.old["subject"]["configuration_revision_id"],"rev-1")
        self.assertEqual(self.old["configuration"]["head_revision_id"],"rev-3")
        self.assertEqual(self.old["configuration"]["superseded_by_revision_id"],"rev-2")
        self.assertEqual(self.new["configuration"]["previous_revision_id"],"rev-2")
        self.assertFalse(any(e["kind"]=="previous_configuration" for e in self.new["inventory"]["edges"]))

    def test_scope_and_selection_pins(self):
        self.reject("SCOPE_MISMATCH",P.build_passport,self.before,{**SB,"project_id":"foreign"},self.old_req)
        self.reject("PASSPORT_SELECTION_INVALID",P.build_passport,self.before,SB,V.without(self.old_req,"workspace_digest"))
        self.reject("PASSPORT_WORKSPACE_PIN_MISMATCH",P.build_passport,self.after,SB,self.old_req)
        for field,value in (("instance_id","unit-2"),("configuration_revision_id","rev-3"),("configuration_digest","sha256:"+"0"*64)):
            self.reject("PASSPORT_CONFIGURATION_PIN_MISMATCH",P.build_passport,self.before,SB,{**self.old_req,field:value})

    def test_source_tampering(self):
        s=json.loads(self.before);s["ledger"]["requirements"][0]["title"]="Uncommitted change"
        with self.assertRaises(E.EvidenceError):
            P.build_passport(json.dumps(s).encode(),SB,self.old_req)

    def test_historical_graph_and_requirements(self):
        inv=self.old["inventory"];nodes={n["id"]:n for n in inv["nodes"]}
        self.assertTrue(all(n["configuration_revision_id"]=="rev-1" for n in nodes.values()))
        self.assertEqual(nodes["req-1"]["record_position"],"superseded")
        self.assertTrue(nodes["doc-1"]["needs_target_review"])
        self.assertTrue(nodes["assessment-1"]["dependency_historical"])
        events={e["event"]["id"]:e for e in inv["edges"] if e["event"] is not None}
        self.assertEqual(events["assoc-2"]["event"]["state"],"withdrawn")
        self.assertEqual(events["assoc-3"]["status"],"proposed_candidate")
        summary={r["requirement_id"]:r for r in inv["requirements"]}
        self.assertEqual(summary["req-2"]["candidate_evidence_ids"],["ev-2"])
        self.assertEqual(summary["req-unlinked"]["inventory_state"],"NO_CURRENT_PROPOSED_LINK")

    def test_derived_configuration_no_inherited_associations(self):
        inv=self.new["inventory"]
        self.assertEqual(len(inv["nodes"]),6);self.assertEqual(len(inv["requirements"]),1)
        self.assertEqual(inv["requirements"][0]["candidate_evidence_ids"],[])
        self.assertEqual(inv["technical_index"]["document_count"],1)
        self.assertFalse(any(e["kind"] in ("requirement_evidence","mitigation_evidence") for e in inv["edges"]))
        self.assertFalse(any(n["kind"]=="assessment" for n in inv["nodes"]))
        self.assertEqual(self.new["evidence"][0]["collection_state"],"to_collect")

    def test_projected_evidence_never_upgraded(self):
        self.assertEqual(len(self.old["evidence"]),3)
        for e in self.old["evidence"]:
            v=e["verification"]
            self.assertEqual(e["origin"],"workspace_projection")
            self.assertEqual(e["observation_class"],"assertion")
            self.assertEqual(v["provenance_state"],"not_established")
            self.assertEqual(v["artifact"]["state"],"not_supplied")
            self.assertIsNone(v["artifact"]["reported_digest"])
            self.assertEqual(v["review_state"],"not_evaluated")
        chain=[e for e in self.old["evidence"] if e["evidence_id"]=="ev-1"]
        self.assertEqual([e["record_position"] for e in chain],["superseded","head"])

    def test_signed_supplements_keep_dimensions_independent(self):
        a,b=[e for e in self.signed["evidence"] if e["origin"]=="unassociated_exchange_candidate"]
        self.assertEqual(a["record_position"],"superseded");self.assertEqual(b["record_position"],"head")
        self.assertIsNone(a["source_record_id"])
        self.assertEqual(a["verification"]["signature_state"],"valid")
        self.assertEqual(a["verification"]["raw_source"]["state"],"matched_reported_commitment")
        self.assertEqual(a["verification"]["artifact"]["state"],"matched_reported_commitment")
        self.assertEqual(b["verification"]["raw_source"]["state"],"mismatch")
        self.assertEqual(b["verification"]["artifact"]["state"],"not_supplied")
        self.assertEqual(b["verification"]["provenance_state"],"local_policy_match")
        self.assertEqual(b["verification"]["ordering_state"],"not_evaluated")
        self.assertEqual(b["verification"]["review_state"],"not_evaluated")

    def test_external_records_never_invent_links(self):
        self.assertEqual(self.signed["inventory"],self.build_adapter()["inventory"])
        self.assertEqual(self.signed["inventory"]["requirements"][0]["candidate_evidence_ids"],["local-ev-001"])

    def test_signed_reproduction_and_stable_order(self):
        raw=P.canonical(self.signed)
        self.assertEqual(P.verify_passport(raw,self.adapter,SA,self.adapter_req,supplemental=self.cases,policy=self.policy,expected_policy_digest=self.pin)["state"],"recomputed_match")
        self.reject("PASSPORT_RECOMPUTATION_MISMATCH",P.verify_passport,raw,self.adapter,SA,self.adapter_req)
        self.assertEqual(self.build_adapter(supplemental=self.cases[::-1],policy=self.policy,expected_policy_digest=self.pin),self.signed)

    def test_revocation_changes_snapshot_not_identity(self):
        policy=copy.deepcopy(self.policy);policy["keys"][0]["state"]="revoked";policy["revision"]+=1
        policy["policy_digest"]=V.digest(V.POLICY,"policy",V.without(policy,"policy_digest"))
        changed=self.build_adapter(supplemental=self.cases,policy=policy,expected_policy_digest=policy["policy_digest"])
        self.assertEqual(changed["passport_id"],self.signed["passport_id"])
        self.assertNotEqual(changed["passport_digest"],self.signed["passport_digest"])
        external=[e for e in changed["evidence"] if e["source_record_id"] is None]
        self.assertTrue(all(e["verification"]["signature_state"]=="valid" and e["verification"]["policy_state"]=="key_revoked" and e["verification"]["provenance_state"]=="rejected" for e in external))
        self.reject("POLICY_PIN_MISMATCH",self.build_adapter,supplemental=self.cases,policy=policy,expected_policy_digest=self.pin)

    def test_absent_policy_and_invalid_signature(self):
        p=self.build_adapter(supplemental=self.cases)
        self.assertTrue(all(e["verification"]["provenance_state"]=="not_established" for e in p["evidence"]))
        c=copy.deepcopy(self.cases[0]);a=c["attestation"];a["signature_hex"]="0"*128
        a["attestation_digest"]=V.digest(V.ATTESTATION,"attestation",V.without(a,"attestation_digest"))
        p=self.build_adapter(supplemental=[c],policy=self.policy,expected_policy_digest=self.pin)
        self.assertEqual(next(e["verification"]["signature_state"] for e in p["evidence"] if e["source_record_id"] is None),"invalid")

    def test_supplement_subject_scope_and_source(self):
        c=copy.deepcopy(self.cases[0]);b=copy.deepcopy(V.without(c["record"],"record_digest"))
        b["subject"]=E.fixture_records()[3]["subject"];b["observation"]["class"]="simulation";c["record"]=E.seal(b)
        self.reject("PASSPORT_SUPPLEMENTAL_SUBJECT_MISMATCH",self.build_adapter,supplemental=[c])
        b["scope"]={**SA,"project_id":"foreign"};c["record"]=E.seal(b)
        self.reject("SCOPE_MISMATCH",self.build_adapter,supplemental=[c])
        b=copy.deepcopy(V.without(self.cases[0]["record"],"record_digest"));b["source"]["kind"]="manual";c["record"]=E.seal(b)
        self.reject("PASSPORT_SUPPLEMENTAL_SOURCE_INVALID",self.build_adapter,supplemental=[c])

    def test_supplement_replay_gap_collision(self):
        self.reject("PASSPORT_SUPPLEMENTAL_SOURCE_REPLAY",self.build_adapter,supplemental=[self.cases[0]]*2)
        self.reject("PASSPORT_SUPPLEMENTAL_LINEAGE_INVALID",self.build_adapter,supplemental=[self.cases[1]])
        c=copy.deepcopy(self.cases[0]);b=copy.deepcopy(V.without(c["record"],"record_digest"))
        b["evidence_id"]="local-ev-001";c["record"]=E.seal(b)
        self.reject("PASSPORT_EVIDENCE_ID_COLLISION",self.build_adapter,supplemental=[c])
        b["evidence_id"]="other-evidence";b["source"]["record_revision"]="different-source-version";c["record"]=E.seal(b);c["attestation"]=None
        self.reject("PASSPORT_SUPPLEMENTAL_SOURCE_COLLISION",self.build_adapter,supplemental=[self.cases[0],c])

    def test_external_vendor_and_simulation_stay_neutral(self):
        record = E.fixture_records()[2]
        c = {"record":record,"attestation":None,"raw_source_bytes":None,"artifact_bytes":None}
        m = self.build_adapter(supplemental=[c])
        e = next(e for e in m["evidence"] if e["source_record_id"] is None)
        self.assertEqual(e["source_kind"],"external_adapter")
        self.assertEqual(e["verification"]["provenance_state"],"not_established")
        self.assertEqual(m["inventory"],self.build_adapter()["inventory"])
        record = E.fixture_records()[3]
        c = {**c,"record":record}
        m = P.build_passport(self.adapter,SA,request(self.adapter,"rev-004"),supplemental=[c])
        self.assertEqual(m["identity"]["declared_kind"],"simulated")
        self.assertEqual(m["configuration"]["observation_class"],"simulation")
        self.assertEqual(m["inventory"]["requirements"],[])
        self.assertEqual(m["evidence"][0]["observation_class"],"simulation")
        self.assertEqual(m["completeness_state"],"not_evaluated")

    def test_supplement_bounds_and_no_receipt_injection(self):
        self.reject("PASSPORT_SUPPLEMENTAL_LIMIT",self.build_adapter,supplemental=self.cases[:1]*17)
        c={**self.cases[0],"receipt":self.signed["evidence"][0]["verification"]}
        self.reject("PASSPORT_SUPPLEMENTAL_CASE_INVALID",self.build_adapter,supplemental=[c])
        c={**self.cases[0],"artifact_bytes":b"x"*(V.MAX_BYTES+1)}
        self.reject("PAYLOAD_SIZE_OR_TYPE_INVALID",self.build_adapter,supplemental=[c])

    def test_private_text_and_bytes_not_exported(self):
        raw=P.canonical(self.signed)
        for marker in (b"PRIVATE_PASSPORT_FIXTURE_NOTE",b"LOCAL_PRIVATE_REFERENCE",b"PRIVATE_ASSOCIATION_REASON",
                       b"LOCAL_PRIVATE_DOCUMENT",b"synthetic source event: fixture-001",b"public_key_spki_hex",b"signature_hex",b"raw_source_hex"):
            self.assertNotIn(marker,raw)
        self.assertEqual(self.signed["visibility"],"PRIVATE_REFERENCE_MANIFEST_ONLY")

    def test_closed_schema(self):
        x=copy.deepcopy(self.old);x["approved"]=True
        self.reject("PASSPORT_SCHEMA_INVALID",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["version"]="rc-robot-digital-passport-v2"
        self.reject("PASSPORT_SCHEMA_INVALID",P.validate_manifest,reseal(x))

    def test_passport_and_receipt_digest(self):
        x=copy.deepcopy(self.old);x["passport_digest"]="sha256:"+"0"*64
        self.reject("PASSPORT_DIGEST_MISMATCH",P.validate_manifest,x)
        x=copy.deepcopy(self.old);x["evidence"][0]["verification"]["record_digest"]="sha256:"+"0"*64
        self.reject("PASSPORT_RECEIPT_BINDING_MISMATCH",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["evidence"][0]["verification"]["receipt_digest"]="sha256:"+"0"*64
        self.reject("PASSPORT_RECEIPT_DIGEST_MISMATCH",P.validate_manifest,reseal(x))

    def test_rehashed_fabricated_projection_not_authentication(self):
        x=copy.deepcopy(self.old);x["identity"]["instance_record_digest"]="sha256:"+"0"*64
        x=reseal(x);P.validate_manifest(x)
        self.reject("PASSPORT_RECOMPUTATION_MISMATCH",P.verify_passport,P.canonical(x),self.before,SB,self.old_req)

    def test_inventory_reference_coherence(self):
        x=copy.deepcopy(self.old);x["evidence"]=[]
        self.reject("PASSPORT_EVIDENCE_INVENTORY_MISMATCH",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["inventory"]["edges"][0]["to"]["id"]="missing-id"
        self.reject("PASSPORT_EDGE_REFERENCE_INVALID",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);r=next(r for r in x["inventory"]["requirements"] if r["candidate_evidence_ids"]);r["candidate_evidence_ids"]=[]
        self.reject("PASSPORT_REQUIREMENT_INVENTORY_MISMATCH",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["configuration"]["selected"]=not x["configuration"]["selected"]
        self.reject("PASSPORT_SELECTION_STATE_INVALID",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["inventory"]["technical_index"]["document_count"]+=1
        self.reject("PASSPORT_INDEX_COUNT_MISMATCH",P.validate_manifest,reseal(x))

    def test_edge_shape_and_state(self):
        x=copy.deepcopy(self.old);e=next(e for e in x["inventory"]["edges"] if e["event"] is not None)
        e["status"]="reference"
        self.reject("PASSPORT_SCHEMA_INVALID",P.validate_manifest,reseal(x))
        x=copy.deepcopy(self.old);x["inventory"]["edges"][0]["endpoints_historical"]=not x["inventory"]["edges"][0]["endpoints_historical"]
        self.reject("PASSPORT_EDGE_STATE_MISMATCH",P.validate_manifest,reseal(x))

    def test_strict_byte_reader(self):
        self.reject("DUPLICATE_KEY",P.decode_manifest,b'{"a":1,"\\u0061":2}')
        self.reject("BOM_UNSUPPORTED",P.decode_manifest,b"\xef\xbb\xbf{}")
        self.reject("INVALID_UTF8",P.decode_manifest,b'"\xff"')
        self.reject("RAW_SIZE_LIMIT",P.decode_manifest,b" "*(P.MAX_BYTES+1))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--b3",type=Path,required=True);parser.add_argument("--b4",type=Path,required=True);parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(parents=False,exist_ok=False)
    adapter=a.out/"adapter-workspace.json"
    subprocess.run(["node",str(HERE/"fixture_workspace.cjs"),str(adapter)],check=True,timeout=60)
    FIXTURES.update(before=E.read_bounded(a.b3/"source-workspace.json",P.MAX_WORKSPACE),after=E.read_bounded(a.b3/"target-workspace.json",P.MAX_WORKSPACE),
                    adapter=E.read_bounded(adapter,P.MAX_WORKSPACE),vectors=E.parse_raw(E.read_bounded(a.b4/"vectors.json",E.MAX_BYTES)))
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PassportTest))
    if not result.wasSuccessful():raise SystemExit(1)
    summary=[]
    for name,m,req in (("historical",PassportTest.old,PassportTest.old_req),("derived",PassportTest.new,PassportTest.new_req),("signed",PassportTest.signed,PassportTest.adapter_req)):
        (a.out/(name+"-passport.json")).write_bytes(P.canonical(m));(a.out/(name+"-request.json")).write_bytes(P.canonical(req))
        summary.append({"name":name,"passport_digest":m["passport_digest"],"nodes":len(m["inventory"]["nodes"]),"edges":len(m["inventory"]["edges"]),"evidence":len(m["evidence"])})
    receipt={"status":"PASS","meaning":"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY","checks":result.testsRun,"passports":summary}
    (a.out/"python-receipt.json").write_bytes(P.canonical(receipt))
    print("RC-013B.5 PYTHON",json.dumps(receipt))

if __name__=="__main__":main()
