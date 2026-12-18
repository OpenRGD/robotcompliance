#!/usr/bin/env python3
"""Offline, evidence-bound intake. Outputs research candidates only."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 10000
MAX_CELLS = 64
MAX_CELL = 32768
MAX_JSON = 8 * 1024 * 1024
BASELINE = {
    "research/standards/RC-003A/standards-registry.json": "8b8c5acf544f3f62f078a7122a454f175ebf9d05",
    "research/standards/RC-003B/oj-evidence.json": "f228e8d9d72eb5e893749de0ea93d9e76d2c053d",
}
MR = "2023/1230"
MD = "2006/42/EC"
ANNOUNCED = "2026-12-31"
ACT = re.compile(r"20[0-9]{2}/[1-9][0-9]{0,5}")
HEX = re.compile(r"[0-9a-f]{64}")
REF = re.compile(r"EN(?: ISO/IEC| ISO| IEC)? [0-9]+(?:[-.][0-9]+)*(?::[0-9]{4})(?:/[A-Z][A-Z0-9]*:[0-9]{4})?")
SOURCE_KINDS = {"OJ_ACT", "PRELIMINARY", "SYNTHETIC"}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def clean(text):
    # No edition/year/amendment equivalence, no punctuation or prefix rewriting.
    return " ".join(text.split())

def day(text):
    need(type(text) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}", text), "date format")
    return date.fromisoformat(text)

def read_bounded(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    need(len(data) <= limit, "input exceeds size limit")
    return data

def unique_json(data):
    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, "duplicate JSON key")
            out[k] = v
        return out
    def invalid(value):
        raise ValueError("nonfinite JSON value")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)

def exact_keys(obj, keys, label):
    need(isinstance(obj, dict) and set(obj) == set(keys), label + " fields")

def positive(value, label, upper=MAX_ROWS):
    need(type(value) is int and 1 <= value <= upper, label)
    return value

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def load_baseline(root=ROOT):
    data = []
    for path, digest in BASELINE.items():
        raw = read_bounded(root / path, MAX_JSON)
        need(git_blob(raw) == digest, "baseline changed: " + path)
        data.append(unique_json(raw))
    registry, oj = data
    need(len(registry["records"]) == 34 and len(oj["citations"]) == 15, "unexpected baseline counts")
    need(len(oj["edition_screening"]) == 34 and oj["new_standard_candidate"]["id"] == "RC-STD-035", "screening baseline")
    need(all(r["legal_act"] == MD for r in oj["citations"]), "MD baseline only")
    need(oj["mr_transition"]["actual_oj_publication_date"] is None, "new source requires new baseline review")
    return registry, oj

class Tables(HTMLParser):
    """Preserve direct table cells; nested/merged layouts require explicit review."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.stack = []
        self.rows = 0
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
            return
        if self.hidden:
            return
        if tag == "table":
            if self.stack:
                parent = self.stack[-1]
                if parent["row"] is not None:
                    parent["row"]["complex"] = True
            need(len(self.tables) < 500 and len(self.stack) < 8, "too many nested tables")
            table = {"table": len(self.tables)+1, "rows": []}
            self.tables.append(table)
            self.stack.append({"table":table, "row":None, "cell":None, "parts":[]})
        elif self.stack:
            ctx = self.stack[-1]
            if tag == "tr":
                need(ctx["row"] is None and ctx["cell"] is None, "malformed table row")
                self.rows += 1
                need(self.rows <= MAX_ROWS, "too many rows")
                ctx["row"] = {"row":len(ctx["table"]["rows"])+1, "complex":False, "cells":[]}
            elif tag in ("td", "th"):
                need(ctx["row"] is not None and ctx["cell"] is None, "malformed table cell")
                a = dict(attrs)
                rowspan, colspan = a.get("rowspan", "1"), a.get("colspan", "1")
                if rowspan != "1" or colspan != "1":
                    ctx["row"]["complex"] = True
                need(len(ctx["row"]["cells"]) < MAX_CELLS, "too many cells")
                ctx["cell"] = {"tag":tag, "rowspan":rowspan, "colspan":colspan}
                ctx["parts"] = []
            elif ctx["cell"] is not None and tag in ("br", "p", "div", "li"):
                ctx["parts"].append(" ")

    def handle_data(self, data):
        if not self.hidden and self.stack and self.stack[-1]["cell"] is not None:
            self.stack[-1]["parts"].append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden-1)
            return
        if self.hidden or not self.stack:
            return
        ctx = self.stack[-1]
        if tag in ("td", "th"):
            need(ctx["cell"] is not None and ctx["cell"]["tag"] == tag, "unbalanced cell")
            value = clean("".join(ctx["parts"]))
            need(len(value) <= MAX_CELL, "cell too long")
            ctx["cell"]["text"] = value
            ctx["row"]["cells"].append(ctx["cell"])
            ctx["cell"] = None
            ctx["parts"] = []
        elif tag == "tr":
            need(ctx["row"] is not None and ctx["cell"] is None, "unbalanced row")
            ctx["table"]["rows"].append(ctx["row"])
            ctx["row"] = None
        elif tag == "table":
            need(ctx["row"] is None and ctx["cell"] is None, "unbalanced table")
            self.stack.pop()
        elif ctx["cell"] is not None and tag in ("p", "div", "li"):
            ctx["parts"].append(" ")

