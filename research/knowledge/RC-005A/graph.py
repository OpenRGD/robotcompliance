#!/usr/bin/env python3
"""Deterministic, offline research graph. No legal inference or robot authority."""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "e9de1264316d0428659343c296b35dc6afe0d710"
AUTHORITY = {"editorial":"HOLD","product_conformity":"NOT_ASSESSED","legal_presumption":"NOT_DETERMINED","operational_authority":"NONE","independent_review":False}
SCHEMA = "0.1.0-candidate"
def req(ok, message):
    if not ok:
        raise ValueError(message)
def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def digest(v):
    return hashlib.sha256(canonical(v)).hexdigest()
def load_bytes(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            req(k not in d,"duplicate JSON key")
            d[k]=v
        return d
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def escape(s):
    return str(s).replace("~","~0").replace("/","~1")
def child(o,k):
    return {"input":o["input"],"pointer":o["pointer"]+"/"+escape(k)}
def origin(k,p=""):
    return {"input":k,"pointer":p}
def resolve(d,p):
    req(isinstance(p,str) and (p=="" or p.startswith("/")),"invalid pointer")
    if p=="":
        return d
    for part in p[1:].split("/"):
        part=part.replace("~1","/").replace("~0","~")
        if isinstance(d,list):
            req(re.fullmatch(r"0|[1-9][0-9]*",part) is not None,"invalid array pointer")
            d=d[int(part)]
        else:
            d=d[part]
    return d
def stable(namespace,*values):
    return namespace+":"+digest(list(values))[:32]
def read_inputs(root=ROOT):
    m=load_bytes((HERE/"inputs.json").read_bytes())
    req(m["baseline_commit"]==BASE and m["schema_version"]==SCHEMA and len(m["inputs"])==29,"input manifest")
    data={}; manifest={}
    for k,item in sorted(m["inputs"].items()):
        path=(root/item["path"]).resolve()
        req(path.is_relative_to(root.resolve()) and item["path"].startswith("research/"),"input scope")
        raw=path.read_bytes()
        req(blob(raw)==item["git_blob"],"input drift: "+k)
        data[k]=load_bytes(raw)
        manifest[k]={**item,"sha256":hashlib.sha256(raw).hexdigest()}
    return m,manifest,data

# Every predicate has a closed endpoint profile and epistemic class.
# No implication, satisfaction, applicability, authority or transitive rules.
REL = {
 "SOURCE_OF_ACT":("source","legal_act","DOCUMENTARY_IDENTITY"),
 "LOCATOR_IN_SOURCE":("source_locator","source","DOCUMENTARY_REFERENCE"),
 "CITES_LOCATOR":("claim|provision|ehsr|operator_duty|document_slot|module_step|category|retention_rule|scenario_role_review","source_locator","DOCUMENTARY_REFERENCE"),
 "PROVISION_REFERENCES_CLAIM":("provision","claim","CANDIDATE_MAPPING"),
 "REQUIREMENT_REFERENCES_CLAIM":("requirement","claim","CANDIDATE_MAPPING"),
 "EHSR_REFERENCES_CLAIM":("ehsr","claim","CANDIDATE_MAPPING"),
 "EHSR_REFERENCES_REQUIREMENT":("ehsr","requirement","CANDIDATE_MAPPING"),
 "REQUESTS_EVIDENCE":("requirement|ehsr|operator_duty|document_slot|module_step|scenario_role_review","evidence_request","CANDIDATE_REQUEST_NOT_COLLECTED"),
 "HAS_ROLE_DUTY":("economic_role","operator_duty","CANDIDATE_MAPPING"),
 "DUTY_REFERENCES_CLAIM":("operator_duty","claim","CANDIDATE_MAPPING"),
 "MODULE_HAS_STEP":("assessment_module","module_step","CANDIDATE_MAPPING"),
 "CATEGORY_ROUTE_LOCATOR":("category","source_locator","CANDIDATE_ROUTE_REFERENCE"),
 "RETENTION_CUSTODIAN":("retention_rule","economic_role","CANDIDATE_MAPPING"),
 "DOCUMENT_EHSR_LINK":("document_slot","ehsr","CANDIDATE_MAPPING"),
 "EHSR_DOCUMENT_REVIEW":("ehsr","document_slot","CANDIDATE_MAPPING"),
 "EHSR_OPERATOR_ARTICLE_REVIEW":("ehsr","source_locator","CANDIDATE_MAPPING"),
 "SCENARIO_REQUIREMENT_REVIEW":("scenario","requirement","FICTIONAL_SCREENING"),
 "SCENARIO_EHSR_REVIEW":("scenario","ehsr","FICTIONAL_SCREENING"),
 "SCENARIO_HAS_RISK":("scenario","scenario_risk","FICTIONAL_SCREENING"),
 "SCENARIO_ROLE_REVIEW":("scenario","scenario_role_review","FICTIONAL_SCREENING"),
 "SCENARIO_STANDARD_REVIEW":("scenario","standard_edition","FICTIONAL_SCREENING"),
 "CHANGE_OF_SCENARIO":("change_scenario","scenario","FICTIONAL_SCREENING"),
 "CHANGE_EHSR_REVIEW":("change_scenario","ehsr","FICTIONAL_SCREENING"),
 "CHANGE_DOCUMENT_REVIEW":("change_scenario","document_slot","FICTIONAL_SCREENING"),
 "CHANGE_OPERATOR_REVIEW":("change_scenario","operator_duty","FICTIONAL_SCREENING"),
 "CHANGE_MODULE_REVIEW":("change_scenario","module_step","FICTIONAL_SCREENING"),
 "SYNTHETIC_IMPACT_LINK":("fixture_configuration|fixture_function|fixture_evidence","fixture_configuration|fixture_function|fixture_evidence","SYNTHETIC_ONLY"),
 "REVIEW_OF_CLAIM":("claim_review","claim","INTERNAL_REVIEW_NOT_APPROVAL"),
 "REVIEW_REFERENCES_OBSERVATION":("claim_review","source_observation","DOCUMENTARY_REFERENCE"),
 "OBSERVATION_OF_SOURCE":("source_observation","source","DOCUMENTARY_REFERENCE"),
 "PROPOSED_SUCCESSOR":("claim","claim","PROPOSED_CORRECTION_NOT_ADMITTED"),
 "OUTLINE_USES_CLAIM":("editorial_outline","claim","EDITORIAL_HOLD"),
 "FAMILY_HAS_EDITION":("standard_family","standard_edition","CATALOGUE_METADATA"),
 "PROPOSED_REVISION_OF":("standard_edition","standard_edition","CATALOGUE_METADATA"),
 "EDITION_REFERENCES_SOURCE":("standard_edition","source","DOCUMENTARY_REFERENCE"),
 "EDITION_SCREENED_IN":("standard_edition","edition_screen","SCOPED_SCREENING"),
 "EDITION_HAS_OJ_OBSERVATION":("standard_edition","oj_citation","OBSERVED_REFERENCE_NOT_PRODUCT_EFFECT"),
 "OJ_HAS_EN_REFERENCE_SET":("oj_citation","en_reference_set","OBSERVED_REFERENCE_NOT_PRODUCT_EFFECT"),
 "OJ_UNDER_LEGAL_ACT":("oj_citation","legal_act","OBSERVED_REFERENCE_NOT_PRODUCT_EFFECT"),
 "OJ_IN_DECISION":("oj_citation","legal_act","OBSERVED_REFERENCE_NOT_PRODUCT_EFFECT"),
 "OJ_REFERENCES_SOURCE":("oj_citation","source","DOCUMENTARY_REFERENCE"),
 "EDITION_ADOPTION_OBSERVATION":("standard_edition","national_adoption","CATALOGUE_METADATA_NOT_OJ"),
 "ADOPTION_REFERENCES_SOURCE":("national_adoption","source","DOCUMENTARY_REFERENCE"),
 "PUBLISHER_EXPECTS_SCOPE":("standard_edition","publisher_scope_expectation","PUBLISHER_EXPECTATION_NOT_OJ"),
 "ARCHITECTURE_REFERENCES_STANDARD":("architecture_decision","standard_edition","THEMATIC_RESEARCH_ONLY"),
 "ARCHITECTURE_REFERENCES_EHSR":("architecture_decision","ehsr","THEMATIC_RESEARCH_ONLY"),
 "ARCHITECTURE_REFERENCES_CLAIM":("architecture_decision","claim","THEMATIC_RESEARCH_ONLY"),
 "ARCHITECTURE_HAS_OPEN_GAP":("architecture_decision","architecture_gap","OPEN_OWNER_REVIEW"),
 "HANDOFF_ADDRESSES_GAP":("owner_handoff","architecture_gap","OPEN_OWNER_REVIEW"),
 "GAP_REFERENCES_OBSERVATION":("architecture_gap","architecture_observation","DOCUMENTARY_REFERENCE"),
 "ARCHITECTURE_REFERENCES_OBSERVATION":("architecture_decision","architecture_observation","DOCUMENTARY_REFERENCE"),
 "OJ_NOTE_REVIEWS_CLAIM":("oj_review_note","claim","INTERNAL_REVIEW_NOT_APPROVAL"),
 "OJ_NOTE_REFERENCES_SOURCE":("oj_review_note","source","DOCUMENTARY_REFERENCE"),
 "MONITOR_WATCHES_CLAIM":("monitor_source","claim","REVIEW_IMPACT_HINT"),
 "MONITOR_WATCHES_STANDARD":("monitor_source","standard_edition","REVIEW_IMPACT_HINT"),
 "MONITOR_WATCHES_SOURCE":("monitor_source","source","REVIEW_IMPACT_HINT"),
 "EVENT_WATCHES_SOURCE":("watch_event","monitor_source","ANNOUNCEMENT_NOT_PUBLICATION"),
}
KINDS={x for a,b,_ in REL.values() for x in (a+"|"+b).split("|")}
class Builder:
    def __init__(self,data):
        self.data=data; self.nodes={}; self.edges={}
    def n(self,id,kind,label,o,attrs=None):
        req(kind in KINDS and isinstance(id,str) and id and isinstance(label,str) and label,"node identity")
        resolve(self.data[o["input"]],o["pointer"])
        n={"id":id,"kind":kind,"label":label,"attributes":attrs if attrs is not None else {},"state":"HOLD","origins":[o]}
        if id in self.nodes:
            prev=self.nodes[id]
            req(all(prev[k]==n[k] for k in ("kind","label","attributes","state")),"node collision: "+id)
            if o not in prev["origins"]:
                prev["origins"].append(o)
        else:
            self.nodes[id]=n
        return id
    def e(self,s,p,t,o,qual=None):
        req(p in REL,"unknown predicate")
        resolve(self.data[o["input"]],o["pointer"])
        d={"from":s,"predicate":p,"to":t,"class":REL[p][2],"qualifiers":qual or {},"origin":o,"state":"HOLD"}
        key="edge:"+digest(d)
        req(key not in self.edges,"duplicate edge: "+key)
        self.edges[key]={"id":key,**d}
    def locator(self,s,loc,o):
        id=stable("locator",s,loc)
        self.n(id,"source_locator",loc,o,{"source_id":s,"locator":loc})
        # The locator has one edge per distinct origin, not one assumed equivalence.
        self.e(id,"LOCATOR_IN_SOURCE",s,o)
        return id
    def cite(self,id,s,loc,o,p="CITES_LOCATOR"):
        self.e(id,p,self.locator(s,loc,o),o)
    def evidence(self,id,label,o):
        if label:
            eid="request:"+id
            self.n(eid,"evidence_request",label,o,{"collection_state":"NOT_COLLECTED"})
            self.e(id,"REQUESTS_EVIDENCE",eid,o)
    def links(self,id,p,targets,o,qual=None):
        for i,t in enumerate(targets):
            self.e(id,p,t,child(o,i),qual)
    def group(self,ns,kind,label,o):
        return self.n(stable(ns,label),kind,label,o,{})
    def record(self,r,kind,label,o):
        return self.n(r["id"],kind,label,o,r)

def rows(data,k,field=None):
    v=data[k] if field is None else data[k][field]
    p="" if field is None else "/"+escape(field)
    for i,r in enumerate(v):
        yield r,origin(k,p+"/"+str(i))

def build(root=ROOT):
    m,manifest,d=read_inputs(root)
    b=Builder(d)
    # Exact original source identities; act grouping is a declared, scoped index.
    acts={"S01":"2006/42/EC","S18":"2006/42/EC","S02":"2023/1230","S17":"2023/1230","S20":"2023/1230","S03":"2026/1744","S04":"2024/1689","S05":"2024/2847","S06":"2024/2853","S07":"2023/988","S08":"2023/2854","S19":"2024/2748","S22":"2026/90364"}
    def act(n,o):
        return b.n("act:"+n,"legal_act",n,o,{"designation":n})
    def source(r,o):
        id=b.record(r,"source",r["title"],o)
        if id in acts:
            b.e(id,"SOURCE_OF_ACT",act(acts[id],o),o,{"association":"explicit_source_index"})
        return id
    for r,o in rows(d,"sources"):
        source(r,o)
    correction=d["critical"]["correction"]
    source(correction["proposed_source"],origin("critical","/correction/proposed_source"))
    for r,o in rows(d,"oj","sources"):
        b.record(r,"source",r["document"],o)
    # Claims are checked against the exact existing index; successor stays a proposal.
    index={x["id"]:x for x in d["index"]["records"]}
    seen=set()
    def claim(r,o,proposed=False):
        id=r["id"]
        if not proposed:
            req(id in index and digest(r)==index[id]["claim_sha256"] and index[id]["publication_state"]=="HOLD","claim digest/state "+id)
            req(id not in seen,"duplicate claim")
            seen.add(id)
        b.n(id,"claim",r["statement"],o,{"record":r,"admission":"PROPOSED_SUCCESSOR_NOT_ADMITTED" if proposed else "FROZEN_CANDIDATE"})
        for j,s in enumerate(r["sources"]):
            b.cite(id,s["source_id"],s["locator"],child(child(o,"sources"),j))
    for k in ("claim_a","claim_b","claim_b1","claim_b2","claim_b3"):
        for r,o in rows(d,k):
            claim(r,o)
    req(seen==set(index) and len(seen)==91,"claim completeness")
    claim(correction["proposed_claim"],origin("critical","/correction/proposed_claim"),True)
    req(correction["status"]=="PROPOSED_SUCCESSOR_NOT_ADMITTED" and correction["supersedes_candidate"]["claim_sha256"]==index["RC-C-005"]["claim_sha256"],"correction boundary")
    b.e(correction["supersedes_candidate"]["claim_id"],"PROPOSED_SUCCESSOR",correction["proposed_claim"]["id"],origin("critical","/correction"),{"admission":correction["status"]})
    for r,o in rows(d,"provisions"):
        id=b.n(stable("provision",r["source_id"],r["provision"]),"provision",r["provision"],o,r)
        b.cite(id,r["source_id"],r["provision"],o)
        b.links(id,"PROVISION_REFERENCES_CLAIM",r["claim_ids"],child(o,"claim_ids"))
    for r,o in rows(d,"requirements"):
        id=b.record(r,"requirement",r["topic"],o)
        b.e(id,"REQUIREMENT_REFERENCES_CLAIM",r["claim_id"],child(o,"claim_id"))
        b.evidence(id,r["evidence_types"],child(o,"evidence_types"))
        for j,sc in enumerate(r["scenario_ids"]):
            b.e(sc,"SCENARIO_REQUIREMENT_REVIEW",id,child(child(o,"scenario_ids"),j))
    for r,o in rows(d,"ehsr"):
        id=b.record(r,"ehsr",r["topic"],o)
        b.cite(id,r["source"]["source_id"],r["source"]["locator"],child(o,"source"))
        b.evidence(id,r["candidate_evidence"],child(o,"candidate_evidence"))
        b.links(id,"EHSR_REFERENCES_CLAIM",r["linked_claim_ids"],child(o,"linked_claim_ids"))
        b.links(id,"EHSR_REFERENCES_REQUIREMENT",r["prior_requirement_ids"],child(o,"prior_requirement_ids"))
    for k,kind,label in [("operators","operator_duty","topic"),("documents","document_slot","topic"),("modules","module_step","topic"),("categories","category","label")]:
        for r,o in rows(d,k):
            id=b.record(r,kind,r[label],o); s=r["source"]
            b.cite(id,s["source_id"],s["locator"],child(o,"source"))
            if "candidate_evidence" in r:
                b.evidence(id,r["candidate_evidence"],child(o,"candidate_evidence"))
            if k=="operators":
                role=b.group("role","economic_role",r["role"],child(o,"role"))
                b.e(role,"HAS_ROLE_DUTY",id,child(o,"role"))
                b.links(id,"DUTY_REFERENCES_CLAIM",r["prior_claim_ids"],child(o,"prior_claim_ids"))
            elif k=="documents":
                b.links(id,"DOCUMENT_EHSR_LINK",r["linked_ehsr_ids"],child(o,"linked_ehsr_ids"))
            elif k=="modules":
                mod=b.group("module","assessment_module",r["module"],child(o,"module"))
                b.e(mod,"MODULE_HAS_STEP",id,child(o,"module"))
            elif k=="categories":
                b.cite(id,s["source_id"],r["route_reference"],child(o,"route_reference"),"CATEGORY_ROUTE_LOCATOR")
    for r,o in rows(d,"retention"):
        id=b.record(r,"retention_rule",r["artifact"],o)
        b.cite(id,r["source_id"],r["locator"],o)
        role=b.group("role","economic_role",r["custodian"],child(o,"custodian"))
        b.e(id,"RETENTION_CUSTODIAN",role,child(o,"custodian"))
    for r,o in rows(d,"crosswalk"):
        id=r["ehsr_id"]
        for field in ("document_slot_candidates","specific_document_slots"):
            b.links(id,"EHSR_DOCUMENT_REVIEW",r[field],child(o,field),{"mapping":field,"applicability":r["applicability"],"limitation":r["limitation"]})
        for i,a in enumerate(r["operator_article_candidates"]):
            p=child(child(o,"operator_article_candidates"),i)
            b.cite(id,"S02","Article "+str(a),p,"EHSR_OPERATOR_ARTICLE_REVIEW")
    for r,o in rows(d,"scenarios"):
        id=b.record(r,"scenario",r["title"],o)
        for i,risk in enumerate(r["risks"]):
            p=child(child(o,"risks"),i)
            rid=b.n(stable("risk",id,risk),"scenario_risk",risk,p,{"scenario_id":id,"assessment":"FICTIONAL_NOT_ASSESSED"})
            b.e(id,"SCENARIO_HAS_RISK",rid,p)
        # Both directional registry views are preserved as independent provenance.
        b.links(id,"SCENARIO_REQUIREMENT_REVIEW",r["linked_requirements"],child(o,"linked_requirements"))
    for r,o in rows(d,"scenario_ehsr"):
        b.links(r["scenario_id"],"SCENARIO_EHSR_REVIEW",r["linked_requirement_ids"],child(o,"linked_requirement_ids"),{"applicability":r["applicability"]})
    for r,o in rows(d,"scenario_roles"):
        id=b.n("role-review:"+r["scenario_id"],"scenario_role_review",r["question"],o,r)
        b.e(r["scenario_id"],"SCENARIO_ROLE_REVIEW",id,child(o,"scenario_id"))
        b.cite(id,r["source"]["source_id"],r["source"]["locator"],child(o,"source"))
        b.evidence(id,r["required_review_evidence"],child(o,"required_review_evidence"))
    for r,o in rows(d,"changes"):
        id=b.record(r,"change_scenario",r["change"],o)
        b.e(id,"CHANGE_OF_SCENARIO",r["parent"],child(o,"parent"))
        for p,k in [("CHANGE_EHSR_REVIEW","ehsr_ids"),("CHANGE_DOCUMENT_REVIEW","document_ids"),("CHANGE_OPERATOR_REVIEW","operator_ids"),("CHANGE_MODULE_REVIEW","module_ids")]:
            b.links(id,p,r[k],child(o,k))
    for name,kind in d["fixture"]["nodes"].items():
        b.n("fixture:"+name,"fixture_"+kind,name,origin("fixture","/nodes/"+escape(name)),{"synthetic":True,"product_result":"NOT_ASSESSED"})
    for pair,o in rows(d,"fixture","edges"):
        b.e("fixture:"+pair[0],"SYNTHETIC_IMPACT_LINK","fixture:"+pair[1],o,{"synthetic":True})
    for r,o in rows(d,"critical","evidence"):
        id=b.n("review-evidence:"+r["id"],"source_observation",r["observation"],o,r)
        b.e(id,"OBSERVATION_OF_SOURCE",r["source_id"],child(o,"source_id"))
    for r,o in rows(d,"critical","records"):
        req(r["claim_sha256"]==index[r["claim_id"]]["claim_sha256"] and r["publication_state"]=="HOLD","review digest")
        id=b.n("review:"+r["claim_id"],"claim_review",r["disposition"],o,r)
        b.e(id,"REVIEW_OF_CLAIM",r["claim_id"],child(o,"claim_id"))
        for j,e in enumerate(r["evidence_ids"]):
            b.e(id,"REVIEW_REFERENCES_OBSERVATION","review-evidence:"+e,child(child(o,"evidence_ids"),j))
    for r,o in rows(d,"editorial","topics"):
        id=b.record(r,"editorial_outline",r["title"],o)
        b.links(id,"OUTLINE_USES_CLAIM",r["claims"],child(o,"claims"))
    def standard(r,o,proposed=False):
        id=b.n(r["id"],"standard_edition",r["designation"],o,{"record":r,"admission":"PROPOSED_EXTENSION" if proposed else "FROZEN_CANDIDATE"})
        fid=b.group("family","standard_family",r["family"],child(o,"family"))
        b.e(fid,"FAMILY_HAS_EDITION",id,child(o,"family"))
        if r.get("revision_of_candidate"):
            b.e(id,"PROPOSED_REVISION_OF",r["revision_of_candidate"],child(o,"revision_of_candidate"))
        if r.get("legacy_source_id"):
            b.e(id,"EDITION_REFERENCES_SOURCE",r["legacy_source_id"],child(o,"legacy_source_id"))
        if proposed:
            b.links(id,"EDITION_REFERENCES_SOURCE",r["evidence_ids"],child(o,"evidence_ids"))
            for j,text in enumerate(r["publisher_expected_mr_coverage"]):
                p=child(child(o,"publisher_expected_mr_coverage"),j)
                eid=b.n(stable("publisher-expectation",id,text),"publisher_scope_expectation",text,p,{"status":"PUBLISHER_EXPECTATION_NOT_OJ_VERIFIED"})
                b.e(id,"PUBLISHER_EXPECTS_SCOPE",eid,p)
    for r,o in rows(d,"standards","records"):
        standard(r,o)
    standard(d["oj"]["new_standard_candidate"],origin("oj","/new_standard_candidate"),True)
    for r,o in rows(d,"oj","edition_screening"):
        id=b.n("screen:"+r["standard_id"],"edition_screen",r["md_status"],o,r)
        b.e(r["standard_id"],"EDITION_SCREENED_IN",id,child(o,"standard_id"))
    for r,o in rows(d,"oj","citations"):
        id=b.record(r,"oj_citation",r["reference_set"],o)
        b.e(r["registry_standard_id"],"EDITION_HAS_OJ_OBSERVATION",id,child(o,"registry_standard_id"),{"relationship":r["relationship"]})
        en=b.group("en","en_reference_set",r["reference_set"],child(o,"reference_set"))
        b.e(id,"OJ_HAS_EN_REFERENCE_SET",en,child(o,"reference_set"))
        b.e(id,"OJ_UNDER_LEGAL_ACT",act(r["legal_act"],child(o,"legal_act")),child(o,"legal_act"))
        b.e(id,"OJ_IN_DECISION",act(r["decision"],child(o,"decision")),child(o,"decision"))
        b.links(id,"OJ_REFERENCES_SOURCE",r["evidence_ids"],child(o,"evidence_ids"))
    for r,o in rows(d,"oj","national_adoption_observations"):
        id=b.record(r,"national_adoption",r["designation"],o)
        b.e(r["registry_standard_id"],"EDITION_ADOPTION_OBSERVATION",id,child(o,"registry_standard_id"))
        b.links(id,"ADOPTION_REFERENCES_SOURCE",r["evidence_ids"],child(o,"evidence_ids"))
    for r,o in rows(d,"oj","claim_review_notes"):
        id=b.record(r,"oj_review_note",r["id"],o)
        b.links(id,"OJ_NOTE_REVIEWS_CLAIM",r["claims"],child(o,"claims"))
        b.links(id,"OJ_NOTE_REFERENCES_SOURCE",r["evidence"],child(o,"evidence"))
    for r,o in rows(d,"architecture","decisions"):
        id=b.record(r,"architecture_decision",r["title"],o)
        for p,k in [("ARCHITECTURE_REFERENCES_STANDARD","standard_ids"),("ARCHITECTURE_REFERENCES_EHSR","ehsr_ids"),("ARCHITECTURE_REFERENCES_CLAIM","claim_ids")]:
            b.links(id,p,r[k],child(o,k))
    for r,o in rows(d,"architecture","scenario_screening"):
        sc=r["scenario_id"]
        req(re.fullmatch(r"RC-F0[1-6]",sc) is not None and r["result"]=="UNDETERMINED","scenario alias")
        b.links(sc[3:],"SCENARIO_STANDARD_REVIEW",r["standards"],child(o,"standards"),{"scope_question":r["scope_question"],"result":r["result"]})
    delta=d["oj"]["new_standard_candidate"]
    for i,id in enumerate(delta["architecture_ids"]):
        b.e(id,"ARCHITECTURE_REFERENCES_STANDARD",delta["id"],origin("oj","/new_standard_candidate/architecture_ids/"+str(i)),{"source":"issuer metadata candidate"})
    for k in ("sources","trees","prs"):
        for r,o in rows(d,"reconciliation",k):
            b.n("arch-observation:"+r["id"],"architecture_observation",r["id"]+" "+r["repository"],o,r)
    for r,o in rows(d,"reconciliation","findings"):
        id=b.record(r,"architecture_gap",r["title"],o)
        for j,a in enumerate(r["architecture_ids"]):
            b.e(a,"ARCHITECTURE_HAS_OPEN_GAP",id,child(child(o,"architecture_ids"),j))
        for j,e in enumerate(r["evidence_ids"]):
            b.e(id,"GAP_REFERENCES_OBSERVATION","arch-observation:"+e,child(child(o,"evidence_ids"),j))
    for r,o in rows(d,"reconciliation","reconciliations"):
        for j,e in enumerate(r["evidence_ids"]):
            b.e(r["architecture_id"],"ARCHITECTURE_REFERENCES_OBSERVATION","arch-observation:"+e,child(child(o,"evidence_ids"),j))
    for r,o in rows(d,"reconciliation","handoffs"):
        id=b.record(r,"owner_handoff",r["workstream"],o)
        b.links(id,"HANDOFF_ADDRESSES_GAP",r["gap_ids"],child(o,"gap_ids"))
    for r,o in rows(d,"monitor","sources"):
        id=b.record(r,"monitor_source",r["label"],o)
        for p,k in [("MONITOR_WATCHES_CLAIM","claim_refs"),("MONITOR_WATCHES_STANDARD","standard_refs"),("MONITOR_WATCHES_SOURCE","oj_source_refs")]:
            b.links(id,p,r[k],child(o,k))
    event=d["monitor"]["expected_event"]; o=origin("monitor","/expected_event")
    id=b.record(event,"watch_event","Announced MR OJ publication watch",o)
    b.links(id,"EVENT_WATCHES_SOURCE",event["source_refs"],child(o,"source_refs"))
    nodes=sorted(b.nodes.values(),key=lambda x:x["id"])
    for n in nodes:
        n["origins"].sort(key=lambda o:(o["input"],o["pointer"]))
    edges=sorted(b.edges.values(),key=lambda x:x["id"])
    graph={"schema_version":SCHEMA,"baseline_commit":BASE,"as_of":m["as_of"],"scope":"Historical candidate graph; no new source retrieval, applicability, legal inference or safety assessment.","authority":AUTHORITY.copy(),"inputs":manifest,"nodes":nodes,"edges":edges}
    graph["stats"]=stats(graph)
    graph["content_sha256"]=digest(graph)
    validate_graph(graph,d)
    return graph

def stats(g):
    return {"nodes":len(g["nodes"]),"edges":len(g["edges"]),"node_kinds":dict(sorted(Counter(n["kind"] for n in g["nodes"]).items())),"predicates":dict(sorted(Counter(e["predicate"] for e in g["edges"]).items())),"inputs":len(g["inputs"])}

def validate_graph(g,data=None):
    req(g["schema_version"]==SCHEMA and g["baseline_commit"]==BASE and g["authority"]==AUTHORITY,"graph scope")
    req(g["content_sha256"]==digest({k:v for k,v in g.items() if k!="content_sha256"}),"graph digest")
    req(g["stats"]==stats(g),"graph stats")
    nodes={n["id"]:n for n in g["nodes"]}; edges={e["id"]:e for e in g["edges"]}
    req(len(nodes)==len(g["nodes"]) and len(edges)==len(g["edges"]),"duplicate graph identity")
    def check_origin(o):
        req(set(o)=={"input","pointer"} and o["input"] in g["inputs"],"origin scope")
        if data is not None:
            resolve(data[o["input"]],o["pointer"])
    for n in nodes.values():
        req(set(n)=={"id","kind","label","attributes","state","origins"} and n["kind"] in KINDS and n["state"]=="HOLD" and n["origins"],"node schema/state")
        for o in n["origins"]:
            check_origin(o)
    for e in edges.values():
        req(set(e)=={"id","from","predicate","to","class","qualifiers","origin","state"} and e["predicate"] in REL and e["state"]=="HOLD","edge schema/state")
        req(e["from"] in nodes and e["to"] in nodes,"dangling edge")
        a,b,c=REL[e["predicate"]]
        req(nodes[e["from"]]["kind"] in a.split("|") and nodes[e["to"]]["kind"] in b.split("|") and e["class"]==c,"edge endpoint/class")
        req(e["id"]=="edge:"+digest({k:v for k,v in e.items() if k!="id"}),"edge digest")
        check_origin(e["origin"])
        if e["predicate"]=="OJ_UNDER_LEGAL_ACT":
            r=nodes[e["from"]]["attributes"]
            req(r["legal_act"]=="2006/42/EC" and e["to"]=="act:"+r["legal_act"],"no cross-regime citation")
        if e["predicate"]=="EDITION_HAS_OJ_OBSERVATION":
            r=nodes[e["to"]]["attributes"]
            req(e["from"]==r["registry_standard_id"] and e["qualifiers"]=={"relationship":r["relationship"]},"exact citation binding")
        if e["predicate"]=="PROPOSED_SUCCESSOR":
            req(e["from"]=="RC-C-005" and e["to"]=="RC-C-092" and e["qualifiers"]["admission"]=="PROPOSED_SUCCESSOR_NOT_ADMITTED","correction not admitted")
    c=[n for n in nodes.values() if n["kind"]=="oj_citation"]
    req(len(c)==15 and all(n["attributes"]["legal_act"]=="2006/42/EC" and n["attributes"]["coverage_state"]=="UNASSESSED" for n in c),"OJ observation scope")
    req(nodes["RC-C-092"]["attributes"]["admission"]=="PROPOSED_SUCCESSOR_NOT_ADMITTED","successor candidate")
    req(nodes["RC-STD-035"]["attributes"]["record"]["oj_citation_id"] is None,"new EN not cited")
    req(all(n["attributes"]["collection_state"]=="NOT_COLLECTED" for n in nodes.values() if n["kind"]=="evidence_request"),"requests not evidence")
    req(all(n["attributes"]["synthetic"] is True for n in nodes.values() if n["kind"].startswith("fixture_")),"fixture scope")
    return g

def verified_export(g):
    validate_graph(g)
    req(canonical(g)==canonical(build()),"export differs from deterministic baseline")
    return g

def query(g,id,mode="neighbors"):
    ns={n["id"]:n for n in g["nodes"]}; req(id in ns,"unknown node")
    es=g["edges"]; root=ns[id]
    # Explicit, bounded named routes; never infer via general reachability.
    profiles={
      "standard":("standard_edition",{"FAMILY_HAS_EDITION","PROPOSED_REVISION_OF","EDITION_REFERENCES_SOURCE","EDITION_SCREENED_IN","EDITION_HAS_OJ_OBSERVATION","EDITION_ADOPTION_OBSERVATION","PUBLISHER_EXPECTS_SCOPE","ARCHITECTURE_REFERENCES_STANDARD","MONITOR_WATCHES_STANDARD"}),
      "requirement":("ehsr|requirement",{"CITES_LOCATOR","REQUESTS_EVIDENCE","EHSR_REFERENCES_REQUIREMENT","REQUIREMENT_REFERENCES_CLAIM","EHSR_REFERENCES_CLAIM","EHSR_DOCUMENT_REVIEW","DOCUMENT_EHSR_LINK","EHSR_OPERATOR_ARTICLE_REVIEW","ARCHITECTURE_REFERENCES_EHSR","SCENARIO_EHSR_REVIEW","SCENARIO_REQUIREMENT_REVIEW"}),
      "scenario":("scenario|change_scenario",{"SCENARIO_REQUIREMENT_REVIEW","SCENARIO_EHSR_REVIEW","SCENARIO_HAS_RISK","SCENARIO_ROLE_REVIEW","SCENARIO_STANDARD_REVIEW","CHANGE_OF_SCENARIO","CHANGE_EHSR_REVIEW","CHANGE_DOCUMENT_REVIEW","CHANGE_OPERATOR_REVIEW","CHANGE_MODULE_REVIEW"}),
      "claim":("claim",{"CITES_LOCATOR","REVIEW_OF_CLAIM","PROPOSED_SUCCESSOR","OJ_NOTE_REVIEWS_CLAIM","OUTLINE_USES_CLAIM","ARCHITECTURE_REFERENCES_CLAIM","MONITOR_WATCHES_CLAIM"}),
      "impact":("monitor_source",{"MONITOR_WATCHES_CLAIM","MONITOR_WATCHES_STANDARD","MONITOR_WATCHES_SOURCE"}),
    }
    req(mode=="neighbors" or mode in profiles,"unknown query mode")
    if mode!="neighbors":
        kinds,preds=profiles[mode]; req(root["kind"] in kinds.split("|"),"wrong query node kind")
    else:
        preds=set(REL)
    selected=[e for e in es if e["predicate"] in preds and id in (e["from"],e["to"])]
    # Only defined second hops, retaining explicit edges and original uncertainty.
    targets={e["to"] for e in selected if e["from"]==id}|{e["from"] for e in selected if e["to"]==id}
    if mode=="standard":
        selected += [e for e in es if e["from"] in targets and e["predicate"] in {"OJ_HAS_EN_REFERENCE_SET","OJ_UNDER_LEGAL_ACT","OJ_IN_DECISION","OJ_REFERENCES_SOURCE","ADOPTION_REFERENCES_SOURCE"}]
    elif mode=="claim":
        selected += [e for e in es if e["from"] in targets and e["predicate"] in {"REVIEW_REFERENCES_OBSERVATION","OJ_NOTE_REFERENCES_SOURCE","LOCATOR_IN_SOURCE"}]
    elif mode=="requirement":
        selected += [e for e in es if e["from"] in targets and e["predicate"]=="LOCATOR_IN_SOURCE"]
    elif mode=="impact":
        selected += [e for e in es if e["to"] in targets and e["predicate"] in {"OUTLINE_USES_CLAIM","ARCHITECTURE_REFERENCES_CLAIM","ARCHITECTURE_REFERENCES_STANDARD","PROPOSED_SUCCESSOR"}]
    selected=sorted({e["id"]:e for e in selected}.values(),key=lambda x:x["id"])
    ids={id}|{v for e in selected for v in (e["from"],e["to"])}
    result_nodes=[ns[k] for k in sorted(ids)]
    used={e["origin"]["input"] for e in selected}|{o["input"] for n in result_nodes for o in n["origins"]}
    return {"mode":mode,"root":id,"baseline_commit":BASE,"as_of":g["as_of"],"graph_sha256":g["content_sha256"],"authority":AUTHORITY.copy(),"interpretation":"Explicit documentary links only; not applicability, coverage, evidence sufficiency, complete impact or current law.","nodes":result_nodes,"edges":selected,"inputs":{k:g["inputs"][k] for k in sorted(used)}}

def main():
    parser=ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("stats")
    e=sub.add_parser("export"); e.add_argument("--out",type=Path,required=True)
    v=sub.add_parser("verify"); v.add_argument("file",type=Path)
    q=sub.add_parser("query"); q.add_argument("mode",choices=["neighbors","standard","requirement","scenario","claim","impact"]); q.add_argument("id")
    a=parser.parse_args()
    if a.cmd=="verify":
        verified_export(load_bytes(a.file.read_bytes())); print("PASS exact deterministic export; no legal or operational approval"); return
    g=build()
    if a.cmd=="export":
        with a.out.open("xb") as f:
            f.write(canonical(g)+b"\n")
        print("RC-KG",json.dumps(g["stats"],sort_keys=True),"sha256",g["content_sha256"])
    elif a.cmd=="stats":
        print(json.dumps({**g["stats"],"sha256":g["content_sha256"],"authority":AUTHORITY},indent=2))
    else:
        print(json.dumps(query(g,a.id,a.mode),ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
