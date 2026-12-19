#!/usr/bin/env python3
"""Noindex profile candidate, using the existing public catalogue and portal."""
import argparse
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("monitor_build",HERE.parent/"RC-010A/build.py")
monitor=importlib.util.module_from_spec(spec);spec.loader.exec_module(monitor)
base=monitor.base
design=base.design
e=base.e
section=base.section
SLUGS=["industrial-robots","autonomous-mobile-robots","humanoid-robots","service-robots","research-robots"]
def profiles():
    data=json.loads((HERE/"profiles.json").read_text())
    if data["version"]!="rc-profiles-v1" or [p["slug"] for p in data["profiles"]]!=SLUGS:raise ValueError("profile inventory")
    # Reuse the catalogue projection; do not copy source metadata or infer applicability.
    catalogue=monitor.dossier.navigator.catalogue
    records={r["designation"]:r for r in catalogue.project()}
    for p in data["profiles"]:
        if set(p)!={"slug","title","intro","questions","evidence","standards","context"}:raise ValueError("profile fields")
        if len(p["questions"])!=4 or len(p["evidence"])!=4 or len(set(p["standards"]))!=len(p["standards"]):raise ValueError("profile structure")
        p["references"]=[records[s] for s in p["standards"]]
    return data["profiles"]
def link(path,label):
    return '<a href="'+e(path)+'">'+e(label)+'</a>'
def items(xs):
    return "<ul>"+''.join("<li>"+e(x)+"</li>" for x in xs)+"</ul>"
def generate(out):
    if out.name=="rc-public":raise ValueError("reserved production output")
    rows=profiles()
    monitor.generate(out,release=False)
    routes={**monitor.ROUTES,"monitor":"monitor.html"}
    # Extend the already-rendered shared navigation without changing previous builders.
    old_paths,old_labels,old_main=design.PATHS,design.LABELS,design.MAIN
    old_p=base.P.copy()
    try:
        design.PATHS={**old_paths,"monitor":"monitor","profiles":"profiles",**{p["slug"]:"profiles/"+p["slug"] for p in rows}}
        design.LABELS={**old_labels,"monitor":"Monitor","profiles":"Profiles",**{p["slug"]:p["title"] for p in rows}}
        design.MAIN=[*old_main[:2],"monitor","profiles",*old_main[2:]]
        base.P["profiles"]={"title":"Robotics compliance profiles","description":"Explore five robot application profiles, documentary references and questions to prepare a qualified review."}
        for p in rows:
            base.P[p["slug"]]={"title":p["title"]+" — compliance profile","description":p["intro"]}
        for k,name in routes.items():
            f=out/name
            h=f.read_text(encoding="utf-8")
            marker='<a href="/monitor"'+(' aria-current="page"' if k=="monitor" else '')+'>Monitor</a>'
            if h.count(marker)!=1:raise ValueError("monitor navigation drift "+k)
            h=h.replace(marker,marker+'<a href="/profiles">Profiles</a>',1)
            f.write_text(h,encoding="utf-8")
        def page(key,body,path):
            h=base.document(key,body).replace('content="index,follow"','content="noindex,nofollow"').replace('data-portal="public-foundation"','data-portal="profiles-preview"')
            if key!="profiles":h=h.replace('<a href="/profiles">Profiles</a>','<a href="/profiles" aria-current="true">Profiles</a>',1)
            path.write_text(h,encoding="utf-8")
        index=base.head("profiles","Robotics compliance profiles","Explore application-specific preparation questions and selected documentary references.")
        index+=section("Choose a profile","Profiles are research starting points, not legal classifications.",''.join('<article><h3>'+link("/profiles/"+p["slug"],p["title"])+'</h3><p>'+e(p["intro"])+'</p></article>' for p in rows))
        page("profiles",index,out/"profiles.html")
        (out/"profiles").mkdir()
        for p in rows:
            k=p["slug"]
            body=base.head(k,p["title"],p["intro"])
            body+=section("Preparation questions","Discuss the actual product and use with a qualified reviewer.",items(p["questions"]))
            body+=section("Selected technical references","Catalogue starting points only. Check the exact edition, scope and legal status independently; this selection is not an applicability list.",''.join('<article><h3>'+link("/standards#"+r["slug"],r["designation"])+'</h3><p>'+e(r["topic"])+' · '+e(r["observed_on"])+'</p><p>'+base.ext(r["publisher_url"],"Publisher source")+'</p></article>' for r in p["references"]))
            body+=section("Documentation to organise","Examples of records to gather, not an exhaustive technical-file requirement.",items(p["evidence"]))
            body+=section("Regulatory sources and next steps","",'<p>'+link("/regulations","Regulatory catalogue")+' · '+link("/monitor","Regulatory monitor")+'</p><p>In the Navigator, consider the self-declared context: '+e(p["context"])+'. Confirm your own answers before generating a checklist.</p><p>'+link("/navigator","Open Navigator and documentation dossier")+'</p><p>'+link("/profiles","All profiles")+'</p>')
            page(k,body,out/"profiles"/(k+".html"))
    finally:
        design.PATHS,design.LABELS,design.MAIN=old_paths,old_labels,old_main
        base.P.clear();base.P.update(old_p)
    print("RC-011A",len(rows),"profiles; preview only")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);generate(p.parse_args().out)