def scan(raw):
    need(len(raw) <= MAX_BYTES, "source too large")
    need(b"\x00" not in raw, "expected UTF-8 HTML, not PDF/binary")
    parser = Tables()
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    need(not parser.stack and not parser.hidden, "unclosed source markup")
    need(bool(parser.tables), "no HTML table found; actual source layout requires adaptation")
    for t in parser.tables:
        for r in t["rows"]:
            r["sha256"] = sha(canonical(r))
    return {"schema":"rc-oj-table-inventory-v1", "source_sha256":sha(raw), "tables":parser.tables}

def source_contract(s, raw):
    exact_keys(s, ("kind","url","act","celex","legal_base","publication_date","effective_date","observed_on","sha256"), "source")
    need(s["kind"] in SOURCE_KINDS and s["legal_base"] == MR, "wrong source kind or legal base")
    need(type(s["sha256"]) is str and HEX.fullmatch(s["sha256"]) and s["sha256"] == sha(raw), "source digest mismatch")
    observed = day(s["observed_on"])
    p = urlsplit(s["url"])
    need(p.scheme == "https" and not p.query and not p.fragment, "exact HTTPS source URL required")
    if s["kind"] == "OJ_ACT":
        need(type(s["act"]) is str and ACT.fullmatch(s["act"]), "decision identifier required")
        year, num = s["act"].split("/")
        need(s["celex"] == f"3{year}D{int(num):04d}", "CELEX mismatch")
        need(p.netloc == "eur-lex.europa.eu" and p.path == f"/eli/dec_impl/{year}/{num}/oj/eng", "exact Official Journal ELI required")
        published = day(s["publication_date"])
        need(day("2026-12-16") <= published <= observed, "publication chronology")
        if s["effective_date"] is not None:
            day(s["effective_date"])
        state = "DECLARED_OJ_SOURCE_REVIEW_PENDING"
    elif s["kind"] == "PRELIMINARY":
        need(p.netloc == "single-market-economy.ec.europa.eu" and p.path.startswith("/document/download/"), "preliminary Commission source only")
        need(all(s[k] is None for k in ("act","celex","publication_date","effective_date")), "preliminary cannot assert OJ identity/dates")
        state = "PRELIMINARY_ONLY"
    else:
        need(p.netloc == "example.invalid" and p.path == "/synthetic-oj", "synthetic origin")
        need(all(s[k] is None for k in ("act","celex","publication_date","effective_date")), "synthetic identity must be empty")
        state = "SYNTHETIC_ONLY"
    return state

