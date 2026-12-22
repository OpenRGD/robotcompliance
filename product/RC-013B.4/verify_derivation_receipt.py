#!/usr/bin/env python3
"""Verify the synthetic Node derivation receipt shape and digest, not live custody."""
import sys
import reference as V

def main():
    if len(sys.argv) != 2:
        raise SystemExit("USAGE: verify_derivation_receipt.py <synthetic receipt>")
    report = V.E.parse_raw(V.E.read_bounded(sys.argv[1], V.E.MAX_BYTES))
    assert report["status"] == "PASS"
    receipt = report["receipt"]
    V.shape(receipt, "derivation_receipt")
    assert receipt["receipt_digest"] == V.digest(
        "RC_DERIVATION_BUNDLE_RECEIPT_SHA256_V1", "receipt", V.without(receipt, "receipt_digest"))
    assert receipt["custody_state"] == "not_established"
    print("RC-013B.4 DERIVATION RECEIPT", V.E.canonical({
        "status": "PASS", "shape_and_digest_only": True, "receipt_digest": receipt["receipt_digest"]}).decode())

if __name__ == "__main__":
    main()
