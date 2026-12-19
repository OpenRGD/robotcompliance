#!/usr/bin/env python3
"""Documentary public projection. Never publishes a raw monitor report."""
import hashlib
import importlib.util
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MON=ROOT/"research/monitoring/RC-004A"
spec=importlib.util.spec_from_file_location("rc_monitor_owner",MON/"monitor.py")
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
PINS={
    "research/monitoring/RC-004A/sources.json":"505c9bfb5083978ec9b83a0817da97d5bc46370a",
    "research/standards/RC-003B/oj-evidence.json":"f228e8d9d72eb5e893749de0ea93d9e76d2c053d",
    "research/standards/RC-003B.1/observation.json":"312be5047a87a29c79c7e8a3b6b2f57047f86051",
}
TOPICS={"machinery":"Machinery","standards":"Harmonised standards","cybersecurity":"Cybersecurity","liability":"Product liability"}
KINDS={"published_act":"Published act","legal_date":"Date in legislation","issuer_update":"Issuer update","commission_announcement":"Commission announcement","expected_event":"Expected event — not confirmed"}
STATUSES={
    "BASELINE_OBSERVED":"Baseline observation",
    "UNCHANGED_OBSERVATION":"No change detected",
    "REPRESENTATION_CHANGED":"Representation changed",
    "CONTENT_CHANGE_CANDIDATE":"Change signal — review required",
    "FEED_CHANGE_CANDIDATE":"Feed change signal — review required",
    "SOURCE_ERROR":"Source access unsuccessful",
}
PUBLIC_SOURCE_LABELS=[
    "EUR-Lex — Official Journal feed",
    "Commission — Machinery Regulation standards",
    "Commission — Machinery Directive standards",
    "EUR-Lex — Machinery Regulation",
    "EUR-Lex — AI Act",
    "EUR-Lex — Cyber Resilience Act",
    "EUR-Lex — Product Liability Directive",
    "EUR-Lex — Product Liability corrigendum",
    "ISO — service robot safety edition 2",
    "CENELEC — EN 50742 announcement",
]
ALLOWED_HOSTS={"eur-lex.europa.eu","single-market-economy.ec.europa.eu","www.iso.org","www.cencenelec.eu"}
ROUTES={"/regulations","/standards"}
RUN_BASE="https://github.com/OpenRGD/robotcompliance/actions/runs/"

def need(ok,message):
    if not ok: raise ValueError(message)
def exact(o,keys):
    need(type(o) is dict and set(o)==set(keys),"unexpected fields")
def valid_date(value):
    need(type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}",value),"invalid calendar date")
    return date.fromisoformat(value)
def safe_url(url):
    need(type(url) is str and 0<len(url)<=1000,"source URL")
    p=urlsplit(url)
    need(p.scheme=="https" and p.netloc in ALLOWED_HOSTS and not p.fragment,"source origin")
    return url
def read_inputs():
    out=[]
    for path,blob in PINS.items():
        p=ROOT/path
        need(owner.git_blob(p)==blob,"pinned source drift: "+path)
        out.append(owner.load(p))
    config,oj,observation=out
    owner.validate_config(config)
    return config,oj,observation
def status_rows(config,rows,good,total,outcome):
    ids=[x["id"] for x in config["sources"]]
    need(type(rows) is list and len(rows)==len(ids)==10,"source count")
    for row in rows:
        exact(row,("source_id","status"))
        need(type(row["status"]) is str and row["status"] in STATUSES,"unknown observation status")
    need([r["source_id"] for r in rows]==ids,"source inventory/order")
    actual=sum(r["status"]!="SOURCE_ERROR" for r in rows)
    need(type(good) is int and good==actual and type(total) is int and total==len(ids),"inconsistent counts")
    need(outcome==("OBSERVED_ALL" if actual==total else "PARTIAL_SOURCE_ACCESS" if actual else "NO_VALID_OBSERVATION"),"inconsistent outcome")
    return [{"label":label,"url":safe_url(src["url"]),"status":row["status"],"label_status":STATUSES[row["status"]]}
            for src,row,label in zip(config["sources"],rows,PUBLIC_SOURCE_LABELS)]

def watch_state(config,when):
    need(owner.time_ok(when),"observation timestamp")
    return "DUE_REVIEW_NOT_PROOF_OF_PUBLICATION" if valid_date(when[:10])>=valid_date(config["expected_event"]["date"]) else "AWAIT_ANNOUNCED_EVENT"

def from_report(config,report,expected_run_id,head_sha):
    """Output a candidate ONLY; an independent versioned receipt is required for display."""
    exact(report,("version","run_id","previous_run_id","checked_at","config_sha256","outcome","successful_observations","source_count","results","review_queue","event_watch","authority"))
    need(type(expected_run_id) is int and expected_run_id>0 and report["run_id"]==expected_run_id and type(report["run_id"]) is int,"run identity")
    need(type(head_sha) is str and re.fullmatch(r"[0-9a-f]{40}",head_sha),"head identity")
    need(report["version"]==1 and report["config_sha256"]==owner.digest(config),"monitor config mismatch")
    need(report["authority"]==owner.AUTHORITY,"monitor authority boundary")
    when=report["checked_at"]
    state=watch_state(config,when)
    event=report["event_watch"]
    exact(event,("id","announced_date","state","actual_oj_publication","official_decision_id"))
    need(event["id"]==config["expected_event"]["id"] and event["announced_date"]==config["expected_event"]["date"] and event["state"]==state and event["actual_oj_publication"] is None and event["official_decision_id"] is None,"watch state cannot establish publication")
    need(type(report["results"]) is list and len(report["results"])==10,"results")
    rows=[]
    for r in report["results"]:
        exact(r,("source_id","status","error","last_good_at","previous_fingerprint","observed_fingerprint","details","claim_refs","standard_refs","priority"))
        rows.append({"source_id":r["source_id"],"status":r["status"]})
    status_rows(config,rows,report["successful_observations"],report["source_count"],report["outcome"])
    return {"version":"rc-monitor-status-v1","review_state":"PENDING_REVIEW","origin":"REPORT_JSON","run_id":expected_run_id,"head_sha":head_sha,"reported_at":when,
            "outcome":report["outcome"],"successful_observations":report["successful_observations"],"source_count":report["source_count"],"watch_state":state,"results":rows,
            "source_note":"Automated technical status candidate. Review run origin and exact report before admitting."}

