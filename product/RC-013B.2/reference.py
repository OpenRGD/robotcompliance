#!/usr/bin/env python3
"""Offline reference reader: closed schema, bounded bytes, and documentary context only."""
import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "evidence.schema.json").read_text(encoding="utf-8"))
VERSION = "rc-evidence-envelope-v1"
PROFILE = "RC_EVIDENCE_RECORD_SHA256_V1"
MAX_BYTES, MAX_DEPTH, MAX_NODES, MAX_FIELDS, MAX_ITEMS = 65536, 16, 2048, 32, 128
MAX_SAFE = 9007199254740991
FORBIDDEN = {"__proto__", "constructor", "prototype"}
ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
FIXTURE_SCOPE = {"organization_id": "fixture-org-a", "project_id": "fixture-project-a"}


class EvidenceError(ValueError):
    """Stable rejection code; no untrusted field contents in the exception."""


def need(condition, code):
    if not condition:
        raise EvidenceError(code)


CHECKER = FormatChecker()


@CHECKER.checks("date-time")
def utc_milliseconds(value):
    if not isinstance(value, str):
        return True
    # Explicit field range, independent of Python's ISO parser extensions.
    if not TIME.fullmatch(value) or int(value[11:13]) > 23:
        return False
    try:
        datetime.fromisoformat(value[:-1] + "+00:00")
        return True
    except ValueError:
        return False


Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=CHECKER)


def preflight(text):
    """Bound nesting before Python's JSON parser allocates recursive objects."""
    level, quoted, escaped = 0, False, False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            level += 1
            need(level <= MAX_DEPTH + 1, "JSON_COMPLEXITY_LIMIT")
        elif char in "]}":
            level -= 1
            need(level >= 0, "INVALID_JSON")
    need(not quoted and level == 0, "INVALID_JSON")


def safe_int(token):
    need(token != "-0" and len(token) <= 17, "UNSUPPORTED_NUMBER")
    value = int(token)
    need(-MAX_SAFE <= value <= MAX_SAFE, "UNSUPPORTED_NUMBER")
    return value


def bad_number(_):
    raise EvidenceError("UNSUPPORTED_NUMBER")


def pairs(items):
    need(len(items) <= MAX_FIELDS, "JSON_COMPLEXITY_LIMIT")
    result = {}
    for key, value in items:
        need(key not in FORBIDDEN, "FORBIDDEN_KEY")
        need(key not in result, "DUPLICATE_KEY")
        result[key] = value
    return result


def scalar(value):
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise EvidenceError("INVALID_UNICODE") from exc


def tree_check(value, *, max_nodes=MAX_NODES, max_items=MAX_ITEMS):
    count = 0

    def walk(v, depth):
        nonlocal count
        count += 1
        need(count <= max_nodes and depth <= MAX_DEPTH, "JSON_COMPLEXITY_LIMIT")
        if v is None or type(v) is bool:
            return
        if type(v) is int:
            need(-MAX_SAFE <= v <= MAX_SAFE, "UNSUPPORTED_NUMBER")
        elif type(v) is str:
            scalar(v)
        elif type(v) is list:
            need(len(v) <= max_items, "JSON_COMPLEXITY_LIMIT")
            for child in v:
                walk(child, depth + 1)
        elif type(v) is dict:
            need(len(v) <= MAX_FIELDS, "JSON_COMPLEXITY_LIMIT")
            for key, child in v.items():
                need(type(key) is str, "INVALID_OBJECT")
                scalar(key)
                need(key not in FORBIDDEN, "FORBIDDEN_KEY")
                walk(child, depth + 1)
        else:
            raise EvidenceError("INVALID_OBJECT")
    walk(value, 0)


def parse_raw(raw, *, limit=MAX_BYTES, max_nodes=MAX_NODES, max_items=MAX_ITEMS):
    need(type(raw) is bytes and len(raw) <= limit, "RAW_SIZE_LIMIT")
    need(not raw.startswith(b"\xef\xbb\xbf"), "BOM_UNSUPPORTED")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise EvidenceError("INVALID_UTF8") from exc
    preflight(text)
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_int=safe_int,
                           parse_float=bad_number, parse_constant=bad_number)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise EvidenceError("INVALID_JSON") from exc
    tree_check(value, max_nodes=max_nodes, max_items=max_items)
    return value


