"""Structural schema acceptance; relationship and transition tests live in JS."""
import copy
import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "identity.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixture.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)

class IdentitySchemaTest(unittest.TestCase):
    def test_schema(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_fixture(self):
        VALIDATOR.validate(FIXTURE)

    def invalid(self, change):
        data = copy.deepcopy(FIXTURE)
        change(data)
        self.assertFalse(VALIDATOR.is_valid(data))

    def test_unknown_root_field(self):
        self.invalid(lambda x: x.update(approved=True))

    def test_unknown_nested_field(self):
        self.invalid(lambda x: x["models"][0].update(verified=True))

    def test_required_null_field(self):
        self.invalid(lambda x: x["instances"][0].pop("serial_number"))

    def test_invalid_id(self):
        self.invalid(lambda x: x["instances"][0].update(id="../escape"))

    def test_control_text(self):
        self.invalid(lambda x: x["models"][0].update(name="a\nb"))

    def test_untrusted_state(self):
        self.invalid(lambda x: x["links"][0].update(state="verified"))

    def test_generation_required(self):
        self.invalid(lambda x: x["links"][1]["source"].update(generation=None))

    def test_catalog_kind(self):
        self.invalid(lambda x: x["links"][1]["source"].update(kind="catalog"))

    def test_array_bound(self):
        self.invalid(lambda x: x.update(models=x["models"] * 51))

if __name__ == "__main__":
    unittest.main(verbosity=2)
