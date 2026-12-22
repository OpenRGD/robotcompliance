#!/usr/bin/env python3
"""Generate public synthetic B.4 interoperability vectors, without private keys."""
import argparse
from pathlib import Path
import reference as V
import fixture_support as F

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    context = F.context()
    r1 = F.make_record()
    policy = F.make_policy(r1)
    pin = policy["policy_digest"]
    p1 = F.pair(r1)
    r2 = F.correction(r1)
    p2 = F.pair(r2, 2, p1["attestation"]["attestation_digest"])
    def verify(p, **kwargs):
        return V.verify_evidence(p["record"], F.SCOPE, context, policy=policy,
                                 expected_policy_digest=pin, attestation=p["attestation"], **kwargs)
    verified = verify(p1, raw_source_bytes=F.RAW, artifact_bytes=F.ARTIFACT)
    mismatched = verify(p1, raw_source_bytes=b"wrong synthetic source", artifact_bytes=F.ARTIFACT)
    missing = verify(p2)
    assert verified["provenance_state"] == "local_policy_match"
    assert verified["raw_source"]["state"] == "matched_reported_commitment"
    assert mismatched["raw_source"]["state"] == "mismatch" and mismatched["signature_state"] == "valid"
    assert missing["artifact"]["state"] == "not_supplied"
    sequence = V.classify_sequence([p1], p2, F.SCOPE, context, policy, pin)
    assert sequence["state"] == "append_candidate"
    result = {"version": "rc-provenance-synthetic-vectors-v1", "status": "PASS",
              "meaning": "SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",
              "scope": F.SCOPE, "context": context, "policy": policy, "policy_pin": pin,
              "pairs": [p1, p2], "raw_source_hex": F.RAW.hex(), "artifact_hex": F.ARTIFACT.hex(),
              "wrong_source_hex": b"wrong synthetic source".hex(),
              "receipts": [verified, mismatched, missing], "sequence": sequence}
    with args.out.open("xb") as f:
        f.write(V.E.canonical(result))
    print("RC-013B.4 PYTHON VECTORS", V.E.canonical({"status": "PASS", "signed_records": 2,
          "verification_receipts": 3, "sequence_results": 1, "policy_digest": pin,
          "attestation_digests": [p["attestation"]["attestation_digest"] for p in (p1, p2)]}).decode("utf-8"))

if __name__ == "__main__":
    main()
