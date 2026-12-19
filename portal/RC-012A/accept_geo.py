#!/usr/bin/env python3
"""Validate the exact GEO artifact against the previously tested semantic build."""
import argparse
import json
import re
from pathlib import Path
from urllib.robotparser import RobotFileParser
from semantic import BASE,ROUTES,parse,load_profiles
from geo import SEARCH_AGENTS,robots,llms,canonical_pages,citation_section,GUIDE_TITLE,GUIDE_ITEMS
from audit import run as seo_run
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("baseline",type=Path);p.add_argument("--release",action="store_true");p.add_argument("--evidence",type=Path,required=True);a=p.parse_args()
    root=a.root.resolve();old=a.baseline.resolve();checks=0
    def ck(ok,label):
        nonlocal checks
        if not ok:raise AssertionError(label)
        checks+=1;print("PASS",label)
    files=lambda d:{f.relative_to(d).as_posix() for f in d.rglob("*") if f.is_file()}
    ck(files(root)==files(old)|{"llms.txt"},"only discovery file added")
    for name in sorted(files(old)-{"robots.txt","research.html"}):
        ck((root/name).read_bytes()==(old/name).read_bytes(),"unchanged "+name)
    section=citation_section(load_profiles())
    current=(root/"research.html").read_text(encoding="utf-8")
    ck(current.count(section)==1 and current.replace(section,"",1)==(old/"research.html").read_text(encoding="utf-8"),"research citation section only")
    for text in [GUIDE_TITLE,*GUIDE_ITEMS]:
        ck(text in parse(current).text,"visible citation guidance")
    docs=canonical_pages(root,a.release)
    txt=(root/"llms.txt").read_text(encoding="utf-8")
    ck(txt==llms(docs),"deterministic index from public pages")
    urls=re.findall(r"^- \[.*?\]\((https://[^)]+)\): ",txt,re.M)
    ck(len(urls)==14 and set(urls)=={BASE+r for r in ROUTES},"exact canonical discovery inventory")
    ck(len(txt.encode("utf-8"))<=16000,"bounded text index")
    ck(all(s not in txt for s in ("RC-C-","RC-STD-","RC-OJ-","review_queue","graph_sha256","PENDING_REVIEW","UNVERIFIED_FOR_CMS","vercel.app")),"no internal data or preview identity")
    ck("## Evidence and citation notes" in txt and "does not provide certification" in txt,"authority boundary")
    original=(old/"robots.txt").read_text(encoding="utf-8");new=(root/"robots.txt").read_text(encoding="utf-8")
    ck(new==robots(original,a.release),"exact crawler policy")
    before=RobotFileParser();before.parse(original.splitlines());after=RobotFileParser();after.parse(new.splitlines())
    for bot in [*SEARCH_AGENTS,"GPTBot","ClaudeBot","Google-Extended","CCBot","unknown"]:
        for path in [*ROUTES,"/llms.txt","/api","/auth"]:
            ck(before.can_fetch(bot,BASE+path)==after.can_fetch(bot,BASE+path)==a.release,"unchanged access "+bot+" "+path)
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck(cfg["buildCommand"] in {"python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public","exact production entrypoint")
    ck(cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu" and len(cfg["redirects"])==13,"canonical host protection unchanged")
    ck(len(cfg["headers"])==3,"only one header rule added")
    ck(cfg["headers"][2]=={"source":"/llms.txt","has":[{"type":"host","value":r"robotcompliance\.eu"}],"headers":[{"key":"Content-Type","value":"text/plain; charset=utf-8"},{"key":"X-Robots-Tag","value":"noindex, follow"}]},"canonical text header scope")
    ck(cfg["headers"][1]["headers"]==[{"key":"X-Robots-Tag","value":"noindex, nofollow"}],"noncanonical noindex/nofollow preserved")
    ck(cfg["headers"][0]["headers"]==[{"key":"Referrer-Policy","value":"no-referrer"},{"key":"X-Content-Type-Options","value":"nosniff"},{"key":"X-Frame-Options","value":"DENY"}],"security headers preserved")
    if a.release:
        result=seo_run(root);ck(result["pages"]==14 and not result["warnings"],"SEO guard")
    else:result=None
    a.evidence.mkdir(parents=True,exist_ok=False)
    report={"status":"PASS","checks":checks,"pages":len(docs),"search_agents":len(SEARCH_AGENTS) if a.release else 0,"index_bytes":len(txt.encode("utf-8")),"seo":result,"mode":"release" if a.release else "preview","scope":"local output; no crawler fetch, AI citation or provider indexing claim"}
    (a.evidence/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("RC-012A.4A-RELEASE-ACCEPTANCE" if a.release else "RC-012A.4A-PREVIEW-ACCEPTANCE",json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
