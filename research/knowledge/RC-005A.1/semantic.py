#!/usr/bin/env python3
"""Snapshot-bound research queries and outline packets, not a CMS or legal engine."""
from argparse import ArgumentParser
import copy
from pathlib import Path
import re
import sys
import unicodedata
from jsonschema import Draft202012Validator

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"RC-005A"))
import graph

GRAPH_SHA="1f144296049ebf4a0cdd3f1befaab3e4656aa76eabbfb1217165de5b37296169"
RELEASE="cd9e46c878eacc77dace7cabfe97715d50af7d49"
MAX_REQUEST=8192
MAX_PACKET=512*1024
MAX_RESPONSE=2*1024*1024
REQUEST=Draft202012Validator(graph.load_bytes((HERE/"request.schema.json").read_bytes()))
PACKET=Draft202012Validator(graph.load_bytes((HERE/"outline-packet.schema.json").read_bytes()))
LIMITATION="Historical research snapshot, not current law, applicability, legal presumption, safety or editorial approval. Missing matches do not establish absence."
def require(ok,msg):
    if not ok:
        raise ValueError(msg)
def schema_check(v,schema,label):
    if not schema.is_valid(v):
        raise ValueError(label)
def decode(raw,cap):
    require(type(raw) is bytes and 0<len(raw)<=cap,"input size")
    return graph.load_bytes(raw)
def tokens(text):
    return re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",text).casefold(),re.UNICODE)
def unique_origins(xs):
    return sorted({(x["input"],x["pointer"]):x for x in xs}.values(),key=lambda x:(x["input"],x["pointer"]))

class ResearchQuery:
    def __init__(self):
        # Regenerate from the canonical pinned files; do not accept a caller's graph.
        g=graph.build()
        require(g["content_sha256"]==GRAPH_SHA,"snapshot drift")
        self.g=g
        self.nodes={n["id"]:n for n in g["nodes"]}
        self.edges=g["edges"]
    def provenance(self,o):
        x=self.g["inputs"][o["input"]]
        return {**o,"path":x["path"],"git_blob":x["git_blob"],"sha256":x["sha256"],
                "repository_url":"https://github.com/OpenRGD/robotcompliance/blob/"+self.g["baseline_commit"]+"/"+x["path"]}
    def origins(self,os):
        return [self.provenance(o) for o in unique_origins(os)]
    def envelope(self,operation):
        return {"version":"rc-response-v1","operation":operation,"graph_sha256":GRAPH_SHA,"graph_release_commit":RELEASE,
                "source_baseline_commit":self.g["baseline_commit"],"as_of":self.g["as_of"],
                "authority":copy.deepcopy(graph.AUTHORITY),"limitation":LIMITATION}
    def summary(self,n):
        label=n["label"] if n["id"]!="RC-C-005" else "Historical claim RC-C-005 — obsolete date; consult proposed RC-C-092"
        return {"id":n["id"],"kind":n["kind"],"label":label,"state":"HOLD","origins":self.origins(n["origins"])}
    def page(self,items,r):
        offset,limit=r["offset"],r["limit"]
        stop=min(offset+limit,len(items))
        return {"offset":offset,"limit":limit,"total":len(items),
                "next_offset":stop if stop<len(items) else None},items[offset:stop]
    def search(self,r):
        tt=tokens(r["text"])
        require(0<len(tt)<=32,"search tokens")
        folded=r["text"].strip().casefold()
        matched=[]
        for n in self.nodes.values():
            if "kind" in r and n["kind"]!=r["kind"]:
                continue
            label=self.summary(n)["label"]
            hay=set(tokens(n["id"]+" "+label))
            exact=n["id"].casefold()==folded
            if exact or set(tt)<=hay:
                matched.append((0 if exact else 1, n["id"],n))
        matched.sort(key=lambda t:(t[0],t[1]))
        paging,rows=self.page(matched,r)
        return {**self.envelope("search"),"match_method":"EXACT_ID_OR_ALL_NORMALIZED_LABEL_TOKENS","page":paging,
                "items":[self.summary(n) for _,_,n in rows]}
    def inspect(self,r):
        v=graph.query(self.g,r["node_id"],r["mode"])
        page,edges=self.page(v["edges"],r)
        ids={r["node_id"]}|{x for e in edges for x in (e["from"],e["to"])}
        nodes=[]
        for id in sorted(ids):
            n=self.nodes[id]; row={**self.summary(n),"attributes":copy.deepcopy(n["attributes"])}
            # Preserve the frozen original in the graph, never present its old date
            # as a usable candidate quotation through the query interface.
            if id=="RC-C-005":
                row["attributes"]={"admission":"FROZEN_CANDIDATE","currentness":"OBSOLETE_DATE_DO_NOT_REUSE",
                                   "proposed_successor_id":"RC-C-092"}
            nodes.append(row)
        return {**self.envelope("inspect"),"root":r["node_id"],"mode":r["mode"],"page":page,
                "nodes":nodes,"edges":[{**e,"origin":self.provenance(e["origin"])} for e in edges]}
    def outline(self,id):
        require(id in self.nodes and self.nodes[id]["kind"]=="editorial_outline","outline ID")
        n=self.nodes[id]; row=n["attributes"]
        require(row["status"]=="outline_only" and row["publication_state"]=="HOLD","outline scope")
        claim_rows=[]; bibliography={}
        for cid in row["claims"]:
            c=self.nodes[cid]; a=c["attributes"]; record=a["record"]
            rev=self.nodes["review:"+cid]
            require(a["admission"]=="FROZEN_CANDIDATE" and rev["attributes"]["publication_state"]=="HOLD","claim admission")
            obsolete=cid=="RC-C-005"
            claim_rows.append({"id":cid,"admission":a["admission"],
                "candidate_text":None if obsolete else record["statement"],
                "review_disposition":rev["attributes"]["disposition"],"review_note":rev["attributes"]["review_note"],
                "limitations":record.get("limitations"),
                "currentness":"OBSOLETE_DATE_DO_NOT_REUSE" if obsolete else "HISTORICAL_SNAPSHOT_NOT_CURRENT_LAW",
                "proposed_successor_id":"RC-C-092" if obsolete else None,
                "origins":self.origins(c["origins"]+rev["origins"])})
            for e in self.edges:
                if e["from"]!=cid or e["predicate"]!="CITES_LOCATOR":
                    continue
                loc=self.nodes[e["to"]]; sid=loc["attributes"]["source_id"]; source=self.nodes[sid]
                url=source["attributes"]["url"]
                require(url.startswith("https://"),"source URL")
                key=(sid,loc["attributes"]["locator"])
                if key not in bibliography:
                    bibliography[key]={"source_id":sid,"title":source["label"],"url":url,"locator":key[1],
                        "claim_ids":[],"verification_status":"UNVERIFIED_FOR_CMS","verified_at":None,"origins":[]}
                item=bibliography[key]
                if cid not in item["claim_ids"]:
                    item["claim_ids"].append(cid)
                item["origins"].extend([e["origin"],*source["origins"]])
        bib=[]
        for key,item in sorted(bibliography.items()):
            item["claim_ids"].sort()
            item["origins"]=self.origins(item["origins"])
            bib.append(item)
        p={"version":"rc-outline-v1","graph_sha256":GRAPH_SHA,"graph_release_commit":RELEASE,
           "source_baseline_commit":self.g["baseline_commit"],"as_of":self.g["as_of"],"target_domain":"robotcompliance.eu",
           "target_binding":"OWNER_REVIEW_REQUIRED_NOT_REGISTERED_BY_PACKET","outline_id":id,
           "title":row["title"],"language":"en","angle":row["angle"],"open_questions":row["blocked"],
           "outline_origins":self.origins(n["origins"]),"claims":claim_rows,"bibliography":bib,
           "state":"OUTLINE_ONLY_NO_CMS_WRITE","authority":copy.deepcopy(graph.AUTHORITY)}
        p["packet_sha256"]=graph.digest(p)
        schema_check(p,PACKET,"packet schema")
        require(len(graph.canonical(p))<=MAX_PACKET,"packet size")
        return p
    def execute(self,r):
        require(len(graph.canonical(r))<=MAX_REQUEST,"request size")
        schema_check(r,REQUEST,"request schema")
        op=r["operation"]
        response=self.search(r) if op=="search" else self.inspect(r) if op=="inspect" else self.outline(r["outline_id"])
        require(len(graph.canonical(response))<=MAX_RESPONSE,"response size")
        return response
    def verify_packet(self,p):
        schema_check(p,PACKET,"packet schema")
        require(p["packet_sha256"]==graph.digest({k:v for k,v in p.items() if k!="packet_sha256"}),"packet digest")
        require(graph.canonical(p)==graph.canonical(self.outline(p["outline_id"])),"packet differs from canonical preparation")
        return p