def reviewed_status(config,r):
    exact(r,("version","review_state","origin","run_id","head_sha","reported_at","outcome","successful_observations","source_count","watch_state","results","source_note"))
    need(r["version"]=="rc-monitor-status-v1" and r["review_state"]=="TECHNICAL_LOG_REVIEW","unreviewed receipt")
    need(r["origin"] in {"WORKFLOW_LOG_SUMMARY","REPORT_JSON"},"unknown receipt origin")
    need(type(r["run_id"]) is int and r["run_id"]>0 and type(r["head_sha"]) is str and re.fullmatch(r"[0-9a-f]{40}",r["head_sha"]),"run identity")
    need(r["watch_state"]==watch_state(config,r["reported_at"]),"invalid watch status")
    rows=status_rows(config,r["results"],r["successful_observations"],r["source_count"],r["outcome"])
    return {"run_url":RUN_BASE+str(r["run_id"]),"reported_at":r["reported_at"],"successful_observations":r["successful_observations"],"source_count":r["source_count"],"outcome":r["outcome"],
            "origin_label":"Workflow console summary" if r["origin"]=="WORKFLOW_LOG_SUMMARY" else "Monitor report","rows":rows}

def timeline(config,oj,observation,t):
    exact(t,("version","reviewed_on","review_scope","events"))
    need(t["version"]=="rc-reviewed-timeline-v1" and t["review_scope"]=="SELECTED_PRIMARY_SOURCE_METADATA_AND_DATE_EXCERPTS","timeline review scope")
    reviewed=valid_date(t["reviewed_on"])
    need(observation["status"]=="AWAIT_AUTHENTIC_OJ" and observation["actual_publication"] is None and observation["act"] is None and observation["actual_rows_ingested"]==0 and observation["publication_state"]=="HOLD","new MR source needs new reviewed projection")
    need(reviewed>=valid_date(observation["observed_on"]),"review older than source observation")
    need(config["expected_event"]["date"]==observation["expected_publication"]==oj["mr_transition"]["expected_oj_publication"],"watch date drift")
    need(type(t["events"]) is list and 0<len(t["events"])<=100,"timeline size")
    by={}
    for x in t["events"]:
        exact(x,("id","date","topic","kind","title","summary","sources","route"))
        need(type(x["id"]) is str and re.fullmatch(r"[a-z0-9-]{1,60}",x["id"]) and x["id"] not in by,"event identity")
        when=valid_date(x["date"])
        need(x["topic"] in TOPICS and x["kind"] in KINDS and x["route"] in ROUTES,"unknown timeline field")
        need(x["kind"] in {"expected_event","legal_date"} or when<=reviewed,"future observation")
        need(type(x["title"]) is str and 0<len(x["title"])<=160 and type(x["summary"]) is str and 0<len(x["summary"])<=500,"timeline copy")
        need(type(x["sources"]) is list and 1<=len(x["sources"])<=4,"source count")
        for s in x["sources"]:
            exact(s,("url","locator"))
            safe_url(s["url"])
            need(type(s["locator"]) is str and 0<len(s["locator"])<=220,"source locator")
        by[x["id"]]=x
    need(sum(x["kind"]=="expected_event" for x in by.values())==1,"one expected OJ event")
    for key,expected,kind in [("mr-list-adoption",observation["adoption_reported"],"commission_announcement"),
        ("mr-oj-watch",observation["expected_publication"],"expected_event"),
        ("mr-general-application",observation["ordinary_application"],"legal_date"),
        ("md-decision-repeal",oj["decision_chain"]["repeal_date"],"legal_date")]:
        need(key in by and by[key]["date"]==expected and by[key]["kind"]==kind,"event source reconciliation: "+key)
    return {"reviewed_on":t["reviewed_on"],"calendar":[x for x in sorted(by.values(),key=lambda x:(x["date"],x["id"])) if valid_date(x["date"])>=reviewed],
            "history":[x for x in sorted(by.values(),key=lambda x:(x["date"],x["id"]),reverse=True) if valid_date(x["date"])<reviewed]}

def project():
    config,oj,obs=read_inputs()
    t=timeline(config,oj,obs,owner.load(HERE/"reviewed-events.json"))
    t["status"]=reviewed_status(config,owner.load(HERE/"run-receipt.json"))
    need(valid_date(t["status"]["reported_at"][:10])<=valid_date(t["reviewed_on"]),"run after review date")
    return t

if __name__=="__main__":
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--run-id",type=int,required=True)
    p.add_argument("--head-sha",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    c,_,_=read_inputs()
    result=from_report(c,owner.load(a.report),a.run_id,a.head_sha)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")

    print("RC-PUBLIC-STATUS-CANDIDATE",result["review_state"],result["outcome"],"sources",str(result["successful_observations"])+"/"+str(result["source_count"]))
