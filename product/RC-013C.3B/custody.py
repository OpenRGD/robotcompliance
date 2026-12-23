#!/usr/bin/env python3
"""Read-only local collection and inspection of S2R originals. Standard library only."""
import argparse
import hashlib
import json
import os
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath

MAX_FILE = 256 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_FILES = 1024
MAX_REPORT = 65536
MAX_INDEX = 512 * 1024
HEX = re.compile(r"[0-9a-f]{64}")
COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,127}")
INDEX = "RC-C3B-custody.json"
PROFILE = "S2R_ORIGINAL_CANDIDATE_CUSTODY_ONLY"


class CustodyError(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise CustodyError(code)


def component(s):
    need(type(s) is str and COMPONENT.fullmatch(s) is not None and
         not s.endswith((".", " ")) and s.split(".")[0].upper() not in
         {"CON", "PRN", "AUX", "NUL", *("COM"+str(i) for i in range(1,10)), *("LPT"+str(i) for i in range(1,10))},
         "UNSUPPORTED_PATH_COMPONENT")
    return s


def member_name(s):
    need(type(s) is str and len(s) <= 512 and "\\" not in s, "UNSUPPORTED_MEMBER_NAME")
    parts = s.split("/")
    need(1 <= len(parts) <= 24, "UNSUPPORTED_MEMBER_NAME")
    for p in parts:
        component(p)
    return s


def plain_stat(path, directory=False):
    st = path.lstat()
    need(not getattr(st, "st_file_attributes", 0) & 0x400 and
         (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)),
         "LINK_REPARSE_OR_SPECIAL_FILE")
    return st


def fingerprint(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def unique_pairs(items):
    result = {}
    for k,v in items:
        need(k not in result, "DUPLICATE_JSON_KEY")
        result[k] = v
    return result


def decode(raw, limit):
    need(type(raw) is bytes and 0 < len(raw) <= limit, "JSON_SIZE_LIMIT")
    try:
        return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_pairs,
                          parse_constant=lambda _: need(False,"NONFINITE_NUMBER"))
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise CustodyError("INVALID_JSON") from exc


def report_fields(raw):
    r = decode(raw, MAX_REPORT)
    need(type(r) is dict and r.get("schema") == "s2r.workcell.acceptance.v1" and
         r.get("milestone") == "S2R-01B.5", "UNSUPPORTED_REPORT")
    need(r.get("physical_admission") == "HOLD" and r.get("calibrated_twin") is False,
         "UNSUPPORTED_REPORT_SCOPE")
    for k in ("runner_sha256", "manifest_sha256"):
        need(type(r.get(k)) is str and HEX.fullmatch(r[k]), "INVALID_DECLARED_COMMITMENT")
    layers = r.get("persistent_composed_layers")
    need(type(layers) is list and 0 < len(layers) <= 128, "INVALID_REPORTED_LAYER_LIST")
    for name in layers:
        member_name(name)
    need(len(set(layers)) == len(layers), "DUPLICATE_REPORTED_LAYER")
    return r


def inventory(root, report, directories, archives):
    report = component(report)
    directories = [component(d) for d in directories]
    archives = [component(a) for a in archives]
    need(len(directories) == 3 and all(a.lower().endswith(".zip") for a in archives), "INVALID_SELECTION")
    selected = [report, *directories, *archives, INDEX]
    need(len(set(s.casefold() for s in selected)) == len(selected), "COLLIDING_SELECTION")
    rows, missing, total = {}, [], 0
    folded = {INDEX.casefold()}
    seen = {INDEX.casefold()}

    def add(path, relative):
        nonlocal total
        member_name(relative)
        need(relative.casefold() not in folded, "COLLIDING_MEMBER")
        folded.add(relative.casefold())
        st = plain_stat(path)
        total += st.st_size
        need(st.st_size <= MAX_FILE and total <= MAX_TOTAL and len(rows) < MAX_FILES,
             "CAPTURE_BOUND_EXCEEDED")
        rows[relative] = (path, fingerprint(st))

    def walk(path, relative):
        plain_stat(path, directory=True)
        for child in sorted(path.iterdir(), key=lambda p:p.name):
            name = member_name(relative+"/"+component(child.name))
            key = name.casefold()
            need(key not in seen, "COLLIDING_MEMBER")
            seen.add(key)
            st = child.lstat()
            if stat.S_ISDIR(st.st_mode):
                walk(child,name)
            else:
                add(child,name)

    add(root/report, report)
    for d in directories:
        path = root/d
        if not os.path.lexists(path):
            missing.append(d)
            continue
        walk(path,d)
    for name in archives:
        path = root/name
        if not os.path.lexists(path):
            missing.append(name)
        else:
            add(path,name)
    return rows, sorted(missing)


