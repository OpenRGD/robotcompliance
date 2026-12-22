#!/usr/bin/env python3
"""Experimental exchange successor. The B.2 envelope and B.4 signature are unchanged."""
import importlib.util
import json
from collections import defaultdict, Counter
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("rc_b6_sdk_v1", HERE / "sdk.py")
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)
E, V, P = S.E, S.V, S.P
need = E.need
IDENTITY_V1, IDENTITY_V2 = S.EVIDENCE_ID, "RC_ADAPTER_EVIDENCE_ID_SHA256_V2"
PROFILES = {"batch":"RC_ADAPTER_EXCHANGE_BATCH_SHA256_V2","receipt":"RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V2"}
VERSIONS = {"batch":"rc-adapter-exchange-batch-v2","receipt":"rc-adapter-exchange-receipt-v2"}
FIELDS = {"batch":"batch_digest","receipt":"receipt_digest"}
SCHEMA = json.loads((HERE / "adapter-v2.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
REGISTRY = Registry().with_resources((s["$id"],Resource.from_contents(s)) for s in (E.SCHEMA,V.SCHEMA))
VALIDATOR = Draft202012Validator(SCHEMA,registry=REGISTRY,format_checker=E.CHECKER)
MAX_RECORDS = 16
MAX_TOTAL_PAYLOAD = P.MAX_SUPPLIED_BYTES


def stable_source(source):
    return {k:source[k] for k in ("kind","namespace","generation","producer_id")}


def evidence_id(scope,subject,source,record_id,kind,observation_class,*,profile=IDENTITY_V2):
    if profile == IDENTITY_V1:
        return S.evidence_id(scope,subject,source,record_id)
    need(profile == IDENTITY_V2,"SDK_IDENTITY_PROFILE_INVALID")
    identity={"scope":scope,"subject":subject,"source":stable_source(source),"record_id":record_id,
              "kind":kind,"observation_class":observation_class}
    return "ad-"+S.hash_object(IDENTITY_V2,"identity",identity)[7:63]


def valid_pins(pins):
    need(type(pins) is list and 1<=len(pins)<=MAX_RECORDS and
         all(type(x) is str and E.DIGEST.fullmatch(x) for x in pins) and pins==sorted(set(pins)),
         "SDK_DESCRIPTOR_SET_INVALID")
    return pins


def anchor_rows(legacy_genesis_pins):
    if legacy_genesis_pins is None:
        legacy_genesis_pins={}
    need(type(legacy_genesis_pins) is dict and len(legacy_genesis_pins)<=MAX_RECORDS and
         all(type(k) is str and E.ID.fullmatch(k) and type(v) is str and E.DIGEST.fullmatch(v)
             for k,v in legacy_genesis_pins.items()),"SDK_LEGACY_PIN_INVALID")
    return [{"evidence_id":k,"genesis_record_digest":v} for k,v in sorted(legacy_genesis_pins.items())]


def shape(value,kind):
    S.canonical(value)
    need(type(value) is dict and value.get("version")==VERSIONS[kind],"SDK_VERSION_INVALID")
    try:
        VALIDATOR.validate(value)
    except ValidationError as exc:
        raise E.EvidenceError("SDK_V2_SCHEMA_INVALID") from exc
    E.check_text(value)
    field=FIELDS[kind]
    need(value[field]==S.hash_object(PROFILES[kind],kind,V.without(value,field)),"SDK_DIGEST_MISMATCH")
    pins=valid_pins(value["descriptor_digests"])
    rows=value["items"] if kind=="batch" else value["records"]
    need(set(x["descriptor_digest"] for x in rows)==set(pins),"SDK_DESCRIPTOR_USAGE_MISMATCH")
    if kind=="receipt":
        anchors=value["legacy_genesis_pins"]
        need(anchors==anchor_rows({x["evidence_id"]:x["genesis_record_digest"] for x in anchors}),"SDK_LEGACY_PIN_INVALID")
        seen=set()
        for row in rows:
            r=row["verification"]
            V.shape(r,"receipt")
            need(row["record_digest"] not in seen and r["record_digest"]==row["record_digest"] and
                 r["scope"]==value["scope"] and r["context_digest"]==value["context_digest"] and
                 r["policy_digest"]==value["policy_digest"],"SDK_RECEIPT_BINDING_MISMATCH")
            seen.add(row["record_digest"])
    return value


def seal(kind,body):
    need(type(body) is dict and FIELDS[kind] not in body,"SDK_BODY_INVALID")
    return S.detached(shape({**body,FIELDS[kind]:S.hash_object(PROFILES[kind],kind,body)},kind))


def decode(raw,kind):
    return shape(E.parse_raw(raw,limit=S.MAX_BYTES,max_nodes=S.MAX_NODES,max_items=128),kind)


def descriptor_index(descriptors,pins):
    valid_pins(pins)
    need(type(descriptors) is list and len(descriptors)==len(pins),"SDK_DESCRIPTOR_SET_INVALID")
    result={}
    stable=None
    for descriptor in descriptors:
        # Validate structure before reading fields; the independently supplied set
        # of pins authorizes only this local comparison, not source admission.
        S.shape(descriptor,"descriptor")
        d=descriptor["descriptor_digest"]
        need(d in pins and d not in result,"SDK_DESCRIPTOR_PIN_MISMATCH")
        S.validate_descriptor(descriptor,d)
        source=stable_source(descriptor["source"])
        need(stable is None or stable==source,"SDK_STABLE_SOURCE_MISMATCH")
        stable=source
        result[d]=descriptor
    need(sorted(result)==pins,"SDK_DESCRIPTOR_SET_INVALID")
    return result


def make_record(descriptor,expected_descriptor_digest,scope,subject,context,*,
                previous=None,identity_profile=IDENTITY_V2,reported_raw_commitment=None,
                reported_artifact_commitment=None,**metadata):
    """Build a B.2 record under the selected lineage profile; a batch checks all historical pins."""
    need(identity_profile==IDENTITY_V2 or (identity_profile==IDENTITY_V1 and previous is not None),
         "SDK_LEGACY_GENESIS_NOT_ALLOWED")
    need(reported_raw_commitment is None or metadata.get("raw_source_bytes") is None,"SDK_COMMITMENT_OVERRIDE")
    need(reported_artifact_commitment is None or metadata.get("artifact_bytes") is None,"SDK_COMMITMENT_OVERRIDE")
    base=S.make_record(descriptor,expected_descriptor_digest,scope,subject,context,previous=None,**metadata)
    body=V.without(base,"record_digest")
    body["evidence_id"]=evidence_id(scope,subject,base["source"],base["source"]["record_id"],
                                    base["kind"],base["observation"]["class"],profile=identity_profile)
    if reported_raw_commitment is not None:
        body["source"]["raw_commitment"]=reported_raw_commitment
    if reported_artifact_commitment is not None:
        need(body["artifact"] is not None,"SDK_ARTIFACT_REFERENCE_REQUIRED")
        body["artifact"]["reported_commitment"]=reported_artifact_commitment
    if previous is not None:
        E.bind(previous,scope,context)
        need(previous["evidence_id"]==body["evidence_id"] and
             previous["source"]["record_revision"]!=body["source"]["record_revision"],
             "SDK_PREVIOUS_RECORD_MISMATCH")
        body["revision"]=previous["revision"]+1
        body["previous_revision_digest"]=previous["record_digest"]
    record=E.seal(body)
    E.bind(record,scope,context)
    S.record_capabilities(record,descriptor,legacy_reported_limit=False)
    if previous is not None:
        need(E.lineage_key(previous)==E.lineage_key(record),"SDK_PREVIOUS_RECORD_MISMATCH")
    return S.detached(record)


def validate_batch(batch,descriptors,expected_descriptor_digests,scope,subject,context,*,legacy_genesis_pins=None):
    idx=descriptor_index(descriptors,expected_descriptor_digests)
    ctx=S.validate_subject(scope,subject,context)
    anchors={x["evidence_id"]:x["genesis_record_digest"] for x in anchor_rows(legacy_genesis_pins)}
    shape(batch,"batch")
    need(batch["descriptor_digests"]==expected_descriptor_digests,"SDK_DESCRIPTOR_SET_MISMATCH")
    need(batch["scope"]==scope,"SCOPE_MISMATCH")
    need(batch["subject"]==subject,"SDK_BATCH_SUBJECT_MISMATCH")
    counts=Counter(x["descriptor_digest"] for x in batch["items"])
    for d,count in counts.items():
        need(count<=idx[d]["capabilities"]["max_records"],"SDK_BATCH_RECORD_LIMIT")
    histories=defaultdict(list)
    profiles,classification_ids,used_anchors={}, {}, set()
    seen_versions,seen_digests=set(),set()
    keys=[]
    for item in batch["items"]:
        record=E.validate(item["record"])
        E.bind_valid(record,scope,ctx)
        need(record["subject"]==subject,"SDK_RECORD_SUBJECT_MISMATCH")
        desc=idx[item["descriptor_digest"]]
        S.record_capabilities(record,desc,legacy_reported_limit=False)
        src=record["source"]
        profile=item["identity_profile"]
        identifier=record["evidence_id"]
        cls=(src["record_id"],record["kind"],record["observation"]["class"])
        need(identifier==evidence_id(scope,subject,src,src["record_id"],cls[1],cls[2],profile=profile),
             "SDK_EVIDENCE_ID_MISMATCH")
        need(classification_ids.get(cls,identifier)==identifier,"SDK_CLASSIFICATION_LINEAGE_COLLISION")
        classification_ids[cls]=identifier
        need(profiles.get(identifier,profile)==profile,"SDK_LINEAGE_PROFILE_MISMATCH")
        profiles[identifier]=profile
        version=(src["record_id"],src["record_revision"])
        need(version not in seen_versions and record["record_digest"] not in seen_digests,"SDK_SOURCE_REPLAY")
        seen_versions.add(version);seen_digests.add(record["record_digest"])
        chain=histories[identifier]
        if profile==IDENTITY_V1 and not chain:
            need(record["revision"]==1 and anchors.get(identifier)==record["record_digest"],"SDK_LEGACY_GENESIS_PIN_REQUIRED")
            used_anchors.add(identifier)
        need(E.classify_revision(chain,record,scope,context)=="append_candidate","SDK_LINEAGE_INVALID")
        chain.append(record)
        keys.append((identifier,record["revision"]))
        if item["attestation"] is not None:
            need(desc["capabilities"]["signing"]=="optional_ed25519","SDK_SIGNATURE_CAPABILITY_MISMATCH")
            V.validate_attestation(item["attestation"],record,scope)
    need(keys==sorted(set(keys)),"SDK_BATCH_ORDER_INVALID")
    need(used_anchors==set(anchors),"SDK_LEGACY_PIN_USAGE_MISMATCH")
    return batch


def make_batch(descriptors,expected_descriptor_digests,scope,subject,context,items,*,legacy_genesis_pins=None):
    need(type(items) is list and 1<=len(items)<=MAX_RECORDS,"SDK_BATCH_RECORD_LIMIT")
    for item in items:
        need(E.exact(item,("record","attestation","identity_profile","descriptor_digest")),"SDK_ITEM_INVALID")
        E.validate(item["record"])
    ordered=sorted(items,key=lambda x:(x["record"]["evidence_id"],x["record"]["revision"]))
    batch=seal("batch",{"version":VERSIONS["batch"],"meaning":"UNADMITTED_DOCUMENTARY_EXCHANGE_ONLY",
          "scope":scope,"subject":subject,"descriptor_digests":expected_descriptor_digests,"items":ordered})
    return validate_batch(batch,descriptors,expected_descriptor_digests,scope,subject,context,
                          legacy_genesis_pins=legacy_genesis_pins)


def verify_exchange(batch,descriptors,expected_descriptor_digests,scope,subject,context,*,
                    legacy_genesis_pins=None,payloads=None,policy=None,expected_policy_digest=None):
    validate_batch(batch,descriptors,expected_descriptor_digests,scope,subject,context,
                   legacy_genesis_pins=legacy_genesis_pins)
    idx=descriptor_index(descriptors,expected_descriptor_digests)
    ctx=V.validate_context(context,scope)
    if policy is not None:
        V.validate_policy(policy,scope,ctx,expected_policy_digest)
    else:
        need(expected_policy_digest is None,"POLICY_PIN_WITHOUT_POLICY")
    if payloads is None:payloads={}
    need(type(payloads) is dict and set(payloads)<={x["record"]["record_digest"] for x in batch["items"]},
         "SDK_PAYLOAD_REFERENCE_INVALID")
    counts=Counter()
    total=0
    cases=[]
    for item in batch["items"]:
        record=item["record"];d=item["descriptor_digest"];caps=idx[d]["capabilities"]
        supplied=payloads.get(record["record_digest"],{"raw_source_bytes":None,"artifact_bytes":None})
        need(E.exact(supplied,("raw_source_bytes","artifact_bytes")),"SDK_PAYLOAD_SHAPE_INVALID")
        for field,payload in supplied.items():
            if payload is not None:
                need(caps[field],"SDK_BYTE_CAPABILITY_MISMATCH")
                need(type(payload) is bytes and len(payload)<=caps["max_payload_bytes"],"SDK_PAYLOAD_LIMIT")
                counts[d]+=len(payload);total+=len(payload)
                need(counts[d]<=caps["max_aggregate_payload_bytes"] and total<=MAX_TOTAL_PAYLOAD,
                     "SDK_AGGREGATE_PAYLOAD_LIMIT")
        cases.append({"record":record,"attestation":item["attestation"],**supplied})
    records=[]
    for item,case in zip(batch["items"],cases):
        verification=V.verify_evidence(case["record"],scope,context,policy=policy,expected_policy_digest=expected_policy_digest,
                           attestation=case["attestation"],raw_source_bytes=case["raw_source_bytes"],artifact_bytes=case["artifact_bytes"])
        records.append({"descriptor_digest":item["descriptor_digest"],"identity_profile":item["identity_profile"],
                        "record_digest":case["record"]["record_digest"],"verification":verification})
    receipt=seal("receipt",{"version":VERSIONS["receipt"],"meaning":"LOCAL_EXCHANGE_RECOMPUTATION_ONLY",
         "scope":scope,"subject":subject,"descriptor_digests":expected_descriptor_digests,
         "legacy_genesis_pins":anchor_rows(legacy_genesis_pins),"batch_digest":batch["batch_digest"],
         "context_digest":V.digest(V.CONTEXT,"context",context),"policy_digest":expected_policy_digest,
         "records":records,"sequence_state":"not_evaluated","intake_state":"not_admitted",
         "custody_state":"not_established","review_state":"not_evaluated"})
    return receipt,cases


def verify_receipt(receipt,*args,**kwargs):
    shape(receipt,"receipt")
    expected,_=verify_exchange(*args,**kwargs)
    need(S.canonical(receipt)==S.canonical(expected),"SDK_RECEIPT_RECOMPUTATION_MISMATCH")
    return expected


def project_passport(workspace_raw,scope,request,batch,descriptors,expected_descriptor_digests,*,
                     legacy_genesis_pins=None,payloads=None,policy=None,expected_policy_digest=None):
    view=P.source_view(workspace_raw,scope,request)
    receipt,cases=verify_exchange(batch,descriptors,expected_descriptor_digests,scope,view["subject"],view["context"],
           legacy_genesis_pins=legacy_genesis_pins,payloads=payloads,policy=policy,expected_policy_digest=expected_policy_digest)
    manifest=P.build_passport(workspace_raw,scope,request,supplemental=cases,policy=policy,expected_policy_digest=expected_policy_digest)
    return {"exchange_receipt":receipt,"passport":manifest}
