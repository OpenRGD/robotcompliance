#!/usr/bin/env python3
"""Public JSON-LD adapter for existing rendered pages, not an entity database."""
import importlib.util
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

HERE=Path(__file__).resolve().parent
BASE="https://robotcompliance.eu"
HOME=BASE+"/"
ORG=HOME+"#organization"
SITE=HOME+"#website"
SCHEMA="https://schema.org"
REPO="https://github.com/OpenRGD/robotcompliance"
RELATED=[
    ("OpenRGD — Robot Graph Definition","https://github.com/OpenRGD/openrgd"),
    ("Italia Robotica — robotics knowledge and research","https://italiarobotica.it/"),
]
SLUGS=["industrial-robots","autonomous-mobile-robots","humanoid-robots","service-robots","research-robots"]
ROUTES=["/","/regulations","/standards","/humanoids","/research","/navigator","/about","/monitor","/profiles",*["/profiles/"+s for s in SLUGS]]
COLLECTIONS={"/profiles","/standards","/regulations","/monitor"}
ORG_DESC="Independent research initiative exploring European robotics regulation, technical standards and safety."
def need(ok,msg):
    if not ok:raise ValueError(msg)
def path_for(route):
    return "index.html" if route=="/" else route.lstrip("/")+".html"
def url(route):return BASE+route
def ref(identifier):return {"@id":identifier}
def norm(s):return " ".join(s.split())
class Facts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.canon=[];self.meta={};self.links=[];self.ids=set();self.h1=[];self.crumb=[];self.body=[];self.in_body=False;self.skip=0;self.in_h1=False;self.in_crumb=False;self.crumb_depth=0
        self.title="";self.in_title=False;self.jsonld=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="body":self.in_body=True
        if tag in {"script","style"}:self.skip+=1
        if tag=="script" and a.get("type")=="application/ld+json":self.jsonld.append(a)
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if tag=="meta" and "name" in a:self.meta.setdefault(a["name"],[]).append(a.get("content",""))
        if tag=="title":self.in_title=True
        if tag=="h1":self.in_h1=True;self.h1.append("")
        if tag=="a" and "href" in a:self.links.append(a["href"])
        if a.get("id"):self.ids.add(a["id"])
    def handle_endtag(self,tag):
        if tag=="body":self.in_body=False
        if tag in {"script","style"}:self.skip=max(0,self.skip-1)
        if tag=="title":self.in_title=False
        if tag=="h1":self.in_h1=False
    def handle_data(self,d):
        if self.in_title:self.title+=d
        if self.in_h1:self.h1[-1]+=d
        if self.in_body and not self.skip:self.body.append(d)
    @property
    def text(self):return norm(" ".join(self.body))
    @property
    def name(self):
        need(len(self.h1)==1 and norm(self.h1[0]),"one visible H1 required")
        return norm(self.h1[0])
def parse(h):
    p=Facts();p.feed(h);p.close();return p
