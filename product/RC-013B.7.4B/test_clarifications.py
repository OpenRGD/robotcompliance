#!/usr/bin/env python3
"""Narrow conformance checks, using only existing first-party synthetic fixture data."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location("rc_retest",HERE.parent/"RC-013B.7.4"/"retest.py")
R=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)
X,S,E,V,P=R.X,R.S,R.E,R.V,R.P
# Exact first-party reference artifact 17553337511, CI 51075121564.
# These are original reference bytes, not any third-party submission.
EXPECTED={
  "consumer/base.json": "6d19e4bee4831451a7b2fac43c2914aabb61d5224663dee6632b220f7fd71bd0",
  "consumer/duplicate-json-key.json": "fdf4bc1010cab5d15981149091d8b2a74a28f8bca0b7882ef4aaf6e0d4f26347",
  "consumer/duplicate-source.json": "198eb2aa1aee1761333b3bf0f4199082f25f2b009f4e17470cfe1ca45c718bb1",
  "consumer/excess-transfer.json": "3ad35fa5412f592c5810dc642a6510edf7378cb41dfa9cdbe9d3fed85a9765d2",
  "consumer/foreign-scope.json": "89f99f2a5b40b61e28d8804177adf3be30fca107bb1db4399617ca14d1a7b4a7",
  "consumer/inspect-consistent.json": "52398999d0f6a5fde17e638350b3dda2f97058db001717e1513851622a538ec9",
  "consumer/inspect-contradiction.json": "cf26b4a7bc117274c5f61510a195dcc90a5c8c513da4425772f58bce0ecd0553",
  "consumer/inspect-nested-contradiction.json": "cf26b4a7bc117274c5f61510a195dcc90a5c8c513da4425772f58bce0ecd0553",
  "consumer/invalid-public-key.json": "86a826d4aaff8dcb381df282a3f58f51488769c4ffb0c7cf2fb9f0fad7e96a2a",
  "consumer/missing-genesis-pin.json": "a1b1d33195fe19ab947a7e39b1825f36779dfeac3c08d381800de679fbd1ee25",
  "consumer/no-policy.json": "7e1991ee9266331c936beeb1e73bd90424bfe68674eeea8e25612913a0ee5d01",
  "consumer/revoked.json": "c5b90bf88a2bee66d456fab9f817b0fb63a85c0429e3c748d151531a3f1a9c5f",
  "consumer/unknown-key.json": "9e98d9fd138a65c509a09d23bdcb0306ca39e79384db3ca7be4c6cd260542209",
  "consumer/wrong-descriptor-pin.json": "37a94ea38f8910a56735a998b9e9f7212f6369dad9c6879250472b69ea602013",
  "consumer/wrong-policy-pin.json": "9b881404688392a8d9bb11a98d24bb2086e58096bb82b35b63e67c460c90d2da",
  "consumer/wrong-predecessor.json": "601dcab36e214ef0c8c1c641c0128940a697b446691f1ee521fe82523a3ebba4",
  "consumer/wrong-record-descriptor.json": "28a6b74c4916388285435e0d39b0ddb207abba06833b3d95b77ab489b1b51798",
  "consumer/wrong-workspace-pin.json": "2909064f9d957f376ec042c73751ee523c95c73114335c9a0d0ea2a332547f0a",
  "producer/batch.json": "5a0f59ee72b652cccb51513fd909f349cfcdf2806832f4b8038ad05a8c4009be",
  "producer/descriptors.json": "1cca956e9d7375cb500ebd5520bcf22b15f7e648052037e53283d1f4d5b89060"
}
def reject(fn):
    try:fn()
    except E.EvidenceError:return
    raise AssertionError("Invalid input accepted")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared",type=Path,required=True)
    a=p.parse_args();root=a.prepared/"owner-reference"
    checks=[]
    def check(name,fn):
        fn();checks.append(name);print("PASS",name)
    def historical_outputs():
        assert set(EXPECTED)=={x.relative_to(root).as_posix() for d in ("producer","consumer") for x in (root/d).glob("*.json")}
        for name,digest in EXPECTED.items():
            assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
    check("All 20 original first-party exchange outputs remain byte-identical",historical_outputs)
    base=json.loads((root/"consumer/base.json").read_bytes())
    batch=json.loads((a.prepared/"consumer/input/batch.json").read_bytes())
    def passport_text():
        original=base["passport"]
        assert P.decode_manifest(P.canonical(original))==original
        for suffix in ("\n","\r","\u007f","\u0085"):
            bad=copy.deepcopy(original)
            bad["identity"]["model_id"]+=suffix
            bad["passport_digest"]=P.hash_object(P.PROFILE,"passport",V.without(bad,"passport_digest"))
            reject(lambda:P.decode_manifest(P.canonical(bad)))
    check("Manifest inspection enforces full decoded field domains",passport_text)
    def nested_text():
        r=copy.deepcopy(batch["items"][0]["record"])
        body=V.without(r,"record_digest");body["evidence_id"]+="\n"
        reject(lambda:E.seal(body))
        desc=json.loads((a.prepared/"consumer/input/descriptors.json").read_bytes())[0]
        src=copy.deepcopy(desc["source"]);src["producer_id"]+="\n"
        reject(lambda:S.make_descriptor(src,desc["capabilities"]))
        receipt=copy.deepcopy(base["exchange_receipt"]["records"][0]["verification"])
        receipt["scope"]["project_id"]+="\n"
        receipt["receipt_digest"]=V.digest(V.RECEIPT,"receipt",V.without(receipt,"receipt_digest"))
        reject(lambda:V.decode_document(E.canonical(receipt),"receipt"))
    check("Full decoded field domains agree across reference contracts",nested_text)
    def outcome_boundary():
        target=next(x for x in batch["items"] if x["record"]["source"]["record_revision"]=="revision-4")
        d=target["record"]["record_digest"]
        for name,expected in (("base",("invalid","matched","rejected")),
                              ("revoked",("invalid","key_revoked","rejected")),
                              ("unknown-key",("key_unavailable","key_unknown","rejected")),
                              ("no-policy",("key_unavailable","not_supplied","not_established"))):
            result=json.loads((root/("consumer/"+name+".json")).read_bytes())
            assert result["status"]=="computed"
            v=next(x["verification"] for x in result["exchange_receipt"]["records"] if x["record_digest"]==d)
            assert (v["signature_state"],v["policy_state"],v["provenance_state"])==expected
        malformed=copy.deepcopy(target["attestation"])
        malformed["signature_hex"]="00"
        malformed["attestation_digest"]=V.digest(V.ATTESTATION,"attestation",V.without(malformed,"attestation_digest"))
        reject(lambda:V.validate_attestation(malformed,target["record"],R.SCOPE))
        assert json.loads((root/"consumer/invalid-public-key.json").read_bytes())["status"]=="rejected"
    check("Structural invalidity and verification outcomes are distinct",outcome_boundary)
    def stream_boundary():
        ctx=json.loads((a.prepared/"consumer/input/context.json").read_bytes())
        p=R.make_fixture("producer",ctx)
        policy=R.policy_for(list(p["keys"].values()))
        a2=p["by_event"]["p2"];a3=p["by_event"]["p3"]
        pair=lambda x:{"record":x["record"],"attestation":x["attestation"]}
        assert V.classify_sequence([],pair(a2),R.SCOPE,ctx,policy,policy["policy_digest"])["state"]=="conflict"
        reject(lambda:V.classify_sequence([pair(a2)],pair(a3),R.SCOPE,ctx,policy,policy["policy_digest"]))
    check("New signing stream does not inherit documentary ordering qualification",stream_boundary)
    def diagnostic():
        # The retest comparison contract deliberately permits different diagnostics
        # while requiring the same rejection disposition.
        import tempfile,shutil
        with tempfile.TemporaryDirectory(prefix="rc-b74b-diagnostic-") as tmp:
            out=Path(tmp)/"consumer";shutil.copytree(root/"consumer",out)
            for name in EXPECTED:
                if not name.startswith("consumer/"):continue
                f=out/Path(name).name
                val=json.loads(f.read_bytes())
                if val["status"]=="rejected":f.write_bytes(P.canonical({"status":"rejected","reason":"specific implementation diagnostic"}))
            result=R.compare(a.prepared,root/"producer",out)
            assert result["consumer_rejected"]==13 and result["consumer_computed"]==4
    check("Diagnostic vocabulary is non-normative; disposition and computed bytes remain exact",diagnostic)
    result={"status":"PASS","meaning":"FIRST_PARTY_RESIDUAL_RECONCILIATION_ONLY","checks":checks,"historical_reference_outputs":len(EXPECTED),
            "wire_versions_changed":0,"independent_source_reproduction":"NOT_EXECUTED"}
    print("RC-013B.7.4B CLARIFICATIONS",json.dumps(result))
if __name__=="__main__":main()
