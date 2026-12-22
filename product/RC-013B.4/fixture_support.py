"""Synthetic fixtures; never real credentials, original industrial bytes or owner admission."""
import copy
import json
import subprocess
from pathlib import Path
import reference as V

E = V.E
HERE = Path(__file__).resolve().parent
SCOPE = E.FIXTURE_SCOPE
RAW = b"synthetic source event: fixture-001\n"
ARTIFACT = b"synthetic test result; no physical observation\n"


def context():
    out = subprocess.run(["node", str(HERE.parent / "RC-013B.2" / "context.cjs"),
                          str(HERE.parent / "RC-013B.1B" / "fixture.json"),
                          str(HERE.parent / "RC-013B.1C" / "fixture.json"),
                          SCOPE["organization_id"], SCOPE["project_id"]],
                         check=True, capture_output=True, timeout=30)
    return E.parse_raw(out.stdout, limit=262144, max_nodes=4096, max_items=256)


def sign_fixture(message, selector="fixture-a"):
    result = subprocess.run(["node", str(HERE / "test_keys.cjs"), selector],
                            input=message, check=True, capture_output=True, timeout=10)
    return json.loads(result.stdout)


def commit_bytes(raw, length=True):
    return {"profile": "RC_RAW_BYTES_SHA256_V1", "digest": E.hash_bytes(raw),
            "byte_length": len(raw) if length else None}


def make_record():
    original = E.fixture_records()[1]
    body = copy.deepcopy(V.without(original, "record_digest"))
    body["source"]["raw_commitment"] = commit_bytes(RAW)
    body["artifact"] = {"reference": "Synthetic artifact", "media_type": "text/plain",
                        "reported_commitment": commit_bytes(ARTIFACT)}
    return E.seal(body)


def change_record(record, change):
    body = copy.deepcopy(V.without(record, "record_digest"))
    change(body)
    return E.seal(body)


def correction(record):
    def edit(x):
        x["revision"] += 1
        x["previous_revision_digest"] = record["record_digest"]
        x["notes"] = "Synthetic correction; original assertion remains unverified."
        x["source"]["record_revision"] = "reported-rev-" + str(x["revision"])
    return change_record(record, edit)


def seal_policy(body):
    return {**body, "policy_digest": V.digest(V.POLICY, "policy", body)}


def make_policy(record, selector="fixture-a"):
    public = sign_fixture(b"", selector)["public_key_spki_hex"]
    entry = {"key_id": V.key_fingerprint(public), "public_key_spki_hex": public,
             "purpose": "evidence_attestation", "state": "active",
             "source": V.source_descriptor(record), "subject": record["subject"]}
    return seal_policy({"version": V.VERSIONS["policy"], "meaning": "CALLER_PINNED_LOCAL_POLICY_ONLY",
                        "scope": SCOPE, "policy_id": "fixture-local-policy", "revision": 1, "keys": [entry]})


def change_policy(policy, change):
    body = copy.deepcopy(V.without(policy, "policy_digest"))
    change(body)
    return seal_policy(body)


def seal_attestation(body):
    return {**body, "attestation_digest": V.digest(V.ATTESTATION, "attestation", body)}


def attest(record, sequence=1, previous=None, selector="fixture-a", change=None, domain=None):
    key = sign_fixture(b"", selector)["public_key_spki_hex"]
    body = {"version": V.VERSIONS["attestation"], "meaning": "SIGNED_DOCUMENTARY_RECORD_CLAIM_ONLY",
            "scope": copy.deepcopy(record["scope"]), "record_digest": record["record_digest"], "key_id": V.key_fingerprint(key),
            "sequence": sequence, "previous_attestation_digest": previous}
    if change:
        change(body)
    msg = V.signing_bytes(body) if domain is None else E.canonical({"profile": domain, "attestation": body})
    signature = sign_fixture(msg, selector)["signature_hex"]
    return seal_attestation({**body, "signature_hex": signature})


def change_attestation(attestation, change):
    body = copy.deepcopy(V.without(attestation, "attestation_digest"))
    change(body)
    return seal_attestation(body)


def pair(record, sequence=1, previous=None, **kwargs):
    return {"record": record, "attestation": attest(record, sequence, previous, **kwargs)}
