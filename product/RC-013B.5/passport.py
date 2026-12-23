#!/usr/bin/env python3
"""Private reference passport projection. No authority, network, trusted time or storage."""
import importlib.util
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
B4_SPEC = importlib.util.spec_from_file_location("rc_b4_reference", HERE.parent / "RC-013B.4" / "reference.py")
V = importlib.util.module_from_spec(B4_SPEC)
B4_SPEC.loader.exec_module(V)
E = V.E
need = E.need
VERSION = "rc-robot-digital-passport-v1"
MEANING = "DOCUMENTARY_PASSPORT_NOT_CONFORMITY"
PROFILE = "RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1"
IDENTITY_PROFILE = "RC_PASSPORT_LOCAL_ID_SHA256_V1"
MAX_BYTES = 2 * 1024 * 1024
MAX_WORKSPACE = 4 * 1024 * 1024
MAX_ITEMS = 1000
MAX_NODES = 100000
MAX_EVIDENCE = 256
MAX_SUPPLEMENTAL = 16
MAX_SUPPLIED_BYTES = 16 * 1024 * 1024
SCHEMA = json.loads((HERE / "passport.schema.json").read_text(encoding="utf-8"))
B3_SCHEMA = json.loads((HERE.parent / "RC-013B.3" / "graph.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
REGISTRY = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in (E.SCHEMA, B3_SCHEMA, V.SCHEMA))
VALIDATOR = Draft202012Validator(SCHEMA, registry=REGISTRY, format_checker=E.CHECKER)


def canonical(v):
    E.tree_check(v, max_nodes=MAX_NODES, max_items=MAX_ITEMS)
    def check_keys(x):
        if type(x) is dict:
            for k, val in x.items():
                need(k.isascii(), "PASSPORT_FIELD_NAME_INVALID")
                check_keys(val)
        elif type(x) is list:
            for val in x:
                check_keys(val)
    check_keys(v)
    raw = json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(len(raw) <= MAX_BYTES, "PASSPORT_SIZE_LIMIT")
    return raw


def hash_object(profile, field, value):
    return E.hash_bytes(canonical({"profile": profile, field: value}))


def local_id(scope, instance_id):
    return hash_object(IDENTITY_PROFILE, "identity", {"scope": scope, "instance_id": instance_id})


def source_view(workspace_raw, scope, request):
    need(type(workspace_raw) is bytes and len(workspace_raw) <= MAX_WORKSPACE, "PASSPORT_WORKSPACE_SIZE_OR_TYPE")
    need(E.scope_ok(scope), "PASSPORT_SCOPE_INVALID")
    need(E.exact(request, ("instance_id", "configuration_revision_id", "configuration_digest", "workspace_digest")),
         "PASSPORT_SELECTION_INVALID")
    need(all(type(request[k]) is str and E.ID.fullmatch(request[k]) for k in ("instance_id", "configuration_revision_id")),
         "PASSPORT_SELECTION_INVALID")
    need(all(type(request[k]) is str and E.DIGEST.fullmatch(request[k]) for k in ("configuration_digest", "workspace_digest")),
         "PASSPORT_SELECTION_INVALID")
    args = ["node", str(HERE / "source_view.cjs"), scope["organization_id"], scope["project_id"],
            request["instance_id"], request["configuration_revision_id"], request["configuration_digest"], request["workspace_digest"]]
    try:
        result = subprocess.run(args, input=workspace_raw, capture_output=True, timeout=60, check=True)
    except subprocess.CalledProcessError as exc:
        # Preserve only stable uppercase rejection codes; never print source data.
        code = exc.stderr.decode("utf-8", errors="replace").strip()
        raise E.EvidenceError(code if re.fullmatch(r"[A-Z0-9_]{1,100}", code)
                              else "PASSPORT_SOURCE_REJECTED") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise E.EvidenceError("PASSPORT_SOURCE_BACKEND_UNAVAILABLE") from exc
    view = E.parse_raw(result.stdout, limit=MAX_BYTES, max_nodes=MAX_NODES, max_items=MAX_ITEMS)
    need(view["version"] == "rc-passport-local-source-view-v1" and view["scope"] == scope and
         view["subject"] == {k: request[k] for k in ("instance_id", "configuration_revision_id", "configuration_digest")}
         and view["source"]["workspace_digest"] == request["workspace_digest"], "PASSPORT_SOURCE_RESPONSE_INVALID")
    return view


def evidence_entry(record, receipt, origin, source_id, position):
    return {"origin": origin, "source_record_id": source_id,
            "evidence_id": record["evidence_id"], "revision": record["revision"],
            "previous_revision_digest": record["previous_revision_digest"], "record_digest": record["record_digest"],
            "record_position": position, "source_kind": record["source"]["kind"],
            "observation_class": record["observation"]["class"], "collection_state": record["collection_state"],
            "verification": receipt}


def supplemental_entries(cases, view, policy, pin, reserved):
    need(type(cases) in (list, tuple) and len(cases) <= MAX_SUPPLEMENTAL, "PASSPORT_SUPPLEMENTAL_LIMIT")
    total = 0
    by_lineage = defaultdict(list)
    source_lineages, source_versions = {}, set()
    for case in cases:
        need(E.exact(case, ("record", "attestation", "raw_source_bytes", "artifact_bytes")), "PASSPORT_SUPPLEMENTAL_CASE_INVALID")
        for field in ("raw_source_bytes", "artifact_bytes"):
            payload = case[field]
            if payload is not None:
                need(type(payload) is bytes and len(payload) <= V.MAX_BYTES, "PAYLOAD_SIZE_OR_TYPE_INVALID")
                total += len(payload)
                need(total <= MAX_SUPPLIED_BYTES, "PASSPORT_SUPPLIED_BYTES_LIMIT")
        record = E.validate(case["record"])
        need(record["scope"] == view["scope"], "SCOPE_MISMATCH")
        need(record["subject"] == view["subject"], "PASSPORT_SUPPLEMENTAL_SUBJECT_MISMATCH")
        source = record["source"]
        need(source["kind"] in ("external_adapter", "openrgd_adapter"), "PASSPORT_SUPPLEMENTAL_SOURCE_INVALID")
        need(record["evidence_id"] not in reserved, "PASSPORT_EVIDENCE_ID_COLLISION")
        key = tuple(source[k] for k in ("kind", "namespace", "generation", "producer_id", "record_id"))
        version = (*key, source["record_revision"])
        need(version not in source_versions, "PASSPORT_SUPPLEMENTAL_SOURCE_REPLAY")
        classification = (*key, record["kind"], record["observation"]["class"])
        need(source_lineages.get(classification, record["evidence_id"]) == record["evidence_id"], "PASSPORT_SUPPLEMENTAL_SOURCE_COLLISION")
        source_versions.add(version)
        source_lineages[classification] = record["evidence_id"]
        by_lineage[record["evidence_id"]].append(case)
    entries = []
    for _, chain in sorted(by_lineage.items()):
        chain = sorted(chain, key=lambda x: x["record"]["revision"])
        history = []
        for i, case in enumerate(chain):
            r = case["record"]
            # Full B.2 chain from genesis; no imported authority or silent duplicate.
            need(E.classify_revision(history, r, view["scope"], view["context"]) == "append_candidate",
                 "PASSPORT_SUPPLEMENTAL_LINEAGE_INVALID")
            receipt = V.verify_evidence(r, view["scope"], view["context"], policy=policy,
                                        expected_policy_digest=pin, attestation=case["attestation"],
                                        raw_source_bytes=case["raw_source_bytes"], artifact_bytes=case["artifact_bytes"])
            entries.append(evidence_entry(r, receipt, "unassociated_exchange_candidate", None,
                                          "head" if i == len(chain) - 1 else "superseded"))
            history.append(r)
    return entries


def build_passport(workspace_raw, expected_scope, request, *, supplemental=(), policy=None, expected_policy_digest=None):
    """Regenerate from actual validated workspace; never accept a submitted graph/receipt as authority."""
    view = source_view(workspace_raw, expected_scope, request)
    ctx = view["context"]
    context_index = V.validate_context(ctx, expected_scope)
    if policy is not None:
        V.validate_policy(policy, expected_scope, context_index, expected_policy_digest)
    else:
        need(expected_policy_digest is None, "POLICY_PIN_WITHOUT_POLICY")
    need(len(view["evidence"]) <= MAX_EVIDENCE, "PASSPORT_EVIDENCE_LIMIT")
    entries, reserved = [], set(view["reserved_evidence_ids"])
    for item in view["evidence"]:
        r = item["record"]
        E.validate(r)
        need(r["subject"] == view["subject"], "PASSPORT_EVIDENCE_SUBJECT_MISMATCH")
        # v4 cannot assert received originals, admitted keys or qualified observation times.
        receipt = V.verify_evidence(r, expected_scope, ctx)
        entries.append(evidence_entry(r, receipt, "workspace_projection", item["source_record_id"], item["record_position"]))
        reserved.add(r["evidence_id"])
    entries.extend(supplemental_entries(supplemental, view, policy, expected_policy_digest, reserved))
    need(len(entries) <= MAX_EVIDENCE, "PASSPORT_EVIDENCE_LIMIT")
    entries.sort(key=lambda e: (e["origin"], e["evidence_id"], e["revision"]))
    source = {**view["source"], "context_digest": V.digest(V.CONTEXT, "context", ctx),
              "verification_policy_digest": policy["policy_digest"] if policy is not None else None}
    body = {"version": VERSION, "meaning": MEANING, "visibility": "PRIVATE_REFERENCE_MANIFEST_ONLY",
            "scope": expected_scope, "passport_id": local_id(expected_scope, view["subject"]["instance_id"]),
            "subject": view["subject"], "identity": view["identity"], "configuration": view["configuration"],
            "source": source, "inventory": view["inventory"], "evidence": entries,
            "review_state": "not_evaluated", "freshness_state": "unknown", "completeness_state": "not_evaluated"}
    passport = {**body, "passport_digest": hash_object(PROFILE, "passport", body)}
    validate_manifest(passport)
    # Detach returned data from caller-owned objects.
    return E.parse_raw(canonical(passport), limit=MAX_BYTES, max_nodes=MAX_NODES, max_items=MAX_ITEMS)


def validate_manifest(passport):
    """Internal schema, digest and reference coherence only. No origin/authenticity conclusion."""
    canonical(passport)
    try:
        VALIDATOR.validate(passport)
    except ValidationError as exc:
        raise E.EvidenceError("PASSPORT_SCHEMA_INVALID") from exc
    E.check_text(passport)
    body = V.without(passport, "passport_digest")
    need(passport["passport_digest"] == hash_object(PROFILE, "passport", body), "PASSPORT_DIGEST_MISMATCH")
    subject, identity, cfg, source, scope = (passport[k] for k in ("subject", "identity", "configuration", "source", "scope"))
    revision_id = subject["configuration_revision_id"]
    need(passport["passport_id"] == local_id(scope, subject["instance_id"]), "PASSPORT_ID_MISMATCH")
    need(subject["instance_id"] == identity["instance_id"] == cfg["instance_id"], "PASSPORT_IDENTITY_MISMATCH")
    need((identity["model_id"] is None) == (identity["model_record_digest"] is None), "PASSPORT_MODEL_REFERENCE_INVALID")
    need((cfg["previous_revision_id"] is None) == (cfg["previous_digest"] is None), "PASSPORT_PREDECESSOR_INVALID")
    need(cfg["selected"] == (cfg["selected_revision_id"] == revision_id), "PASSPORT_SELECTION_STATE_INVALID")
    need((cfg["position"] == "head_of_stream") == (cfg["superseded_by_revision_id"] is None) ==
         (cfg["head_revision_id"] == revision_id), "PASSPORT_CONFIGURATION_STATE_INVALID")
    need(cfg["observation_class"] == "declared_instance" or
         (cfg["observation_class"] == "reported_observation" and identity["declared_kind"] == "physical") or
         (cfg["observation_class"] == "simulation" and identity["declared_kind"] == "simulated"), "PASSPORT_OBSERVATION_CLASS_INVALID")
    inv = passport["inventory"]
    nodes = {n["id"]: n for n in inv["nodes"]}
    need(len(nodes) == len(inv["nodes"]) and list(nodes) == sorted(nodes), "PASSPORT_NODE_ORDER_OR_DUPLICATE")
    config_nodes = [n for n in nodes.values() if n["kind"] == "configuration"]
    need(len(config_nodes) == 1 and config_nodes[0]["id"] == revision_id, "PASSPORT_CONFIGURATION_NODE_INVALID")
    need(all(n["configuration_revision_id"] == revision_id and n["configuration_digest"] == subject["configuration_digest"] and
             n["configuration_position"] == cfg["position"] for n in nodes.values()), "PASSPORT_NODE_SCOPE_MISMATCH")
    edge_digests = [e["edge_digest"] for e in inv["edges"]]
    need(edge_digests == sorted(set(edge_digests)), "PASSPORT_EDGE_ORDER_OR_DUPLICATE")
    for e in inv["edges"]:
        need(e["kind"] != "previous_configuration", "PASSPORT_CROSS_CONFIGURATION_EDGE")
        for endpoint in (e["from"], e["to"]):
            node = nodes.get(endpoint["id"])
            need(node is not None and node["kind"] == endpoint["kind"], "PASSPORT_EDGE_REFERENCE_INVALID")
        f, t = nodes[e["from"]["id"]], nodes[e["to"]["id"]]
        historical = any(n["record_position"] == "superseded" or n["dependency_historical"] for n in (f, t))
        need(e["endpoints_historical"] == historical, "PASSPORT_EDGE_STATE_MISMATCH")
        if e["kind"] == "previous_record":
            need(f["kind"] == t["kind"], "PASSPORT_EDGE_TYPE_MISMATCH")
        event = e["event"]
        expected_state = ("reference" if event is None else "historical" if historical or event["record_position"] == "superseded"
                          else "withdrawn" if event["state"] == "withdrawn" else "proposed_candidate")
        need(e["status"] == expected_state, "PASSPORT_EDGE_STATE_MISMATCH")
    expected = []
    for n in nodes.values():
        if n["kind"] != "requirement" or n["record_position"] != "head":
            continue
        links = [e for e in inv["edges"] if e["kind"] == "requirement_evidence" and e["from"]["id"] == n["id"]]
        need(all(e["event"] is not None and e["to"]["kind"] == "evidence" for e in links), "PASSPORT_REQUIREMENT_LINK_INVALID")
        ids = sorted({e["to"]["id"] for e in links if e["status"] == "proposed_candidate"})
        expected.append({"requirement_id": n["id"], "candidate_evidence_ids": ids,
                         "inventory_state": "HAS_PROPOSED_LINK" if ids else "NO_CURRENT_PROPOSED_LINK",
                         "historical_event_count": sum(e["status"] == "historical" for e in links),
                         "withdrawn_event_count": sum(e["event"]["state"] == "withdrawn" for e in links)})
    need(inv["requirements"] == expected, "PASSPORT_REQUIREMENT_INVENTORY_MISMATCH")
    index = inv["technical_index"]
    need(index["document_count"] == sum(index["category_counts"].values()) ==
         sum(n["kind"] == "document" and n["record_position"] == "head" for n in nodes.values()), "PASSPORT_INDEX_COUNT_MISMATCH")
    entries = passport["evidence"]
    keys = [(e["origin"], e["evidence_id"], e["revision"]) for e in entries]
    need(keys == sorted(set(keys)), "PASSPORT_EVIDENCE_ORDER_OR_DUPLICATE")
    projected, external, chain_ids, digests = set(), set(), {}, set()
    for e in entries:
        receipt = e["verification"]
        need(e["record_digest"] not in digests, "PASSPORT_DUPLICATE_RECORD_DIGEST")
        digests.add(e["record_digest"])
        need(receipt["scope"] == scope and receipt["record_digest"] == e["record_digest"] and
             receipt["context_digest"] == source["context_digest"], "PASSPORT_RECEIPT_BINDING_MISMATCH")
        need(receipt["receipt_digest"] == V.digest(V.RECEIPT, "receipt", V.without(receipt, "receipt_digest")),
             "PASSPORT_RECEIPT_DIGEST_MISMATCH")
        V.shape(receipt, "receipt")
        chain_ids.setdefault((e["origin"], e["evidence_id"]), []).append(e)
        if e["origin"] == "workspace_projection":
            node = nodes.get(e["source_record_id"])
            need(node is not None and node["kind"] == "evidence" and node["evidence_envelope_digest"] == e["record_digest"]
                 and node["record_position"] == e["record_position"], "PASSPORT_PROJECTED_EVIDENCE_MISMATCH")
            need(e["source_record_id"] not in projected, "PASSPORT_DUPLICATE_PROJECTED_EVIDENCE")
            projected.add(e["source_record_id"])
            need(receipt["policy_digest"] is None and receipt["attestation_digest"] is None and
                 receipt["provenance_state"] == "not_established" and receipt["raw_source"]["state"] == "not_supplied" and
                 receipt["artifact"]["state"] == "not_supplied", "PASSPORT_PROJECTED_EVIDENCE_PROMOTION")
        else:
            external.add(e["evidence_id"])
            need(receipt["policy_digest"] == source["verification_policy_digest"], "PASSPORT_POLICY_REFERENCE_MISMATCH")
    need(projected == {n["id"] for n in nodes.values() if n["kind"] == "evidence"}, "PASSPORT_EVIDENCE_INVENTORY_MISMATCH")
    need(not external.intersection(e["evidence_id"] for e in entries if e["origin"] == "workspace_projection"),
         "PASSPORT_EVIDENCE_ID_COLLISION")
    for chain in chain_ids.values():
        previous = None
        for position, e in enumerate(chain, start=1):
            need(e["revision"] == position and e["previous_revision_digest"] == previous and
                 e["record_position"] == ("head" if position == len(chain) else "superseded"), "PASSPORT_EVIDENCE_LINEAGE_INVALID")
            previous = e["record_digest"]
    return passport


def decode_manifest(raw):
    return validate_manifest(E.parse_raw(raw, limit=MAX_BYTES, max_nodes=MAX_NODES, max_items=MAX_ITEMS))


def verify_passport(raw, workspace_raw, expected_scope, request, **inputs):
    """Exact reproduction against independently supplied source and verification inputs."""
    supplied = decode_manifest(raw)
    expected = build_passport(workspace_raw, expected_scope, request, **inputs)
    need(canonical(supplied) == canonical(expected), "PASSPORT_RECOMPUTATION_MISMATCH")
    return {"version": "rc-passport-recomputation-result-v1", "meaning": "EXACT_LOCAL_PROJECTION_MATCH_ONLY",
            "passport_digest": expected["passport_digest"], "source_workspace_digest": expected["source"]["workspace_digest"],
            "state": "recomputed_match", "authority_state": "not_evaluated"}
