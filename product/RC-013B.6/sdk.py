#!/usr/bin/env python3
"""Experimental neutral SDK: produce and verify local documentary exchange candidates."""
import copy
import importlib.util
import json
from collections import defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
B5_SPEC = importlib.util.spec_from_file_location("rc_b5_passport", HERE.parent / "RC-013B.5" / "passport.py")
P = importlib.util.module_from_spec(B5_SPEC)
B5_SPEC.loader.exec_module(P)
E, V = P.E, P.V
need = E.need
DESCRIPTOR = "RC_ADAPTER_DESCRIPTOR_SHA256_V1"
BATCH = "RC_ADAPTER_EXCHANGE_BATCH_SHA256_V1"
RECEIPT = "RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V1"
EVIDENCE_ID = "RC_ADAPTER_EVIDENCE_ID_SHA256_V1"
VERSIONS = {"descriptor":"rc-adapter-descriptor-v1","batch":"rc-adapter-exchange-batch-v1","receipt":"rc-adapter-exchange-receipt-v1"}
MAX_BYTES, MAX_RECORDS, MAX_NODES = 1024*1024, 16, 20000
SCHEMA = json.loads((HERE / "adapter.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
REGISTRY = Registry().with_resources((s["$id"],Resource.from_contents(s)) for s in (E.SCHEMA,V.SCHEMA))
VALIDATOR = Draft202012Validator(SCHEMA,registry=REGISTRY,format_checker=E.CHECKER)
DIGEST_FIELDS = {"descriptor":"descriptor_digest","batch":"batch_digest","receipt":"receipt_digest"}
PROFILES = {"descriptor":DESCRIPTOR,"batch":BATCH,"receipt":RECEIPT}


def canonical(value):
    E.tree_check(value,max_nodes=MAX_NODES,max_items=128)
    def keys(v):
        if type(v) is dict:
            for k,x in v.items():
                need(k.isascii(),"SDK_FIELD_NAME_INVALID")
                keys(x)
        elif type(v) is list:
            for x in v:keys(x)
    keys(value)
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    need(len(raw)<=MAX_BYTES,"SDK_ENCODE_SIZE_LIMIT")
    return raw


def hash_object(profile,field,value):
    return E.hash_bytes(canonical({"profile":profile,field:value}))


def detached(value):
    return E.parse_raw(canonical(value),limit=MAX_BYTES,max_nodes=MAX_NODES,max_items=128)


def shape(value,kind):
    canonical(value)
    need(type(value) is dict and value.get("version")==VERSIONS[kind],"SDK_VERSION_INVALID")
    try:
        VALIDATOR.validate(value)
    except ValidationError as exc:
        raise E.EvidenceError("SDK_SCHEMA_INVALID") from exc
    E.check_text(value)
    field=DIGEST_FIELDS[kind]
    need(value[field]==hash_object(PROFILES[kind],kind,V.without(value,field)),"SDK_DIGEST_MISMATCH")
    if kind == "receipt":
        seen=set()
        for entry in value["records"]:
            receipt=entry["verification"]
            V.shape(receipt,"receipt")
            need(entry["record_digest"] not in seen and receipt["record_digest"]==entry["record_digest"] and
                 receipt["scope"]==value["scope"] and receipt["context_digest"]==value["context_digest"] and
                 receipt["policy_digest"]==value["policy_digest"],"SDK_RECEIPT_BINDING_MISMATCH")
            seen.add(entry["record_digest"])
    return value


def decode(raw,kind):
    """Bounded structural/digest inspection only; not source or admission verification."""
    return shape(E.parse_raw(raw,limit=MAX_BYTES,max_nodes=MAX_NODES,max_items=128),kind)


def seal(kind,body):
    need(type(body) is dict and DIGEST_FIELDS[kind] not in body,"SDK_BODY_INVALID")
    return detached(shape({**body,DIGEST_FIELDS[kind]:hash_object(PROFILES[kind],kind,body)},kind))


def make_descriptor(source,capabilities):
    descriptor=seal("descriptor",{"version":VERSIONS["descriptor"],"meaning":"DECLARED_EXPORT_CAPABILITIES_ONLY",
        "mode":"read_only_evidence_export","source":source,"capabilities":capabilities})
    return validate_descriptor(descriptor,descriptor["descriptor_digest"])


def validate_descriptor(descriptor,expected_descriptor_digest):
    shape(descriptor,"descriptor")
    need(type(expected_descriptor_digest) is str and descriptor["descriptor_digest"]==expected_descriptor_digest,
         "SDK_DESCRIPTOR_PIN_MISMATCH")
    caps=descriptor["capabilities"]
    need(caps["evidence_kinds"]==sorted(caps["evidence_kinds"]) and
         caps["observation_classes"]==sorted(caps["observation_classes"]),"SDK_CAPABILITY_ORDER_INVALID")
    need(caps["max_payload_bytes"]<=caps["max_aggregate_payload_bytes"],"SDK_CAPABILITY_LIMIT_INVALID")
    need(caps["raw_source_bytes"] or caps["artifact_bytes"] or caps["max_payload_bytes"]==0,
         "SDK_CAPABILITY_LIMIT_INVALID")
    return descriptor


def validate_subject(scope,subject,context):
    index=V.validate_context(context,scope)
    need(E.exact(subject,("instance_id","configuration_revision_id","configuration_digest")) and
         all(type(subject[k]) is str and E.ID.fullmatch(subject[k]) for k in ("instance_id","configuration_revision_id")) and
         type(subject["configuration_digest"]) is str and E.DIGEST.fullmatch(subject["configuration_digest"]),
         "SDK_SUBJECT_INVALID")
    revision=index.get(subject["configuration_revision_id"])
    need(revision is not None and revision["instance_id"]==subject["instance_id"] and
         revision["snapshot_digest"]==subject["configuration_digest"],"SDK_SUBJECT_CONTEXT_MISMATCH")
    return index


def evidence_id(scope,subject,source,record_id):
    # This producer profile derives a scoped deterministic ID from a stable declared source tuple.
    # It is neither a global ID nor a source-admission token.
    identity={"scope":scope,"subject":subject,"source":{k:source[k] for k in ("kind","namespace","generation","producer_id")},
              "record_id":record_id}
    return "ad-"+hash_object(EVIDENCE_ID,"identity",identity)[7:63]


def raw_commitment(payload):
    need(type(payload) is bytes and len(payload)<=V.MAX_BYTES,"PAYLOAD_SIZE_OR_TYPE_INVALID")
    return {"profile":"RC_RAW_BYTES_SHA256_V1","digest":E.hash_bytes(payload),"byte_length":len(payload)}


def record_capabilities(record,descriptor,*,legacy_reported_limit=True):
    caps=descriptor["capabilities"]
    need(V.source_descriptor(record)==descriptor["source"],"SDK_SOURCE_DESCRIPTOR_MISMATCH")
    need(record["kind"] in caps["evidence_kinds"] and record["observation"]["class"] in caps["observation_classes"],
         "SDK_CAPABILITY_MISMATCH")
    for commitment,field in ((record["source"]["raw_commitment"],"raw_source_bytes"),
                             (record["artifact"]["reported_commitment"] if record["artifact"] else None,"artifact_bytes")):
        if commitment is not None:
            need(caps[field],"SDK_BYTE_CAPABILITY_MISMATCH")
            if legacy_reported_limit and commitment["byte_length"] is not None:
                need(commitment["byte_length"]<=caps["max_payload_bytes"],"SDK_REPORTED_PAYLOAD_LIMIT")


def make_record(descriptor,expected_descriptor_digest,scope,subject,context,*,record_id,record_revision,
                kind,title,notes,observation,artifact_reference=None,media_type=None,raw_source_bytes=None,
                artifact_bytes=None,previous=None,collection_state="unknown"):
    """Build a B.2 envelope from declared metadata and explicitly supplied bytes."""
    validate_descriptor(descriptor,expected_descriptor_digest)
    validate_subject(scope,subject,context)
    caps=descriptor["capabilities"]
    for payload,field in ((raw_source_bytes,"raw_source_bytes"),(artifact_bytes,"artifact_bytes")):
        if payload is not None:
            need(caps[field],"SDK_BYTE_CAPABILITY_MISMATCH")
            need(type(payload) is bytes and len(payload)<=caps["max_payload_bytes"],"SDK_PAYLOAD_LIMIT")
    need(sum(len(x) for x in (raw_source_bytes,artifact_bytes) if x is not None)<=caps["max_aggregate_payload_bytes"],
         "SDK_AGGREGATE_PAYLOAD_LIMIT")
    need(artifact_reference is not None or (media_type is None and artifact_bytes is None),"SDK_ARTIFACT_REFERENCE_REQUIRED")
    source={**descriptor["source"],"record_id":record_id,"record_revision":record_revision,
            "raw_commitment":raw_commitment(raw_source_bytes) if raw_source_bytes is not None else None}
    identity=evidence_id(scope,subject,source,record_id)
    if previous is not None:
        E.bind(previous,scope,context)
        record_capabilities(previous,descriptor)
        need(previous["evidence_id"]==identity and previous["subject"]==subject and
             previous["source"]["record_revision"]!=record_revision,"SDK_PREVIOUS_RECORD_MISMATCH")
    body={"schema_version":E.VERSION,"meaning":"UNVERIFIED_DOCUMENTARY_EVIDENCE_ONLY",
          "scope":scope,"evidence_id":identity,"revision":previous["revision"]+1 if previous else 1,
          "previous_revision_digest":previous["record_digest"] if previous else None,
          "subject":subject,"kind":kind,"title":title,"notes":notes,"source":source,"observation":observation,
          "artifact":None if artifact_reference is None else {"reference":artifact_reference,"media_type":media_type,
                     "reported_commitment":raw_commitment(artifact_bytes) if artifact_bytes is not None else None},
          "collection_state":collection_state}
    record=E.seal(body)
    E.bind(record,scope,context)
    record_capabilities(record,descriptor)
    if previous is not None:
        need(E.lineage_key(previous)==E.lineage_key(record),"SDK_PREVIOUS_RECORD_MISMATCH")
    return detached(record)


def signing_request(record, key_id, sequence, previous_attestation_digest):
    """Prepare the exact existing B.4 statement for an external signer; no private key."""
    E.validate(record)
    need(type(key_id) is str and E.DIGEST.fullmatch(key_id),"SDK_KEY_ID_INVALID")
    need(type(sequence) is int and 1<=sequence<=V.MAX_HISTORY,"SDK_SEQUENCE_INVALID")
    need((sequence==1 and previous_attestation_digest is None) or
         (sequence>1 and type(previous_attestation_digest) is str and E.DIGEST.fullmatch(previous_attestation_digest)),
         "SDK_PREDECESSOR_INVALID")
    body={"version":V.VERSIONS["attestation"],"meaning":"SIGNED_DOCUMENTARY_RECORD_CLAIM_ONLY",
          "scope":record["scope"],"record_digest":record["record_digest"],"key_id":key_id,
          "sequence":sequence,"previous_attestation_digest":previous_attestation_digest}
    return detached(body),V.signing_bytes(body)


def attach_signature(record,public_key_spki_hex,sequence,previous_attestation_digest,signature_hex):
    """Validate an external signature mathematically, without granting policy authority."""
    body,message=signing_request(record,V.key_fingerprint(public_key_spki_hex),sequence,previous_attestation_digest)
    signed={**body,"signature_hex":signature_hex}
    attestation={**signed,"attestation_digest":V.digest(V.ATTESTATION,"attestation",signed)}
    V.validate_attestation(attestation,record,record["scope"])
    need(V.verify_ed25519(public_key_spki_hex,message,signature_hex),"SDK_SIGNATURE_INVALID")
    return detached(attestation)


def make_batch(descriptor,expected_descriptor_digest,scope,subject,context,items):
    """Assemble metadata only. Attestations are supplied externally; no secret key input."""
    validate_descriptor(descriptor,expected_descriptor_digest)
    validate_subject(scope,subject,context)
    need(type(items) is list and 1<=len(items)<=descriptor["capabilities"]["max_records"],"SDK_BATCH_RECORD_LIMIT")
    # Canonical ordering for transport, not a trusted global event sequence.
    for item in items:
        need(E.exact(item,("record","attestation")),"SDK_ITEM_INVALID")
        E.validate(item["record"])
    ordered=sorted(items,key=lambda item:(item["record"]["evidence_id"],item["record"]["revision"]))
    batch=seal("batch",{"version":VERSIONS["batch"],"meaning":"UNADMITTED_DOCUMENTARY_EXCHANGE_ONLY",
          "scope":scope,"subject":subject,"descriptor_digest":expected_descriptor_digest,"items":ordered})
    validate_batch(batch,descriptor,expected_descriptor_digest,scope,subject,context)
    return batch


def validate_batch(batch,descriptor,expected_descriptor_digest,expected_scope,expected_subject,context):
    validate_descriptor(descriptor,expected_descriptor_digest)
    index=validate_subject(expected_scope,expected_subject,context)
    shape(batch,"batch")
    need(batch["descriptor_digest"]==expected_descriptor_digest,"SDK_BATCH_DESCRIPTOR_MISMATCH")
    need(batch["scope"]==expected_scope,"SCOPE_MISMATCH")
    need(batch["subject"]==expected_subject,"SDK_BATCH_SUBJECT_MISMATCH")
    caps=descriptor["capabilities"]
    need(len(batch["items"])<=caps["max_records"],"SDK_BATCH_RECORD_LIMIT")
    histories=defaultdict(list)
    source_versions,digests=set(),set()
    keys=[]
    for item in batch["items"]:
        record=E.validate(item["record"])
        E.bind_valid(record,expected_scope,index)
        need(record["subject"]==expected_subject,"SDK_RECORD_SUBJECT_MISMATCH")
        record_capabilities(record,descriptor)
        src=record["source"]
        need(record["evidence_id"]==evidence_id(expected_scope,expected_subject,src,src["record_id"]),
             "SDK_EVIDENCE_ID_MISMATCH")
        version=(src["record_id"],src["record_revision"])
        need(version not in source_versions and record["record_digest"] not in digests,"SDK_SOURCE_REPLAY")
        source_versions.add(version);digests.add(record["record_digest"])
        key=(record["evidence_id"],record["revision"])
        keys.append(key)
        chain=histories[record["evidence_id"]]
        need(E.classify_revision(chain,record,expected_scope,context)=="append_candidate","SDK_LINEAGE_INVALID")
        chain.append(record)
        if item["attestation"] is not None:
            need(caps["signing"]=="optional_ed25519","SDK_SIGNATURE_CAPABILITY_MISMATCH")
            V.validate_attestation(item["attestation"],record,expected_scope)
    need(keys==sorted(set(keys)),"SDK_BATCH_ORDER_INVALID")
    return batch


def verify_exchange(batch,descriptor,expected_descriptor_digest,expected_scope,expected_subject,context,
                    *,payloads=None,policy=None,expected_policy_digest=None):
    """Verify local bytes and signatures, preserving all independent B.4 states."""
    validate_batch(batch,descriptor,expected_descriptor_digest,expected_scope,expected_subject,context)
    index=V.validate_context(context,expected_scope)
    if policy is not None:
        V.validate_policy(policy,expected_scope,index,expected_policy_digest)
    else:
        need(expected_policy_digest is None,"POLICY_PIN_WITHOUT_POLICY")
    if payloads is None:payloads={}
    need(type(payloads) is dict and set(payloads)<= {x["record"]["record_digest"] for x in batch["items"]},
         "SDK_PAYLOAD_REFERENCE_INVALID")
    caps=descriptor["capabilities"]
    total=0
    cases=[]
    for item in batch["items"]:
        record=item["record"]
        supplied=payloads.get(record["record_digest"],{"raw_source_bytes":None,"artifact_bytes":None})
        need(E.exact(supplied,("raw_source_bytes","artifact_bytes")),"SDK_PAYLOAD_SHAPE_INVALID")
        for field,payload in supplied.items():
            if payload is not None:
                need(caps[field],"SDK_BYTE_CAPABILITY_MISMATCH")
                need(type(payload) is bytes and len(payload)<=caps["max_payload_bytes"],"SDK_PAYLOAD_LIMIT")
                total+=len(payload)
                need(total<=caps["max_aggregate_payload_bytes"],"SDK_AGGREGATE_PAYLOAD_LIMIT")
        cases.append({"record":record,"attestation":item["attestation"],**supplied})
    records=[]
    for case in cases:
        r=V.verify_evidence(case["record"],expected_scope,context,policy=policy,expected_policy_digest=expected_policy_digest,
                           attestation=case["attestation"],raw_source_bytes=case["raw_source_bytes"],artifact_bytes=case["artifact_bytes"])
        records.append({"record_digest":case["record"]["record_digest"],"verification":r})
    receipt=seal("receipt",{"version":VERSIONS["receipt"],"meaning":"LOCAL_EXCHANGE_RECOMPUTATION_ONLY",
         "scope":expected_scope,"subject":expected_subject,"descriptor_digest":expected_descriptor_digest,
         "batch_digest":batch["batch_digest"],"context_digest":V.digest(V.CONTEXT,"context",context),
         "policy_digest":expected_policy_digest,"records":records,"sequence_state":"not_evaluated","intake_state":"not_admitted",
         "custody_state":"not_established","review_state":"not_evaluated"})
    return receipt,cases


def verify_receipt(receipt,*args,**kwargs):
    shape(receipt,"receipt")
    expected,_=verify_exchange(*args,**kwargs)
    need(canonical(receipt)==canonical(expected),"SDK_RECEIPT_RECOMPUTATION_MISMATCH")
    return expected


def project_passport(workspace_raw,expected_scope,request,batch,descriptor,expected_descriptor_digest,
                     *,payloads=None,policy=None,expected_policy_digest=None):
    # Never accept a caller-submitted view or verification receipt as a substitute for B.5.
    view=P.source_view(workspace_raw,expected_scope,request)
    receipt,cases=verify_exchange(batch,descriptor,expected_descriptor_digest,expected_scope,view["subject"],view["context"],
                                    payloads=payloads,policy=policy,expected_policy_digest=expected_policy_digest)
    manifest=P.build_passport(workspace_raw,expected_scope,request,supplemental=cases,
                               policy=policy,expected_policy_digest=expected_policy_digest)
    return {"exchange_receipt":receipt,"passport":manifest}
