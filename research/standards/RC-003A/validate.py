#!/usr/bin/env python3
"""Offline structural checks for RC-003A. No safety or legal approval."""
import copy
import json
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def verify(registry, alignment, claims, ehsr):
    checks = []
    def require(name, value):
        if not value:
            raise ValueError(name)
        checks.append(name)
    rows = registry["records"]
    ids = {x["id"] for x in rows}
    by_id = {x["id"]: x for x in rows}
    require("34 unique edition records", len(rows) == len(ids) == 34)
    require("24 published, 10 not published", sum(r["publication_status"]=="published" for r in rows)==24 and sum(r["publication_status"] in {"under_development","under_publication"} for r in rows)==10)
    require("stable sequential IDs", [r["id"] for r in rows]==[f"RC-STD-{i:03d}" for i in range(1,35)])
    require("official metadata sources", all(urlparse(r["source"]["url"]).scheme=="https" and urlparse(r["source"]["url"]).hostname in {"www.iso.org","webstore.iec.ch"} and r["source"]["observed_on"]==registry["as_of"] and r["source"]["access"]=="public_metadata_only" for r in rows))
    require("no draft published or publication date invented", all((r["document_kind"]=="draft") == (r["publication_status"]!="published") and (r["document_kind"]!="draft" or r["publication_month"] is None) for r in rows))
    require("candidate revision links", all(r["revision_of_candidate"] is None or (r["revision_of_candidate"] in ids and r["revision_of_candidate"]!=r["id"] and by_id[r["revision_of_candidate"]]["family"]==r["family"] and by_id[r["revision_of_candidate"]]["publication_status"]=="published") for r in rows))
    require("no invented adoption or legal effect", all(r["en_adoption"]=="UNVERIFIED" and r["oj_citation"]=="UNASSESSED" and r["legal_presumption"]=="NOT_DETERMINED" for r in rows))
    require("no full text, product or editorial admission", all(r["full_text_review"]=="NOT_PERFORMED" and r["product_assessment"]=="NOT_ASSESSED" and r["editorial_state"]=="HOLD" for r in rows))
    require("OJ scope remains deferred", registry["eu_context"]["harmonisation_mapping"]=="DEFERRED_RC_003B")
    require("legacy claims held", len(claims["records"])==91 and claims["approved_count"]==0 and all(r["publication_state"]=="HOLD" for r in claims["records"]))
    cids={x["id"] for x in claims["records"]}
    eids={x["id"] for x in ehsr}
    d=alignment["decisions"]
    require("12 stable architecture candidates", len(d)==12 and [x["id"] for x in d]==[f"RC-ARCH-{i:02d}" for i in range(1,13)])
    require("architecture references resolve", all(x["standard_ids"] and set(x["standard_ids"])<=ids and x["ehsr_ids"] and set(x["ehsr_ids"])<=eids and x["claim_ids"] and set(x["claim_ids"])<=cids for x in d))
    require("no authority or safety integrity claims", all(x["status"]=="CANDIDATE_HANDOFF" and x["safety_integrity"]=="NOT_ASSESSED" and x["operational_authority"]=="NONE" and x["negative_control"] for x in d))
    s=alignment["scenario_screening"]
    require("six unresolved scenario screens", len(s)==6 and [x["scenario_id"] for x in s]==[f"RC-F0{i}" for i in range(1,7)] and all(x["result"]=="UNDETERMINED" and set(x["standards"])<=ids for x in s))
    require("no deployment or actuation authority", alignment["status"]=="RESEARCH_CANDIDATE_NOT_NORMATIVE" and alignment["authority_boundary"]["real_robot_operation"]=="NOT_AUTHORISED" and alignment["authority_boundary"]["portal"]=="HOLD" and alignment["authority_boundary"]["required_or_achieved_PL_SIL"]=="NOT_ASSESSED")
    require("baseline identity", registry["baseline_commit"]==alignment["baseline_commit"]=="e33b4a6bc8f604f5c65ad5a00f3d16fa065bbb18")
    return len(checks)

def main():
    reg=load(HERE/"standards-registry.json")
    align=load(HERE/"architecture-alignment.json")
    claims=load(ROOT/"research/review/claim-index.json")
    ehsr=load(ROOT/"research/milestones/RC-002B.1/ehsr-register.json")
    n=verify(reg,align,claims,ehsr)
    mutations=[
        ("duplicate edition id", lambda r,a:r["records"][1].update(id=r["records"][0]["id"])),
        ("draft treated as published", lambda r,a:r["records"][-1].update(publication_status="published")),
        ("invented EN adoption", lambda r,a:r["records"][0].update(en_adoption="ADOPTED")),
        ("invented OJ citation", lambda r,a:r["records"][0].update(oj_citation="CITED")),
        ("false editorial release", lambda r,a:r["records"][0].update(editorial_state="APPROVED")),
        ("false safety authority", lambda r,a:a["decisions"][2].update(operational_authority="GRANTED")),
        ("unknown EHSR", lambda r,a:a["decisions"][0]["ehsr_ids"].append("RC-EHSR-INVALID")),
        ("scenario clearance", lambda r,a:a["scenario_screening"][0].update(result="COMPLIANT")),
        ("fake standard reference", lambda r,a:a["decisions"][0]["standard_ids"].append("RC-STD-999")),
        ("operation granted", lambda r,a:a["authority_boundary"].update(real_robot_operation="AUTHORISED")),
    ]
    for name, mutate in mutations:
        r,a=copy.deepcopy(reg),copy.deepcopy(align)
        mutate(r,a)
        try:
            verify(r,a,claims,ehsr)
        except ValueError:
            continue
        raise RuntimeError("negative control escaped: "+name)
    print(f"PASS: {n} structural checks; {len(mutations)}/{len(mutations)} negative controls; 34 catalogue records, 12 architecture candidates, 6 unresolved scenarios. No conformity or operational approval.")
if __name__=="__main__":
    main()