def intake(raw, config, root=ROOT):
    exact_keys(config, ("schema","source","tables"), "intake")
    need(config["schema"] == "rc-oj-intake-v1", "schema version")
    source = config["source"]
    state = source_contract(source, raw)
    inventory = scan(raw)
    tables = inventory["tables"]
    need(isinstance(config["tables"], list) and 0 < len(config["tables"]) <= len(tables), "mapped tables")
    result, used = [], set()
    for m in config["tables"]:
        exact_keys(m, ("table","annex","expected_rows","reference_col","number_col","restriction_col","coverage_col","skips"), "table mapping")
        n = positive(m["table"],"table index",len(tables))
        need(n not in used, "duplicate table mapping")
        used.add(n)
        need(type(m["annex"]) is str and 0 < len(m["annex"].strip()) <= 200, "annex locator")
        actual = tables[n-1]["rows"]
        need(type(m["expected_rows"]) is int and m["expected_rows"] == len(actual), "table row count drift")
        refcol = positive(m["reference_col"],"reference column",MAX_CELLS)
        cols = [refcol]
        for k in ("number_col","restriction_col","coverage_col"):
            if m[k] is not None:
                cols.append(positive(m[k],k,MAX_CELLS))
        need(len(cols) == len(set(cols)), "column overlap")
        need(isinstance(m["skips"], list), "skips list")
        skips = {}
        for skipped in m["skips"]:
            exact_keys(skipped,("row","reason"),"skip")
            index = positive(skipped["row"],"skipped row",len(actual))
            need(index not in skips and type(skipped["reason"]) is str and 0 < len(skipped["reason"].strip()) <= 500, "skip reason")
            skips[index] = skipped["reason"]
        for row in actual:
            idx = row["row"]
            if idx in skips:
                continue
            need(not row["complex"], "merged/nested annex row needs reviewed extraction adapter")
            need(len(row["cells"]) >= max(cols), "column missing; map or explicitly skip row")
            cell = lambda col: row["cells"][col-1]["text"] if col is not None else None
            reference = cell(refcol)
            need(bool(reference) and len(reference) <= 2000, "missing or overlong reference cell")
            number = cell(m["number_col"])
            # Preserve the entire cell as observed. Only simple reference sets are
            # considered for exact text matching; ambiguous layouts stay candidates.
            parts = [x.strip() for x in reference.split("+")]
            simple = all(REF.fullmatch(x) for x in parts)
            restriction = cell(m["restriction_col"])
            coverage = cell(m["coverage_col"])
            result.append({
                "id":f"{n}:{idx}", "annex":m["annex"], "row_number":number,
                "table":n, "row":idx, "row_sha256":row["sha256"],
                "reference_cell":reference, "reference_format":"SIMPLE_REFERENCE_SET" if simple else "NEEDS_REVIEW",
                "restriction_cell":restriction, "coverage_cell":coverage,
                "restriction_state":"TEXT_OBSERVED_REVIEW_PENDING" if restriction else "UNKNOWN",
                "coverage_state":"TEXT_OBSERVED_REVIEW_PENDING" if coverage else "UNKNOWN",
                "row_effective_date":None, "row_withdrawal_date":None,
                "source_state":state, "publication_state":"HOLD",
            })
    need(bool(result), "no selected references")
    registry, oj = load_baseline(root)
    return reconcile(source, state, result, registry, oj, config, inventory)

def reconcile(source, state, rows, registry, oj, config, inventory):
    observed = defaultdict(list)
    for row in rows:
        # Exact text only: no inferred transfer of status, edition or coverage.
        if row["reference_format"] == "SIMPLE_REFERENCE_SET":
            observed[clean(row["reference_cell"])].append(row["id"])
    by_md = defaultdict(list)
    md_comparison = []
    for record in oj["citations"]:
        key = clean(record["reference_set"])
        matches = observed.get(key, [])
        comparison = {
            "md_id":record["id"], "standard_id":record["registry_standard_id"],
            "md_reference_set":record["reference_set"], "md_relationship":record["relationship"],
            "md_restriction_observation":record["restriction_observation"],
            "candidate_row_ids":matches,
            "comparison":"EXACT_TEXT_OBSERVED" if matches else "NOT_OBSERVED_IN_SUBMITTED_ROWS",
        }
        md_comparison.append(comparison)
        by_md[record["registry_standard_id"]].append(comparison)
    edition_screen = []
    for record in registry["records"]:
        m = by_md.get(record["id"], [])
        edition_screen.append({
            "standard_id":record["id"],"designation":record["designation"],
            "md_reference_comparisons":[x["md_id"] for x in m],
            "candidate_row_ids":sorted({v for x in m for v in x["candidate_row_ids"]}),
            "status":"REVIEW_REQUIRED" if any(x["candidate_row_ids"] for x in m) else "NO_EXACT_MD_TEXT_MATCH_OBSERVED",
        })
    candidate = oj["new_standard_candidate"]
    edition_screen.append({"standard_id":candidate["id"],"designation":candidate["designation"],"md_reference_comparisons":[],
                           "candidate_row_ids":observed.get(clean(candidate["designation"]),[]),"status":"ISSUER_CANDIDATE_REVIEW_REQUIRED"})
    matched = {rid for x in md_comparison for rid in x["candidate_row_ids"]}
    counts = {
        "selected_rows":len(rows), "distinct_reference_cells":len({r["reference_cell"] for r in rows}),
        "ambiguous_format_rows":sum(r["reference_format"]=="NEEDS_REVIEW" for r in rows),
        "md_rows_compared":len(md_comparison), "md_rows_with_exact_text":sum(bool(x["candidate_row_ids"]) for x in md_comparison),
        "registry_editions_screened":len(edition_screen), "rows_without_selected_md_exact_match":len(rows)-len(matched),
        "duplicate_simple_reference_sets":sum(len(v)>1 for v in observed.values()),
    }
    return {
        "schema":"rc-mr-intake-candidate-v1", "source":source, "source_state":state,
        "baseline_git_blobs":BASELINE, "mapping_sha256":sha(canonical(config)),
        "inventory_sha256":sha(canonical(inventory)),
        "table_inventory_count":len(inventory["tables"]),
        "mapped_tables":config["tables"],"counts":counts,
        "complete_annex_review":False, "source_authenticity_reviewed":False,
        "editorial_state":"HOLD", "product_assessment":"NOT_ASSESSED",
        "rows":rows,"md_comparison":md_comparison,"registry_screen":edition_screen,
        "limitations":["Exact text comparison against 15 selected historical MD observations, not the complete MD list.",
                       "No match does not establish addition, omission, withdrawal or non-applicability.",
                       "No classification, coverage, legal-effect start or conformity is inferred from a reference.",
                       "Only selected mapped HTML rows; complete authentic annexes and restrictions require source review."],
    }

