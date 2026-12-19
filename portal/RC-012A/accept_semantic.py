#!/usr/bin/env python3
"""Static graph closure, source parity, baseline bytes and browser checks."""
import argparse
import json
import re
from pathlib import Path
from html.parser import HTMLParser
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from playwright.sync_api import sync_playwright
from semantic import BASE,HOME,SITE,ORG,SCHEMA,ROUTES,COLLECTIONS,RELATED,path_for,parse,url,source_links

PAT=re.compile(r'<script type="application/ld\+json">([^\n]*)</script>\n')
FORBID={"sameAs","parentOrganization","subOrganization","legalName","founder","employee","memberOf","certification","aggregateRating","offers","datePublished","dateModified","author","hasCertification"}
TYPES={"Organization","WebSite","WebPage","AboutPage","CollectionPage","BreadcrumbList","ListItem","ItemList","Thing"}
def walk(v):
    if isinstance(v,dict):
        yield v
        for x in v.values():yield from walk(x)
    elif isinstance(v,list):
        for x in v:yield from walk(x)
class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        p=urlsplit(self.path).path
        if p!="/" and not p.endswith("/") and "." not in p.rsplit("/",1)[-1]:self.path=p+".html"
        super().do_GET()
    def log_message(self,*a):pass
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("baseline",type=Path);p.add_argument("--release",action="store_true");p.add_argument("--evidence",type=Path,required=True);a=p.parse_args()
    root=a.root.resolve();old=a.baseline.resolve();checks=0;definitions={};references=set();graphs={};counts={}
    def ck(ok,label):
        nonlocal checks
        if not ok:raise AssertionError(label)
        checks+=1;print("PASS",label)
    ck({f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}=={f.relative_to(old).as_posix() for f in old.rglob("*") if f.is_file()},"same file inventory")
    for f in old.rglob("*"):
        if f.is_file() and f.suffix!=".html":ck(f.read_bytes()==(root/f.relative_to(old)).read_bytes(),f.name+" unchanged")
    ck((root/"404.html").read_bytes()==(old/"404.html").read_bytes(),"404 unchanged and no graph")
    for route in ROUTES:
        f=path_for(route);h=(root/f).read_text(encoding="utf-8");before=(old/f).read_text(encoding="utf-8");facts=parse(h)
        matches=PAT.findall(h)
        ck(len(matches)==1 and len(facts.jsonld)==1,"one JSON-LD block "+route)
        ck("<" not in matches[0] and ">" not in matches[0] and "&" not in matches[0],"safe JSON serialization "+route)
        stripped=PAT.sub("",h)
        if route=="/about":
            ck(all(u in source_links(facts,route) for _,u in RELATED) and "Related research resources" in facts.text,"visible ecosystem links")
            extra=stripped[len(before[:before.index("</main>")]):stripped.index("</main>")]
            ck(extra.startswith('<section class="section alt">') and stripped.replace(extra,"",1)==before,"only documented about addition")
        else:ck(stripped==before,"visible output unchanged "+route)
        ck(facts.meta["robots"]==["index,follow" if a.release else "noindex,nofollow"],"robots "+route)
        g=json.loads(matches[0]);graphs[route]=g
        ck(set(g)=={"@context","@graph"} and g["@context"]==SCHEMA,"schema context "+route)
        nodes=g["@graph"];ids=[n["@id"] for n in nodes];ck(len(ids)==len(set(ids)),"unique top-level IDs "+route)
        by={n["@id"]:n for n in nodes}
        local_refs={n["@id"] for n in walk(nodes) if set(n)=={"@id"}}
        local_ids={n["@id"] for n in walk(nodes) if "@id" in n and set(n)!={"@id"}}
        ck(local_refs<=local_ids,"locally resolved IDs "+route)
        ck(ORG in by and SITE in by,"shared identities on page "+route)
        wp=by[url(route)+"#webpage"]
        ck(wp["url"]==url(route) and wp["name"]==facts.name and wp["description"]==facts.meta["description"][0],"page metadata parity "+route)
        ck(wp["isPartOf"]=={"@id":SITE} and wp["publisher"]=={"@id":ORG},"site/publisher identity "+route)
        ck(wp["@type"]==("CollectionPage" if route in COLLECTIONS else "AboutPage" if route=="/about" else "WebPage"),"page type "+route)
        if route=="/":ck("breadcrumb" not in wp,"home breadcrumb omitted")
        else:
            b=by[wp["breadcrumb"]["@id"]];paths=[HOME]+([BASE+"/profiles"] if route.startswith("/profiles/") else [])+[url(route)]
            ck(b["@type"]=="BreadcrumbList" and [v["item"] for v in b["itemListElement"]]==paths and [v["position"] for v in b["itemListElement"]]==list(range(1,len(paths)+1)),"breadcrumb "+route)
        links=source_links(facts,route)
        ck(all(v in links for v in wp.get("citation",[])+wp.get("relatedLink",[])),"visible citations/related links "+route)
        if route in COLLECTIONS:
            lst=by[wp["mainEntity"]["@id"]];items=lst["itemListElement"];counts[route]=len(items)
            ck(lst["@type"]=="ItemList" and lst["numberOfItems"]==len(items) and [i["position"] for i in items]==list(range(1,len(items)+1)),"ordered list "+route)
            for i in items:
                x=i["item"];ck(x["name"] in facts.text,"visible list name "+x["name"])
                dest=urlsplit(x["url"])
                ck(x["url"] in links or (dest.netloc=="robotcompliance.eu" and dest.path==route and dest.fragment in facts.ids),"visible list destination "+x["url"])
        for n in walk(nodes):
            ck(not (set(n)&FORBID) and ("@type" not in n or n["@type"] in TYPES),"allowed semantics "+route)
            if set(n)=={"@id"}:references.add(n["@id"])
            elif "@id" in n:
                # The full page definition and the hub's short item reference can share an ID.
                key=n["@id"];definitions.setdefault(key,[]).append(n)
    ck(counts=={"/regulations":8,"/standards":14,"/monitor":9,"/profiles":5},"collection counts")
    ck(references<=set(definitions),"all identity references resolve")
    for key in [ORG,SITE]:
        ds=definitions[key];ck(len(ds)==len(ROUTES) and all(x==ds[0] for x in ds),"consistent shared identity "+key)
    topic=BASE+"/profiles/humanoid-robots#topic"
    ck(len(definitions[topic])==2 and definitions[topic][0]==definitions[topic][1],"shared humanoid topic identity")
    for key,ds in definitions.items():
        for left in ds:
            for right in ds:
                ck(all(left[k]==right[k] for k in set(left)&set(right)),"consistent overlapping definitions "+key)
    ck(all(not any(s in json.dumps(g) for s in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256","review_queue")) for g in graphs.values()),"no internal research data")
    ck((root/"sitemap.xml").exists()==a.release,"sitemap mode unchanged")
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck(cfg["buildCommand"] in {"python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public","exact production build")
    ck(cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu" and len(cfg["redirects"])==13 and cfg["cleanUrls"] is True and cfg["trailingSlash"] is False,"canonical routing boundary")
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    local="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            ctx=browser.new_context(viewport={"width":360,"height":900})
            pg=ctx.new_page();errors=[];blocked=[]
            pg.on("pageerror",lambda e:errors.append(str(e)))
            pg.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
            def route(r):
                if r.request.url.startswith(local+"/"):r.continue_()
                else:blocked.append(r.request.url);r.abort()
            ctx.route("**/*",route)
            for path in ["/","/standards","/monitor","/profiles/research-robots","/navigator","/about"]:
                ck(pg.goto(local+path).status==200,"browser "+path)
                ck(pg.locator('script[type="application/ld+json"]').count()==1,"browser graph "+path)
                ck(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"),"mobile fit "+path)
                if path=="/standards":pg.locator("#rc-query").wait_for(state="visible")
                if path=="/monitor":pg.locator("#monitor-query").wait_for(state="visible")
                if path=="/navigator":pg.locator("#prep-context").wait_for(state="visible")
            ck(not errors and not blocked,"no browser errors or external calls: "+str(errors[:2]))
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    report={"checks":checks,"pages":len(graphs),"collections":counts,"unique_defined_ids":len(definitions),"top_level_node_occurrences":sum(len(x["@graph"]) for x in graphs.values()),"mode":"release" if a.release else "preview","status":"PASS","scope":"local semantic and browser acceptance; not Google rich results or index acceptance"}
    (a.evidence/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("RC-012A.3A-RELEASE-ACCEPTANCE" if a.release else "RC-012A.3A-PREVIEW-ACCEPTANCE",json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
