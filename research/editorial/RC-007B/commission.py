#!/usr/bin/env python3
"""Editorial preparation from the existing graph; no CMS mutation or publication."""
from argparse import ArgumentParser
from pathlib import Path
import copy
import re
import sys
import json
from urllib.parse import urlparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"research/knowledge/RC-005A.1"))
import semantic
from semantic import graph

BASE="7eda3a9d6090f7fecd445b85c2b1f05676b4af1d"
PINS={
 "research/standards/RC-003B/oj-evidence.json":"f228e8d9d72eb5e893749de0ea93d9e76d2c053d",
 "research/milestones/RC-002B.3/experiment-results.json":"777d3de21e711bc10dadc962c3cacbfc21342899"
}
IDS={f"RC-P{i:03}" for i in range(1,8)}
AUTH={"cms":"NOT_ADMITTED","editorial":"HOLD","source_attestation":"NOT_PERFORMED","publication":"NOT_AUTHORISED","product_conformity":"NOT_ASSESSED","operational_authority":"NONE"}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):
    return graph.load_bytes(p.read_bytes())
def checked_input(path):
    raw=(ROOT/path).read_bytes()
    require(graph.blob(raw)==PINS[path],"input drift: "+path)
    return graph.load_bytes(raw)
def link_ok(url):
    p=urlparse(url)
    return p.scheme=="https" and bool(p.hostname) and not p.username and not p.password
def plain(s,cap):
    require(isinstance(s,str) and 0<len(s.strip())<=cap and "\n" not in s and "\r" not in s and "<" not in s and ">" not in s,"plain text")
    return s
