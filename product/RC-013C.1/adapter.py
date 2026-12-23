#!/usr/bin/env python3
"""C.1 local supplied RI metadata projection; not an RI reader or an authority."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("rc_c1_frozen_sdk_v2", HERE.parent / "RC-013B.6" / "sdk_v2.py")
X = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(X)
S, E, V, P = X.S, X.E, X.V, X.P
need = E.need
# A schema file is supplied by the owner checkout, never fetched at runtime.
RI_SCHEMA_BLOB = "3d92e074e71593bf6db0a735394c628ea131668d"
RI_COMMIT = "4f46a27d2ddb55a24a41a5bc8728d753e1de33aa"
RI_VERSION = "ri.consumer-observation-ref.v0.1-candidate"
MAX_REFERENCE = 16 * 1024
MEDIA_TYPE = "application/vnd.openrgd.experimental.sensor-sample+json"
OBS_ID = re.compile(r"obs_[0-9a-f]{32}\Z")
DIGEST_HEX = re.compile(r"[0-9a-f]{64}\Z")
SELECT_FIELDS = ("source_link_id", "source_id", "reference_frame_id", "generation",
                 "observation_id", "reference_digest")


def owner_validator(schema_bytes):
    need(type(schema_bytes) is bytes and 0 < len(schema_bytes) <= 65536, "NATIVE_OWNER_SCHEMA_LIMIT")
    blob = hashlib.sha1(f"blob {len(schema_bytes)}\0".encode() + schema_bytes).hexdigest()
    need(blob == RI_SCHEMA_BLOB, "NATIVE_OWNER_SCHEMA_PIN_MISMATCH")
    schema = E.parse_raw(schema_bytes, limit=65536, max_nodes=4096, max_items=256)
    need(schema["$id"] == "urn:openrgd:reality-ingress:consumer-observation-ref:v0.1-candidate",
         "NATIVE_OWNER_SCHEMA_ID_MISMATCH")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=E.CHECKER)


def descriptor(generation):
    """Known local adapter declaration; the receiving caller must pin it independently."""
    need(type(generation) is str and E.ID.fullmatch(generation), "NATIVE_GENERATION_INVALID")
    return S.make_descriptor(
        {"kind": "openrgd_adapter", "namespace": "openrgd-reality-ingress",
         "generation": generation, "producer_id": "rc-ri-reference-adapter",
         "producer_version": "0.1.0",
         "normalization": {"id": "ri-reference-metadata", "version": "1"}},
        {"envelope_version": E.VERSION, "evidence_kinds": ["document_reference"],
         "observation_classes": ["assertion"], "signing": "unsigned_only",
         "raw_source_bytes": True, "artifact_bytes": False, "max_records": 1,
         "max_payload_bytes": MAX_REFERENCE, "max_aggregate_payload_bytes": MAX_REFERENCE})


def validate_selection(selection):
    need(E.exact(selection, SELECT_FIELDS), "NATIVE_SELECTION_INVALID")
    for field in ("source_link_id", "generation"):
        need(type(selection[field]) is str and E.ID.fullmatch(selection[field]), "NATIVE_SELECTION_INVALID")
    for field in ("source_id", "reference_frame_id"):
        value = selection[field]
        need(type(value) is str and 0 < len(value) <= 256, "NATIVE_SELECTION_INVALID")
    need(type(selection["observation_id"]) is str and OBS_ID.fullmatch(selection["observation_id"]) and
         type(selection["reference_digest"]) is str and E.DIGEST.fullmatch(selection["reference_digest"]),
         "NATIVE_SELECTION_INVALID")
    E.canonical(selection)
    E.check_text(selection)


def validate_reference(raw, schema_bytes, selection):
    validate_selection(selection)
    need(type(raw) is bytes and 0 < len(raw) <= MAX_REFERENCE, "NATIVE_REFERENCE_LIMIT")
    need(E.hash_bytes(raw) == selection["reference_digest"], "NATIVE_REFERENCE_PIN_MISMATCH")
    value = E.parse_raw(raw, limit=MAX_REFERENCE)
    try:
        owner_validator(schema_bytes).validate(value)
    except ValidationError as exc:
        raise E.EvidenceError("NATIVE_OWNER_REFERENCE_SCHEMA_INVALID") from exc
    E.check_text(value)
    # Strict subset of the owner contract. No automatic promotion of hash-verified
    # or physical/simulation claims. The actual metadata read/consent is external.
    need(value["schema_version"] == RI_VERSION and value["origin_status"] == "unknown" and
         value["integrity_status"] == "not_verified", "NATIVE_REFERENCE_PROFILE_UNSUPPORTED")
    need(value["modality"] == "imu" and value["payload_media_type"] == MEDIA_TYPE,
         "NATIVE_MODALITY_UNSUPPORTED")
    need(all(value[k] is False for k in ("source_verified", "robot_binding_verified",
                                         "history_committed", "actuation_enabled")),
         "NATIVE_AUTHORITY_CLAIM_UNSUPPORTED")
    time = value["time"]
    need(time["source_time_status"] == "unknown" and time["source_measurement_time"] is None and
         time["chronograf_anchor_ref"] is None, "NATIVE_TIME_UNSUPPORTED")
    need(OBS_ID.fullmatch(value["observation_id"]) and DIGEST_HEX.fullmatch(value["payload_sha256_hex"]),
         "NATIVE_REFERENCE_IDENTIFIER_INVALID")
    for n in (value["sample_sequence"], value["payload_size_bytes"], time["received_monotonic_ns"]):
        need(type(n) is int and 0 <= n <= (1 << 53) - 1, "NATIVE_COUNTER_UNSUPPORTED")
    for k in ("observation_id", "source_id", "reference_frame_id"):
        need(value[k] == selection[k], "NATIVE_REFERENCE_SELECTION_MISMATCH")
    return value


def documentary_view(workspace_raw, scope, request, selection, *, expected_source_link=None):
    # Reuse the actual pinned v4/B.1/graph view. Never infer scope from RI.
    view = P.source_view(workspace_raw, scope, request)
    need(view["identity"]["declared_kind"] == "physical" and
         view["configuration"]["observation_class"] in ("declared_instance", "reported_observation"),
         "NATIVE_DOCUMENTARY_SUBJECT_UNSUPPORTED")
    # C.1 supports the bounded non-legacy subset. The input has already passed
    # v4 validation; the stricter local JSON reader may reject wider valid v4s.
    workspace = E.parse_raw(workspace_raw, limit=P.MAX_WORKSPACE, max_nodes=250000, max_items=1024)
    need(not workspace["legacy_imports"], "NATIVE_LEGACY_WORKSPACE_UNSUPPORTED")
    cfg = next((r for r in workspace["configuration"]["revisions"]
                if r["id"] == request["configuration_revision_id"]), None)
    need(cfg is not None, "NATIVE_CONFIGURATION_MISSING")
    link = next((r for r in cfg["source_refs"] if r["id"] == selection["source_link_id"]), None)
    need(link is not None and link["target_kind"] == "instance" and
         link["target_id"] == request["instance_id"] and link["state"] == "declared_unverified" and
         link["source"]["kind"] in ("console", "openrgd") and link["source"]["subject_kind"] == "instance",
         "NATIVE_DOCUMENTARY_LINK_MISMATCH")
    if expected_source_link is not None:
        need(type(expected_source_link) is dict and E.canonical(link) == E.canonical(expected_source_link),
             "NATIVE_SOURCE_LINK_PIN_MISMATCH")
    # A caller's selection relates RI source/frame to an existing documentary
    # instance link. A source_id is not an instance ID. This is not enrollment.
    return view


def project_reference(workspace_raw, scope, request, selection, raw_reference, owner_schema_bytes,
                      *, expected_descriptor_digest, expected_source_link=None):
    """Pure local projection of a supplied metadata reference into existing B.6/B.5.

    Caller independently retains all pins; no read permission is implied.
    No private-key input, network, device, store, clock or persistent write.
    """
    ref = validate_reference(raw_reference, owner_schema_bytes, selection)
    desc = descriptor(selection["generation"])
    S.validate_descriptor(desc, expected_descriptor_digest)
    view = documentary_view(workspace_raw, scope, request, selection, expected_source_link=expected_source_link)
    record = X.make_record(desc, expected_descriptor_digest, scope, view["subject"], view["context"],
        record_id=ref["observation_id"], record_revision="reference-v1", kind="document_reference",
        title="Reality Ingress IMU observation reference",
        notes="Documentary B.1 link " + selection["source_link_id"] +
              "; supplied metadata only; payload, origin and time not established.",
        observation={"class": "assertion", "method": "RI supplied metadata projection",
                     "time": {"basis": "unknown", "value": None, "uncertainty_ms": None}},
        raw_source_bytes=raw_reference, collection_state="unknown")
    items = [{"descriptor_digest": expected_descriptor_digest, "identity_profile": X.IDENTITY_V2,
              "record": record, "attestation": None}]
    batch = X.make_batch([desc], [expected_descriptor_digest], scope, view["subject"], view["context"], items)
    result = X.project_passport(workspace_raw, scope, request, batch, [desc], [expected_descriptor_digest],
        payloads={record["record_digest"]: {"raw_source_bytes": raw_reference, "artifact_bytes": None}})
    # A local explanatory trace, NOT a new exchange schema/receipt or persistent ledger.
    # The payload commitment belongs to RI's declared payload, not the supplied reference.
    trace = {"meaning": "LOCAL_UNADMITTED_METADATA_PROJECTION_ONLY",
             "owner_commit": RI_COMMIT, "owner_schema_git_blob": RI_SCHEMA_BLOB,
             "workspace_digest": request["workspace_digest"], "selection": S.detached(selection),
             "supplied_reference_digest": E.hash_bytes(raw_reference), "supplied_reference_bytes": len(raw_reference),
             "declared_payload_digest": "sha256:" + ref["payload_sha256_hex"],
             "declared_payload_bytes": ref["payload_size_bytes"], "payload_state": "not_supplied",
             "source_authority": "not_evaluated", "robot_binding": "declared_unverified",
             "current_authority": "not_evaluated", "time_state": "unknown", "owner_admission": "hold"}
    return {"descriptor": desc, "batch": batch, **result, "local_trace": trace}
