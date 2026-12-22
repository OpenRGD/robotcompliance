"""Synthetic negative conformance, context and lineage acceptance."""
import copy
import json
import subprocess
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator
import reference as E

HERE = Path(__file__).resolve().parent
SCOPE = E.FIXTURE_SCOPE


def body(record):
    return copy.deepcopy({k: v for k, v in record.items() if k != "record_digest"})


class EvidenceContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = subprocess.run(
            ["node", str(HERE / "context.cjs"),
             str(HERE.parent / "RC-013B.1B" / "fixture.json"),
             str(HERE.parent / "RC-013B.1C" / "fixture.json"),
             SCOPE["organization_id"], SCOPE["project_id"]],
            check=True, capture_output=True, timeout=60)
        cls.context = E.parse_raw(result.stdout, limit=262144, max_nodes=4096, max_items=256)
        cls.records = E.fixture_records()

    def reject(self, code, fn, *args):
        with self.assertRaises(E.EvidenceError) as cm:
            fn(*args)
        self.assertEqual(str(cm.exception), code)

    def mutated(self, index, change):
        x = body(self.records[index])
        change(x)
        return E.seal(x)

    def bind(self, record):
        return E.bind(record, SCOPE, self.context)

    def classify(self, history, record):
        return E.classify_revision(history, record, SCOPE, self.context)

    def test_schema_meta(self):
        Draft202012Validator.check_schema(E.SCHEMA)
        self.assertEqual(E.SCHEMA["$id"], "urn:openrgd:robotcompliance:evidence-envelope:1")

    def test_six_sealed_examples(self):
        self.assertEqual(len(self.records), 6)
        for record in self.records:
            with self.subTest(id=record["evidence_id"], revision=record["revision"]):
                self.assertEqual(E.decode(E.canonical(record)), record)
                self.assertEqual(self.bind(record), "DOCUMENTARY_CONTEXT_MATCH_ONLY")

    def test_architecture_neutral_sources(self):
        self.assertEqual({r["source"]["kind"] for r in self.records},
                         {"manual", "external_adapter", "openrgd_adapter", "legacy_import"})
        self.assertEqual({r["observation"]["class"] for r in self.records},
                         {"assertion", "reported_observation", "simulation"})

    def test_key_order_independence(self):
        record = self.records[0]
        reversed_keys = dict(reversed(list(record.items())))
        noncanonical = json.dumps(reversed_keys, ensure_ascii=True, indent=2).encode()
        self.assertEqual(E.canonical(E.decode(noncanonical)), E.canonical(record))

    def test_unicode_no_normalization(self):
        nfc = self.records[0]
        nfd = self.mutated(0, lambda x: x.update(title=x["title"].replace("é", "e\u0301")))
        self.assertNotEqual(nfc["record_digest"], nfd["record_digest"])
        self.assertEqual(self.bind(nfd), "DOCUMENTARY_CONTEXT_MATCH_ONLY")

    def test_unknown_wire_version(self):
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x.update(schema_version="rc-evidence-envelope-v2"))

    def test_unsupported_authority_fields(self):
        for mutate in [
            lambda x: x.update(approved=True),
            lambda x: x.update(received_at="2026-12-20T00:00:00.000Z"),
            lambda x: x.update(review_state="accepted"),
            lambda x: x["source"].update(verified=True),
            lambda x: x["subject"].update(physical_verified=True),
            lambda x: x["artifact"].update(bytes="not a permitted payload"),
            lambda x: x["artifact"].update(signature="not a verified signature"),
        ]:
            with self.subTest(mutation=mutate):
                self.reject("SCHEMA_INVALID", self.mutated, 0, mutate)

    def test_collection_cannot_be_promoted(self):
        for state in ("verified", "received_artifact", "approved", "compliant"):
            self.reject("SCHEMA_INVALID", self.mutated, 0,
                        lambda x: x.update(collection_state=state))

    def test_required_fields_closed(self):
        self.reject("SCHEMA_INVALID", self.mutated, 0, lambda x: x.pop("scope"))
        self.reject("SCHEMA_INVALID", self.mutated, 0, lambda x: x["source"].pop("generation"))

    def test_scope_and_id_syntax(self):
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x["scope"].update(project_id="../other"))
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x.update(evidence_id="invalid/record"))

    def test_adapter_requires_exact_declared_metadata(self):
        for field in ("generation", "producer_version", "record_revision", "normalization"):
            with self.subTest(field=field):
                self.reject("SCHEMA_INVALID", self.mutated, 1,
                            lambda x: x["source"].update({field: None}))

    def test_legacy_is_assertion_only(self):
        self.reject("SCHEMA_INVALID", self.mutated, 4,
                    lambda x: x["observation"].update({"class": "reported_observation"}))
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x.update(kind="legacy_record"))

    def test_unknown_time_cannot_claim_precision(self):
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x["observation"]["time"].update(uncertainty_ms=0))
        self.reject("SCHEMA_INVALID", self.mutated, 0,
                    lambda x: x["observation"]["time"].update(value="2026-12-20T00:00:00.000Z"))

    def test_canonical_gregorian_dates(self):
        for invalid in ("2026-02-29T00:00:00.000Z", "0000-01-01T00:00:00.000Z",
                        "2026-12-20T24:00:00.000Z", "2026-12-20T00:00:60.000Z",
                        "2026-12-20T00:00:00Z", "2026-12-20T00:00:00.000+01:00"):
            with self.subTest(invalid=invalid):
                self.reject("SCHEMA_INVALID", self.mutated, 1,
                            lambda x: x["observation"]["time"].update(value=invalid))
        valid = self.mutated(1, lambda x: x["observation"]["time"].update(
            value="2024-02-29T23:59:59.999Z", uncertainty_ms=0))
        self.assertEqual(self.bind(valid), "DOCUMENTARY_CONTEXT_MATCH_ONLY")

    def test_reported_time_requires_value(self):
        self.reject("SCHEMA_INVALID", self.mutated, 1,
                    lambda x: x["observation"]["time"].update(value=None))

    def test_digest_profile_and_length(self):
        self.reject("SCHEMA_INVALID", self.mutated, 2,
                    lambda x: x["artifact"]["reported_commitment"].update(
                        profile="RC_CONFIG_SNAPSHOT_SHA256_V1"))
        self.reject("SCHEMA_INVALID", self.mutated, 2,
                    lambda x: x["artifact"]["reported_commitment"].update(byte_length=-1))
        self.reject("SCHEMA_INVALID", self.mutated, 2,
                    lambda x: x["artifact"]["reported_commitment"].update(digest="sha256:" + "A" * 64))

    def test_tampering_without_rehash(self):
        changed = copy.deepcopy(self.records[0])
        changed["title"] = "Changed"
        self.reject("RECORD_DIGEST_MISMATCH", E.validate, changed)

    def test_internal_digest_is_not_authenticity(self):
        forged = self.mutated(0, lambda x: x.update(title="Different unverified claim"))
        self.assertNotEqual(forged["record_digest"], self.records[0]["record_digest"])
        self.assertEqual(self.bind(forged), "DOCUMENTARY_CONTEXT_MATCH_ONLY")
        self.assertEqual(self.classify([self.records[0]], forged), "conflict")

    def test_invalid_text(self):
        self.reject("INVALID_TEXT", self.mutated, 0, lambda x: x.update(title=" Leading space"))
        self.reject("SCHEMA_INVALID", self.mutated, 0, lambda x: x.update(title="a\nb"))

    def test_bounded_utf8_and_bom(self):
        self.reject("INVALID_UTF8", E.decode, b'"\xff"')
        self.reject("BOM_UNSUPPORTED", E.decode, b"\xef\xbb\xbf{}")
        self.reject("RAW_SIZE_LIMIT", E.decode, b" " * (E.MAX_BYTES + 1))

    def test_duplicate_decoded_keys(self):
        self.reject("DUPLICATE_KEY", E.parse_raw, b'{"a":1,"\\u0061":2}')

    def test_forbidden_keys(self):
        for key in (b"__proto__", b"constructor", b"prototype"):
            self.reject("FORBIDDEN_KEY", E.parse_raw, b'{"nested":{"' + key + b'":null}}')

    def test_numeric_spellings(self):
        for value in (b"-0", b"1.0", b"1e0", b"NaN", b"Infinity", b"9007199254740992"):
            self.reject("UNSUPPORTED_NUMBER", E.parse_raw, value)

    def test_escaped_surrogates(self):
        self.reject("INVALID_UNICODE", E.parse_raw, b'"\\ud800"')
        self.assertEqual(E.parse_raw(b'"\\ud83e\\udd16"'), "🤖")

    def test_complexity_bounds(self):
        self.reject("JSON_COMPLEXITY_LIMIT", E.parse_raw, b"[" * 18 + b"0" + b"]" * 18)
        self.reject("JSON_COMPLEXITY_LIMIT", E.parse_raw,
                    json.dumps({str(k): None for k in range(33)}).encode())
        self.reject("JSON_COMPLEXITY_LIMIT", E.parse_raw, json.dumps([None] * 129).encode())
        self.reject("JSON_COMPLEXITY_LIMIT", E.parse_raw,
                    json.dumps([[0] * 128 for _ in range(20)]).encode())

    def test_foreign_scope_rehashed(self):
        record = self.mutated(0, lambda x: x["scope"].update(project_id="other-project"))
        self.reject("SCOPE_MISMATCH", self.bind, record)

    def test_context_is_explicit(self):
        self.reject("EXPECTED_SCOPE_INVALID", E.bind, self.records[0], None, self.context)
        self.reject("CONTEXT_SCOPE_MISMATCH", E.bind, self.records[0],
                    {**SCOPE, "project_id": "other-project"}, self.context)

    def test_no_unknown_configuration(self):
        record = self.mutated(0, lambda x: x["subject"].update(configuration_revision_id="absent"))
        self.reject("CONFIGURATION_REFERENCE_INVALID", self.bind, record)

    def test_wrong_instance(self):
        record = self.mutated(0, lambda x: x["subject"].update(instance_id="unit-002"))
        self.reject("INSTANCE_MISMATCH", self.bind, record)

    def test_wrong_configuration_commitment(self):
        record = self.mutated(0, lambda x: x["subject"].update(configuration_digest="sha256:" + "0"*64))
        self.reject("CONFIGURATION_DIGEST_MISMATCH", self.bind, record)

    def test_simulation_cannot_describe_physical_revision(self):
        record = self.mutated(3, lambda x: x.update(subject=copy.deepcopy(self.records[1]["subject"])))
        self.reject("OBSERVATION_CLASS_MISMATCH", self.bind, record)

    def test_reported_observation_cannot_describe_simulation(self):
        record = self.mutated(1, lambda x: x.update(subject=copy.deepcopy(self.records[3]["subject"])))
        self.reject("OBSERVATION_CLASS_MISMATCH", self.bind, record)

    def test_assertion_on_simulated_configuration(self):
        record = self.mutated(0, lambda x: x.update(subject=copy.deepcopy(self.records[3]["subject"])))
        self.assertEqual(self.bind(record), "DOCUMENTARY_CONTEXT_MATCH_ONLY")

    def test_context_duplicate_revision_rejected(self):
        context = copy.deepcopy(self.context)
        context["revisions"].append(copy.deepcopy(context["revisions"][0]))
        self.reject("CONTEXT_INVALID", E.bind, self.records[0], SCOPE, context)

    def test_genesis_and_successor(self):
        first, second = self.records[0], self.records[-1]
        self.assertEqual(self.classify([], first), "append_candidate")
        self.assertEqual(self.classify([first], second), "append_candidate")

    def test_replay_does_not_mutate_history(self):
        first, second = self.records[0], self.records[-1]
        chain = [first, second]
        before = copy.deepcopy(chain)
        self.assertEqual(self.classify(chain, first), "duplicate")
        self.assertEqual(self.classify(chain, second), "duplicate")
        self.assertEqual(chain, before)

    def test_missing_predecessor_and_gap(self):
        first, second = self.records[0], self.records[-1]
        self.assertEqual(self.classify([], second), "conflict")
        gap = self.mutated(5, lambda x: x.update(revision=3))
        self.assertEqual(self.classify([first], gap), "conflict")

    def test_wrong_predecessor(self):
        record = self.mutated(5, lambda x: x.update(previous_revision_digest="sha256:" + "0"*64))
        self.assertEqual(self.classify([self.records[0]], record), "conflict")

    def test_lineage_cannot_rebind_subject(self):
        record = self.mutated(5, lambda x: x.update(subject=copy.deepcopy(self.records[3]["subject"])))
        self.assertEqual(self.classify([self.records[0]], record), "conflict")

    def test_lineage_cannot_switch_producer(self):
        record = self.mutated(5, lambda x: x["source"].update(producer_id="other-producer"))
        self.assertEqual(self.classify([self.records[0]], record), "conflict")

    def test_invalid_stored_history(self):
        first, second = self.records[0], self.records[-1]
        self.reject("HISTORY_SEQUENCE_INVALID", self.classify, [second], first)
        other = self.mutated(5, lambda x: x["source"].update(record_id="other-record"))
        self.reject("HISTORY_LINEAGE_MISMATCH", self.classify, [first, other], first)
        self.reject("HISTORY_LIMIT", self.classify, [first] * 129, first)

    def test_revision_and_predecessor_schema(self):
        self.reject("SCHEMA_INVALID", self.mutated, 0, lambda x: x.update(revision=0))
        self.reject("SCHEMA_INVALID", self.mutated, 0, lambda x: x.update(revision=129))
        self.reject("SCHEMA_INVALID", self.mutated, 5, lambda x: x.update(previous_revision_digest=None))


if __name__ == "__main__":
    unittest.main()
