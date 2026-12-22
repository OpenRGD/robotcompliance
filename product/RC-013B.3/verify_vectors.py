#!/usr/bin/env python3
"""Independent Python checks of synthetic graph and derivation vectors, not source authority."""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "RC-013B.2"))
import reference as E

PROFILE = "RC_DOCUMENTARY_GRAPH_SHA256_V1"
ROW_PROFILE = "RC_GRAPH_SOURCE_RECORD_SHA256_V1"
EDGE_PROFILE = "RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1"
PLAN_PROFILE = "RC_DOCUMENTARY_DERIVATION_SHA256_V1"
GRAPH_SCHEMA = json.loads((HERE / "graph.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(GRAPH_SCHEMA)
REGISTRY = Registry().with_resource(E.SCHEMA["$id"], Resource.from_contents(E.SCHEMA))
VALIDATOR = Draft202012Validator(GRAPH_SCHEMA, registry=REGISTRY, format_checker=E.CHECKER)


def canonical(v):
    # All keys are closed ASCII names; no float or non-scalar input passes the reader.
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(v):
    return "sha256:" + hashlib.sha256(canonical(v)).hexdigest()


def read(root, name):
    raw = E.read_bounded(root / name, 4 * 1024 * 1024)
    value = E.parse_raw(raw, limit=4 * 1024 * 1024, max_nodes=250000, max_items=1024)
    assert raw == canonical(value), name + " is not canonical"
    return value


def body_without(v, key):
    return {k: val for k, val in v.items() if k != key}


def row_digest(scope, kind, config_digest, row):
    return digest({"profile": ROW_PROFILE, "scope": scope, "kind": kind,
                   "configuration_digest": config_digest, "record": row})


def heads(rows, previous="previous_id"):
    superseded = {r[previous] for r in rows if r[previous] is not None}
    return {r["id"] for r in rows if r["id"] not in superseded}


def lists(w):
    return {"configuration": w["configuration"]["revisions"], "requirement": w["ledger"]["requirements"],
            "evidence": w["ledger"]["evidence"], "hazard": w["risk"]["hazards"],
            "assessment": w["risk"]["assessments"], "mitigation": w["risk"]["mitigations"],
            "document": w["documentation"]["documents"]}


def verify_workspace(w):
    # Independently recompute the four nested workspace commitments and B.1 revision commitments.
    core = {k: w[k] for k in ("meaning", "scope", "legacy_model_digest", "identity", "configuration", "legacy_imports")}
    core["version"] = "rc-portable-workspace-v1"
    assert w["core_digest"] == digest({"profile": "RC_PORTABLE_WORKSPACE_SHA256_V1", "workspace": core})
    manager = {**core, "version": "rc-portable-workspace-v2", "core_digest": w["core_digest"], "ledger": w["ledger"]}
    assert w["manager_digest"] == digest({"profile": "RC_PORTABLE_WORKSPACE_SHA256_V2", "workspace": manager})
    risk = {**manager, "version": "rc-portable-workspace-v3", "manager_digest": w["manager_digest"], "risk": w["risk"]}
    assert w["risk_digest"] == digest({"profile": "RC_PORTABLE_WORKSPACE_SHA256_V3", "workspace": risk})
    full = {**risk, "version": "rc-portable-workspace-v4", "risk_digest": w["risk_digest"], "documentation": w["documentation"]}
    assert full == body_without(w, "snapshot_digest")
    assert w["snapshot_digest"] == digest({"profile": "RC_PORTABLE_WORKSPACE_SHA256_V4", "workspace": full})
    cfg = w["configuration"]
    for row in cfg["revisions"]:
        preimage = {"profile": "RC_CONFIG_SNAPSHOT_SHA256_V1", "version": cfg["version"], "meaning": cfg["meaning"],
                    "scope": cfg["scope"], "revision": body_without(row, "snapshot_digest")}
        assert row["snapshot_digest"] == digest(preimage)
    for archive in w["legacy_imports"]:
        assert archive["source_digest"] == E.hash_bytes(archive["source_text"].encode("utf-8"))


def verify_graph(w, graph, context):
    VALIDATOR.validate(graph)
    verify_workspace(w)
    assert graph["scope"] == w["scope"] == context["scope"]
    assert graph["workspace_digest"] == w["snapshot_digest"]
    assert graph["graph_digest"] == digest({"profile": PROFILE, "graph": body_without(graph, "graph_digest")})
    scope = w["scope"]
    groups = lists(w)
    config = {r["id"]: r for r in groups["configuration"]}
    hazard = {r["id"]: r for r in groups["hazard"]}
    rows = {r["id"]: (kind, r) for kind, group in groups.items() for r in group}
    assert len(rows) == sum(map(len, groups.values()))
    current = {kind: heads(group, "previous_revision_id" if kind == "configuration" else "previous_id")
               for kind, group in groups.items()}
    active_mitigations = {r["id"] for r in groups["mitigation"] if r["id"] in current["mitigation"] and r["hazard_id"] in current["hazard"]}
    active_assessments = {r["id"] for r in groups["assessment"] if r["id"] in current["assessment"] and
                          r["hazard_id"] in current["hazard"] and set(r["mitigation_ids"]) <= active_mitigations}
    active = {**current, "mitigation": active_mitigations, "assessment": active_assessments}
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert len(nodes) == len(graph["nodes"]) == len(rows) and set(nodes) == set(rows)
    assert list(nodes) == sorted(nodes)
    archives = {x["content_digest"]: x for x in w["legacy_imports"]}
    envelopes = {}
    for e in graph["evidence_envelopes"]:
        E.validate(e)
        assert E.bind(e, scope, context) == "DOCUMENTARY_CONTEXT_MATCH_ONLY"
        original_id = e["source"]["record_revision"]
        assert original_id not in envelopes
        envelopes[original_id] = e
    assert set(envelopes) == {r["id"] for r in groups["evidence"]}
    assert [(e["evidence_id"], e["revision"]) for e in graph["evidence_envelopes"]] == sorted(
        (e["evidence_id"], e["revision"]) for e in graph["evidence_envelopes"])
    for identifier, (kind, r) in rows.items():
        n = nodes[identifier]
        rev_id = identifier if kind == "configuration" else r.get("revision_id")
        if rev_id is None:
            rev_id = hazard[r["hazard_id"]]["revision_id"]
        rev = config[rev_id]
        assert n["kind"] == kind and n["configuration_revision_id"] == rev_id
        assert n["configuration_digest"] == rev["snapshot_digest"]
        assert n["source_record_digest"] == row_digest(scope, kind, rev["snapshot_digest"], r)
        assert n["record_position"] == ("head" if identifier in current[kind] else "superseded")
        assert n["configuration_position"] == ("head_of_stream" if rev_id in current["configuration"] else "superseded")
        assert n["dependency_historical"] == (identifier in current[kind] and identifier not in active[kind])
        needs_review = None
        if kind == "document" and identifier in current[kind]:
            needs_review = any(t["id"] not in active[t["kind"]] for t in r["targets"])
        assert n["needs_target_review"] == needs_review
        legacy = None
        if r.get("legacy_ref") is not None:
            ref = r["legacy_ref"]
            archive = archives[ref["content_digest"]]
            assert archive["kind"] == "dossier"
            legacy = {"content_digest": archive["content_digest"], "source_digest": archive["source_digest"],
                      "record_id": ref["record_id"]}
        assert n["legacy_origin"] == legacy
        assert n["evidence_envelope_digest"] == (envelopes[identifier]["record_digest"] if kind == "evidence" else None)

    evidence_chains = defaultdict(list)
    for row in groups["evidence"]:
        e = envelopes[row["id"]]
        previous = envelopes.get(row["previous_id"])
        assert e["evidence_id"] == (previous["evidence_id"] if previous else row["id"])
        assert e["revision"] == (previous["revision"] + 1 if previous else 1)
        assert e["previous_revision_digest"] == (previous["record_digest"] if previous else None)
        assert e["subject"]["configuration_revision_id"] == row["revision_id"]
        assert e["kind"] == row["kind"] and e["title"] == row["title"] and e["notes"] == row["notes"]
        assert e["collection_state"] == row["collection_state"]
        assert e["observation"]["class"] == "assertion" and e["observation"]["time"]["basis"] == "unknown"
        assert e["source"]["kind"] == ("legacy_import" if row["kind"] == "legacy_record" else "manual")
        assert e["source"]["record_id"] == e["evidence_id"] and e["source"]["raw_commitment"] is None
        assert e["artifact"] == {"reference": row["reference"], "media_type": None, "reported_commitment": None}
        history = evidence_chains[e["evidence_id"]]
        assert E.classify_revision(history, e, scope, context) == "append_candidate"
        history.append(e)

    # Reconstruct the expected complete edge inventory independently.
    expected = Counter()
    events = {}
    for identifier, (kind, r) in rows.items():
        if kind == "configuration":
            if r["previous_revision_id"] is not None:
                expected[("previous_configuration", identifier, r["previous_revision_id"], None)] += 1
            continue
        expected[("bound_to_configuration", identifier, nodes[identifier]["configuration_revision_id"], None)] += 1
        if r["previous_id"] is not None:
            expected[("previous_record", identifier, r["previous_id"], None)] += 1
        if kind == "assessment":
            expected[("assessment_of_hazard", identifier, r["hazard_id"], None)] += 1
            for mid in r["mitigation_ids"]:
                expected[("assessment_assumes_mitigation", identifier, mid, None)] += 1
        if kind == "mitigation":
            expected[("mitigation_of_hazard", identifier, r["hazard_id"], None)] += 1
        if kind == "document":
            for t in r["targets"]:
                expected[("document_references", identifier, t["id"], None)] += 1
    for kind, group, fk, tk in (("requirement_evidence", w["ledger"]["associations"], "requirement_id", "evidence_id"),
                                ("mitigation_evidence", w["risk"]["mitigation_links"], "mitigation_id", "evidence_id")):
        head_ids = heads(group)
        for r in group:
            expected[(kind, r[fk], r[tk], r["id"])] += 1
            events[r["id"]] = (r, head_ids)

    actual = Counter()
    for e in graph["edges"]:
        f, t = nodes[e["from"]["id"]], nodes[e["to"]["id"]]
        assert e["from"]["kind"] == f["kind"] and e["to"]["kind"] == t["kind"]
        assert e["kind"] == "previous_configuration" or f["configuration_revision_id"] == t["configuration_revision_id"]
        historical = any(n["record_position"] == "superseded" or n["dependency_historical"] for n in (f, t))
        assert e["endpoints_historical"] == historical
        event = e["event"]
        status = "reference"
        if event is not None:
            original, event_heads = events[event["id"]]
            assert all(event[k] == original[k] for k in ("id", "previous_id", "state", "reason"))
            assert event["record_position"] == ("head" if event["id"] in event_heads else "superseded")
            assert event["source_record_digest"] == row_digest(scope, e["kind"], f["configuration_digest"], original)
            status = ("historical" if historical or event["record_position"] == "superseded"
                      else "withdrawn" if event["state"] == "withdrawn" else "proposed_candidate")
        assert e["status"] == status
        assert e["edge_digest"] == digest({"profile": EDGE_PROFILE, "scope": scope, "edge": body_without(e, "edge_digest")})
        actual[(e["kind"], f["id"], t["id"], event["id"] if event else None)] += 1
    assert actual == expected
    edge_digests = [e["edge_digest"] for e in graph["edges"]]
    assert edge_digests == sorted(set(edge_digests))
    return len(envelopes)


def verify_derivation(source, target, sg, tg, plan):
    assert plan["version"] == "rc-documentary-derivation-plan-v1"
    assert plan["meaning"] == "UNREVIEWED_CANDIDATE_DERIVATION_ONLY"
    assert plan["scope"] == source["scope"] == target["scope"]
    assert plan["source_workspace_digest"] == source["snapshot_digest"]
    assert plan["target_workspace_digest"] == target["snapshot_digest"]
    assert plan["source_graph_digest"] == sg["graph_digest"]
    assert plan["target_graph_digest"] == tg["graph_digest"]
    assert plan["plan_digest"] == digest({"profile": PLAN_PROFILE, "plan": body_without(plan, "plan_digest")})
    assert plan["reason"] and len(plan["entries"]) == 5
    assert all(plan[k] == 0 for k in ("inherited_association_count", "inherited_assessment_count", "inherited_verified_artifact_count"))
    for k in ("identity", "configuration", "legacy_imports", "legacy_model_digest"):
        assert source[k] == target[k]
    assert source["ledger"]["associations"] == target["ledger"]["associations"]
    assert source["risk"]["assessments"] == target["risk"]["assessments"]
    assert source["risk"]["mitigation_links"] == target["risk"]["mitigation_links"]
    old_groups, new_groups = lists(source), lists(target)
    old_nodes, new_nodes = ({n["id"]: n for n in g["nodes"]} for g in (sg, tg))
    by_kind = defaultdict(list)
    mapped = {e["derived_from"]["id"]: e["candidate_record"]["id"] for e in plan["entries"]}
    assert len(mapped) == len(plan["entries"])
    for entry in plan["entries"]:
        r, f, t, kind = (entry[k] for k in ("candidate_record", "derived_from", "target", "candidate_kind"))
        assert entry["review_disposition"] == "REASSESS_REQUIRED"
        assert f["kind"] == t["kind"] == kind and r["id"] == t["id"]
        assert f["configuration_revision_id"] == plan["source_configuration"]["id"]
        assert t["configuration_revision_id"] == plan["target_configuration"]["id"]
        assert f["configuration_digest"] == plan["source_configuration"]["digest"]
        assert t["configuration_digest"] == plan["target_configuration"]["digest"]
        assert all(old_nodes[f["id"]][k] == v for k, v in f.items())
        assert all(new_nodes[t["id"]][k] == v for k, v in t.items())
        assert r["id"] not in old_nodes and r["previous_id"] is None and r["notes"] is None
        expected_id = "cf-" + digest({"profile": "RC_DOCUMENTARY_DERIVED_ID_SHA256_V1", "scope": plan["scope"],
                                      "source": f, "target": plan["target_configuration"]})[7:63]
        assert r["id"] == expected_id
        original = next(row for row in old_groups[kind] if row["id"] == f["id"])
        assert r["title"] == original["title"]
        if kind != "mitigation":
            assert r["revision_id"] == plan["target_configuration"]["id"]
        if kind == "requirement":
            assert r["applicability"] == "needs_scope_review"
        elif kind == "mitigation":
            assert r["hazard_id"] == mapped[original["hazard_id"]]
            assert r["implementation_state"] == "planned" and r["review_state"] == "needs_review"
        elif kind in ("evidence", "document"):
            assert r["collection_state"] == "to_collect" and r["review_state"] == "needs_review"
            assert r["legacy_ref"] is None and r["reported_digest"] is None
            if kind == "document":
                assert r["document_date"] is None and r["document_revision"] is None and r["targets"] == []
        elif kind == "hazard":
            assert r["legacy_ref"] is None
        by_kind[kind].append(r)
    for kind, group in old_groups.items():
        assert new_groups[kind] == group + by_kind[kind]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("USAGE: verify_vectors.py <output-directory>")
    root = Path(sys.argv[1])
    source, target, sg, tg, plan, context, node = (
        read(root, name) for name in ("source-workspace.json", "target-workspace.json", "source-graph.json",
                                     "target-graph.json", "derivation-manifest.json", "context.json", "node-receipt.json"))
    assert node["status"] == "PASS"
    count = verify_graph(source, sg, context) + verify_graph(target, tg, context)
    verify_derivation(source, target, sg, tg, plan)
    assert node["source"]["graph_digest"] == sg["graph_digest"]
    assert node["target"]["graph_digest"] == tg["graph_digest"]
    assert node["plan_digest"] == plan["plan_digest"]
    # Structural negative checks only; exact provenance binding needs the source workspace.
    bad = {**sg, "approved": True}
    assert not VALIDATOR.is_valid(bad)
    assert not VALIDATOR.is_valid({**sg, "version": "rc-requirements-evidence-graph-v2"})
    bad_node = {**sg["nodes"][0], "verified": True}
    assert not VALIDATOR.is_valid({**sg, "nodes": [bad_node, *sg["nodes"][1:]]})
    wrong_edge = {**sg["edges"][0], "kind": "requirement_evidence", "from": {"kind": "configuration", "id": sg["edges"][0]["from"]["id"]}}
    assert not VALIDATOR.is_valid({**sg, "edges": [wrong_edge, *sg["edges"][1:]]})
    receipt = {"status": "PASS", "meaning": "SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",
               "graphs": 2, "b2_envelopes_validated": count, "derived_records": len(plan["entries"]),
               "canonical_bytes": "identical", "structural_negative_cases": 4,
               "source_graph_digest": sg["graph_digest"], "target_graph_digest": tg["graph_digest"],
               "plan_digest": plan["plan_digest"]}
    with (root / "python-receipt.json").open("xb") as f:
        f.write(canonical(receipt))
    print("RC-013B.3 PYTHON", json.dumps(receipt))


if __name__ == "__main__":
    main()