def summary(report, rows, report_pin):
    r = report_fields(report)
    indexed = {row["path"]: row for row in rows}
    states = {}
    for kind in ("runner","manifest"):
        digest = r[kind+"_sha256"]
        # Match bytes only; do not infer a manifest filename or execute a runner.
        matches = sorted(row["path"] for row in rows if row["sha256"] == digest)
        states[kind] = {"reported_sha256":digest,"matching_paths":matches,
                        "state":"matched_supplied_bytes" if matches else "not_matched"}
    absent = sorted(p for p in r["persistent_composed_layers"] if p not in indexed)
    observed = hashlib.sha256(report).hexdigest()
    need(report_pin is None or observed == report_pin, "RETAINED_REPORT_PIN_MISMATCH")
    return {"report_sha256":observed,
            "report_prior_pin_state":"matched" if report_pin is not None else "not_supplied",
            "runner":states["runner"],"manifest":states["manifest"],
            "reported_layers_present":len(r["persistent_composed_layers"])-len(absent),
            "reported_layers_missing":absent,
            "manifest_dependency_closure":"not_evaluated",
            "originality":"operator_supplied_not_authenticated",
            "simulation_reproduction":"not_executed","physical_admission":"hold",
            "owner_admission":"hold"}


def stream_digest(source, dest=None, expected_size=None):
    h = hashlib.sha256()
    total = 0
    while True:
        chunk = source.read(1024*1024)
        if not chunk:
            break
        total += len(chunk)
        need(total <= MAX_FILE and (expected_size is None or total <= expected_size), "FILE_SIZE_LIMIT")
        h.update(chunk)
        if dest is not None:
            dest.write(chunk)
    need(expected_size is None or total == expected_size, "SOURCE_SIZE_CHANGED")
    return h.hexdigest(), total


