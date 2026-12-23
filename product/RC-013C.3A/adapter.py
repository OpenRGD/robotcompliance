#!/usr/bin/env python3
"""Read an already supplied S2R report as private, unadmitted simulation evidence."""
import importlib.util
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("rc_c3a_frozen_sdk_v2", HERE.parent / "RC-013B.6" / "sdk_v2.py")
X = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(X)
S, E, V, P = X.S, X.E, X.V, X.P
need = E.need
PINS = json.loads((HERE / "SOURCE-PINS.json").read_bytes())
MAX_REPORT = 64 * 1024
MAX_REPORT_NODES = 4096
MAX_NUMBER_TOKEN = 128
SHA_HEX = re.compile(r"[0-9a-f]{64}")
RUN_LABEL = re.compile(r"[0-9]{8}T[0-9]{12}Z")
ROOT_FIELDS = ("schema", "milestone", "time_utc", "runner_sha256", "manifest_sha256",
               "foundation_commit", "source_commit", "status", "physical_admission",
               "calibrated_twin", "scope", "gates", "camera_capture", "task_trials",
               "physical_measurements", "persistent_composed_layers", "persistent_nominal_tensors",
               "cameras", "physics_steps", "runtime_articulation", "runtime_links", "test_cube",
               "joint_state", "effort_status", "stage_detached", "postflight_integrity")
GATES = ("persistent_composition", "persistent_nominal_tensors", "physx_attach",
         "runtime_nominal_readback", "object_body", "joint_state")
BINDING_FIELDS = ("scope", "request", "source_link", "report_digest", "report_time_utc",
                  "runner_sha256", "manifest_sha256", "descriptor_digest")
EFFORT_APIS = ("get_dof_projected_joint_forces", "get_dof_actuation_forces")


def number(token):
    # Source report format contains scientific notation and negative zero.
    # Parse only as bounded finite decimal metadata, never as B.2 wire numbers.
    need(len(token) <= MAX_NUMBER_TOKEN, "SIM_NUMBER_LIMIT")
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise E.EvidenceError("SIM_NUMBER_INVALID") from exc
    need(value.is_finite() and abs(value.as_tuple().exponent) <= 1000 and
         abs(value.adjusted()) <= 1000, "SIM_NUMBER_LIMIT")
    return value


def read_report(raw):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_REPORT, "SIM_REPORT_SIZE_INVALID")
    need(not raw.startswith(b"\xef\xbb\xbf"), "BOM_UNSUPPORTED")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise E.EvidenceError("INVALID_UTF8") from exc
    E.preflight(text)
    try:
        report = json.loads(text, object_pairs_hook=E.pairs, parse_int=E.safe_int,
                            parse_float=number, parse_constant=E.bad_number)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, E.EvidenceError):
            raise
        raise E.EvidenceError("SIM_REPORT_JSON_INVALID") from exc
    count = 0

    def walk(v, depth):
        nonlocal count
        count += 1
        need(count <= MAX_REPORT_NODES and depth <= E.MAX_DEPTH, "JSON_COMPLEXITY_LIMIT")
        if type(v) is str:
            E.scalar(v)
            need(len(v) <= 2048 and E.CONTROL.search(v) is None, "SIM_REPORT_TEXT_INVALID")
        elif type(v) is list:
            need(len(v) <= 128, "JSON_COMPLEXITY_LIMIT")
            for child in v:
                walk(child, depth + 1)
        elif type(v) is dict:
            need(len(v) <= E.MAX_FIELDS, "JSON_COMPLEXITY_LIMIT")
            for k, child in v.items():
                E.scalar(k)
                need(len(k) <= 128 and E.CONTROL.search(k) is None, "SIM_REPORT_TEXT_INVALID")
                walk(child, depth + 1)
        else:
            need(v is None or type(v) in (bool, int, Decimal), "SIM_REPORT_TYPE_INVALID")
    walk(report, 0)
    return report


def fields(obj, names):
    need(E.exact(obj, names), "SIM_REPORT_SHAPE_INVALID")


def is_num(v):
    return type(v) in (int, Decimal)


def vector(v, n):
    need(type(v) is list and len(v) == n and all(is_num(x) for x in v), "SIM_NUMERIC_SHAPE_INVALID")


