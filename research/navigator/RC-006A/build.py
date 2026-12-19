#!/usr/bin/env python3
"""Build a disposable offline Navigator from the accepted research query contract."""
from pathlib import Path
from argparse import ArgumentParser
import importlib.util
import sys
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"research/knowledge/RC-005A.1"))
import semantic
from semantic import graph

BASE="cd1ccdb771a0aa8dd7c4daebef35ba6017cf9202"
PINS={
 "research/knowledge/RC-005A.1/semantic.py":"3b674dbc133ebcc8c20423e37870cfc134f3e77b",
 "research/knowledge/RC-005A/graph.py":"9c4b3585f3f03d27971d022f97867846718919d8",
 "research/milestones/RC-002B.2/navigator.py":"311f4f6db76cfed5b3b5650a76aa90a85be8e8e1",
 "research/milestones/RC-002B.3/change_screen.py":"6b7813f0634fc201caef7d6bf6886dbc060f89f6"
}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def verify_pins():
    for path,sha in PINS.items():
        require(graph.blob((ROOT/path).read_bytes())==sha,"owner source changed: "+path)
def owner_module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
def collect(service,id,mode):
    nodes={}; edges={}; offset=0; total=None
    for _ in range(100):
        p=service.execute({"version":"rc-query-v1","graph_sha256":semantic.GRAPH_SHA,"operation":"inspect","node_id":id,"mode":mode,"offset":offset,"limit":50})
        require(p["graph_sha256"]==semantic.GRAPH_SHA and p["authority"]==graph.AUTHORITY,"response scope")
        require(total is None or total==p["page"]["total"],"page drift")
        total=p["page"]["total"]
        for n in p["nodes"]:
            require(n["id"] not in nodes or nodes[n["id"]]==n,"node drift")
            nodes[n["id"]]=n
        for e in p["edges"]:
            require(e["id"] not in edges,"duplicate page edge")
            edges[e["id"]]=e
        nxt=p["page"]["next_offset"]
        if nxt is None:
            require(len(edges)==total and id in nodes,"incomplete query")
            require(all(e["from"] in nodes and e["to"] in nodes for e in edges.values()),"page endpoints")
            return nodes,list(edges.values())
        require(nxt>offset,"pagination did not advance")
        offset=nxt
    raise ValueError("page budget")
def targets(edges,id,predicate):
    return sorted({e["to"] for e in edges if e["from"]==id and e["predicate"]==predicate})
def refs(nodes,edges,id):
    out=[]
    for l in targets(edges,id,"CITES_LOCATOR"):
        n=nodes[l]; s=n["attributes"]["source_id"]
        require(s in nodes,"source locator without source")
        src=nodes[s]
        out.append({"source_id":s,"locator":n["attributes"]["locator"],"title":src["label"],
                    "url":src["attributes"]["url"],"origins":n["origins"]})
    return out
def short_node(n):
    return {k:n[k] for k in ("id","kind","label","origins")}