def capture(root, report, directories, archives, out, report_pin=None):
    root, out = Path(root), Path(out)
    plain_stat(root,directory=True)
    root = root.resolve(strict=True)
    plain_stat(out.parent,directory=True)
    out = out.parent.resolve(strict=True)/out.name
    need(report_pin is None or type(report_pin) is str and HEX.fullmatch(report_pin),
         "INVALID_RETAINED_REPORT_PIN")
    # Explicit selection only. No path inside the report is followed.
    rows, missing = inventory(root,report,directories,archives)
    need(out not in {p.resolve() for p,_ in rows.values()}, "OUTPUT_IS_SOURCE")
    need(not any(out.is_relative_to(root/d) for d in directories), "OUTPUT_INSIDE_SOURCE")
    need(out.name.casefold() not in {n.casefold() for n in [report,*archives,INDEX]}, "OUTPUT_IS_SOURCE")
    original, fp = rows[report]
    need(fp[2] <= MAX_REPORT, "REPORT_SIZE_LIMIT")
    raw = original.read_bytes()
    report_fields(raw)
    need(fingerprint(plain_stat(original)) == fp, "SOURCE_CHANGED")
    if report_pin is not None:
        need(hashlib.sha256(raw).hexdigest() == report_pin, "RETAINED_REPORT_PIN_MISMATCH")
    created = False
    try:
        with out.open("xb") as file:
            created = True
            records = []
            with zipfile.ZipFile(file,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
                for name,(path,initial) in sorted(rows.items()):
                    need(fingerprint(plain_stat(path)) == initial, "SOURCE_CHANGED")
                    info = zipfile.ZipInfo(name)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    with path.open("rb") as src, z.open(info,"w") as dst:
                        digest, size = stream_digest(src,dst,initial[2])
                    need(fingerprint(plain_stat(path)) == initial, "SOURCE_CHANGED")
                    if name == report:
                        need(digest == hashlib.sha256(raw).hexdigest(), "REPORT_CHANGED")
                    records.append({"path":name,"bytes":size,"sha256":digest})
                current,current_missing = inventory(root,report,directories,archives)
                need(current == rows and current_missing == missing, "SOURCE_SET_CHANGED")
                receipt = {"meaning":PROFILE,"report_path":report,"directories":directories,"archives":archives,
                           "missing_selected_inputs":missing,"files":records,
                           "summary":summary(raw,records,report_pin)}
                z.writestr(INDEX,json.dumps(receipt,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())
        # Re-read the actual package, not just the in-memory inventory.
        inspected = inspect(out,report_pin=report_pin)
        need(inspected == receipt, "CAPTURE_INSPECTION_MISMATCH")
        return inspected
    except BaseException:
        if created:
            out.unlink(missing_ok=True)
        raise


def inspect(path,report_pin=None):
    path = Path(path)
    st = plain_stat(path)
    need(st.st_size <= MAX_TOTAL+MAX_INDEX+4*1024*1024, "ARCHIVE_SIZE_LIMIT")
    try:
        with zipfile.ZipFile(path,"r") as z:
            infos = z.infolist()
            need(1 < len(infos) <= MAX_FILES+1, "ARCHIVE_MEMBER_LIMIT")
            names,folded,total = {},set(),0
            for i in infos:
                name = member_name(i.filename)
                mode = i.external_attr >> 16
                need(not i.is_dir() and not stat.S_ISLNK(mode) and
                     (stat.S_IFMT(mode) in (0,stat.S_IFREG)) and
                     not i.flag_bits & 1 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),
                     "UNSUPPORTED_ARCHIVE_MEMBER")
                need(name.casefold() not in folded, "COLLIDING_MEMBER")
                folded.add(name.casefold())
                names[name] = i
                total += i.file_size
                need(i.file_size <= (MAX_INDEX if name==INDEX else MAX_FILE) and
                     total <= MAX_TOTAL+MAX_INDEX, "ARCHIVE_EXPANSION_LIMIT")
            need(INDEX in names, "MISSING_CAPTURE_INDEX")
            with z.open(names[INDEX]) as f:
                receipt = decode(f.read(MAX_INDEX+1),MAX_INDEX)
            need(type(receipt) is dict and set(receipt)=={"meaning","report_path","directories","archives","missing_selected_inputs","files","summary"} and
                 receipt["meaning"]==PROFILE, "INVALID_CAPTURE_INDEX")
            report = component(receipt["report_path"])
            dirs,archives = receipt["directories"],receipt["archives"]
            need(type(dirs) is list and len(dirs)==3 and type(archives) is list, "INVALID_SELECTION")
            for item in [*dirs,*archives]:
                component(item)
            selected = [report,*dirs,*archives,INDEX]
            need(len(set(s.casefold() for s in selected))==len(selected) and all(a.lower().endswith(".zip") for a in archives),
                 "COLLIDING_SELECTION")
            missing = receipt["missing_selected_inputs"]
            need(type(missing) is list and all(type(n) is str and n in dirs+archives for n in missing) and
                 missing==sorted(set(missing)), "INVALID_MISSING_INPUTS")
            records=receipt["files"]
            need(type(records) is list and len(records)==len(infos)-1, "CAPTURE_INVENTORY_MISMATCH")
            expected_names=set(names)-{INDEX}
            observed_rows=[]
            for row in records:
                need(type(row) is dict and set(row)=={"path","bytes","sha256"}, "INVALID_CAPTURE_ROW")
                n=member_name(row["path"])
                need(n in expected_names and (n==report or n in archives or n.split("/")[0] in dirs and "/" in n) and
                     type(row["bytes"]) is int and row["bytes"]==names[n].file_size and
                     type(row["sha256"]) is str and HEX.fullmatch(row["sha256"]), "CAPTURE_INVENTORY_MISMATCH")
                expected_names.remove(n)
                with z.open(names[n]) as f:
                    digest,size=stream_digest(f,expected_size=row["bytes"])
                need(digest==row["sha256"], "CAPTURE_MEMBER_DIGEST_MISMATCH")
                observed_rows.append(row)
            need(not expected_names and [r["path"] for r in records]==sorted(r["path"] for r in records),
                 "CAPTURE_INVENTORY_MISMATCH")
            need(report in names and names[report].file_size <= MAX_REPORT, "MISSING_OR_OVERSIZED_REPORT")
            need(not any(n in names or any(k.startswith(n+"/") for k in names) for n in missing),
                 "CONTRADICTORY_MISSING_INPUT")
            with z.open(names[report]) as f:
                raw=f.read(MAX_REPORT+1)
            # A prior pin must come from the caller, not from the untrusted index.
            computed=summary(raw,observed_rows,report_pin)
            claimed=receipt["summary"]
            need(type(claimed) is dict and set(claimed)==set(computed), "INVALID_CAPTURE_SUMMARY")
            claimed_pin=claimed["report_prior_pin_state"]
            need(claimed_pin in ("matched","not_supplied"),"INVALID_CAPTURE_SUMMARY")
            comparable={**computed,"report_prior_pin_state":claimed_pin}
            need(comparable==claimed,"CAPTURE_SUMMARY_MISMATCH")
            return {**receipt,"summary":computed}
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as exc:
        raise CustodyError("INVALID_ARCHIVE") from exc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    c=sub.add_parser("capture")
    c.add_argument("--root",type=Path,default=Path.home()/"Downloads")
    c.add_argument("--report",required=True)
    for field in ("base-dir","nominal-dir","workcell-dir"):
        c.add_argument("--"+field,required=True)
    c.add_argument("--archive",action="append",default=[])
    c.add_argument("--out",type=Path,required=True)
    c.add_argument("--expected-report-sha256")
    i=sub.add_parser("inspect")
    i.add_argument("--archive",type=Path,required=True)
    i.add_argument("--expected-report-sha256")
    a=parser.parse_args()
    if a.command=="capture":
        result=capture(a.root,a.report,[a.base_dir,a.nominal_dir,a.workcell_dir],a.archive,a.out,a.expected_report_sha256)
        archive=a.out
    else:
        result=inspect(a.archive,a.expected_report_sha256)
        archive=a.archive
    with archive.open("rb") as f:
        # Archive may exceed per-member cap, so use a separate streaming hash.
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    print(json.dumps({"archive_sha256":digest,"captured_files":len(result["files"]),
                      "missing_selected_inputs":result["missing_selected_inputs"],
                      "summary":result["summary"]},indent=2))


if __name__=="__main__":
    try:
        main()
    except (CustodyError,OSError) as exc:
        raise SystemExit("CUSTODY HOLD: "+str(exc))
