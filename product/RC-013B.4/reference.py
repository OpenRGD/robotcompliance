#!/usr/bin/env python3
"""Local experimental verification. No authority, network, trusted clock or persistence."""
import json
import re
import subprocess
import importlib.util
from pathlib import Path
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource
from nacl.bindings import (crypto_core_ed25519_is_valid_point, crypto_core_ed25519_add,
                           crypto_scalarmult_ed25519_noclamp)
from nacl.exceptions import RuntimeError as NaClRuntimeError

HERE = Path(__file__).resolve().parent
B2_SPEC = importlib.util.spec_from_file_location("rc_b2_reference", HERE.parent / "RC-013B.2" / "reference.py")
E = importlib.util.module_from_spec(B2_SPEC)
B2_SPEC.loader.exec_module(E)

SCHEMA = json.loads((HERE / "provenance.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
REGISTRY = Registry().with_resource(E.SCHEMA["$id"], Resource.from_contents(E.SCHEMA))
VALIDATOR = Draft202012Validator(SCHEMA, registry=REGISTRY, format_checker=E.CHECKER)
POLICY = "RC_PROVENANCE_POLICY_SHA256_V1"
SIGNATURE = "RC_EVIDENCE_ATTESTATION_ED25519_V1"
ATTESTATION = "RC_EVIDENCE_ATTESTATION_SHA256_V1"
CONTEXT = "RC_PROVENANCE_CONTEXT_SHA256_V1"
RECEIPT = "RC_PROVENANCE_RECEIPT_SHA256_V1"
SEQUENCE = "RC_ATTESTATION_SEQUENCE_RESULT_SHA256_V1"
MAX_BYTES = 8 * 1024 * 1024
MAX_HISTORY = 64
SOURCE_FIELDS = ("kind", "namespace", "generation", "producer_id", "producer_version", "normalization")
need = E.need
VERSIONS = {
    "policy": "rc-provenance-policy-v1",
    "attestation": "rc-evidence-attestation-v1",
    "receipt": "rc-provenance-verification-receipt-v1",
    "result": "rc-attestation-sequence-result-v1",
    "derivation_receipt": "rc-derivation-verification-receipt-v1",
}


def digest(profile, kind, value):
    return E.hash_bytes(E.canonical({"profile": profile, kind: value}))


def without(value, *keys):
    return {k: v for k, v in value.items() if k not in keys}


def shape(value, kind):
    E.canonical(value)
    need(type(value) is dict and value.get("version") == VERSIONS[kind], "PROVENANCE_VERSION_INVALID")
    try:
        VALIDATOR.validate(value)
    except ValidationError as exc:
        raise E.EvidenceError("PROVENANCE_SCHEMA_INVALID") from exc
    E.check_text(value)
    if kind == "receipt":
        validate_receipt_semantics(value)


def decode_document(raw, kind):
    """Inspect closed shape; receipts also check digest and state coherence. Recompute for source verification."""
    value = E.parse_raw(raw)
    shape(value, kind)
    return value


def validate_bytes_result(result):
    """Check internal coherence only; this cannot establish which bytes were supplied."""
    rd, rl, od, ol = (result[k] for k in ("reported_digest", "reported_byte_length",
                                         "observed_digest", "observed_byte_length"))
    need((od is None) == (ol is None) and (rd is not None or rl is None),
         "PROVENANCE_BYTES_INCONSISTENT")
    length_state = "not_reported" if rl is None else "not_checked" if ol is None else "matched" if rl == ol else "mismatch"
    state = ("not_supplied" if od is None else "uncommitted_bytes" if rd is None
             else "matched_reported_commitment" if od == rd and length_state != "mismatch" else "mismatch")
    need(result["length_state"] == length_state and result["state"] == state,
         "PROVENANCE_BYTES_INCONSISTENT")


def validate_receipt_semantics(receipt):
    need(receipt["receipt_digest"] == digest(RECEIPT, "receipt", without(receipt, "receipt_digest")),
         "PROVENANCE_RECEIPT_DIGEST_MISMATCH")
    validate_bytes_result(receipt["raw_source"])
    validate_bytes_result(receipt["artifact"])
    sig, pol, prov = (receipt[k] for k in ("signature_state", "policy_state", "provenance_state"))
    att, key, policy = (receipt[k] for k in ("attestation_digest", "key_id", "policy_digest"))
    need((att is None) == (key is None), "PROVENANCE_ATTESTATION_REFERENCE_INCONSISTENT")
    if att is None:
        allowed = (sig, pol, prov) == ("not_supplied", "not_evaluated", "not_established")
    elif policy is None:
        allowed = (sig, pol, prov) == ("key_unavailable", "not_supplied", "not_established")
    elif pol == "key_unknown":
        allowed = (sig, prov) == ("key_unavailable", "rejected")
    else:
        allowed = (sig in ("valid", "invalid") and
                   pol in ("matched", "key_revoked", "source_mismatch", "subject_mismatch") and
                   prov == ("local_policy_match" if sig == "valid" and pol == "matched" else "rejected"))
    need(allowed, "PROVENANCE_STATES_INCONSISTENT")
    return receipt


# RFC 8032 Pure Ed25519; this contract adds strict non-identity prime-order
# point admission for A and R. Use library group operations, not a bespoke
# signature algorithm. The subgroup check also follows libsodium's documented
# (L-1)P + P workaround for older point-validation implementations.
ED25519_L = 2**252 + 27742317777372353535851937790883648493
ED25519_IDENTITY = b"\x01" + bytes(31)


def strict_ed25519_point(point):
    if type(point) is not bytes or len(point) != 32:
        return False
    try:
        if not crypto_core_ed25519_is_valid_point(point):
            return False
        t = crypto_scalarmult_ed25519_noclamp((ED25519_L - 1).to_bytes(32, "little"), point)
        return crypto_core_ed25519_add(t, point) == ED25519_IDENTITY
    except (NaClRuntimeError, ValueError):
        return False


def public_key_bytes(public_key_spki_hex):
    key_fingerprint(public_key_spki_hex)  # fixed DER syntax and encoding
    return bytes.fromhex(public_key_spki_hex)[12:]


def key_fingerprint(public_key_spki_hex):
    need(type(public_key_spki_hex) is str and
         re.fullmatch(r"302a300506032b6570032100[0-9a-f]{64}", public_key_spki_hex),
         "PUBLIC_KEY_ENCODING_INVALID")
    return E.hash_bytes(bytes.fromhex(public_key_spki_hex))


def source_descriptor(record):
    return {k: record["source"][k] for k in SOURCE_FIELDS}


def validate_context(context, expected_scope):
    index = E.context_index(context, expected_scope)
    # This first implementation reuses the bounded B.2 canonical encoder.
    need(len(index) <= 128, "PROVENANCE_CONTEXT_LIMIT")
    return index


def validate_policy(policy, expected_scope, index, expected_policy_digest):
    shape(policy, "policy")
    need(policy["scope"] == expected_scope, "POLICY_SCOPE_MISMATCH")
    computed = digest(POLICY, "policy", without(policy, "policy_digest"))
    need(computed == policy["policy_digest"], "POLICY_DIGEST_MISMATCH")
    need(type(expected_policy_digest) is str and expected_policy_digest == computed, "POLICY_PIN_MISMATCH")
    keys = {}
    for key in policy["keys"]:
        kid = key["key_id"]
        need(kid == key_fingerprint(key["public_key_spki_hex"]), "KEY_FINGERPRINT_MISMATCH")
        need(strict_ed25519_point(public_key_bytes(key["public_key_spki_hex"])), "PUBLIC_KEY_POINT_INVALID")
        need(kid not in keys, "DUPLICATE_POLICY_KEY")
        subject = key["subject"]
        rev = index.get(subject["configuration_revision_id"])
        need(rev is not None and subject["instance_id"] == rev["instance_id"] and
             subject["configuration_digest"] == rev["snapshot_digest"], "POLICY_SUBJECT_INVALID")
        keys[kid] = key
    return keys


def signing_bytes(attestation):
    return E.canonical({"profile": SIGNATURE,
                        "attestation": without(attestation, "signature_hex", "attestation_digest")})


def validate_attestation(attestation, record, expected_scope):
    shape(attestation, "attestation")
    need(attestation["attestation_digest"] == digest(
        ATTESTATION, "attestation", without(attestation, "attestation_digest")), "ATTESTATION_DIGEST_MISMATCH")
    need(attestation["scope"] == expected_scope, "ATTESTATION_SCOPE_MISMATCH")
    need(attestation["record_digest"] == record["record_digest"], "ATTESTATION_RECORD_MISMATCH")


def verify_ed25519(key, message, signature_hex):
    need(strict_ed25519_point(public_key_bytes(key)), "PUBLIC_KEY_POINT_INVALID")
    need(type(signature_hex) is str and re.fullmatch(r"[0-9a-f]{128}", signature_hex), "SIGNATURE_ENCODING_INVALID")
    signature = bytes.fromhex(signature_hex)
    if not strict_ed25519_point(signature[:32]) or int.from_bytes(signature[32:], "little") >= ED25519_L:
        return False
    request = E.canonical({"public_key_spki_hex": key, "message_hex": message.hex(),
                           "signature_hex": signature_hex})
    try:
        result = subprocess.run(["node", str(HERE / "verify_signature.cjs")],
                                input=request, capture_output=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise E.EvidenceError("CRYPTO_BACKEND_UNAVAILABLE") from exc
    need(result.stdout in (b"valid\n", b"invalid\n"), "CRYPTO_BACKEND_INVALID_RESPONSE")
    return result.stdout == b"valid\n"


def bytes_result(commitment, supplied):
    reported_digest = commitment["digest"] if commitment else None
    reported_length = commitment["byte_length"] if commitment else None
    result = {"reported_digest": reported_digest, "reported_byte_length": reported_length,
              "observed_digest": None, "observed_byte_length": None,
              "length_state": "not_reported" if reported_length is None else "not_checked"}
    if supplied is None:
        return {"state": "not_supplied", **result}
    need(type(supplied) is bytes and len(supplied) <= MAX_BYTES, "PAYLOAD_SIZE_OR_TYPE_INVALID")
    observed = E.hash_bytes(supplied)
    result["observed_digest"], result["observed_byte_length"] = observed, len(supplied)
    if commitment is None:
        return {"state": "uncommitted_bytes", **result}
    if reported_length is not None:
        result["length_state"] = "matched" if reported_length == len(supplied) else "mismatch"
    state = ("matched_reported_commitment" if observed == reported_digest and result["length_state"] != "mismatch"
             else "mismatch")
    return {"state": state, **result}


def verify_evidence(record, expected_scope, context, *, policy=None, expected_policy_digest=None,
                    attestation=None, raw_source_bytes=None, artifact_bytes=None):
    """Returns independent local results; never an authoritative acceptance decision."""
    E.validate(record)
    index = validate_context(context, expected_scope)
    binding = E.bind_valid(record, expected_scope, index)
    keys = {}
    if policy is not None:
        keys = validate_policy(policy, expected_scope, index, expected_policy_digest)
    else:
        need(expected_policy_digest is None, "POLICY_PIN_WITHOUT_POLICY")
    signature_state, policy_state, provenance_state = "not_supplied", "not_evaluated", "not_established"
    if attestation is not None:
        validate_attestation(attestation, record, expected_scope)
        key = keys.get(attestation["key_id"])
        if policy is None:
            signature_state, policy_state = "key_unavailable", "not_supplied"
        elif key is None:
            signature_state, policy_state, provenance_state = "key_unavailable", "key_unknown", "rejected"
        else:
            signature_state = ("valid" if verify_ed25519(key["public_key_spki_hex"],
                               signing_bytes(attestation), attestation["signature_hex"]) else "invalid")
            if key["state"] == "revoked":
                policy_state = "key_revoked"
            elif key["source"] != source_descriptor(record):
                policy_state = "source_mismatch"
            elif key["subject"] != record["subject"]:
                policy_state = "subject_mismatch"
            else:
                policy_state = "matched"
            provenance_state = "local_policy_match" if signature_state == "valid" and policy_state == "matched" else "rejected"
    artifact = record["artifact"]
    body = {"version": VERSIONS["receipt"], "meaning": "LOCAL_DOCUMENTARY_VERIFICATION_ONLY",
            "scope": expected_scope, "record_digest": record["record_digest"],
            "context_digest": digest(CONTEXT, "context", context), "context_binding": binding,
            "policy_digest": policy["policy_digest"] if policy is not None else None,
            "attestation_digest": attestation["attestation_digest"] if attestation is not None else None,
            "key_id": attestation["key_id"] if attestation is not None else None,
            "raw_source": bytes_result(record["source"]["raw_commitment"], raw_source_bytes),
            "artifact": bytes_result(artifact["reported_commitment"] if artifact else None, artifact_bytes),
            "signature_state": signature_state, "policy_state": policy_state,
            "provenance_state": provenance_state, "ordering_state": "not_evaluated",
            "review_state": "not_evaluated", "freshness_state": "unknown"}
    receipt = {**body, "receipt_digest": digest(RECEIPT, "receipt", body)}
    shape(receipt, "receipt")
    return receipt


def verify_receipt(receipt, record, expected_scope, context, **kwargs):
    shape(receipt, "receipt")
    expected = verify_evidence(record, expected_scope, context, **kwargs)
    need(E.canonical(receipt) == E.canonical(expected), "RECEIPT_RECOMPUTATION_MISMATCH")
    return expected


def pair_receipt(pair, expected_scope, context, policy, expected_policy_digest):
    need(E.exact(pair, ("record", "attestation")) and pair["attestation"] is not None, "SEQUENCE_PAIR_INVALID")
    return verify_evidence(pair["record"], expected_scope, context, policy=policy,
                           expected_policy_digest=expected_policy_digest, attestation=pair["attestation"])


def classify_sequence(history, incoming, expected_scope, context, policy, expected_policy_digest):
    """A pure bounded replay classifier against the supplied prefix, not a durable fence."""
    need(policy is not None and type(history) is list and len(history) <= MAX_HISTORY, "SEQUENCE_HISTORY_LIMIT_OR_POLICY_MISSING")
    candidate = pair_receipt(incoming, expected_scope, context, policy, expected_policy_digest)
    need(candidate["provenance_state"] == "local_policy_match", "SEQUENCE_PROVENANCE_REQUIRED")
    key_id = candidate["key_id"]
    seen_digests, seen_revisions, source_lineages, lineages = set(), set(), {}, {}
    previous = None

    def admissible(r):
        source = r["source"]
        source_id = source["record_id"]
        source_rev = (source_id, source["record_revision"])
        classification = (source_id, r["kind"], r["observation"]["class"])
        chain = lineages.get(r["evidence_id"], [])
        return (r["record_digest"] not in seen_digests and source_rev not in seen_revisions and
                source_lineages.get(classification, r["evidence_id"]) == r["evidence_id"] and
                E.classify_revision(chain, r, expected_scope, context) == "append_candidate")

    def add(r):
        source = r["source"]
        seen_digests.add(r["record_digest"])
        seen_revisions.add((source["record_id"], source["record_revision"]))
        source_lineages[(source["record_id"], r["kind"], r["observation"]["class"])] = r["evidence_id"]
        lineages.setdefault(r["evidence_id"], []).append(r)

    for position, pair in enumerate(history, start=1):
        checked = pair_receipt(pair, expected_scope, context, policy, expected_policy_digest)
        a, r = pair["attestation"], pair["record"]
        need(checked["provenance_state"] == "local_policy_match" and checked["key_id"] == key_id,
             "SEQUENCE_HISTORY_PROVENANCE_INVALID")
        need(a["sequence"] == position and a["previous_attestation_digest"] == previous, "SEQUENCE_HISTORY_CHAIN_INVALID")
        need(admissible(r), "SEQUENCE_HISTORY_REPLAY_OR_LINEAGE_INVALID")
        add(r)
        previous = a["attestation_digest"]

    a, r = incoming["attestation"], incoming["record"]
    n = a["sequence"]
    if n <= len(history):
        state = "duplicate" if E.canonical(incoming) == E.canonical(history[n - 1]) else "conflict"
    elif n > len(history) + 1:
        state = "gap"
    elif a["previous_attestation_digest"] != previous or not admissible(r):
        state = "conflict"
    else:
        state = "append_candidate"
    body = {"version": VERSIONS["result"], "meaning": "SUPPLIED_HISTORY_CLASSIFICATION_ONLY",
            "scope": expected_scope, "policy_digest": policy["policy_digest"], "key_id": key_id,
            "candidate_attestation_digest": a["attestation_digest"],
            "head_attestation_digest": previous, "head_sequence": len(history), "state": state}
    result = {**body, "result_digest": digest(SEQUENCE, "result", body)}
    shape(result, "result")
    return result
