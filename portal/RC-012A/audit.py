#!/usr/bin/env python3
"""Offline SEO custody checks for the released static site; not an indexing claim."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin, unquote
import xml.etree.ElementTree as ET

BASE="https://robotcompliance.eu"
NS="{http://www.sitemaps.org/schemas/sitemap/0.9}"
ROOT=Path(__file__).resolve().parents[2]
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title="";self.in_title=False;self.h1=0;self.canon=[];self.meta={};self.links=[];self.ids=set();self.jsonld=0;self.lang=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="html":self.lang=a.get("lang")
        if tag=="title":self.in_title=True
        if tag=="h1":self.h1+=1
        if tag=="meta" and "name" in a:self.meta.setdefault(a["name"].lower(),[]).append(a.get("content",""))
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if tag=="a" and "href" in a:self.links.append(a["href"])
        if tag=="script" and a.get("type")=="application/ld+json":self.jsonld+=1
        if a.get("id"):self.ids.add(a["id"])
    def handle_endtag(self,tag):
        if tag=="title":self.in_title=False
    def handle_data(self,value):
        if self.in_title:self.title+=value
def path_for(url):
    p=urlsplit(url)
    return p.path
def filename(path):
    return "index.html" if path=="/" else path.lstrip("/")+".html"
def read_page(path):
    p=Page();p.feed(path.read_text(encoding="utf-8"));p.close();return p
def run(root):
    root=root.resolve()
    checks=0;warnings=[];pages={};graph={}
    def ck(ok,label):
        nonlocal checks
        if not ok:raise ValueError(label)
        checks+=1
    locs=[x.text for x in ET.parse(root/"sitemap.xml").getroot().iter(NS+"loc")]
    ck(len(locs)==len(set(locs)) and len(locs)>=14,"sitemap inventory")
    for url in locs:
        p=urlsplit(url)
        ck(p.scheme=="https" and p.netloc=="robotcompliance.eu" and not p.query and not p.fragment and (p.path=="/" or not p.path.endswith("/")),"canonical sitemap URL: "+url)
        ck((root/filename(p.path)).is_file(),"missing sitemap page: "+url)
        pages[url]=read_page(root/filename(p.path))
    expected={BASE+("/" if f.name=="index.html" and f.parent==root else "/"+f.relative_to(root).as_posix().removesuffix(".html")) for f in root.rglob("*.html") if f.relative_to(root).as_posix()!="404.html"}
    ck(set(locs)==expected,"all indexable output HTML is in sitemap")
    titles=[];descs=[]
    for url,p in pages.items():
        ck(p.canon==[url],"canonical "+url)
        ck(p.meta.get("robots")==["index,follow"],"robots "+url)
        ck(p.lang=="en","document language "+url)
        ck(p.h1==1,"one H1 "+url)
        ck(bool(p.title.strip()),"title "+url)
        desc=p.meta.get("description",[])
        ck(len(desc)==1 and bool(desc[0].strip()),"description "+url)
        titles.append(p.title.strip());descs.append(desc[0].strip())
        if not p.jsonld:warnings.append({"url":url,"code":"NO_JSON_LD"})
        targets=set()
        for href in p.links:
            dest=urlsplit(urljoin(url,href))
            if dest.scheme!="https" or dest.netloc!="robotcompliance.eu":continue
            if dest.path in {"/robots.txt","/sitemap.xml"}:continue
            canonical=BASE+dest.path
            ck(canonical in pages,"broken internal link "+url+" -> "+href)
            if dest.fragment:
                ck(unquote(dest.fragment) in pages[canonical].ids,"broken internal anchor "+url+" -> "+href)
            targets.add(canonical)
        graph[url]=targets
    ck(len(set(titles))==len(titles),"unique titles")
    ck(len(set(descs))==len(descs),"unique descriptions")
    reachable={BASE+"/"}
    while True:
        next_set=reachable|{y for x in reachable for y in graph[x]}
        if next_set==reachable:break
        reachable=next_set
    ck(reachable==set(locs),"all pages reachable from homepage")
    not_found=read_page(root/"404.html")
    ck(not_found.meta.get("robots")==["noindex,nofollow"] and not not_found.canon,"404 noindex")
    robots=(root/"robots.txt").read_text(encoding="utf-8")
    ck("Allow: /" in robots and "Sitemap: "+BASE+"/sitemap.xml" in robots,"robots sitemap")
    config=json.loads((ROOT/"vercel.json").read_text())
    destinations={"roboticcompliance.eu":BASE+"/:path*","roboticscompliance.eu":BASE+"/:path*","humanoidcompliance.eu":BASE+"/humanoids","robotregulation.eu":BASE+"/regulations","robotstandards.eu":BASE+"/standards"}
    configured={}
    for rule in config["redirects"]:
        if rule.get("source")!="/:path*" or not rule.get("permanent"):continue
        for cond in rule.get("has",[]):
            if cond.get("type")=="host":configured[cond["value"].replace("\\.",".")]=rule["destination"]
    for domain,target in destinations.items():
        ck(configured.get(domain)==target and configured.get("www."+domain)==target,"permanent redirect policy "+domain)
    ck(configured.get("www.robotcompliance.eu")==BASE+"/:path*","www canonical redirect")
    return {"scope":"offline static build and configured redirects; not live HTTP or Google index status","checks":checks,"pages":len(pages),"reachable":len(reachable),"unique_internal_edges":sum(len(v) for v in graph.values()),"warnings":warnings}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    result=run(a.root);a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2);f.write("\n")
    print("RC-012A.1-SEO",result["checks"],"PASS",result["pages"],"pages",len(result["warnings"]),"advisories")
