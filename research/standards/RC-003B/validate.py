#!/usr/bin/env python3
"""RC-003B structural validation only; not a legal or robot assessment."""
from pathlib import Path
import copy
import hashlib
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def load(p):
    return json.loads(p.read_text(encoding="utf-8"))
def blob(p):
    b=p.read_bytes()
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def verify(r):
    checks=[]
    def ck(name,ok):
        if not ok: raise ValueError(name)
        checks.append(name)
    paths={"registry":"research/standards/RC-003A/standards-registry.json","architecture":"research/standards/RC-003A/architecture-alignment.json","reconciliation":"research/standards/RC-003A.1/reconciliation.json","claim_index":"research/review/claim-index.json"}
    ck("pinned baseline",r["baseline_commit"]=="46be85ac8045d14ea1a114b2e0df54cfd5d542c8" and r["baseline_blobs"]=={"registry":"8b8c5acf544f3f62f078a7122a454f175ebf9d05","architecture":"4a512a315c04d21a64d99c5ebacc6d801d612b44","reconciliation":"394144c0cb54679ee819a5793c9ffc9594b5eaa6","claim_index":"60710a321eaa4ff84f90c5733dc83bf1e103c95a"} and all(blob(ROOT/p)==r["baseline_blobs"][k] for k,p in paths.items()))
    b={k:load(ROOT/p) for k,p in paths.items()}
    originals=b["registry"]["records"]
    src=r["sources"]; si={x["id"]:x for x in src}
    ck("unique source observations",len(src)==len(si)==14 and all(x["observed_on"]==r["as_of"] and x["url"].startswith("https://") for x in src))
    c=r["citations"]; ci={x["id"]:x for x in c}
    ck("15 exact OJ row records",len(c)==len(ci)==15 and len({(x["legal_act"],x["decision"],x["locator"]) for x in c})==15)
    ck("MD citations backed by legal evidence only",all(x["legal_act"]=="2006/42/EC" and x["decision"]=="2023/1586" and x["snapshot_date"]=="2026-09-07" and x["evidence_ids"] and all(z in si and si[z]["kind"] in {"official_act_excerpt","consolidated_working_text"} for z in x["evidence_ids"]) and x["listing_observation"]=="PRESENT_IN_REVIEWED_OJ_EXCERPT" for x in c))
    ck("no invented dates or product coverage",all(x["decision_repeal_date"]=="2027-01-20" and x["first_historical_citation_date"] is None and x["product_assessment"]=="NOT_ASSESSED" and x["coverage_state"]=="UNASSESSED" and x["publication_state"]=="HOLD" for x in c))
    ck("known removal separate from repeal",ci["RC-OJ-015"]["scheduled_row_removal_date"]=="2027-05-15" and ci["RC-OJ-015"]["decision_repeal_date"]<ci["RC-OJ-015"]["scheduled_row_removal_date"] and all(x["scheduled_row_removal_date"] is None for x in c if x["id"]!="RC-OJ-015"))
    ck("partial amendment sets remain partial",all(ci[z]["relationship"]=="partial_reference_set" for z in ["RC-OJ-010","RC-OJ-011","RC-OJ-012"]) and "AMD2" not in ci["RC-OJ-011"]["reference_set"] and "A1:2025" not in ci["RC-OJ-012"]["reference_set"])
    ck("earlier editions separate",all(ci[z]["relationship"]=="earlier_edition_same_family" for z in ["RC-OJ-013","RC-OJ-014","RC-OJ-015"]))
    screens=r["edition_screening"]; by={x["standard_id"]:x for x in screens}
    ck("34 ordered inherited IDs and designations",len(screens)==len(by)==34 and [(x["standard_id"],x["designation"]) for x in screens]==[(x["id"],x["designation"]) for x in originals])
    wanted={"EXACT_EDITION_REFERENCE_FOUND":9,"PARTIAL_REFERENCE_SET_FOUND":2,"REFERENCE_NOT_ESTABLISHED":13,"BASELINE_UNPUBLISHED_RECHECK_PENDING":10}
    ck("scoped screening counts",all(sum(x["md_status"]==k for x in screens)==v for k,v in wanted.items()))
    ck("edition citation joins are exact and exhaustive for observed rows",all(set(x["md_citation_ids"])=={z["id"] for z in c if z["registry_standard_id"]==x["standard_id"]} and all(z in ci for z in x["md_citation_ids"]) for x in screens))
    ck("no draft or unknown to MD citation",all((x["md_status"]=="EXACT_EDITION_REFERENCE_FOUND" and any(ci[z]["relationship"]=="exact_edition" for z in x["md_citation_ids"])) or (x["md_status"]=="PARTIAL_REFERENCE_SET_FOUND" and any(ci[z]["relationship"]=="partial_reference_set" for z in x["md_citation_ids"]) and all(ci[z]["relationship"]!="exact_edition" for z in x["md_citation_ids"])) or (x["md_status"] in {"REFERENCE_NOT_ESTABLISHED","BASELINE_UNPUBLISHED_RECHECK_PENDING"} and not x["md_citation_ids"]) for x in screens) and all(by[x["id"]]["md_status"]=="BASELINE_UNPUBLISHED_RECHECK_PENDING" for x in originals if x["publication_status"]!="published"))
    ck("no MR carryover or clearance",all(x["mr_status"]=="ADOPTED_LIST_ANNOUNCED_ROW_NOT_VERIFIED" and x["mr_citation_ids"]==[] and x["product_assessment"]=="NOT_ASSESSED" and x["publication_state"]=="HOLD" for x in screens))
    t=r["mr_transition"]
    ck("announced event is not actual OJ",t["adoption_reported"]=="2026-12-16" and t["expected_oj_publication"]=="2026-12-31" and t["ordinary_mr_application"]=="2027-01-20" and t["official_decision_identifier"] is None and t["actual_oj_publication_date"] is None and t["preliminary_list_retrieved"] is False and t["state"]=="AWAIT_AUTHENTIC_OJ")
    d=r["new_standard_candidate"]
    ck("new EN metadata only",d["id"]=="RC-STD-035" and d["id"] not in by and d["designation"]=="EN 50742:2026" and d["oj_citation_id"] is None and d["mr_status"]=="CITATION_EXPECTED_NOT_VERIFIED" and d["coverage_state"]=="PUBLISHER_EXPECTATION_NOT_OJ_VERIFIED" and d["publication_state"]=="HOLD" and d["full_text_review"]=="NOT_PERFORMED" and set(d["architecture_ids"])<={x["id"] for x in b["architecture"]["decisions"]} and set(d["gap_ids"])<={x["id"] for x in b["reconciliation"]["findings"]})
    en=r["national_adoption_observations"]
    ck("adoption not OJ",len(en)==1 and en[0]["status"]=="NATIONAL_CATALOGUE_ADOPTION_OBSERVED" and en[0]["md_oj_status"]=="NOT_ESTABLISHED_FOR_COMPLETE_REFERENCE_SET" and en[0]["mr_oj_status"]=="NOT_ESTABLISHED" and all(si[z]["kind"]=="national_catalogue_metadata" for z in en[0]["evidence_ids"]))
    q=b["claim_index"]; ids={x["id"] for x in q["records"]}
    ck("original claims HOLD and notes only",len(ids)==91 and q["approved_count"]==0 and all(x["publication_state"]=="HOLD" for x in q["records"]) and len(r["claim_review_notes"])==5 and all(set(x["claims"])<=ids and set(x["evidence"])<=set(si) and x["publication_state"]=="HOLD" for x in r["claim_review_notes"]) and set(d["claim_ids"])<=ids)
    ck("no authority",r["authority"]=={"product_conformity":"NOT_ASSESSED","legal_presumption_for_product":"NOT_DETERMINED","editorial":"HOLD","independent_review":False,"physical_operation":"NOT_AUTHORISED","runtime_dependency":False})
    return len(checks)
