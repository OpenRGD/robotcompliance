#!/usr/bin/env python3
"""Synthetic report fixture, pinned source files, actual frozen SDK and passport."""
import argparse
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
import adapter as A

X,S,E,P=A.X,A.S,A.E,A.P
HERE=Path(__file__).resolve().parent
SCOPE={"organization_id":"fixture-org-a","project_id":"fixture-project-a"}
FIX={}
def git(root,*args):
    return subprocess.run(["git",*args],cwd=root,check=True,capture_output=True,timeout=30).stdout.decode().strip()

def check_owner(root,pin):
    assert git(root,"rev-parse","HEAD")==pin["commit"]
    assert git(root,"rev-parse","HEAD^{tree}")==pin["tree"]
    assert not git(root,"status","--porcelain","--untracked-files=no")
    p=root/pin["file"]
    assert p.is_file() and not p.is_symlink()
    raw=p.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==pin["git_blob_sha1"]
    return raw

def source_check(model,foundation):
    # Read exact public source files. No upstream import, build, simulation or XML network resolution.
    check_owner(foundation,A.PINS["foundation"])
    raw=check_owner(model,A.PINS["model"])
    root=ET.fromstring(raw)
    links=[x.attrib["name"] for x in root.findall("link")]
    joints=[x.attrib["name"] for x in root.findall("joint") if x.attrib["type"]!="fixed"]
    assert len(links)==8 and set(links)==set(A.PINS["links"])
    assert len(joints)==6 and set(joints)==set(A.PINS["dofs"])
    assert len(root.findall("joint"))==7
    return {"link_count":len(links),"movable_joint_count":len(joints),"total_joint_count":len(root.findall("joint"))}

def synthetic_report():
    # Entirely synthetic numeric payload. Only the public URDF names and the
    # already observed source report's field structure and narrow scope are reused.
    names=A.PINS["links"];dofs=A.PINS["dofs"]
    persistent=[];runtime=[]
    for i,name in enumerate(names):
        has_error=name!="gripper_frame_link"
        persistent.append({"name":name,"relative_inertia_error":1e-6 if has_error else None})
        runtime.append({"name":name,"mass_kg":0.1+i*0.01,
                        "com_pose_xyzw":[0.0,0.0,0.0,0.0,0.0,0.0,1.0],
                        "inertia_link_frame_kg_m2":[[0.001,0.0,0.0],[0.0,0.002,0.0],[0.0,0.0,0.003]],
                        "relative_to_source":2e-6 if has_error else None})
    cam=lambda name:{"prim_path":"/Synthetic/"+name,"pose_row_major":[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],
                     "focal_length_mm":10,"status":"AUTHORED_ONLY_NO_IMAGES"}
    return {"schema":A.PINS["source_report"]["schema"],"milestone":"S2R-01B.5",
            "time_utc":"20000101T000000000001Z","runner_sha256":"a"*64,"manifest_sha256":"b"*64,
            "foundation_commit":A.PINS["foundation"]["commit"],"source_commit":A.PINS["model"]["commit"],
            "status":"PASS_WORKCELL_NOMINAL_READBACK","physical_admission":"HOLD","calibrated_twin":False,
            "scope":A.PINS["source_report"]["scope"],"gates":{k:True for k in A.GATES},
            "camera_capture":"NOT_RUN","task_trials":0,"physical_measurements":None,
            "persistent_composed_layers":["synthetic/fixture.usda"],"persistent_nominal_tensors":persistent,
            "cameras":{"Overhead":cam("Overhead"),"Oblique":cam("Oblique")},"physics_steps":2,
            "runtime_articulation":{"link_names":list(names),"dof_names":list(dofs),"fixed_base":True},
            "runtime_links":runtime,"test_cube":{"mass_kg":0.01,"status":"RUNTIME_BODY_PRESENT"},
            "joint_state":{"kind":"SIMULATED_INITIALIZATION_SAMPLE_NOT_PHYSICAL","sim_step":2,
                           "nominal_sim_time_s":0.02,"joint_names":list(dofs),"position_rad":[0.0]*6,"velocity_rad_s":[0.0]*6,
                           "effort_apis":{k:{"status":"AVAILABLE","values":[-0.0,0.0,0.0,0.0,0.0,0.0]} for k in A.EFFORT_APIS},
                           "note":"Synthetic fixture only; projected effort is not measured motor torque."},
            "effort_status":"AVAILABLE","stage_detached":True,"postflight_integrity":"PASS"}