def project():
    verify_pins()
    s=semantic.ResearchQuery()
    routing=owner_module("rc_historical_route","research/milestones/RC-002B.2/navigator.py")
    changes=owner_module("rc_historical_change","research/milestones/RC-002B.3/change_screen.py")
    # Interactive answers are declarations, never authenticated reviewed facts.
    # Exercise the actual owner screens at the unreviewed boundary, without inventing receipts.
    route=routing.route_screen({"scope":"unknown","product_kind":"unknown","review_refs":{}})
    role=routing.role_screen({"product_kind":"unknown","review_refs":{}})
    boundary={"route":route,"role":role,"machinery_change":changes.machinery({"regime":"unknown","reviewed":False}),
              "ai_change":changes.ai_change({"aia_direct_change_route_reviewed":False,"reviewed":False}),
              "certificate":changes.certificate({"reviewed":False})}
    require(route["state"]=="HOLD_SCOPE" and role["state"]=="HOLD_ROLE" and not route["release_authorised"] and not role["release_authorised"],"unreviewed route boundary")
    require(all(boundary[k].startswith("HOLD_") for k in ("machinery_change","ai_change","certificate")),"unreviewed change boundary")
    scenarios={}; change_cases={}; requirement_ids=set(); standard_ids=set(); document_ids=set(); documents={}
    for i in range(1,7):
        id=f"F{i:02d}"; n,e=collect(s,id,"scenario"); root=n[id]; a=root["attributes"]
        require(a["state"]=="fictional_not_assessed","scenario state")
        reqs=targets(e,id,"SCENARIO_REQUIREMENT_REVIEW")
        ehsrs=targets(e,id,"SCENARIO_EHSR_REVIEW")
        standards=targets(e,id,"SCENARIO_STANDARD_REVIEW")
        rr=targets(e,id,"SCENARIO_ROLE_REVIEW")
        require(len(rr)==1,"scenario role review")
        role_record=n[rr[0]]["attributes"]
        scenario_changes=sorted({x["from"] for x in e if x["to"]==id and x["predicate"]=="CHANGE_OF_SCENARIO"})
        require(role_record["role_state"]=="UNDETERMINED" and role_record["route_state"]=="UNDETERMINED","role state")
        scenarios[id]={**short_node(root),"profile":a["profile"],"risks":a["risks"],"unknowns":a["unknowns"],
                       "alternatives":a["alternatives"],"counterexample":a["counterexample"],
                       "role_question":role_record["question"],"role_candidates":role_record["role_candidates"],
                       "role_evidence":role_record["required_review_evidence"],"role_origins":n[rr[0]]["origins"],
                       "requirements":reqs,"ehsrs":ehsrs,"standards":standards,"changes":scenario_changes,
                       "state":"FICTIONAL_ANALOGUE_NOT_PRODUCT_ASSESSMENT"}
        requirement_ids.update(reqs+ehsrs); standard_ids.update(standards)
        for cid in scenario_changes:
            cn,ce=collect(s,cid,"scenario"); c=cn[cid]; ca=c["attributes"]
            require(ca["fictional"] and ca["parent"]==id,"change analogue scope")
            cr=targets(ce,cid,"CHANGE_EHSR_REVIEW"); cd=targets(ce,cid,"CHANGE_DOCUMENT_REVIEW")
            requirement_ids.update(cr); document_ids.update(cd)
            change_cases[cid]={**short_node(c),"parent":id,"question":ca["review_question"],"ehsrs":cr,"documents":cd,
                              "operators":targets(ce,cid,"CHANGE_OPERATOR_REVIEW"),
                              "module_steps":targets(ce,cid,"CHANGE_MODULE_REVIEW"),"state":"FICTIONAL_ANALOGUE_NOT_PRODUCT_ASSESSMENT"}
    require(len(scenarios)==6 and len(change_cases)==12,"scenario coverage")
    requirements={}
    for id in sorted(requirement_ids):
        n,e=collect(s,id,"requirement"); r=n[id]; a=r["attributes"]
        docs=sorted({x["to"] for x in e if x["from"]==id and x["predicate"]=="EHSR_DOCUMENT_REVIEW" and x["qualifiers"].get("mapping")=="specific_document_slots"}
                    |{x["from"] for x in e if x["to"]==id and x["predicate"]=="DOCUMENT_EHSR_LINK"})
        document_ids.update(docs)
        for d in docs:
            documents[d]=short_node(n[d])
        requirements[id]={**short_node(r),"question":a.get("scope_question",a.get("proposed_verification","Review actual scope.")),
                          "negative_or_gap":a.get("negative_or_gap"),"evidence_requests":[n[x]["label"] for x in targets(e,id,"REQUESTS_EVIDENCE")],
                          "claim_ids":targets(e,id,"REQUIREMENT_REFERENCES_CLAIM")+targets(e,id,"EHSR_REFERENCES_CLAIM"),
                          "source_refs":refs(n,e,id),"documents":docs,"state":"CANDIDATE_REVIEW_NOT_APPLICABILITY"}
    for id in sorted(document_ids-set(documents)):
        n,e=collect(s,id,"neighbors")
        documents[id]=short_node(n[id])
    # Include issuer-metadata watch candidate as an explicitly separate optional item.
    standard_ids.add("RC-STD-035")
    standards={}
    for id in sorted(standard_ids):
        n,e=collect(s,id,"standard"); r=n[id]; a=r["attributes"]["record"]
        cites=[]
        for cid in targets(e,id,"EDITION_HAS_OJ_OBSERVATION"):
            c=n[cid]; x=c["attributes"]
            require(x["legal_act"]=="2006/42/EC","MR citation not admitted")
            cites.append({"id":cid,"reference_set":x["reference_set"],"legal_act":x["legal_act"],"decision":x["decision"],
                          "locator":x["locator"],"relationship":x["relationship"],"snapshot_date":x["snapshot_date"],
                          "repeal_date":x["decision_repeal_date"],"restriction_observation":x["restriction_observation"],
                          "coverage_state":x["coverage_state"],"origins":c["origins"]})
        standards[id]={**short_node(r),"publication_status":a.get("publication_status",a.get("status","UNKNOWN")),
                       "scope":a.get("scope_summary",a.get("scope","")),"limitations":a.get("scope_limitations",a.get("note","")),
                       "oj_observations":cites,"mr_citation":"NOT_VERIFIED",
                       "publisher_expectations":[n[x]["label"] for x in targets(e,id,"PUBLISHER_EXPECTS_SCOPE")],
                       "state":"CANDIDATE_REFERENCE_NOT_PRODUCT_APPLICABILITY"}
    tasks=json.loads((HERE/"review-tasks.json").read_text(encoding="utf-8"))
    require(len({t["id"] for t in tasks})==len(tasks),"task ID")
    claims={}
    for id in sorted({c for t in tasks for c in t["claim_ids"]}):
        n,e=collect(s,id,"claim"); c=n[id]
        require(id!="RC-C-005" and c["kind"]=="claim","claim boundary")
        reviews=[n[x["from"]]["attributes"] for x in e if x["to"]==id and x["predicate"]=="REVIEW_OF_CLAIM"]
        require(len(reviews)==1,"review provenance")
        claims[id]={**short_node(c),"statement":c["attributes"]["record"]["statement"],"source_refs":refs(n,e,id),
                    "review_disposition":reviews[0]["disposition"],"limitations":c["attributes"]["record"].get("limitations"),
                    "state":"HOLD"}
    result={"version":"rc-navigator-v1","consumer_commit":BASE,"graph_sha256":semantic.GRAPH_SHA,
            "graph_release_commit":semantic.RELEASE,"as_of":s.g["as_of"],"authority":graph.AUTHORITY,
            "scope":"Offline research preview; fictional analogues, user declarations and candidate review tasks; not current law, applicability, conformity, a complete risk assessment or permission to operate.",
            "historical_transition_date":routing.THRESHOLD.isoformat(),"unreviewed_screens":boundary,
            "scenarios":scenarios,"changes":change_cases,"requirements":requirements,"documents":documents,
            "standards":standards,"claims":claims,"tasks":tasks}
    result["projection_sha256"]=graph.digest(result)
    return result
