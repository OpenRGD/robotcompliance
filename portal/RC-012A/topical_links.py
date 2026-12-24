#!/usr/bin/env python3
"""Contextual presentation derived from the admitted profile/catalogue projection."""
from collections import defaultdict
from html.parser import HTMLParser
import re
from urllib.parse import urljoin,urlsplit
from semantic import BASE,ROUTES,path_for,load_profiles,need

PROFILE_ROUTES=tuple(r for r in ROUTES if r.startswith("/profiles/"))
EXTERNAL={
    "catalogue":"https://italiarobotica.it/robot",
    "lab":"https://italiarobotica.it/lab",
    "safety":"https://openrgd.org/robot-safety-architecture",
    "architecture":"https://openrgd.org/architecture",
    "ecosystem":"https://openrgd.org/ecosystem",
    "institutional_ecosystem":"https://italiarobotica.it/ecosistema-openrgd",
}
# Small presentation map, not an editable entity or backlink registry.
# The original four destinations were checked on 19 Dec 2026. The two hubs
# were subsequently released in SEO-0.5D.1A.1; no fresh HTTP claim here.
SECTIONS={
    "/regulations":("From legislation to an application","Select the intended use before preparing a qualified review.",[
        ("Compare the five robot application profiles","/profiles"),
    ]),
    "/monitor":("Use regulatory updates in your review","Keep announced dates, official acts and evidence requests separate.",[
        ("Robot application profiles","/profiles"),
        ("Source and citation guidance","/research"),
    ]),
    "/navigator":("Context for your preparation","Choose a profile for background questions and review dated source observations. Confirm your own Navigator answers.",[
        ("Application-specific preparation profiles","/profiles"),
        ("Regulatory dates and source observations","/monitor"),
    ]),
    "/profiles":("Explore robot platforms and legislation","The Italian-language platform catalogue gives engineering context; assess the actual product separately.",[
        ("European regulatory catalogue","/regulations"),
        ("Italia Robotica — robot platform catalogue (Italian)",EXTERNAL["catalogue"]),
    ]),
    "/humanoids":("Physical safety and system boundaries","For complementary engineering context, investigate the separation of models, controls and physical execution.",[
        ("OpenRGD — robot safety architecture",EXTERNAL["safety"]),
    ]),
    "/research":("Engineering context","Related technical research on semantic descriptions and physical system boundaries.",[
        ("OpenRGD — system architecture",EXTERNAL["architecture"]),
        ("OpenRGD Ecosystem — technical research directory",EXTERNAL["ecosystem"]),
        ("Italia Robotica — ecosystem and applied research (Italian)",EXTERNAL["institutional_ecosystem"]),
        ("Research robot preparation profile","/profiles/research-robots"),
    ]),
    "/profiles/research-robots":("Experimental context","Explore practical experiments and research workflows. These resources are not evidence of product conformity.",[
        ("Italia Robotica — Lab (Italian)",EXTERNAL["lab"]),
    ]),
}
class MainLinks(HTMLParser):
    """Only links in main, excluding breadcrumb links and inert scripts/styles."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.main=False;self.skip=0;self.crumb=False;self.depth=0;self.anchor=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="main":self.main=True
        if not self.main:return
        if tag in {"script","style"}:self.skip+=1
        if self.skip:return
        if tag=="div" and (self.crumb or "breadcrumb" in a.get("class","").split()):
            self.crumb=True;self.depth+=1
        if self.crumb:return
        if tag=="a" and "href" in a:self.anchor=[a["href"],""]
    def handle_data(self,d):
        if self.main and not self.skip and self.anchor is not None:self.anchor[1]+=d
    def handle_endtag(self,tag):
        if tag in {"script","style"} and self.skip:self.skip-=1
        if not self.main or self.skip:return
        if self.crumb:
            if tag=="div":
                self.depth-=1
                if not self.depth:self.crumb=False
            return
        if tag=="a" and self.anchor is not None:
            self.links.append((self.anchor[0]," ".join(self.anchor[1].split())));self.anchor=None
        if tag=="main":self.main=False
def links(h):
    p=MainLinks();p.feed(h);p.close();return p.links
def body_targets(h,route):
    result=set()
    for href,label in links(h):
        u=urlsplit(urljoin(BASE+route,href))
        if u.scheme=="https" and u.netloc=="robotcompliance.eu" and u.path in ROUTES and u.path!=route:
            result.add(u.path)
    return result
def metrics(docs):
    need(set(docs)==set(ROUTES),"route scope")
    graph={r:body_targets(h,r) for r,h in docs.items()}
    distance={"/":0};frontier=["/"]
    while frontier:
        current=frontier.pop(0)
        for dest in sorted(graph[current]):
            if dest not in distance:distance[dest]=distance[current]+1;frontier.append(dest)
    return {"contextual_edges":sum(len(v) for v in graph.values()),
            "contextual_reachable":len(distance),
            "profile_depth":{r:distance.get(r) for r in PROFILE_ROUTES}}
def link(model,label,target):
    need(type(label) is str and bool(label.strip()) and len(label)<=160,"link label")
    need(target in ROUTES or target in EXTERNAL.values(),"unadmitted target "+str(target))
    return '<a href="'+model.base.e(target)+'">'+model.base.e(label)+'</a>'
def append_section(h,section):
    need(h.count("</main>")==1,"main template drift")
    return h.replace("</main>",section+"</main>",1)
def associations(model):
    profiles=model.profiles();by=defaultdict(list);refs=0
    catalogue=model.catalogue.project()
    keys={r["slug"]:r["designation"] for r in catalogue}
    need(len(keys)==len(catalogue)==14,"catalogue inventory")
    for p in profiles:
        route="/profiles/"+p["slug"]
        need(route in PROFILE_ROUTES,"profile inventory")
        for r in p["references"]:
            slug=r["slug"]
            need(keys.get(slug)==r["designation"],"profile reference drift")
            need(route not in [x[1] for x in by[slug]],"duplicate profile association")
            by[slug].append((p["title"],route));refs+=1
    need(set(by)==set(keys) and refs==27,"review association inventory before extending")
    return profiles,by
def transform(docs,model):
    need(set(docs)==set(ROUTES),"route scope")
    out=dict(docs)
    profiles,by=associations(model)
    # Enrich the existing home section, rather than adding a second profile directory.
    marker='<p><a href="/profiles">Explore robotics profiles</a></p>'
    need(out["/"].count(marker)==1,"homepage profile section drift")
    home='<ul class="profile-context-links">'+''.join("<li>"+link(model,p["title"],"/profiles/"+p["slug"])+"</li>" for p in profiles)+"</ul>"
    out["/"]=out["/"].replace(marker,marker+home,1)
    # Each catalogue entry links back only to profiles that already cite that exact edition.
    # The association describes an existing editorial cross-reference, not applicability.
    for slug,items in by.items():
        marker='<article class="rc-entry" id="'+model.base.e(slug)+'"'
        h=out["/standards"]
        need(h.count(marker)==1,"catalogue article drift "+slug)
        start=h.index(marker);end=h.index("</article>",start)
        need("<article" not in h[start+len(marker):end],"nested article drift")
        block='<p class="rc-profile-links">Referenced in these preparation profiles: '+', '.join(link(model,title,route) for title,route in items)+'.</p>'
        need('class="rc-profile-links"' not in h[start:end],"duplicate profile links")
        out["/standards"]=h[:end]+block+h[end:]
    for route,(title,lead,items) in SECTIONS.items():
        h=out[route];existing=body_targets(h,route)
        need(title not in h,"context section duplicate "+route)
        for label,target in items:
            need(target!=route and target not in existing,"redundant route "+route+" -> "+target)
            if target in EXTERNAL.values():
                need(target not in {x[0] for x in links(h)},"duplicate external target")
        actions='<ul>'+''.join("<li>"+link(model,label,target)+"</li>" for label,target in items)+"</ul>"
        out[route]=append_section(h,model.base.section(title,lead,actions,True))
    return out
def apply(out):
    model=load_profiles()
    docs={r:(out/path_for(r)).read_text(encoding="utf-8") for r in ROUTES}
    changed=transform(docs,model)
    for route,h in changed.items():
        if h!=docs[route]:(out/path_for(route)).write_text(h,encoding="utf-8")
    return {"before":metrics(docs),"after":metrics(changed),"changed_pages":sum(changed[r]!=docs[r] for r in ROUTES),
            "reverse_reference_links":27,"external_destinations":len(EXTERNAL)}