def load_profiles():
    spec=importlib.util.spec_from_file_location("rc_public_profiles",HERE.parent/"RC-011A/build.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def source_links(p,route):
    return {urljoin(url(route),v) for v in p.links}
def public_ref(p,route,u):
    need(u in source_links(p,route),"not a visible reference: "+u)
    return u
def list_node(route,items):
    need(items and len(items)==len({item["url"] for item in items}),"duplicate or empty collection")
    return {"@type":"ItemList","@id":url(route)+"#items","itemListOrder":"https://schema.org/ItemListOrderAscending","numberOfItems":len(items),
            "itemListElement":[{"@type":"ListItem","position":i,"item":item} for i,item in enumerate(items,1)]}
def organization():
    return {"@type":"Organization","@id":ORG,"name":"Robot Compliance","url":HOME,"description":ORG_DESC}
def website():
    return {"@type":"WebSite","@id":SITE,"url":HOME,"name":"Robot Compliance","inLanguage":"en","publisher":ref(ORG)}
def item(name,u,desc=None,typ="Thing",ident=None):
    v={"@type":typ,"@id":ident or u,"name":name,"url":u}
    if desc:v["description"]=desc
    return v
def breadcrumb(route,pages):
    paths=["/"]
    if route.startswith("/profiles/"):paths.append("/profiles")
    paths.append(route)
    return {"@type":"BreadcrumbList","@id":url(route)+"#breadcrumb","itemListElement":[
        {"@type":"ListItem","position":i,"name":"Home" if path=="/" else pages[path].name,"item":url(path)}
        for i,path in enumerate(paths,1)]}
def graphs(pages,catalogue,profiles,timeline,life):
    need(set(pages)==set(ROUTES),"public route scope")
    by_slug={p["slug"]:p for p in profiles}
    need(set(by_slug)==set(SLUGS),"profile inventory")
    for route,p in pages.items():
        need(p.canon==[url(route)] and not p.jsonld,"canonical or duplicate JSON-LD: "+route)
        need(len(p.meta.get("description",[]))==1 and p.meta["description"][0],"description: "+route)
    def visible(route,value):
        need(norm(value) in pages[route].text,"not visible on "+route+": "+value)
        return value
    def visible_anchor(route,fragment):
        need(fragment in pages[route].ids,"missing anchor: "+route+"#"+fragment)
        return url(route)+"#"+fragment
    def citations(route,urls):
        return list(dict.fromkeys(public_ref(pages[route],route,u) for u in urls))
    out={}
    for route,p in pages.items():
        # Stable identities, locally resolvable even when a crawler sees a single page.
        graph=[organization(),website()]
        wp={"@type":"CollectionPage" if route in COLLECTIONS else "AboutPage" if route=="/about" else "WebPage",
            "@id":url(route)+"#webpage","url":url(route),"name":p.name,"description":p.meta["description"][0],
            "inLanguage":"en","isPartOf":ref(SITE),"publisher":ref(ORG)}
        if route!="/":
            b=breadcrumb(route,pages);wp["breadcrumb"]=ref(b["@id"]);graph.append(b)
        if route=="/about":
            wp["about"]=ref(ORG)
            wp["relatedLink"]=citations(route,[REPO,"https://paky.dev/projects/robot-compliance/",*[u for _,u in RELATED]])
        if route=="/research":
            wp["relatedLink"]=citations(route,[REPO]) if REPO in source_links(p,route) else []
            if not wp["relatedLink"]:del wp["relatedLink"]
        if route=="/profiles":
            nodes=[item(visible(route,v["title"]),public_ref(p,route,url("/profiles/"+v["slug"])),typ="WebPage",ident=url("/profiles/"+v["slug"])+"#webpage") for v in profiles]
            lst=list_node(route,nodes);wp["mainEntity"]=ref(lst["@id"]);graph.append(lst)
        elif route=="/standards":
            nodes=[]
            for r in catalogue:
                name=visible(route,r["designation"]);stage=visible(route,life[r["lifecycle"]]);visible(route,r["observed_on"])
                nodes.append(item(name,visible_anchor(route,r["slug"]),stage+" · Catalogue observation "+r["observed_on"]))
            lst=list_node(route,nodes);wp["mainEntity"]=ref(lst["@id"]);graph.append(lst)
            wp["citation"]=citations(route,[r["publisher_url"] for r in catalogue])
        elif route=="/regulations":
            # Use only the exact visible official catalogue entries; no new legal assertions.
            records=[
              ("Regulation (EU) 2023/1230","https://eur-lex.europa.eu/eli/reg/2023/1230/oj"),
              ("Directive 2006/42/EC","https://eur-lex.europa.eu/eli/dir/2006/42/oj"),
              ("Regulation (EU) 2024/1689","https://eur-lex.europa.eu/eli/reg/2024/1689/oj"),
              ("Regulation (EU) 2024/2847","https://eur-lex.europa.eu/eli/reg/2024/2847/oj"),
              ("Directive (EU) 2024/2853","https://eur-lex.europa.eu/eli/dir/2024/2853/oj"),
              ("Decision (EU) 2023/1586","https://eur-lex.europa.eu/eli/dec_impl/2023/1586/oj"),
              ("Decision (EU) 2026/2015","https://eur-lex.europa.eu/eli/dec_impl/2026/2015/oj"),
              ("Machinery Regulation standards list","https://single-market-economy.ec.europa.eu/single-market/goods/european-standards/harmonised-standards/machinery-mr_en"),
            ]
            nodes=[item(visible(route,n),public_ref(p,route,u)) for n,u in records]
            lst=list_node(route,nodes);wp["mainEntity"]=ref(lst["@id"]);graph.append(lst)
            wp["citation"]=citations(route,[u for _,u in records])
        elif route=="/monitor":
            rows=timeline["calendar"]+timeline["history"]
            nodes=[item(visible(route,r["title"]),visible_anchor(route,r["id"]),visible(route,r["summary"])) for r in rows]
            lst=list_node(route,nodes);wp["mainEntity"]=ref(lst["@id"]);graph.append(lst)
            wp["citation"]=citations(route,[s["url"] for r in rows for s in r["sources"]])
        elif route.startswith("/profiles/") or route=="/humanoids":
            slug="humanoid-robots" if route=="/humanoids" else route.rsplit("/",1)[1]
            v=by_slug[slug];topic=url("/profiles/"+slug)+"#topic"
            wp["about"]=ref(topic)
            if route=="/humanoids":
                public_ref(p,route,url("/profiles/"+slug))
            else:
                visible(route,v["title"])
            graph.append({"@type":"Thing","@id":topic,"name":v["title"]})
            if route.startswith("/profiles/"):
                wp["citation"]=citations(route,[r["publisher_url"] for r in v["references"]])
                wp["relatedLink"]=citations(route,[url("/standards#"+r["slug"]) for r in v["references"]]+[url("/regulations"),url("/monitor"),url("/navigator")])
        graph.append(wp)
        out[route]={"@context":SCHEMA,"@graph":graph}
    return out
def script(graph):
    # JSON-LD is inert data, not executable JS. Escape HTML-sensitive characters before embedding.
    data=json.dumps(graph,ensure_ascii=True,separators=(",",":"),allow_nan=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    need("<" not in data and ">" not in data and "&" not in data,"unsafe embedded JSON")
    return '<script type="application/ld+json">'+data+'</script>\n'
def apply(out,model):
    docs={route:(out/path_for(route)).read_text(encoding="utf-8") for route in ROUTES}
    about=docs["/about"]
    need(about.count("</main>")==1 and 'id="related-research-resources"' not in about,"about template drift")
    links='<ul>'+''.join('<li>'+model.base.ext(u,n)+'</li>' for n,u in RELATED)+'</ul>'
    resource=model.base.section("Related research resources","Related public robotics research and knowledge resources.",links,True)
    docs["/about"]=about.replace("</main>",resource+"</main>",1)
    pages={route:parse(h) for route,h in docs.items()}
    catalogue=model.catalogue.project()
    profiles=model.profiles()
    timeline=model.monitor.project()
    output=graphs(pages,catalogue,profiles,timeline,model.catalogue.LIFECYCLE)
    for route,h in docs.items():
        need(h.count("</head>")==1,"head template drift")
        (out/path_for(route)).write_text(h.replace("</head>",script(output[route])+"</head>",1),encoding="utf-8")
    return output