def render(data):
    template=(HERE/"navigator.html.in").read_text(encoding="utf-8")
    engine=(HERE/"review-topics.js").read_text(encoding="utf-8")+"\n"+(HERE/"navigator.js").read_text(encoding="utf-8")
    ui=(HERE/"ui.js").read_text(encoding="utf-8")
    # JSON is inert text, escape HTML-significant characters even in source data.
    packed=graph.canonical(data).decode("utf-8").replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    require(all(template.count(x)==1 for x in ("__RC_DATA__","__RC_ENGINE__","__RC_UI__")),"template placeholders")
    require("</script" not in engine.lower() and "</script" not in ui.lower(),"script delimiter")
    return template.replace("__RC_DATA__",packed).replace("__RC_ENGINE__",engine).replace("__RC_UI__",ui)
def main():
    p=ArgumentParser(description=__doc__);p.add_argument("--out-dir",type=Path,required=True);a=p.parse_args()
    d=project();a.out_dir.mkdir(parents=True,exist_ok=False)
    (a.out_dir/"navigator-data.json").write_bytes(graph.canonical(d)+b"\n")
    (a.out_dir/"navigator.html").write_text(render(d),encoding="utf-8")
    print("RC-NAVIGATOR",json.dumps({k:len(d[k]) for k in ("scenarios","changes","requirements","documents","standards","claims","tasks")},sort_keys=True),"sha256",d["projection_sha256"])
if __name__=="__main__":main()