def report_bytes(report):
    return (json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()

class ImportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=FIX["workspace"];w=json.loads(cls.raw)
        cfg=next(r for r in w["configuration"]["revisions"] if r["id"]=="rev-004")
        cls.req={"instance_id":cfg["instance_id"],"configuration_revision_id":cfg["id"],
                 "configuration_digest":cfg["snapshot_digest"],"workspace_digest":w["snapshot_digest"]}
        # Retain exact original B.1 source link independently from the report.
        links=json.loads((HERE.parent/"RC-013B.1B/fixture.json").read_bytes())["links"]
        cls.link=next(l for l in links if l["id"]=="link-004")
        cls.report=synthetic_report();cls.report_raw=report_bytes(cls.report)
        cls.desc=A.descriptor(cls.link["source"]["generation"])
        cls.binding={"scope":SCOPE,"request":cls.req,"source_link":cls.link,"report_digest":E.hash_bytes(cls.report_raw),
                     "report_time_utc":cls.report["time_utc"],"runner_sha256":cls.report["runner_sha256"],
                     "manifest_sha256":cls.report["manifest_sha256"],"descriptor_digest":cls.desc["descriptor_digest"]}
        cls.result=A.project_report(cls.raw,SCOPE,cls.req,cls.report_raw,expected_binding=cls.binding)
        cls.record=cls.result["batch"]["items"][0]["record"]

    def reject(self,fn,code=None):
        with self.assertRaises(E.EvidenceError) as cm:fn()
        if code is not None:self.assertEqual(str(cm.exception),code)

    def project(self,**changes):
        args={"workspace_raw":self.raw,"scope":SCOPE,"request":self.req,"report_raw":self.report_raw,
              "expected_binding":self.binding}
        return A.project_report(**{**args,**changes})

    def changed(self,fn):
        r=copy.deepcopy(self.report);fn(r);raw=report_bytes(r)
        return {"report_raw":raw,"expected_binding":{**self.binding,"report_digest":E.hash_bytes(raw)}}

    def test_exact_frozen_envelope_and_simulated_subject(self):
        r=self.record
        self.assertEqual(r["source"]["kind"],"openrgd_adapter")
        self.assertEqual(r["source"]["record_id"],"s2r-01b5-20000101t000000000001z")
        self.assertEqual(r["source"]["record_revision"],"report-v1")
        self.assertEqual(r["kind"],"reported_test")
        self.assertEqual(r["subject"],{"instance_id":self.req["instance_id"],"configuration_revision_id":self.req["configuration_revision_id"],
                                       "configuration_digest":self.req["configuration_digest"]})
        self.assertEqual(r["observation"]["class"],"simulation")
        self.assertEqual(r["observation"]["time"],{"basis":"unknown","value":None,"uncertainty_ms":None})
        self.assertEqual(r["collection_state"],"reported_collected")
        self.assertIsNone(r["artifact"]);self.assertEqual(r["revision"],1)

    def test_actual_raw_report_commitment_not_normalized_json(self):
        r=self.record;v=self.result["exchange_receipt"]["records"][0]["verification"]
        self.assertEqual(r["source"]["raw_commitment"]["digest"],E.hash_bytes(self.report_raw))
        self.assertEqual(r["source"]["raw_commitment"]["byte_length"],len(self.report_raw))
        self.assertEqual(v["raw_source"]["state"],"matched_reported_commitment")
        self.assertEqual(v["raw_source"]["observed_digest"],E.hash_bytes(self.report_raw))
        self.assertEqual(v["artifact"]["state"],"not_supplied")
        self.assertEqual(self.result["local_trace"]["runner_manifest_state"],"not_supplied")

    def test_decimal_source_does_not_change_frozen_wire(self):
        parsed=A.read_report(self.report_raw)
        self.assertEqual(str(parsed["runtime_links"][0]["relative_to_source"]),"0.000002")
        # E.canonical still refuses source-format decimal values. Only the
        # report-byte digest and explicit string summaries enter frozen outputs.
        self.reject(lambda:E.canonical(parsed))
        E.parse_raw(E.canonical(self.record))
        self.assertEqual(self.result["local_trace"]["reported_max_runtime_relative_error"],"0.000002")

    def test_no_physical_or_authority_promotion(self):
        v=self.result["exchange_receipt"]["records"][0]["verification"]
        self.assertEqual(v["signature_state"],"not_supplied")
        self.assertEqual(v["provenance_state"],"not_established")
        self.assertEqual(v["review_state"],"not_evaluated")
        self.assertEqual(self.result["exchange_receipt"]["intake_state"],"not_admitted")
        self.assertEqual(self.result["exchange_receipt"]["custody_state"],"not_established")
        t=self.result["local_trace"]
        self.assertEqual(t["physical_admission"],"hold")
        self.assertEqual(t["simulation_reproduction"],"not_executed")
        self.assertEqual(t["simulation_engine_version"],"unknown_in_report")

    def test_passport_inventory_unchanged(self):
        baseline=P.build_passport(self.raw,SCOPE,self.req)
        p=self.result["passport"]
        self.assertEqual(p["identity"]["declared_kind"],"simulated")
        self.assertEqual(p["configuration"]["observation_class"],"simulation")
        self.assertEqual(p["inventory"],baseline["inventory"])
        self.assertEqual(p["passport_id"],baseline["passport_id"])
        new=[x for x in p["evidence"] if x["origin"]=="unassociated_exchange_candidate"]
        self.assertEqual(len(new),1);self.assertIsNone(new[0]["source_record_id"])
        self.assertEqual(new[0]["observation_class"],"simulation")

    def test_exact_determinism_and_no_mutation(self):
        before=copy.deepcopy(self.binding)
        self.assertEqual(self.result,self.project());self.assertEqual(before,self.binding)

    def test_same_run_changed_bytes_are_not_a_new_revision(self):
        raw=self.report_raw+b"\n"
        other=self.project(report_raw=raw,expected_binding={**self.binding,"report_digest":E.hash_bytes(raw)})["batch"]["items"][0]["record"]
        self.assertEqual(other["evidence_id"],self.record["evidence_id"])
        self.assertNotEqual(other["record_digest"],self.record["record_digest"])
        ctx=P.source_view(self.raw,SCOPE,self.req)["context"]
        self.assertEqual(E.classify_revision([self.record],other,SCOPE,ctx),"conflict")

    def test_no_implicit_authority_or_binding_fields(self):
        self.reject(lambda:self.project(expected_binding={**self.binding,"approved":True}),"SIM_BINDING_INVALID")
        self.reject(lambda:self.project(expected_binding={k:v for k,v in self.binding.items() if k!="source_link"}),"SIM_BINDING_INVALID")

    def test_explicit_scope_and_revision_pin(self):
        self.reject(lambda:self.project(scope={**SCOPE,"project_id":"other"}),"SIM_BINDING_MISMATCH")
        self.reject(lambda:self.project(request={**self.req,"configuration_revision_id":"rev-003"}),"SIM_BINDING_MISMATCH")

    def test_reject_physical_configuration_even_if_caller_agrees(self):
        w=json.loads(self.raw);cfg=next(r for r in w["configuration"]["revisions"] if r["id"]=="rev-003")
        req={**self.req,"instance_id":cfg["instance_id"],"configuration_revision_id":cfg["id"],"configuration_digest":cfg["snapshot_digest"]}
        self.reject(lambda:self.project(request=req,expected_binding={**self.binding,"request":req}),"SIM_SUBJECT_UNSUPPORTED")

    def test_exact_source_link_not_only_id(self):
        link=copy.deepcopy(self.link);link["source"]["generation"]="changed-run"
        self.reject(lambda:self.project(expected_binding={**self.binding,"source_link":link}),"SIM_SOURCE_LINK_PIN_MISMATCH")

    def test_report_and_declared_commitment_pins(self):
        self.reject(lambda:self.project(report_raw=self.report_raw+b"\n"),"SIM_REPORT_PIN_MISMATCH")
        for field in ("runner_sha256","manifest_sha256"):
            self.reject(lambda:self.project(expected_binding={**self.binding,field:"0"*64}),"SIM_REPORT_SELECTION_MISMATCH")
        self.reject(lambda:self.project(expected_binding={**self.binding,"descriptor_digest":"sha256:"+"0"*64}),"SDK_DESCRIPTOR_PIN_MISMATCH")

    def test_wrong_source_commit(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r.update(source_commit="0"*40))),"SIM_SOURCE_PIN_MISMATCH")

    def test_unknown_profile_and_failure_are_not_nominal_pass(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r.update(schema="other"))),"SIM_PROFILE_UNSUPPORTED")
        self.reject(lambda:self.project(**self.changed(lambda r:r.update(status="FAIL"))),"SIM_REPORT_SCOPE_UNSUPPORTED")
        self.reject(lambda:self.project(**self.changed(lambda r:r["gates"].update(physx_attach=False))),"SIM_NOMINAL_REPORT_INCONSISTENT")

    def test_physical_measurement_calibration_task_and_camera_claims_refused(self):
        for field,value in (("physical_measurements",[]),("physical_admission","GO"),("calibrated_twin",True),
                            ("task_trials",1),("camera_capture","PASS")):
            self.reject(lambda:self.project(**self.changed(lambda r:r.update({field:value}))),"SIM_REPORT_SCOPE_UNSUPPORTED")

    def test_report_model_and_joint_order(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r["runtime_articulation"]["link_names"].__setitem__(0,"other"))),
                    "SIM_MODEL_NAMES_MISMATCH")
        changed=self.changed(lambda r:r["joint_state"]["joint_names"].reverse())
        parsed=A.read_report(changed["report_raw"])
        self.assertNotEqual(parsed["joint_state"]["joint_names"],parsed["runtime_articulation"]["dof_names"])
        self.reject(lambda:self.project(**changed),"SIM_JOINT_ORDER_MISMATCH")

    def test_comparison_coverage_and_numeric_dimensions(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r["runtime_links"][0].update(relative_to_source=None))),
                    "SIM_COMPARISON_COVERAGE_INVALID")
        self.reject(lambda:self.project(**self.changed(lambda r:r["runtime_links"][0].update(com_pose_xyzw=[1]))),
                    "SIM_NUMERIC_SHAPE_INVALID")
        self.reject(lambda:self.project(**self.changed(lambda r:r["runtime_links"][0].update(mass_kg=True))),
                    "SIM_REPORTED_MASS_INVALID")

    def test_no_reported_motion_or_image_import(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r["joint_state"]["position_rad"].__setitem__(0,0.1))),
                    "SIM_INITIAL_STATE_UNSUPPORTED")
        self.reject(lambda:self.project(**self.changed(lambda r:r["cameras"]["Overhead"].update(status="CAPTURED"))),
                    "SIM_CAMERA_SCOPE_UNSUPPORTED")

    def test_bounded_original_json_reader(self):
        for raw,code in ((b'{"x":0,"\\u0078":1}',"DUPLICATE_KEY"),(b'{"x":NaN}',"UNSUPPORTED_NUMBER"),
                         (b'{"x":1e9999}',"SIM_NUMBER_LIMIT"),(b'\xef\xbb\xbf{}',"BOM_UNSUPPORTED"),
                         (b"x"*(A.MAX_REPORT+1),"SIM_REPORT_SIZE_INVALID"),(b'{"x":"\\ud800"}',"INVALID_UNICODE")):
            self.reject(lambda:A.read_report(raw),code)

    def test_cli_writes_new_private_projection_only(self):
        with tempfile.TemporaryDirectory(prefix="rc-c3a-cli-") as tmp:
            d=Path(tmp)
            (d/"workspace.json").write_bytes(self.raw)
            (d/"report.json").write_bytes(self.report_raw)
            (d/"binding.json").write_bytes(E.canonical(self.binding))
            out=d/"result.json"
            args=[sys.executable,str(HERE/"cli.py"),"--workspace",str(d/"workspace.json"),
                  "--report",str(d/"report.json"),"--binding",str(d/"binding.json"),"--out",str(out)]
            subprocess.run(args,check=True,capture_output=True,timeout=60)
            self.assertEqual(out.read_bytes(),P.canonical(self.result))
            old=out.read_bytes()
            second=subprocess.run(args,capture_output=True,timeout=60)
            self.assertNotEqual(second.returncode,0)
            self.assertEqual(out.read_bytes(),old)
            self.assertEqual((d/"workspace.json").read_bytes(),self.raw)
            self.assertEqual((d/"report.json").read_bytes(),self.report_raw)

    def test_closed_report_fields_and_invalid_calendar(self):
        self.reject(lambda:self.project(**self.changed(lambda r:r.update(approved=True))),"SIM_REPORT_SHAPE_INVALID")
        self.reject(lambda:self.project(**self.changed(lambda r:r.update(time_utc="20000231T000000000001Z"))),
                    "SIM_RUN_LABEL_INVALID")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("model","foundation","b5","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    a=parser.parse_args()
    source=source_check(a.model,a.foundation)
    FIX["workspace"]=E.read_bounded(a.b5/"adapter-workspace.json",P.MAX_WORKSPACE)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ImportTest))
    if not result.wasSuccessful():raise SystemExit(1)
    a.out.mkdir(exist_ok=False)
    c=ImportTest
    for name,value in c.result.items():
        (a.out/(name+".json")).write_bytes(P.canonical(value))
    (a.out/"synthetic-report.json").write_bytes(c.report_raw)
    (a.out/"synthetic-binding.json").write_bytes(E.canonical(c.binding))
    receipt={"status":"PASS","meaning":"SYNTHETIC_SIMULATION_REPORT_IMPORT_ONLY","checks":result.testsRun,
             "source_reconciliation":source,"batch_digest":c.result["batch"]["batch_digest"],
             "passport_digest":c.result["passport"]["passport_digest"],"simulation_execution":"NOT_EXECUTED",
             "historical_original_import":"NOT_EXECUTED","physical_admission":"HOLD","owner_admission":"HOLD"}
    (a.out/"receipt.json").write_bytes(P.canonical(receipt))
    print("RC-013C.3A ACCEPTANCE",json.dumps(receipt))
if __name__=="__main__":main()
