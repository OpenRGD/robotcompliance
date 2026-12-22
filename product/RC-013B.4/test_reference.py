"""Reference acceptance: actual platform Ed25519, B.2 reader and exact B.1 context."""
import copy
import unittest
from unittest.mock import patch
from jsonschema import Draft202012Validator
import reference as V
import fixture_support as F

E = V.E
SCOPE = F.SCOPE


class ProvenanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = F.context()
        cls.r1 = F.make_record()
        cls.policy = F.make_policy(cls.r1)
        cls.pin = cls.policy["policy_digest"]
        cls.a1 = F.attest(cls.r1)
        cls.r2 = F.correction(cls.r1)
        cls.a2 = F.attest(cls.r2, 2, cls.a1["attestation_digest"])
        cls.p1 = {"record": cls.r1, "attestation": cls.a1}
        cls.p2 = {"record": cls.r2, "attestation": cls.a2}

    def reject(self, code, fn, *args, **kwargs):
        with self.assertRaises(E.EvidenceError) as cm:
            fn(*args, **kwargs)
        self.assertEqual(str(cm.exception), code)

    def verify(self, r=None, a=None, policy=None, pin=None, **kwargs):
        return V.verify_evidence(self.r1 if r is None else r, SCOPE, self.context,
                                 policy=policy, expected_policy_digest=pin, attestation=a, **kwargs)

    def signed(self, r=None, a=None, **kwargs):
        return self.verify(r, self.a1 if a is None else a, self.policy, self.pin, **kwargs)

    def seq(self, history, incoming):
        return V.classify_sequence(history, incoming, SCOPE, self.context, self.policy, self.pin)["state"]

    def test_schema_and_bounded_reader(self):
        Draft202012Validator.check_schema(V.SCHEMA)
        for obj, kind in ((self.policy, "policy"), (self.a1, "attestation"), (self.signed(), "receipt")):
            self.assertEqual(V.decode_document(E.canonical(obj), kind), obj)
        self.reject("DUPLICATE_KEY", V.decode_document, b'{"a":0,"\\u0061":1}', "policy")
        self.reject("RAW_SIZE_LIMIT", V.decode_document, b" " * (E.MAX_BYTES + 1), "policy")

    def test_unsigned_missing_bytes_remain_unknown(self):
        r = self.verify()
        self.assertEqual(r["signature_state"], "not_supplied")
        self.assertEqual(r["provenance_state"], "not_established")
        self.assertEqual(r["raw_source"]["state"], "not_supplied")
        self.assertEqual(r["artifact"]["state"], "not_supplied")
        self.assertIsNone(r["artifact"]["observed_digest"])
        self.assertEqual(r["review_state"], "not_evaluated")
        self.assertEqual(r["freshness_state"], "unknown")

    def test_supplied_bytes_without_commitment(self):
        r = E.fixture_records()[0]
        receipt = self.verify(r=r, artifact_bytes=F.ARTIFACT)
        self.assertEqual(receipt["artifact"]["state"], "uncommitted_bytes")
        self.assertEqual(receipt["artifact"]["observed_digest"], E.hash_bytes(F.ARTIFACT))
        self.assertIsNone(receipt["artifact"]["reported_digest"])

    def test_actual_raw_and_artifact_match(self):
        r = self.signed(raw_source_bytes=F.RAW, artifact_bytes=F.ARTIFACT)
        self.assertEqual(r["raw_source"]["state"], "matched_reported_commitment")
        self.assertEqual(r["artifact"]["state"], "matched_reported_commitment")
        self.assertEqual(r["artifact"]["length_state"], "matched")
        self.assertEqual(r["signature_state"], "valid")
        self.assertEqual(r["provenance_state"], "local_policy_match")
        self.assertEqual(r["ordering_state"], "not_evaluated")

    def test_independent_bytes_mismatch(self):
        r = self.signed(raw_source_bytes=b"Different bytes", artifact_bytes=F.ARTIFACT)
        self.assertEqual(r["raw_source"]["state"], "mismatch")
        self.assertEqual(r["artifact"]["state"], "matched_reported_commitment")
        self.assertEqual(r["provenance_state"], "local_policy_match")
        r = self.signed(raw_source_bytes=F.RAW, artifact_bytes=b"Different artifact")
        self.assertEqual(r["raw_source"]["state"], "matched_reported_commitment")
        self.assertEqual(r["artifact"]["state"], "mismatch")

    def test_length_mismatch_with_matching_digest(self):
        r = F.change_record(self.r1, lambda x: x["artifact"]["reported_commitment"].update(byte_length=1))
        v = self.signed(r, F.attest(r), artifact_bytes=F.ARTIFACT)
        self.assertEqual(v["artifact"]["state"], "mismatch")
        self.assertEqual(v["artifact"]["observed_digest"], v["artifact"]["reported_digest"])
        self.assertEqual(v["artifact"]["length_state"], "mismatch")

    def test_unknown_length_does_not_assert_length_match(self):
        r = F.change_record(self.r1, lambda x: x["artifact"]["reported_commitment"].update(byte_length=None))
        v = self.signed(r, F.attest(r), artifact_bytes=F.ARTIFACT)
        self.assertEqual(v["artifact"]["state"], "matched_reported_commitment")
        self.assertEqual(v["artifact"]["length_state"], "not_reported")

    def test_empty_payload_is_not_missing(self):
        r = F.change_record(self.r1, lambda x: x["artifact"].update(reported_commitment=F.commit_bytes(b"")))
        v = self.signed(r, F.attest(r), artifact_bytes=b"")
        self.assertEqual(v["artifact"]["state"], "matched_reported_commitment")
        self.assertEqual(v["artifact"]["observed_byte_length"], 0)

    def test_payload_limit_and_type(self):
        self.reject("PAYLOAD_SIZE_OR_TYPE_INVALID", self.verify, artifact_bytes=b"x" * (V.MAX_BYTES + 1))
        self.reject("PAYLOAD_SIZE_OR_TYPE_INVALID", self.verify, artifact_bytes="reference is not bytes")

    def test_valid_signature_without_original_bytes(self):
        r = self.signed()
        self.assertEqual(r["signature_state"], "valid")
        self.assertEqual(r["policy_state"], "matched")
        self.assertEqual(r["provenance_state"], "local_policy_match")
        self.assertEqual(r["artifact"]["state"], "not_supplied")

    def test_rehashed_bad_signature_does_not_authenticate(self):
        a = F.change_attestation(self.a1, lambda x: x.update(signature_hex="0"*128))
        r = self.signed(a=a)
        self.assertEqual(r["signature_state"], "invalid")
        self.assertEqual(r["policy_state"], "matched")
        self.assertEqual(r["provenance_state"], "rejected")

    def test_signature_domain_separation(self):
        a = F.attest(self.r1, domain="UNRELATED_SIGNATURE_DOMAIN")
        self.assertEqual(self.signed(a=a)["signature_state"], "invalid")

    def test_signature_over_sequence_cannot_be_rehashed_into_new_sequence(self):
        a = F.change_attestation(self.a1, lambda x: x.update(sequence=2, previous_attestation_digest=self.a1["attestation_digest"]))
        self.assertEqual(self.signed(a=a)["signature_state"], "invalid")

    def test_attestation_without_policy_is_not_admitted(self):
        r = self.verify(a=self.a1)
        self.assertEqual(r["signature_state"], "key_unavailable")
        self.assertEqual(r["policy_state"], "not_supplied")
        self.assertEqual(r["provenance_state"], "not_established")

    def test_unknown_key(self):
        a = F.attest(self.r1, selector="fixture-b")
        r = self.signed(a=a)
        self.assertEqual(r["signature_state"], "key_unavailable")
        self.assertEqual(r["policy_state"], "key_unknown")
        self.assertEqual(r["provenance_state"], "rejected")

    def test_policy_requires_independently_pinned_digest(self):
        self.reject("POLICY_PIN_MISMATCH", self.verify, a=self.a1, policy=self.policy)
        self.reject("POLICY_PIN_WITHOUT_POLICY", self.verify, pin=self.pin)
        other = F.change_policy(self.policy, lambda x: x.update(revision=2))
        self.reject("POLICY_PIN_MISMATCH", self.verify, a=self.a1, policy=other, pin=self.pin)

    def test_policy_tamper_without_digest_change(self):
        p = copy.deepcopy(self.policy)
        p["keys"][0]["state"] = "revoked"
        self.reject("POLICY_DIGEST_MISMATCH", self.verify, a=self.a1, policy=p, pin=self.pin)

    def test_revoked_key_math_valid_but_policy_rejected(self):
        p = F.change_policy(self.policy, lambda x: x["keys"][0].update(state="revoked"))
        r = self.verify(a=self.a1, policy=p, pin=p["policy_digest"])
        self.assertEqual(r["signature_state"], "valid")
        self.assertEqual(r["policy_state"], "key_revoked")
        self.assertEqual(r["provenance_state"], "rejected")

    def test_key_fingerprint_and_duplicate_key(self):
        p = F.change_policy(self.policy, lambda x: x["keys"][0].update(key_id="sha256:"+"0"*64))
        self.reject("KEY_FINGERPRINT_MISMATCH", self.verify, a=self.a1, policy=p, pin=p["policy_digest"])
        p = F.change_policy(self.policy, lambda x: x["keys"].append(copy.deepcopy(x["keys"][0])))
        self.reject("DUPLICATE_POLICY_KEY", self.verify, a=self.a1, policy=p, pin=p["policy_digest"])

    def test_policy_scope_and_subject_binding(self):
        p = F.change_policy(self.policy, lambda x: x["scope"].update(project_id="foreign"))
        self.reject("POLICY_SCOPE_MISMATCH", self.verify, a=self.a1, policy=p, pin=p["policy_digest"])
        p = F.change_policy(self.policy, lambda x: x["keys"][0]["subject"].update(configuration_digest="sha256:"+"0"*64))
        self.reject("POLICY_SUBJECT_INVALID", self.verify, a=self.a1, policy=p, pin=p["policy_digest"])

    def test_correct_signature_wrong_source_or_normalization(self):
        for mutate in (lambda x: x["source"].update(producer_version="0.9.9"),
                       lambda x: x["source"]["normalization"].update(version="2"),
                       lambda x: x["source"].update(generation="other-generation"),
                       lambda x: x["source"].update(namespace="other-namespace")):
            r = F.change_record(self.r1, mutate)
            v = self.signed(r, F.attest(r))
            self.assertEqual(v["signature_state"], "valid")
            self.assertEqual(v["policy_state"], "source_mismatch")
            self.assertEqual(v["provenance_state"], "rejected")

    def test_correct_signature_wrong_subject(self):
        subject = E.fixture_records()[0]["subject"]
        def edit(x):
            x["subject"] = subject
            x["observation"]["class"] = "assertion"
        r = F.change_record(self.r1, edit)
        v = self.signed(r, F.attest(r))
        self.assertEqual(v["signature_state"], "valid")
        self.assertEqual(v["policy_state"], "subject_mismatch")
        self.assertEqual(v["provenance_state"], "rejected")

    def test_attestation_binds_exact_record_and_scope(self):
        self.reject("ATTESTATION_RECORD_MISMATCH", self.signed, self.r2, self.a1)
        a = F.attest(self.r1, change=lambda x: x["scope"].update(project_id="foreign"))
        self.reject("ATTESTATION_SCOPE_MISMATCH", self.signed, a=a)
        a = copy.deepcopy(self.a1)
        a["sequence"] = 2
        a["previous_attestation_digest"] = self.a1["attestation_digest"]
        self.reject("ATTESTATION_DIGEST_MISMATCH", self.signed, a=a)

    def test_algorithm_agility_and_approval_injection_rejected(self):
        for field, value in (("algorithm", "none"), ("approved", True), ("trusted_time", "now")):
            a = F.change_attestation(self.a1, lambda x: x.update({field: value}))
            self.reject("PROVENANCE_SCHEMA_INVALID", self.signed, a=a)

    def test_unknown_version_fails_closed(self):
        a = F.change_attestation(self.a1, lambda x: x.update(version="rc-evidence-attestation-v2"))
        self.reject("PROVENANCE_VERSION_INVALID", self.signed, a=a)

    def test_actual_B2_and_B1_validation_not_bypassed(self):
        r = copy.deepcopy(self.r1)
        r["title"] = "Tampered"
        self.reject("RECORD_DIGEST_MISMATCH", self.verify, r=r)
        r = F.change_record(self.r1, lambda x: x["subject"].update(configuration_digest="sha256:"+"0"*64))
        self.reject("CONFIGURATION_DIGEST_MISMATCH", self.verify, r=r)
        r = F.change_record(self.r1, lambda x: x["scope"].update(project_id="foreign"))
        self.reject("SCOPE_MISMATCH", self.verify, r=r)

    def test_crypto_backend_failure_is_not_admission(self):
        with patch.object(V.subprocess, "run", side_effect=OSError("fixture unavailable")):
            self.reject("CRYPTO_BACKEND_UNAVAILABLE", self.signed)

    def test_receipt_recomputed_not_accepted_as_authority(self):
        r = self.signed(raw_source_bytes=F.RAW, artifact_bytes=F.ARTIFACT)
        kwargs = dict(policy=self.policy, expected_policy_digest=self.pin, attestation=self.a1,
                      raw_source_bytes=F.RAW, artifact_bytes=F.ARTIFACT)
        self.assertEqual(V.verify_receipt(r, self.r1, SCOPE, self.context, **kwargs), r)
        forged = copy.deepcopy(r)
        forged["artifact"]["observed_digest"] = "sha256:"+"0"*64
        forged["artifact"]["state"] = "mismatch"
        forged["receipt_digest"] = V.digest(V.RECEIPT, "receipt", V.without(forged, "receipt_digest"))
        self.reject("RECEIPT_RECOMPUTATION_MISMATCH", V.verify_receipt, forged, self.r1, SCOPE, self.context, **kwargs)
        forged = copy.deepcopy(r)
        forged["review_state"] = "accepted"
        self.reject("PROVENANCE_SCHEMA_INVALID", V.verify_receipt, forged, self.r1, SCOPE, self.context, **kwargs)

    def test_sequence_genesis_successor_and_replay(self):
        chain = [self.p1, self.p2]
        before = copy.deepcopy(chain)
        self.assertEqual(self.seq([], self.p1), "append_candidate")
        self.assertEqual(self.seq([self.p1], self.p2), "append_candidate")
        self.assertEqual(self.seq(chain, self.p1), "duplicate")
        self.assertEqual(self.seq(chain, self.p2), "duplicate")
        self.assertEqual(chain, before)

    def test_sequence_gap_and_wrong_predecessor(self):
        self.assertEqual(self.seq([], self.p2), "gap")
        p = F.pair(self.r2, 2, "sha256:"+"0"*64)
        self.assertEqual(self.seq([self.p1], p), "conflict")

    def test_sequence_fork_with_real_signature(self):
        r = F.change_record(self.r2, lambda x: x.update(title="Other signed revision"))
        p = F.pair(r, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1, self.p2], p), "conflict")

    def test_replay_same_record_at_new_sequence(self):
        p = F.pair(self.r1, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1], p), "conflict")

    def test_reused_source_revision_rejected(self):
        r = F.change_record(self.r2, lambda x: x["source"].update(record_revision=self.r1["source"]["record_revision"]))
        p = F.pair(r, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1], p), "conflict")

    def test_same_source_record_cannot_open_another_lineage(self):
        r = F.change_record(self.r1, lambda x: (x.update(evidence_id="different-evidence"), x["source"].update(record_revision="other-source-revision")))
        p = F.pair(r, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1], p), "conflict")

    def test_distinct_source_record_can_open_new_lineage(self):
        r = F.change_record(self.r1, lambda x: (x.update(evidence_id="other-evidence"), x["source"].update(record_id="other-event")))
        p = F.pair(r, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1], p), "append_candidate")

    def test_B2_revision_chain_is_required_in_signed_stream(self):
        r = F.change_record(self.r2, lambda x: x.update(previous_revision_digest="sha256:"+"0"*64))
        p = F.pair(r, 2, self.a1["attestation_digest"])
        self.assertEqual(self.seq([self.p1], p), "conflict")

    def test_invalid_supplied_history_and_bound(self):
        self.reject("SEQUENCE_HISTORY_CHAIN_INVALID", self.seq, [self.p2], self.p1)
        bad = F.pair(self.r1, 2, self.a1["attestation_digest"])
        self.reject("SEQUENCE_HISTORY_REPLAY_OR_LINEAGE_INVALID", self.seq, [self.p1, bad], self.p2)
        self.reject("SEQUENCE_HISTORY_LIMIT_OR_POLICY_MISSING", self.seq, [self.p1]*65, self.p1)

    def test_revoked_or_invalid_candidate_cannot_be_sequenced(self):
        revoked = F.change_policy(self.policy, lambda x: x["keys"][0].update(state="revoked"))
        self.reject("SEQUENCE_PROVENANCE_REQUIRED", V.classify_sequence, [], self.p1, SCOPE,
                    self.context, revoked, revoked["policy_digest"])
        bad = {"record": self.r1, "attestation": F.change_attestation(self.a1, lambda x: x.update(signature_hex="0"*128))}
        self.reject("SEQUENCE_PROVENANCE_REQUIRED", self.seq, [], bad)


if __name__ == "__main__":
    unittest.main()
