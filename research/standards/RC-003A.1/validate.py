#!/usr/bin/env python3
"""RC-003A.1 offline research register checks; not safety or runtime tests."""
from pathlib import Path
import copy
import hashlib
import json
import re
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def blob(path):
    b = path.read_bytes()
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def verify(r, a, s, q):
    checks=[]
    def ck(name, ok):
        if not ok:
            raise ValueError(name)
        checks.append(name)
    sha=lambda v: isinstance(v,str) and re.fullmatch(r"[a-f0-9]{40}",v) is not None
    ids=lambda x,k: {v[k] for v in x}
    d,t,p=r["sources"],r["trees"],r["prs"]
    ei=ids(d+t+p,"id")
    ck("31 source files, five tree inventories and 26 PR snapshots",len(d)==31 and len(t)==5 and len(p)==26 and len(ei)==62)
    ck("pinned file and no upstream execution claims",all(sha(x["commit"]) and sha(x["blob_sha"]) and x["url"]==f'https://github.com/{x["repository"]}/blob/{x["commit"]}/{x["path"]}' and x["repository"].startswith("OpenRGD/") and x["execution"]=="NOT_REEXECUTED" for x in d))
    ck("scoped tree evidence",all(sha(x["commit"]) and sha(x["tree_sha"]) and x["truncated"] is False and x["url"]==f'https://github.com/{x["repository"]}/tree/{x["commit"]}' for x in t))
    ck("open PR metadata not adopted code",all(sha(x["head"]) and x["state"]=="OPEN_NOT_MERGED" and x["evidence_kind"]=="PR_METADATA_DESCRIPTION_ONLY" and x["url"]==f'https://github.com/{x["repository"]}/pull/{x["number"]}' for x in p))
    ck("exact baseline commit and blobs",r["base_commit"]=="bf80b05a0fe0e86ee19d9291725fd668645a5876" and r["baseline_blobs"]=={"alignment":"4a512a315c04d21a64d99c5ebacc6d801d612b44","registry":"8b8c5acf544f3f62f078a7122a454f175ebf9d05","claims":"60710a321eaa4ff84f90c5733dc83bf1e103c95a"} and all(blob(ROOT/path)==r["baseline_blobs"][name] for name,path in [("alignment","research/standards/RC-003A/architecture-alignment.json"),("registry","research/standards/RC-003A/standards-registry.json"),("claims","research/review/claim-index.json")]))
    ck("91 original claims HOLD",len(q["records"])==91 and q["approved_count"]==0 and all(x["publication_state"]=="HOLD" for x in q["records"]))
    ck("34 catalogue records HOLD",len(s["records"])==34 and all(x["editorial_state"]=="HOLD" and x["oj_citation"]=="UNASSESSED" for x in s["records"]))
    ar=r["reconciliations"]; ai=ids(ar,"architecture_id"); g=r["findings"]; gi=ids(g,"id")
    ck("12 exact parent decisions",len(ar)==len(ai)==12 and [x["architecture_id"] for x in ar]==[x["id"] for x in a["decisions"]])
    ck("9 findings, 5 P0",len(g)==len(gi)==9 and sum(x["priority"]=="P0" for x in g)==5)
    ck("all decision references resolve",all(x["evidence_ids"] and set(x["evidence_ids"])<=ei and x["gap_ids"] and set(x["gap_ids"])<=gi for x in ar))
    ck("findings traceable and open",all(x["evidence_ids"] and set(x["evidence_ids"])<=ei and set(x["architecture_ids"])<=ai and x["state"]=="OPEN_OWNER_REVIEW" and x["physical_clearance"] is False for x in g))
    h=r["handoffs"]
    ck("5 existing-owner handoffs cover all findings",len(h)==len(ids(h,"id"))==5 and set().union(*(set(x["gap_ids"]) for x in h))==gi and all(set(x["existing_evidence"])<=ei and x["state"]=="PROPOSED_OWNER_HANDOFF" for x in h))
    ck("no safety or execution authority",all(x["state"]=="CANDIDATE_OWNER_RECONCILIATION" and x["safety_integrity"]=="NOT_ASSESSED" and x["operational_authority"]=="NONE" for x in ar))
    ac=r["acceptance_scenarios"]
    ck("12 proposed acceptance scenarios not executed",len(ac)==len(ids(ac,"id"))==12 and all(x["gap_id"] in gi and x["state"]=="PROPOSED_NOT_EXECUTED" and x["physical_execution"] is False for x in ac))
    ck("no operation, compliance, rating, publication or dependency",r["authority"]=={"physical_operation":"NOT_AUTHORISED","product_conformity":"NOT_ASSESSED","PL_SIL":"NOT_ASSESSED","canonical_changes":"NONE","portal":"HOLD","runtime_dependency_on_robotcompliance":False,"external_runtime_owner":"UNRESOLVED","independent_review":False})
    return len(checks)
def main():
    r=load(HERE/"reconciliation.json")
    a=load(ROOT/"research/standards/RC-003A/architecture-alignment.json")
    s=load(ROOT/"research/standards/RC-003A/standards-registry.json")
    q=load(ROOT/"research/review/claim-index.json")
    n=verify(r,a,s,q)
    mutations=[
        ("lost decision",lambda v:v["reconciliations"].pop()),
        ("duplicate evidence",lambda v:v["sources"][1].update(id=v["sources"][0]["id"])),
        ("unknown gap",lambda v:v["reconciliations"][0]["gap_ids"].append("RC-GAP-99")),
        ("adopted PR",lambda v:v["prs"][0].update(state="MERGED")),
        ("invent source execution",lambda v:v["sources"][0].update(execution="PASS")),
        ("invent rating",lambda v:v["reconciliations"][0].update(safety_integrity="VALIDATED")),
        ("invent operational grant",lambda v:v["reconciliations"][0].update(operational_authority="GRANTED")),
        ("close physical gap",lambda v:v["findings"][0].update(physical_clearance=True)),
        ("invent executed scenario",lambda v:v["acceptance_scenarios"][0].update(state="PASS")),
        ("mandatory RC runtime dependency",lambda v:v["authority"].update(runtime_dependency_on_robotcompliance=True)),
        ("invent runtime owner",lambda v:v["authority"].update(external_runtime_owner="ADOPTED")),
        ("publish",lambda v:v["authority"].update(portal="APPROVED")),
    ]
    for name,change in mutations:
        v=copy.deepcopy(r)
        change(v)
        try:
            verify(v,a,s,q)
        except ValueError:
            continue
        raise RuntimeError("negative control escaped: "+name)
    print(f"PASS: {n} structural checks; {len(mutations)}/{len(mutations)} negative controls; 12 reconciliations, 9 open findings, 12 unexecuted owner scenarios. No operational authority.")
if __name__=="__main__":
    main()