def main():
    parser=ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("execute");s.add_argument("request",type=Path);s.add_argument("--out",type=Path)
    v=sub.add_parser("verify-packet");v.add_argument("packet",type=Path)
    e=sub.add_parser("export-outlines");e.add_argument("--out-dir",type=Path,required=True)
    args=parser.parse_args(); service=ResearchQuery()
    if args.cmd=="execute":
        result=service.execute(decode(args.request.read_bytes(),MAX_REQUEST))
        raw=graph.canonical(result)+b"\n"
        if args.out:
            with args.out.open("xb") as f:f.write(raw)
        else:
            sys.stdout.buffer.write(raw)
    elif args.cmd=="verify-packet":
        service.verify_packet(decode(args.packet.read_bytes(),MAX_PACKET)); print("PASS exact outline; no CMS write or publication")
    else:
        args.out_dir.mkdir(parents=True,exist_ok=False)
        manifest=[]
        for i in range(1,8):
            id=f"RC-P{i:03d}";p=service.outline(id);service.verify_packet(p)
            (args.out_dir/(id+".json")).write_bytes(graph.canonical(p)+b"\n")
            manifest.append({"id":id,"claims":len(p["claims"]),"bibliography_rows":len(p["bibliography"]),"packet_sha256":p["packet_sha256"]})
        (args.out_dir/"manifest.json").write_bytes(graph.canonical({"version":"rc-outline-manifest-v1","graph_sha256":GRAPH_SHA,"packets":manifest,"authority":graph.AUTHORITY})+b"\n")
        print("RC-SEMANTIC",graph.canonical({"packets":manifest,"graph_sha256":GRAPH_SHA}).decode())
if __name__=="__main__":
    main()
