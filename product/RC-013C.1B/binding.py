#!/usr/bin/env python3
"""C.1B local retained documentary binding comparison, never source access."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("rc_c1_local_adapter", HERE.parent / "RC-013C.1" / "adapter.py")
A = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(A)
E = A.E
need = E.need
FIELDS = ("scope", "request", "selection", "source_link", "descriptor_digest")


def project_bound_reference(workspace_raw, scope, request, selection, raw_reference, owner_schema_bytes,
                            *, expected_binding):
    """Reuse C.1A with a separately retained exact documentary comparison.

    expected_binding is an in-process caller input, not a wire contract, grant,
    issuer receipt, current-authority proof or permission to retrieve data.
    The caller must independently retain it. Never construct it from the
    received reference or silently select a replacement configuration.
    """
    need(E.exact(expected_binding, FIELDS), "NATIVE_RETAINED_BINDING_INVALID")
    expected = E.parse_raw(E.canonical(expected_binding))
    E.check_text(expected)
    need(type(expected["source_link"]) is dict and
         type(expected["descriptor_digest"]) is str and
         E.DIGEST.fullmatch(expected["descriptor_digest"]), "NATIVE_RETAINED_BINDING_INVALID")
    for field, supplied in (("scope", scope), ("request", request), ("selection", selection)):
        need(E.canonical(expected[field]) == E.canonical(supplied), "NATIVE_RETAINED_BINDING_MISMATCH")
    # The exact B.1 source link is compared inside the existing validated
    # workspace view. No new identity resolver, record type or digest domain.
    return A.project_reference(workspace_raw, expected["scope"], expected["request"], expected["selection"],
        raw_reference, owner_schema_bytes,
        expected_descriptor_digest=expected["descriptor_digest"], expected_source_link=expected["source_link"])
