#!/usr/bin/env python3
"""First-party conformance vectors of published hash profiles from actual synthetic exports."""
import argparse
import copy
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SPEC=importlib.util.spec_from_file_location("rc_b6_v2",HERE.parent/"RC-013B.6"/"sdk_v2.py")
X=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(X)
S,E,V,P=X.S,X.E,X.V,X.P
PREFIX="https://robotcompliance.eu/specification/"
ALIASES={
    "product/RC-013B.1B/identity.schema.json":PREFIX+"identity-v1.schema.json",
    "product/RC-013B.1C/configuration.schema.json":PREFIX+"configuration-v1.schema.json",
}
SCHEMA_PATHS=[
    *ALIASES,
    "product/RC-013B.2/evidence.schema.json","product/RC-013B.3/graph.schema.json",
    "product/RC-013B.4/provenance.schema.json","product/RC-013B.5/passport.schema.json",
    "product/RC-013B.6/adapter.schema.json","product/RC-013B.6/adapter-v2.schema.json",
    *[str((HERE/n).relative_to(ROOT)) for n in ("evidence-context-v1.schema.json","workspace-v4.schema.json",
                                             "derivation-plan-v1.schema.json","technical-index-v2.schema.json")],
]
EXPECTED={
 "RC_CONFIG_SNAPSHOT_SHA256_V1","RC_PORTABLE_WORKSPACE_SHA256_V1","RC_PORTABLE_WORKSPACE_SHA256_V2",
 "RC_PORTABLE_WORKSPACE_SHA256_V3","RC_PORTABLE_WORKSPACE_SHA256_V4","RC_EVIDENCE_RECORD_SHA256_V1",
 "RC_GRAPH_SOURCE_RECORD_SHA256_V1","RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1","RC_DOCUMENTARY_GRAPH_SHA256_V1",
 "RC_DOCUMENTARY_DERIVED_ID_SHA256_V1","RC_DOCUMENTARY_DERIVATION_SHA256_V1","RC_TECHNICAL_INDEX_SHA256_V2",
 "RC_PROVENANCE_POLICY_SHA256_V1","RC_EVIDENCE_ATTESTATION_SHA256_V1","RC_PROVENANCE_CONTEXT_SHA256_V1",
 "RC_PROVENANCE_RECEIPT_SHA256_V1","RC_ATTESTATION_SEQUENCE_RESULT_SHA256_V1","RC_DERIVATION_BUNDLE_RECEIPT_SHA256_V1",
 "RC_PASSPORT_IDENTITY_RECORD_SHA256_V1","RC_PASSPORT_LOCAL_ID_SHA256_V1","RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1",
 "RC_ADAPTER_DESCRIPTOR_SHA256_V1","RC_ADAPTER_EXCHANGE_BATCH_SHA256_V1","RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V1",
 "RC_ADAPTER_EVIDENCE_ID_SHA256_V1","RC_ADAPTER_EXCHANGE_BATCH_SHA256_V2","RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V2",
 "RC_ADAPTER_EVIDENCE_ID_SHA256_V2",
}
def read(path):
    return json.loads(E.read_bounded(path,4*1024*1024).decode("utf-8"))
def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def h(raw):return "sha256:"+hashlib.sha256(raw).hexdigest()