def canonical(value):
    tree_check(value)
    # This profile is intentionally restricted to closed ASCII field names.
    def check_keys(v):
        if type(v) is dict:
            for k, child in v.items():
                need(k.isascii(), "INVALID_FIELD_NAME")
                check_keys(child)
        elif type(v) is list:
            for child in v:
                check_keys(child)
    check_keys(value)
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(len(raw) <= MAX_BYTES, "ENCODE_SIZE_LIMIT")
    return raw


def hash_bytes(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def commitment(record_body):
    return hash_bytes(canonical({"profile": PROFILE, "record": record_body}))


def check_text(v):
    if type(v) is str:
        # Keep exact bytes/Unicode; never normalize identifiers or historical text.
        need(v == v.strip(" ") and not CONTROL.search(v), "INVALID_TEXT")
    elif type(v) is dict:
        for x in v.values():
            check_text(x)
    elif type(v) is list:
        for x in v:
            check_text(x)


def validate(record):
    canonical(record)
    try:
        VALIDATOR.validate(record)
    except ValidationError as exc:
        raise EvidenceError("SCHEMA_INVALID") from exc
    check_text(record)
    body = {k: v for k, v in record.items() if k != "record_digest"}
    need(record["record_digest"] == commitment(body), "RECORD_DIGEST_MISMATCH")
    return record


def decode(raw):
    return validate(parse_raw(raw))


def seal(body):
    need(type(body) is dict and "record_digest" not in body, "INVALID_BODY")
    record = {**body, "record_digest": commitment(body)}
    return validate(record)


def exact(value, fields):
    return type(value) is dict and set(value) == set(fields)


def scope_ok(scope):
    return exact(scope, ("organization_id", "project_id")) and all(
        type(x) is str and ID.fullmatch(x) for x in scope.values())


def context_index(context, expected_scope):
    """Caller-supplied documentary context; use context.cjs to validate B.1 first.

    This cannot establish the authenticity of a context or authority of its caller.
    """
    need(scope_ok(expected_scope), "EXPECTED_SCOPE_INVALID")
    need(exact(context, ("version", "meaning", "scope", "revisions")) and
         context["version"] == "rc-evidence-context-v1" and
         context["meaning"] == "LOCAL_DOCUMENTARY_CONTEXT_ONLY",
         "CONTEXT_INVALID")
    need(scope_ok(context["scope"]) and context["scope"] == expected_scope, "CONTEXT_SCOPE_MISMATCH")
    rows = context["revisions"]
    need(type(rows) is list and len(rows) <= 200, "CONTEXT_INVALID")
    index = {}
    for row in rows:
        need(exact(row, ("id", "instance_id", "instance_kind", "observation_class", "snapshot_digest")),
             "CONTEXT_INVALID")
        need(all(type(row[k]) is str and ID.fullmatch(row[k]) for k in ("id", "instance_id")),
             "CONTEXT_INVALID")
        need(type(row["snapshot_digest"]) is str and DIGEST.fullmatch(row["snapshot_digest"]),
             "CONTEXT_INVALID")
        cls, kind = row["observation_class"], row["instance_kind"]
        need(kind in ("physical", "simulated", "unknown") and
             (cls == "declared_instance" or
              (cls == "reported_observation" and kind == "physical") or
              (cls == "simulation" and kind == "simulated")), "CONTEXT_INVALID")
        need(row["id"] not in index, "CONTEXT_INVALID")
        index[row["id"]] = row
    return index


def bind_valid(record, expected_scope, index):
    need(record["scope"] == expected_scope, "SCOPE_MISMATCH")
    subject = record["subject"]
    revision = index.get(subject["configuration_revision_id"])
    need(revision is not None, "CONFIGURATION_REFERENCE_INVALID")
    need(subject["instance_id"] == revision["instance_id"], "INSTANCE_MISMATCH")
    need(subject["configuration_digest"] == revision["snapshot_digest"], "CONFIGURATION_DIGEST_MISMATCH")
    cls = record["observation"]["class"]
    need(cls == "assertion" or
         (cls == revision["observation_class"] and cls in ("reported_observation", "simulation")),
         "OBSERVATION_CLASS_MISMATCH")
    return "DOCUMENTARY_CONTEXT_MATCH_ONLY"


def bind(record, expected_scope, context):
    return bind_valid(validate(record), expected_scope, context_index(context, expected_scope))


def lineage_key(record):
    src = record["source"]
    return (record["scope"], record["evidence_id"], record["subject"], record["kind"],
            record["observation"]["class"],
            tuple(src[k] for k in ("kind", "namespace", "generation", "producer_id", "record_id")))


def classify_revision(history, incoming, expected_scope, context):
    """Pure per-lineage classification; does not mutate or persist any state."""
    index = context_index(context, expected_scope)
    need(type(history) is list and len(history) <= MAX_ITEMS, "HISTORY_LIMIT")
    previous = None
    for position, record in enumerate(history, start=1):
        bind_valid(validate(record), expected_scope, index)
        need(record["revision"] == position, "HISTORY_SEQUENCE_INVALID")
        if previous is not None:
            need(lineage_key(record) == lineage_key(previous), "HISTORY_LINEAGE_MISMATCH")
            need(record["previous_revision_digest"] == previous["record_digest"], "HISTORY_PREDECESSOR_MISMATCH")
        previous = record
    bind_valid(validate(incoming), expected_scope, index)
    if previous is not None and lineage_key(incoming) != lineage_key(previous):
        return "conflict"
    n = incoming["revision"]
    if n <= len(history):
        return "duplicate" if canonical(incoming) == canonical(history[n - 1]) else "conflict"
    if n != len(history) + 1:
        return "conflict"
    if incoming["previous_revision_digest"] != (previous["record_digest"] if previous else None):
        return "conflict"
    return "append_candidate"


def fixture_records():
    bodies = json.loads((HERE / "fixture-bodies.json").read_text(encoding="utf-8"))
    records = [seal(body) for body in bodies]
    correction = {k: v for k, v in records[0].items() if k != "record_digest"}
    correction.update(revision=2, previous_revision_digest=records[0]["record_digest"],
                      notes="Corrected synthetic description; still unverified.")
    return records + [seal(correction)]


def read_bounded(path, limit):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    need(len(raw) <= limit, "RAW_SIZE_LIMIT")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("validate", help="structural and internal digest check only")
    check.add_argument("file", type=Path)
    fixtures = commands.add_parser("fixtures", help="synthetic deterministic fixture vectors")
    fixtures.add_argument("--context", type=Path, required=True)
    fixtures.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "validate":
        r = decode(read_bounded(args.file, MAX_BYTES))
        print(json.dumps({"status": "PASS", "meaning": "STRUCTURAL_AND_INTERNAL_DIGEST_ONLY",
                          "record_digest": r["record_digest"]}))
        return
    context = parse_raw(read_bounded(args.context, 262144), limit=262144,
                        max_nodes=4096, max_items=256)
    records = fixture_records()
    for r in records:
        bind(r, FIXTURE_SCOPE, context)
    need(classify_revision([records[0]], records[-1], FIXTURE_SCOPE, context) == "append_candidate",
         "FIXTURE_LINEAGE_INVALID")
    report = {"version": "rc-evidence-vector-receipt-v1", "status": "PASS",
              "meaning": "SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",
              "scope": FIXTURE_SCOPE,
              "vectors": [{"canonical": canonical(r).decode("utf-8"),
                           "record_digest": r["record_digest"]} for r in records]}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write("\n")
    print("RC-013B.2 PYTHON VECTORS", json.dumps({"status": "PASS", "vectors": len(records),
          "digests": [r["record_digest"] for r in records]}))


if __name__ == "__main__":
    main()
