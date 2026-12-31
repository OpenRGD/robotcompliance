#!/usr/bin/env python3
"""Synthetic local custody fixtures only, no Isaac or original experiment data."""
import copy
import hashlib
import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch
import custody as C

def sha(raw):return hashlib.sha256(raw).hexdigest()

class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="rc-c3b-synthetic-")
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.dirs=["base","nominal","workcell"]
        self.archives=["workcell.zip","nominal.zip"]
        self.report="report.json"
        self.out=self.root/"capture.zip"
        for name in self.dirs:(self.root/name).mkdir()
        self.runner=b"synthetic inert runner bytes; never executable by collector\n"
        self.manifest=b'{"synthetic":"not a real dependency manifest"}\n'
        (self.root/"workcell/accept.py").write_bytes(self.runner)
        (self.root/"workcell/manifest.json").write_bytes(self.manifest)
        self.layers=["base/model.usda","nominal/nominal.usda","workcell/workcell.usda"]
        for name in self.layers:(self.root/name).write_bytes(b"synthetic inert layer\n")
        for name in self.archives:
            with zipfile.ZipFile(self.root/name,"w") as z:z.writestr("fixture.txt",b"opaque original candidate")
        self.record={"schema":"s2r.workcell.acceptance.v1","milestone":"S2R-01B.5",
                     "physical_admission":"HOLD","calibrated_twin":False,
                     "runner_sha256":sha(self.runner),"manifest_sha256":sha(self.manifest),
                     "persistent_composed_layers":self.layers,"value":1.2e-8}
        self.raw=(json.dumps(self.record,indent=2)+"\r\n").encode()
        (self.root/self.report).write_bytes(self.raw)
    def capture(self,**kw):
        return C.capture(self.root,self.report,self.dirs,self.archives,self.out,**kw)
    def rewrite(self,changes=None,extra=None):
        target=self.root/"altered.zip"
        changes=changes or {}
        with zipfile.ZipFile(self.out) as src,zipfile.ZipFile(target,"w") as dst:
            for info in src.infolist():
                dst.writestr(info,changes.get(info.filename,src.read(info)))
            if extra is not None:dst.writestr(*extra)
        return target
    def reject(self,fn,code):
        with self.assertRaises(C.CustodyError) as cm:fn()
        self.assertEqual(str(cm.exception),code)
    def test_exact_capture_and_reinspection(self):
        result=self.capture()
        self.assertEqual(result,C.inspect(self.out))
        self.assertEqual(result["summary"]["report_sha256"],sha(self.raw))
        self.assertEqual(result["summary"]["report_prior_pin_state"],"not_supplied")
        self.assertEqual(result["summary"]["runner"]["matching_paths"],["workcell/accept.py"])
        self.assertEqual(result["summary"]["manifest"]["matching_paths"],["workcell/manifest.json"])
        self.assertEqual(result["summary"]["reported_layers_present"],3)
        self.assertEqual(result["summary"]["manifest_dependency_closure"],"not_evaluated")
        self.assertEqual(result["summary"]["physical_admission"],"hold")
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.read(self.report),self.raw)
            for row in result["files"]:self.assertEqual(z.read(row["path"]),(self.root/row["path"]).read_bytes())
        self.assertEqual((self.root/self.report).read_bytes(),self.raw)
    def test_retained_pin_independent(self):
        r=self.capture(report_pin=sha(self.raw))
        self.assertEqual(r["summary"]["report_prior_pin_state"],"matched")
        self.assertEqual(C.inspect(self.out)["summary"]["report_prior_pin_state"],"not_supplied")
        self.assertEqual(C.inspect(self.out,sha(self.raw))["summary"]["report_prior_pin_state"],"matched")
        self.reject(lambda:C.inspect(self.out,"0"*64),"RETAINED_REPORT_PIN_MISMATCH")
    def test_wrong_report_pin_does_not_create_output(self):
        self.reject(lambda:self.capture(report_pin="0"*64),"RETAINED_REPORT_PIN_MISMATCH")
        self.assertFalse(self.out.exists())
    def test_missing_dependency_and_mismatch_preserved(self):
        (self.root/"nominal/nominal.usda").unlink()
        (self.root/"nominal").rmdir()
        (self.root/"nominal.zip").unlink()
        (self.root/"workcell/accept.py").write_bytes(b"different bytes")
        r=self.capture()
        self.assertEqual(r["missing_selected_inputs"],["nominal","nominal.zip"])
        self.assertEqual(r["summary"]["runner"]["state"],"not_matched")
        self.assertEqual(r["summary"]["reported_layers_missing"],["nominal/nominal.usda"])
        self.assertEqual(r["summary"]["manifest_dependency_closure"],"not_evaluated")
    def test_refuse_overwrite_and_output_in_source(self):
        self.capture();old=self.out.read_bytes()
        with self.assertRaises(FileExistsError):self.capture()
        self.assertEqual(self.out.read_bytes(),old)
        self.reject(lambda:C.capture(self.root,self.report,self.dirs,self.archives,self.root/"workcell/out.zip"),
                    "OUTPUT_INSIDE_SOURCE")
    def test_no_path_traversal_or_unselected_members(self):
        self.capture()
        self.reject(lambda:C.inspect(self.rewrite(extra=("../escape",b"x"))),"UNSUPPORTED_PATH_COMPONENT")
        self.reject(lambda:C.inspect(self.rewrite(extra=("unselected.json",b"x"))),"CAPTURE_INVENTORY_MISMATCH")
        self.reject(lambda:C.capture(self.root,"../report.json",self.dirs,self.archives,self.root/"new.zip"),
                    "UNSUPPORTED_PATH_COMPONENT")
    def test_tampered_member_rejected(self):
        self.capture()
        self.reject(lambda:C.inspect(self.rewrite({"workcell/accept.py":b"x"*len(self.runner)})),
                    "CAPTURE_MEMBER_DIGEST_MISMATCH")
    def test_tampered_index_rejected(self):
        r=self.capture()
        r["summary"]["manifest_dependency_closure"]="verified"
        raw=json.dumps(r).encode()
        self.reject(lambda:C.inspect(self.rewrite({C.INDEX:raw})),"CAPTURE_SUMMARY_MISMATCH")
    def test_duplicate_archive_entry_and_case_collision(self):
        self.capture()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            self.reject(lambda:C.inspect(self.rewrite(extra=(self.report,self.raw))),"COLLIDING_MEMBER")
        self.reject(lambda:C.inspect(self.rewrite(extra=("REPORT.json",self.raw))),"COLLIDING_MEMBER")
    def test_refuse_symlink(self):
        path=self.root/"workcell/link"
        try:path.symlink_to(self.root/self.report)
        except (OSError,NotImplementedError):self.skipTest("symlink unavailable")
        self.reject(self.capture,"LINK_REPARSE_OR_SPECIAL_FILE")
    def test_bounded_file_set(self):
        with patch.object(C,"MAX_FILES",2):
            self.reject(self.capture,"CAPTURE_BOUND_EXCEEDED")
        self.assertFalse(self.out.exists())
    def test_invalid_report_does_not_create_output(self):
        (self.root/self.report).write_bytes(b'{"schema":"a","schema":"b"}')
        self.reject(self.capture,"DUPLICATE_JSON_KEY")
        self.assertFalse(self.out.exists())

if __name__=="__main__":unittest.main(verbosity=2)
