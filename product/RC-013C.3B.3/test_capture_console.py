#!/usr/bin/env python3
"""Read-only documentary capture tests, no actual host or robot access."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
import capture_console as C

def wire(x):return json.dumps(x,separators=(",",":")).encode()
class CaptureTests(unittest.TestCase):
 def setUp(self):
    self.profile=b"synthetic archive bytes"
    self.digest=C.sha(self.profile)
    self.robot={"id":"instance-0007","name":"Fixture arm","kind":"physical","rgd_model_id":"rgd-"+self.digest[7:27]}
    self.model={"model_id":self.robot["rgd_model_id"],"source_sha256":self.digest,"name":"Fixture model"}
    self.rows=[self.robot]
    self.calls=[]
 def get(self,path):
    self.calls.append(path)
    return wire({"/api/v1/status":{"api_version":"console.v1","console_version":"fixture"},
                 "/api/v1/robots":self.rows,"/api/v1/robots/instance-0007":self.robot,
                 "/api/v1/robots/instance-0007/model":self.model}[path])
 def run_capture(self,**kw):
    return C.capture(self.get,robot_id="instance-0007",**kw)
 def test_preserves_exact_source_bytes(self):
    r,f=self.run_capture()
    self.assertEqual(f["robot.json"],wire(self.robot))
    self.assertEqual(f["model.json"],wire(self.model))
    self.assertEqual(r["authority"],"not_evaluated")
    self.assertEqual(r["profile_state"],"not_supplied")
    self.assertEqual(self.calls,["/api/v1/status","/api/v1/robots","/api/v1/robots/instance-0007",
          "/api/v1/robots/instance-0007/model","/api/v1/robots/instance-0007/model","/api/v1/robots/instance-0007"])
 def test_actual_archive_match_and_mismatch(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/"profile.zip";p.write_bytes(self.profile)
      r,f=self.run_capture(profile=p)
      self.assertEqual(f["profile.zip"],self.profile)
      self.assertEqual(r["profile_state"],"matched_supplied_bytes")
      p.write_bytes(b"changed")
      with self.assertRaisesRegex(ValueError,"PROFILE_ARCHIVE_MISMATCH"):self.run_capture(profile=p)
 def test_declared_unbound_instance_is_preserved(self):
    self.robot["rgd_model_id"]=None
    r,f=self.run_capture()
    self.assertEqual(r["model_state"],"not_attached")
    self.assertEqual(set(f),{"robot.json"})
 def test_name_is_only_selector_not_dedup(self):
    self.rows.append({**self.robot,"id":"instance-0008"})
    with self.assertRaisesRegex(ValueError,"EXISTING_ROBOT_NOT_UNIQUE"):
      C.capture(self.get,robot_name="Fixture arm")
 def test_model_binding_mismatch(self):
    self.model["model_id"]="rgd-"+"0"*20
    with self.assertRaisesRegex(ValueError,"MODEL_BINDING_MISMATCH"):self.run_capture()
 def test_registry_change(self):
    self.rows=[{**self.robot,"name":"Earlier name"}]
    with self.assertRaisesRegex(ValueError,"REGISTRY_CHANGED_OR_INCONSISTENT"):self.run_capture()
 def test_refuse_simulation_alias(self):
    self.robot["kind"]="simulated"
    with self.assertRaisesRegex(ValueError,"NOT_DECLARED_PHYSICAL_INSTANCE"):self.run_capture()
 def test_port_and_route_restrictions(self):
    with self.assertRaisesRegex(ValueError,"UNSUPPORTED_LAB_PORT"):C.reader(80)
    get=C.reader(8188)
    for path in ("/api/v1/robots/id/telemetry","/api/v1/models/import","//external","/api/v1/robots/../model"):
      with self.assertRaisesRegex(ValueError,"UNSUPPORTED_ROUTE"):get(path)
 def test_duplicate_keys(self):
    with self.assertRaisesRegex(ValueError,"DUPLICATE_KEY"):C.decode(b'{"id":"a","id":"b"}')
if __name__=="__main__":unittest.main(verbosity=2)