def main():
    r=load(HERE/"oj-evidence.json")
    n=verify(r)
    tests=[
        ("duplicate OJ row",lambda v:v["citations"][1].update(locator=v["citations"][0]["locator"])),
        ("cross-regime carryover",lambda v:v["citations"][0].update(legal_act="2023/1230")),
        ("press release as OJ",lambda v:v["citations"][0]["evidence_ids"].append("OJ-S08")),
        ("invent historical date",lambda v:v["citations"][0].update(first_historical_citation_date="2023-08-02")),
        ("extend old decision",lambda v:v["citations"][-1].update(decision_repeal_date="2027-05-15")),
        ("promote incomplete amendment set",lambda v:v["citations"][10].update(relationship="exact_edition")),
        ("wrong edition join",lambda v:v["edition_screening"][0]["md_citation_ids"].append("RC-OJ-002")),
        ("draft cited",lambda v:v["edition_screening"][-1].update(md_status="EXACT_EDITION_REFERENCE_FOUND")),
        ("MR row inferred",lambda v:v["edition_screening"][0]["mr_citation_ids"].append("RC-OJ-001")),
        ("scheduled day treated as publication",lambda v:v["mr_transition"].update(actual_oj_publication_date="2026-12-31")),
        ("invent preliminary retrieval",lambda v:v["mr_transition"].update(preliminary_list_retrieved=True)),
        ("EN 50742 premature OJ",lambda v:v["new_standard_candidate"].update(oj_citation_id="RC-OJ-016")),
        ("adoption equated with OJ",lambda v:v["national_adoption_observations"][0].update(md_oj_status="CITED")),
        ("product approval",lambda v:v["authority"].update(product_conformity="APPROVED")),
        ("unknown declared absent",lambda v:v["edition_screening"][4].update(md_status="NOT_HARMONISED")),
        ("historical claim approval",lambda v:v["claim_review_notes"][0].update(publication_state="APPROVED")),
    ]
    for name,change in tests:
        v=copy.deepcopy(r)
        change(v)
        try:
            verify(v)
        except ValueError:
            continue
        raise RuntimeError("negative control escaped: "+name)
    print(f"PASS: {n} structural checks; {len(tests)}/{len(tests)} negative controls; 34 screened baseline records, 15 MD citation observations, zero MR citations asserted. No product or legal approval.")
if __name__=="__main__":
    main()