def catalogue(candidate):
    """Derived internal catalogue index; no public delivery authority."""
    need(candidate["editorial_state"] == "HOLD", "candidate only")
    return {"schema":"rc-mr-catalogue-candidate-v1","candidate_sha256":sha(canonical(candidate)),
            "source":candidate["source"],"publication_state":"HOLD",
            "rows":[{"id":r["id"],"reference":r["reference_cell"],"annex":r["annex"],"number":r["row_number"],
                     "format":r["reference_format"],"source_state":r["source_state"],"restriction_state":r["restriction_state"],
                     "coverage_state":r["coverage_state"],"row_sha256":r["row_sha256"]} for r in candidate["rows"]]}

def search(index, query="", offset=0, limit=50):
    need(type(query) is str and len(query)<=200, "query length")
    need(type(offset) is int and 0<=offset<=MAX_ROWS, "offset")
    positive(limit,"page size",100)
    need(index["schema"]=="rc-mr-catalogue-candidate-v1" and index["publication_state"]=="HOLD", "internal catalogue only")
    terms=clean(query).casefold().split()
    matches=[r for r in index["rows"] if all(t in (r["reference"]+" "+r["annex"]).casefold() for t in terms)]
    return {"total":len(matches),"offset":offset,"limit":limit,"rows":matches[offset:offset+limit],"publication_state":"HOLD"}

def write_new(path, obj):
    with Path(path).open("xb") as f:
        f.write(canonical(obj)+b"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    s=sub.add_parser("scan");s.add_argument("html",type=Path);s.add_argument("--out",type=Path,required=True)
    s=sub.add_parser("intake");s.add_argument("html",type=Path);s.add_argument("mapping",type=Path);s.add_argument("--out",type=Path,required=True)
    s=sub.add_parser("search");s.add_argument("index",type=Path);s.add_argument("--query",default="");s.add_argument("--offset",type=int,default=0);s.add_argument("--limit",type=int,default=50)
    args=p.parse_args()
    if args.command=="scan":
        write_new(args.out,scan(read_bounded(args.html,MAX_BYTES)))
    elif args.command=="intake":
        candidate=intake(read_bounded(args.html,MAX_BYTES),unique_json(read_bounded(args.mapping,MAX_JSON)))
        args.out.mkdir(parents=True,exist_ok=False)
        write_new(args.out/"candidate.json",candidate)
        write_new(args.out/"catalogue.json",catalogue(candidate))
        print(json.dumps({"state":candidate["source_state"],"counts":candidate["counts"],"publication":"HOLD"},sort_keys=True))
    else:
        print(json.dumps(search(unique_json(read_bounded(args.index,MAX_JSON)),args.query,args.offset,args.limit),ensure_ascii=False))
if __name__=="__main__":
    main()