def registry():
    schemas={}
    for path in SCHEMA_PATHS:
        schema=read(ROOT/path)
        Draft202012Validator.check_schema(schema)
        uri=ALIASES.get(path) or schema["$id"]
        assert uri not in schemas
        schemas[uri]=schema
    return schemas,Registry().with_resources((uri,Resource.from_contents(s)) for uri,s in schemas.items())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("b3","b4","b5","b6","b72","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(exist_ok=False)
    schemas,reg=registry()
    def validator(uri):return Draft202012Validator(schemas[uri],registry=reg,format_checker=E.CHECKER)
    wv,cv,dv,iv=[validator(PREFIX+n+".schema.json") for n in ("workspace-v4","evidence-context-v1","derivation-plan-v1","technical-index-v2")]
    source=read(a.b3/"source-workspace.json");target=read(a.b3/"target-workspace.json");sg=read(a.b3/"source-graph.json")
    plan=read(a.b3/"derivation-manifest.json");ctx=read(a.b3/"context.json");b4=read(a.b4/"vectors.json")
    adapter=read(a.b5/"adapter-workspace.json");passport=read(a.b5/"signed-passport.json")
    vendor=read(a.b6/"vendor-vector.json")
    batch2=read(a.b72/"batch.json");receipt2=read(a.b72/"exchange-receipt.json")
    derivation_receipt=read(a.b4/"derivation.json")["receipt"]
    technical_file=a.out/"technical-index.json"
    subprocess.run(["node",str(HERE/"export_index.cjs"),str(a.b5/"adapter-workspace.json"),str(technical_file)],check=True,timeout=60)
    technical=read(technical_file)
    assert len(schemas)==12
    for w in (source,target,adapter):wv.validate(w)
    for c in (ctx,b4["context"]):cv.validate(c)
    dv.validate(plan);iv.validate(technical)
    for p in (passport,read(a.b5/"historical-passport.json"),read(a.b5/"derived-passport.json"),read(a.b72/"passport.json")):P.validate_manifest(p)
    X.shape(batch2,"batch");X.shape(receipt2,"receipt")
    for v,obj,field in ((wv,source,"approved"),(cv,ctx,"source_authority"),(dv,plan,"custody_verified"),(iv,technical,"compliant")):
        assert not v.is_valid({**obj,field:True})
    bad=copy.deepcopy(plan);bad["entries"][0]["review_disposition"]="ACCEPTED";assert not dv.is_valid(bad)
    bad=copy.deepcopy(ctx);bad["revisions"][0]["observation_class"]="simulation";bad["revisions"][0]["instance_kind"]="physical"
    assert not cv.is_valid(bad)
    vectors=[]
    def add(profile,preimage,expected,*,transform="sha256"):
        assert profile in EXPECTED and profile not in {x["profile"] for x in vectors}
        raw=canonical(preimage);digest=h(raw)
        actual=digest if transform=="sha256" else transform+digest[7:63]
        assert actual==expected,(profile,actual,expected)
        vectors.append({"profile":profile,"preimage_utf8":raw.decode(),"sha256":digest,"result":expected,"transform":transform})
    def obj(profile,field,value,key):
        add(profile,{"profile":profile,field:V.without(value,key)},value[key])
    cfg=adapter["configuration"];row=cfg["revisions"][0];scope=adapter["scope"]
    add("RC_CONFIG_SNAPSHOT_SHA256_V1",{"profile":"RC_CONFIG_SNAPSHOT_SHA256_V1","version":cfg["version"],
        "meaning":cfg["meaning"],"scope":scope,"revision":V.without(row,"snapshot_digest")},row["snapshot_digest"])
    w={k:adapter[k] for k in ("meaning","scope","legacy_model_digest","identity","configuration","legacy_imports")}
    for n,key,next_key,next_ledger in ((1,"core_digest","core_digest","ledger"),(2,"manager_digest","manager_digest","risk"),
                                        (3,"risk_digest","risk_digest","documentation"),(4,"snapshot_digest",None,None)):
        w["version"]="rc-portable-workspace-v"+str(n)
        profile="RC_PORTABLE_WORKSPACE_SHA256_V"+str(n)
        add(profile,{"profile":profile,"workspace":copy.deepcopy(w)},adapter[key])
        if next_key is not None:w[next_key]=adapter[key];w[next_ledger]=adapter[next_ledger]
    assert w==V.without(adapter,"snapshot_digest")
    obj("RC_EVIDENCE_RECORD_SHA256_V1","record",b4["pairs"][0]["record"],"record_digest")
    node=next(n for n in sg["nodes"] if n["kind"]=="configuration")
    config=next(r for r in source["configuration"]["revisions"] if r["id"]==node["id"])
    add("RC_GRAPH_SOURCE_RECORD_SHA256_V1",{"profile":"RC_GRAPH_SOURCE_RECORD_SHA256_V1","scope":source["scope"],
        "kind":"configuration","configuration_digest":config["snapshot_digest"],"record":config},node["source_record_digest"])
    edge=sg["edges"][0]
    add("RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1",{"profile":"RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1","scope":sg["scope"],
        "edge":V.without(edge,"edge_digest")},edge["edge_digest"])
    obj("RC_DOCUMENTARY_GRAPH_SHA256_V1","graph",sg,"graph_digest")
    entry=plan["entries"][0]
    add("RC_DOCUMENTARY_DERIVED_ID_SHA256_V1",{"profile":"RC_DOCUMENTARY_DERIVED_ID_SHA256_V1","scope":plan["scope"],
        "source":entry["derived_from"],"target":plan["target_configuration"]},entry["candidate_record"]["id"],transform="cf-")
    obj("RC_DOCUMENTARY_DERIVATION_SHA256_V1","plan",plan,"plan_digest")
    obj("RC_TECHNICAL_INDEX_SHA256_V2","index",technical,"index_digest")
    obj(V.POLICY,"policy",b4["policy"],"policy_digest")
    obj(V.ATTESTATION,"attestation",b4["pairs"][0]["attestation"],"attestation_digest")
    add(V.CONTEXT,{"profile":V.CONTEXT,"context":b4["context"]},b4["receipts"][0]["context_digest"])
    obj(V.RECEIPT,"receipt",b4["receipts"][0],"receipt_digest")
    obj(V.SEQUENCE,"result",b4["sequence"],"result_digest")
    obj("RC_DERIVATION_BUNDLE_RECEIPT_SHA256_V1","receipt",derivation_receipt,"receipt_digest")
    instance=next(i for i in adapter["identity"]["instances"] if i["id"]==passport["subject"]["instance_id"])
    add("RC_PASSPORT_IDENTITY_RECORD_SHA256_V1",{"profile":"RC_PASSPORT_IDENTITY_RECORD_SHA256_V1","scope":scope,
        "kind":"instance","record":instance},passport["identity"]["instance_record_digest"])
    add(P.IDENTITY_PROFILE,{"profile":P.IDENTITY_PROFILE,"identity":{"scope":scope,"instance_id":instance["id"]}},passport["passport_id"])
    obj(P.PROFILE,"passport",passport,"passport_digest")
    obj(S.DESCRIPTOR,"descriptor",vendor["descriptor"],"descriptor_digest")
    obj(S.BATCH,"batch",vendor["batch"],"batch_digest")
    obj(S.RECEIPT,"receipt",vendor["exchange_receipt"],"receipt_digest")
    def id_vector(record,profile):
        src=record["source"]
        identity={"scope":record["scope"],"subject":record["subject"],"source":{k:src[k] for k in ("kind","namespace","generation","producer_id")},
                  "record_id":src["record_id"]}
        if profile==X.IDENTITY_V2:identity.update(kind=record["kind"],observation_class=record["observation"]["class"])
        add(profile,{"profile":profile,"identity":identity},record["evidence_id"],transform="ad-")
    id_vector(vendor["batch"]["items"][0]["record"],X.IDENTITY_V1)
    obj(X.PROFILES["batch"],"batch",batch2,"batch_digest")
    obj(X.PROFILES["receipt"],"receipt",receipt2,"receipt_digest")
    id_vector(batch2["items"][0]["record"],X.IDENTITY_V2)
    assert {v["profile"] for v in vectors}==EXPECTED
    pair=b4["pairs"][0];att=pair["attestation"];key=b4["policy"]["keys"][0]["public_key_spki_hex"]
    message=canonical({"profile":V.SIGNATURE,"attestation":V.without(att,"signature_hex","attestation_digest")})
    assert message==V.signing_bytes(att)
    assert V.verify_ed25519(key,message,att["signature_hex"])
    assert not V.verify_ed25519(key,message+b"!",att["signature_hex"])
    raw_vectors=[]
    for name,hex_value,expected in (("raw-source",b4["raw_source_hex"],pair["record"]["source"]["raw_commitment"]["digest"]),
                                    ("artifact",b4["artifact_hex"],pair["record"]["artifact"]["reported_commitment"]["digest"]),
                                    ("spki-key",key,b4["policy"]["keys"][0]["key_id"])):
        assert h(bytes.fromhex(hex_value))==expected
        raw_vectors.append({"name":name,"bytes_hex":hex_value,"digest":expected})
    canonical_cases=[
        {"input":' { "z" : "cafe\\u0301", "a" : "café 🤖" } ',"canonical":'{"a":"café 🤖","z":"café"}'},
        {"input":r'{"b":"\u2028","a":"\u003c\/\u003e"}',"canonical":'{"a":"</>","b":"\u2028"}'},
        {"input":r'{"s":"\u0000\u0008\u0009\u000a\u000c\u000d\u001f\"\\","n":-125}',"canonical":r'{"n":-125,"s":"\u0000\b\t\n\f\r\u001f\"\\"}'},
    ]
    negative=[{"input":'{"a":1,"\\u0061":2}',"error":"duplicate_decoded_key"},
              {"input":'{"__proto__":null}',"error":"forbidden_key"},
              {"input":'{"x":-0}',"error":"negative_zero"},{"input":'{"x":1e0}',"error":"exponent"},
              {"input":'{"x":9007199254740992}',"error":"unsafe_integer"},{"input":r'{"x":"\ud800"}',"error":"lone_surrogate"}]
    for v in canonical_cases:assert E.canonical(E.parse_raw(v["input"].encode())).decode()==v["canonical"]
    for v in negative:
        try:E.parse_raw(v["input"].encode())
        except E.EvidenceError:pass
        else:raise AssertionError(v["error"])
    result={"version":"rc-consumer-conformance-v1","meaning":"SYNTHETIC_FIRST_PARTY_CONFORMANCE_ONLY",
            "profiles":sorted(vectors,key=lambda x:x["profile"]),"raw_byte_vectors":raw_vectors,
            "signature":{"profile":V.SIGNATURE,"message_utf8":message.decode(),"public_key_spki_hex":key,
                         "signature_hex":att["signature_hex"],"valid":True},
            "canonical_cases":canonical_cases,"negative_cases":negative}
    (a.out/"conformance-vectors.json").write_bytes(canonical(result))
    receipt={"status":"PASS","meaning":"FIRST_PARTY_SPECIFICATION_COVERAGE_ONLY","schemas":len(schemas),"profiles":len(vectors),
             "signature_vectors":1,"raw_byte_vectors":len(raw_vectors),"canonical_cases":len(canonical_cases),
             "negative_cases":len(negative),"structural_negative_cases":6,"independent_consumer":"NOT_EXECUTED"}
    (a.out/"receipt.json").write_bytes(canonical(receipt))
    print("RC-013B.7.3 CONFORMANCE",json.dumps(receipt))
if __name__=="__main__":main()