def matrix(v, n):
    need(type(v) is list and len(v) == n, "SIM_NUMERIC_SHAPE_INVALID")
    for row in v:
        vector(row, n)


def nonempty_text(v):
    need(type(v) is str and bool(v.strip()), "SIM_REPORT_TEXT_INVALID")


def exact_names(values, expected):
    need(type(values) is list and all(type(v) is str for v in values) and
         len(values) == len(expected) and set(values) == set(expected), "SIM_MODEL_NAMES_MISMATCH")


def comparison_rows(rows, names, expected_fields, error_field):
    need(type(rows) is list and len(rows) == len(names), "SIM_MODEL_NAMES_MISMATCH")
    for row in rows:
        fields(row, expected_fields)
    exact_names([r["name"] for r in rows], names)
    errors = []
    for row in rows:
        error = row[error_field]
        if row["name"] == "gripper_frame_link":
            need(error is None, "SIM_COMPARISON_COVERAGE_INVALID")
        else:
            need(is_num(error) and error >= 0, "SIM_COMPARISON_COVERAGE_INVALID")
            errors.append(error)
    return errors


def summarize_report(report):
    """Check the observed nominal-readback report profile, not physics truth."""
    fields(report, ROOT_FIELDS)
    need(report["schema"] == PINS["source_report"]["schema"] and
         report["milestone"] == PINS["source_report"]["milestone"], "SIM_PROFILE_UNSUPPORTED")
    label = report["time_utc"]
    need(type(label) is str and RUN_LABEL.fullmatch(label), "SIM_RUN_LABEL_INVALID")
    try:
        datetime.strptime(label, "%Y%m%dT%H%M%S%fZ")
    except ValueError as exc:
        raise E.EvidenceError("SIM_RUN_LABEL_INVALID") from exc
    for name in ("runner_sha256", "manifest_sha256"):
        need(type(report[name]) is str and SHA_HEX.fullmatch(report[name]), "SIM_DECLARED_DIGEST_INVALID")
    need(report["foundation_commit"] == PINS["foundation"]["commit"] and
         report["source_commit"] == PINS["model"]["commit"], "SIM_SOURCE_PIN_MISMATCH")
    # Other experiment results require their own documented profile.
    need(report["status"] == PINS["source_report"]["profile"] and
         report["scope"] == PINS["source_report"]["scope"] and
         report["physical_admission"] == "HOLD" and report["calibrated_twin"] is False and
         report["camera_capture"] == "NOT_RUN" and type(report["task_trials"]) is int and
         report["task_trials"] == 0 and report["physical_measurements"] is None,
         "SIM_REPORT_SCOPE_UNSUPPORTED")
    fields(report["gates"], GATES)
    need(all(v is True for v in report["gates"].values()) and
         report["stage_detached"] is True and report["postflight_integrity"] == "PASS",
         "SIM_NOMINAL_REPORT_INCONSISTENT")
    layers = report["persistent_composed_layers"]
    need(type(layers) is list and 0 < len(layers) <= 128, "SIM_LAYER_INVENTORY_INVALID")
    for layer in layers:
        nonempty_text(layer)
    need(len(set(layers)) == len(layers), "SIM_LAYER_INVENTORY_INVALID")
    names = PINS["links"]
    art = report["runtime_articulation"]
    fields(art, ("link_names", "dof_names", "fixed_base"))
    exact_names(art["link_names"], names)
    exact_names(art["dof_names"], PINS["dofs"])
    need(art["fixed_base"] is True, "SIM_ARTICULATION_UNSUPPORTED")
    persistent = comparison_rows(report["persistent_nominal_tensors"], names,
                                 ("name", "relative_inertia_error"), "relative_inertia_error")
    runtime = comparison_rows(report["runtime_links"], names,
                              ("name", "mass_kg", "com_pose_xyzw", "inertia_link_frame_kg_m2", "relative_to_source"),
                              "relative_to_source")
    for row in report["runtime_links"]:
        need(is_num(row["mass_kg"]) and row["mass_kg"] > 0, "SIM_REPORTED_MASS_INVALID")
        vector(row["com_pose_xyzw"], 7)
        matrix(row["inertia_link_frame_kg_m2"], 3)
    fields(report["cameras"], ("Overhead", "Oblique"))
    for cam in report["cameras"].values():
        fields(cam, ("prim_path", "pose_row_major", "focal_length_mm", "status"))
        nonempty_text(cam["prim_path"])
        matrix(cam["pose_row_major"], 4)
        need(is_num(cam["focal_length_mm"]) and cam["focal_length_mm"] > 0 and
             cam["status"] == "AUTHORED_ONLY_NO_IMAGES", "SIM_CAMERA_SCOPE_UNSUPPORTED")
    cube = report["test_cube"]
    fields(cube, ("mass_kg", "status"))
    need(is_num(cube["mass_kg"]) and cube["mass_kg"] > 0 and cube["status"] == "RUNTIME_BODY_PRESENT",
         "SIM_REPORTED_OBJECT_INVALID")
    state = report["joint_state"]
    fields(state, ("kind", "sim_step", "nominal_sim_time_s", "joint_names",
                   "position_rad", "velocity_rad_s", "effort_apis", "note"))
    need(type(report["physics_steps"]) is int and report["physics_steps"] == 2 and
         type(state["sim_step"]) is int and state["sim_step"] == report["physics_steps"] and
         is_num(state["nominal_sim_time_s"]) and state["nominal_sim_time_s"] > 0 and
         state["kind"] == "SIMULATED_INITIALIZATION_SAMPLE_NOT_PHYSICAL",
         "SIM_INITIALIZATION_SCOPE_UNSUPPORTED")
    need(state["joint_names"] == art["dof_names"], "SIM_JOINT_ORDER_MISMATCH")
    for name in ("position_rad", "velocity_rad_s"):
        vector(state[name], len(PINS["dofs"]))
        need(all(v == 0 for v in state[name]), "SIM_INITIAL_STATE_UNSUPPORTED")
    fields(state["effort_apis"], EFFORT_APIS)
    for api in state["effort_apis"].values():
        fields(api, ("status", "values"))
        need(api["status"] == "AVAILABLE", "SIM_EFFORT_SCOPE_UNSUPPORTED")
        vector(api["values"], len(PINS["dofs"]))
    nonempty_text(state["note"])
    need(report["effort_status"] == "AVAILABLE", "SIM_EFFORT_SCOPE_UNSUPPORTED")
    # Decimal metrics remain declared strings; no rounding or canonical wire widening.
    return {"report_status": report["status"], "reported_gate_count": len(GATES),
            "reported_link_count": len(names), "reported_dof_count": len(PINS["dofs"]),
            "reported_persistent_comparison_count": len(persistent),
            "reported_runtime_comparison_count": len(runtime),
            "reported_max_persistent_relative_error": str(max(persistent)),
            "reported_max_runtime_relative_error": str(max(runtime)),
            "reported_physics_steps": report["physics_steps"],
            "reported_effort_status": report["effort_status"], "reported_camera_capture": report["camera_capture"],
            "reported_task_trials": report["task_trials"], "reported_physical_admission": report["physical_admission"]}


