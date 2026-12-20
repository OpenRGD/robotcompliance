"""Structural acceptance and independent SHA-256 vector reproduction."""
import copy
import hashlib
import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "configuration.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixture.json").read_text(encoding="utf-8"))
IDENTITY_SCHEMA = json.loads((ROOT.parent / "RC-013B.1B" / "identity.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())

class ConfigurationSchemaTest(unittest.TestCase):
    def test_schema(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_fixture(self):
        VALIDATOR.validate(FIXTURE)

    def test_reused_identity_definitions(self):
        for name in ("scope", "source", "link"):
            self.assertEqual(SCHEMA["$defs"][name], IDENTITY_SCHEMA["$defs"][name])

    def test_independent_digest_vectors(self):
        for r in FIXTURE["revisions"]:
            body = {k: v for k, v in r.items() if k != "snapshot_digest"}
            envelope = {"profile": "RC_CONFIG_SNAPSHOT_SHA256_V1",
                        "version": FIXTURE["version"], "meaning": FIXTURE["meaning"],
                        "scope": FIXTURE["scope"], "revision": body}
            raw = json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            self.assertEqual("sha256:" + hashlib.sha256(raw).hexdigest(), r["snapshot_digest"])

    def invalid(self, change):
        data = copy.deepcopy(FIXTURE)
        change(data)
        self.assertFalse(VALIDATOR.is_valid(data))

    def test_unknown_root_field(self):
        self.invalid(lambda x: x.update(approved=True))

    def test_unknown_revision_field(self):
        self.invalid(lambda x: x["revisions"][0].update(physical_verified=True))

    def test_missing_coverage(self):
        self.invalid(lambda x: x["revisions"][0]["coverage"].pop("hardware"))

    def test_unknown_with_entries(self):
        self.invalid(lambda x: x["revisions"][0]["coverage"]["firmware"].update(state="unknown"))

    def test_known_null(self):
        self.invalid(lambda x: x["revisions"][0]["coverage"]["firmware"]["entries"][0].update(value=None))

    def test_invalid_digest(self):
        self.invalid(lambda x: x["revisions"][0].update(snapshot_digest="sha256:abc"))

    def test_source_digest_type(self):
        self.invalid(lambda x: x["revisions"][0]["commitments"][0].update(kind="snapshot_digest"))

    def test_invalid_date(self):
        self.invalid(lambda x: x["revisions"][0].update(captured_at="2026-02-30T00:00:00.000Z"))

    def test_source_trust(self):
        self.invalid(lambda x: x["revisions"][0]["source_refs"][0].update(state="verified"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