class Commission:
    def __init__(self):
        self.q=semantic.ResearchQuery()
        self.plan=read(HERE/"commissioning.json")
        m=self.plan
        require(m["version"]=="rc-commissioning-v1" and m["site_code_proposed"]=="robotcompliance" and m["domain"]=="robotcompliance.eu" and m["content_type_proposed"]=="post" and m["language"]=="en" and m["publication"]=="HOLD" and m["cms_admission"]=="PENDING_OWNER_ACCEPTANCE","site/authority")
        require(len(m["order"])==7 and set(m["order"])==IDS,"queue")
        require(set(m["manuscript_ids"])=={"RC-P001","RC-P004","RC-P007"},"pilot scope")
        self.packets={i:self.q.verify_packet(self.q.outline(i)) for i in sorted(IDS)}
        oj=checked_input("research/standards/RC-003B/oj-evidence.json")
        require(oj["mr_transition"]["actual_oj_publication_date"] is None,"OJ baseline changed")
        self.extra={}
        observed={s["id"]:s for s in m["source_observations"]}
        for i,s in enumerate(oj["sources"]):
            if s["id"] in observed:
                self.extra[s["id"]]={"source_id":s["id"],"title":s["document"],"url":s["url"],"locator":observed[s["id"]]["scope"],"observation_date":observed[s["id"]]["observed_on"],"origin":{"path":"research/standards/RC-003B/oj-evidence.json","git_blob":PINS["research/standards/RC-003B/oj-evidence.json"],"pointer":f"/sources/{i}"}}
        require(set(self.extra)==set(observed),"supplemental sources")
        path="research/milestones/RC-002B.3/experiment-results.json"
        ex=checked_input(path)
        a,b,c=(ex["methods"][k] for k in ("direct_edge_only","full_review","transitive"))
        require((ex["cases"],ex["evidence_per_case"],a["missed"],b["flags"],c["flags"],c["missed"],c["unnecessary"])==(10,6,22,60,25,0,0),"synthetic experiment")
        require(ex["hidden_edge"]["honest_incomplete"]["status"]=="HOLD_INCOMPLETE_GRAPH" and ex["conformity"]=="NOT_ASSESSED","negative control")
        reduction=(b["flags"]-c["flags"])/b["flags"]*100
        self.experiment_summary=f"In this fixture, direct-edge screening missed {a['missed']} expected review items. Full review flagged {b['flags']} items, including {b['unnecessary']} unnecessary flags. Transitive traversal flagged {c['flags']} items with no missed or unnecessary flags against the fixture labels, a {reduction:.1f}% reduction in flagged items relative to full review."
        self.extra["RC-EVID-EXPERIMENT"]={"source_id":"RC-EVID-EXPERIMENT","title":"RC-002B.3 synthetic experiment results","url":"https://github.com/OpenRGD/robotcompliance/blob/"+BASE+"/"+path,"locator":"methods; hidden_edge; per_case","observation_date":m["date"],"origin":{"path":path,"git_blob":PINS[path],"pointer":""}}
    def draft(self,doc):
        require(set(doc)=={"id","slug","title","summary","review_questions","sections"},"manuscript fields")
        id=doc["id"];require(id in self.plan["manuscript_ids"],"manuscript scope")
        packet=self.packets[id]
        require(doc["title"]==packet["title"] and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",doc["slug"]) and len(doc["slug"])<=120,"outline title/slug")
        plain(doc["summary"],500)
        require(len(doc["review_questions"])>=2,"review questions")
        for t in doc["review_questions"]:plain(t,600)
        claim_rows={c["id"]:c for c in packet["claims"]}
        sources=[]; source_index={}; section_records=[]; markdown=[]
        used=set(); source_numbers={}
        def add(source):
            k=(source["source_id"],source["locator"])
            if k not in source_index:
                require(link_ok(source["url"]),"source url")
                row=copy.deepcopy(source)
                row["verification_status"]="UNVERIFIED_FOR_CMS"
                row["verified_at"]=None
                row["row_number"]=len(sources)+1
                sources.append(row);source_index[k]=row["row_number"]
            return source_index[k]
        require(3<=len(doc["sections"])<=8,"sections")
        for i,s in enumerate(doc["sections"],1):
            require(set(s)=={"heading","paragraphs","claim_ids","supplemental_source_ids"},"section fields")
            h=plain(s["heading"],160)
            c=s["claim_ids"];extra=s["supplemental_source_ids"]
            require(len(c)==len(set(c)) and set(c)<=set(claim_rows) and (c or extra),"claim coverage")
            require("RC-C-005" not in c and "RC-C-092" not in c,"obsolete or unadmitted claim")
            require(len(extra)==len(set(extra)) and set(extra)<=set(self.extra),"supplemental reference")
            if "RC-C-006" in c:require({"OJ-S07","OJ-S08"}<=set(extra),"historical claim needs dated update")
            require(all(claim_rows[x]["candidate_text"] is not None for x in c),"claim unavailable")
            used.update(c)
            nums=set()
            for row in packet["bibliography"]:
                if set(row["claim_ids"])&set(c):
                    nums.add(add(row))
            for x in extra:nums.add(add(self.extra[x]))
            require(bool(nums),"section sources")
            paragraphs=[]
            for text in s["paragraphs"]:
                if text=="{{experiment_summary}}":
                    require(id=="RC-P007" and "RC-EVID-EXPERIMENT" in extra,"experiment substitution")
                    text=self.experiment_summary
                text=plain(text,3000)
                require("{{" not in text and "}}" not in text,"unresolved placeholder")
                paragraphs.append(text)
            require(bool(paragraphs),"empty section")
            markdown.extend(["## "+h,"",*sum(([p,""] for p in paragraphs),[])])
            markdown.extend(["Sources: "+", ".join("["+str(n)+"]" for n in sorted(nums))+".",""])
            section_records.append({"section":i,"heading":h,"claim_ids":c,"supplemental_source_ids":extra,"source_numbers":sorted(nums),"editorial_state":"REVIEW_REQUIRED"})
        markdown.extend(["## Sources",""])
        for row in sources:
            markdown.extend([f"- [{row['row_number']}] [{row['title']}]({row['url']}) — {row['locator']}"])
        markdown.extend(["","Research article candidate. No product-specific assessment or independent specialist approval.",""])
        body="\n".join(markdown)
        require(2000<=len(body)<=250000 and "<script" not in body.lower(),"body scope")
        out={"version":"rc-editorial-draft-v1","target":{"domain":"robotcompliance.eu","proposed_site_code":"robotcompliance","binding":"NOT_ADMITTED"},"outline_id":id,"outline_packet_sha256":packet["packet_sha256"],"graph_sha256":packet["graph_sha256"],"source_baseline_commit":packet["source_baseline_commit"],"as_of":self.plan["date"],"content_type_proposed":"post","language":"en","proposed_slug":doc["slug"],"title":doc["title"],"summary":doc["summary"],"body":{"format":"markdown_v1","markdown":body},"section_provenance":section_records,"source_rows":sources,"unused_outline_claim_ids":sorted(set(claim_rows)-used),"review_questions":[packet["open_questions"],*doc["review_questions"]],"author_status":"AUTHOR_AND_RIGHTS_REVIEW_PENDING","authority":copy.deepcopy(AUTH),"state":"PREPARED_FOR_OWNER_REVIEW_NOT_IMPORTED"}
        out["draft_sha256"]=graph.digest(out)
        return out
    def load_doc(self,id):
        require(id in self.plan["manuscript_ids"],"manuscript scope")
        return read(HERE/"manuscripts"/(id+".json"))
    def verify(self,p):
        require(p["outline_id"] in self.plan["manuscript_ids"],"manuscript scope")
        require(graph.canonical(p)==graph.canonical(self.draft(self.load_doc(p["outline_id"]))),"draft differs from canonical preparation")
        return p
    def build(self):
        drafts={id:self.draft(self.load_doc(id)) for id in self.plan["manuscript_ids"]}
        require(len({x["proposed_slug"] for x in drafts.values()})==len(drafts),"slug collision")
        queue=[{"id":id,"title":self.packets[id]["title"],"state":"MANUSCRIPT_PREPARED_REVIEW_REQUIRED" if id in drafts else "OUTLINE_ONLY","outline_packet_sha256":self.packets[id]["packet_sha256"],"draft_sha256":drafts[id]["draft_sha256"] if id in drafts else None,"cms_state":"NOT_IMPORTED","editorial":"HOLD"} for id in self.plan["order"]]
        return drafts,{"version":"rc-editorial-queue-v1","site":self.plan["site_code_proposed"],"graph_sha256":semantic.GRAPH_SHA,"queue":queue,"authority":AUTH.copy()}
def main():
    p=ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    c=Commission();drafts,queue=c.build()
    a.out.mkdir(parents=True,exist_ok=False)
    for id,d in sorted(drafts.items()):
        c.verify(d)
        (a.out/(id+".json")).write_bytes(graph.canonical(d)+b"\n")
        (a.out/(id+".md")).write_text("# "+d["title"]+"\n\n"+d["summary"]+"\n\n"+d["body"]["markdown"],encoding="utf-8")
    (a.out/"queue.json").write_bytes(graph.canonical(queue)+b"\n")
    print("RC-EDITORIAL",json.dumps({"queue":len(queue["queue"]),"drafts":len(drafts),"sources":sum(len(d["source_rows"]) for d in drafts.values()),"words":sum(len(d["body"]["markdown"].split()) for d in drafts.values()),"draft_digests":{id:d["draft_sha256"] for id,d in sorted(drafts.items())},"cms":"NOT_IMPORTED"},sort_keys=True))
if __name__=="__main__":main()