def descriptor(generation):
    need(type(generation) is str and E.ID.fullmatch(generation), "SIM_GENERATION_INVALID")
    return S.make_descriptor(
        {"kind": "openrgd_adapter", "namespace": "openrgd-s2r-workcell",
         "generation": generation, "producer_id": "rc-s2r-workcell-adapter",
         "producer_version": "0.1.0", "normalization": {"id": "s2r-workcell-report", "version": "1"}},
        {"envelope_version": E.VERSION, "evidence_kinds": ["reported_test"],
         "observation_classes": ["simulation"], "signing": "unsigned_only",
         "raw_source_bytes": True, "artifact_bytes": False, "max_records": 1,
         "max_payload_bytes": MAX_REPORT, "max_aggregate_payload_bytes": MAX_REPORT})


def project_report(workspace_raw, scope, request, report_raw, *, expected_binding):
    """Local projection only. Expected binding is independent caller input, not a grant."""
    need(E.exact(expected_binding, BINDING_FIELDS), "SIM_BINDING_INVALID")
    expected = E.parse_raw(E.canonical(expected_binding))
    E.check_text(expected)
    need(E.canonical(scope) == E.canonical(expected["scope"]) and
         E.canonical(request) == E.canonical(expected["request"]), "SIM_BINDING_MISMATCH")
    need(type(expected["report_digest"]) is str and E.DIGEST.fullmatch(expected["report_digest"]),
         "SIM_BINDING_INVALID")
    report = read_report(report_raw)
    need(E.hash_bytes(report_raw) == expected["report_digest"], "SIM_REPORT_PIN_MISMATCH")
    summary = summarize_report(report)
    for name in ("report_time_utc", "runner_sha256", "manifest_sha256"):
        field = "time_utc" if name == "report_time_utc" else name
        need(expected[name] == report[field], "SIM_REPORT_SELECTION_MISMATCH")

    scope, request = expected["scope"], expected["request"]
    view = P.source_view(workspace_raw, scope, request)
    need(view["identity"]["declared_kind"] == "simulated" and
         view["configuration"]["observation_class"] == "simulation", "SIM_SUBJECT_UNSUPPORTED")
    workspace = E.parse_raw(workspace_raw, limit=P.MAX_WORKSPACE, max_nodes=250000, max_items=1024)
    need(not workspace["legacy_imports"], "SIM_LEGACY_WORKSPACE_UNSUPPORTED")
    cfg = next((r for r in workspace["configuration"]["revisions"] if r["id"] == request["configuration_revision_id"]), None)
    link = expected["source_link"]
    need(type(link) is dict and cfg is not None, "SIM_BINDING_INVALID")
    matched = next((r for r in cfg["source_refs"] if r["id"] == link.get("id")), None)
    need(matched is not None and E.canonical(matched) == E.canonical(link), "SIM_SOURCE_LINK_PIN_MISMATCH")
    need(link["target_kind"] == "instance" and link["target_id"] == request["instance_id"] and
         link["state"] == "declared_unverified" and link["source"]["kind"] == "simulator" and
         link["source"]["subject_kind"] == "simulated_instance", "SIM_SOURCE_LINK_UNSUPPORTED")
    # The caller selects an already-existing documentary simulated instance and its
    # source link. Report names/commit labels are not robot IDs or proof of binding.
    desc = descriptor(link["source"]["generation"])
    pin = expected["descriptor_digest"]
    S.validate_descriptor(desc, pin)
    record = X.make_record(desc, pin, scope, view["subject"], view["context"],
        record_id="s2r-01b5-" + report["time_utc"].lower(), record_revision="report-v1",
        kind="reported_test", title="SO-101 Workcell nominal simulation readback (reported)",
        notes=("Supplied S2R-01B.5 report; documentary B.1 link " + link["id"] +
               "; 8 links, 6 DOF, 7 reported inertia comparisons; two virtual steps; physical admission HOLD."),
        observation={"class": "simulation", "method": "Supplied Workcell nominal readback report",
                     "time": {"basis": "unknown", "value": None, "uncertainty_ms": None}},
        raw_source_bytes=report_raw, collection_state="reported_collected")
    batch = X.make_batch([desc], [pin], scope, view["subject"], view["context"],
        [{"descriptor_digest": pin, "identity_profile": X.IDENTITY_V2, "record": record, "attestation": None}])
    result = X.project_passport(workspace_raw, scope, request, batch, [desc], [pin],
        payloads={record["record_digest"]: {"raw_source_bytes": report_raw, "artifact_bytes": None}})
    trace = {"meaning": "LOCAL_UNADMITTED_SIMULATION_REPORT_PROJECTION_ONLY",
             "report_digest": E.hash_bytes(report_raw), "report_bytes": len(report_raw),
             "reported_run_label": report["time_utc"], "reported_foundation_commit": report["foundation_commit"],
             "reported_model_commit": report["source_commit"],
             "reported_runner_sha256": report["runner_sha256"], "reported_manifest_sha256": report["manifest_sha256"],
             "runner_manifest_state": "not_supplied", "simulation_engine_version": "unknown_in_report",
             "simulation_reproduction": "not_executed", "source_authority": "not_evaluated",
             "binding": "declared_unverified", "physical_admission": "hold", "owner_admission": "hold",
             **summary}
    return {"descriptor": desc, "batch": batch, **result, "local_trace": trace}
