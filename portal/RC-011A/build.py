#!/usr/bin/env python3
"""Build the bounded profiles preview or explicit public v0.6 release."""
import argparse
import importlib.util
import json
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("monitor_build",HERE.parent/"RC-010A/build.py")
monitor=importlib.util.module_from_spec(spec);spec.loader.exec_module(monitor)
base=monitor.base
design=base.design
e=base.e
section=base.section
catalogue=monitor.dossier.navigator.catalogue
SLUGS=["industrial-robots","autonomous-mobile-robots","humanoid-robots","service-robots","research-robots"]
def profiles():
    data=json.loads((HERE/"profiles.json").read_text())
    if data["version"]!="rc-profiles-v1" or [p["slug"] for p in data["profiles"]]!=SLUGS:raise ValueError("profile inventory")
    # Reuse the catalogue projection; do not copy source metadata or infer applicability.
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
def generate(out, release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    rows=profiles()
    monitor.generate(out,release=release)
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
            if k in {"home","humanoids"}:
                action=link("/profiles" if k=="home" else "/profiles/humanoid-robots","Explore robotics profiles" if k=="home" else "Explore the humanoid compliance profile")
                title="Explore by robot application" if k=="home" else "Prepare a humanoid review"
                lead="Five documentary starting points for a qualified review." if k=="home" else "Questions, selected technical references and evidence examples for the actual application."
                if h.count("</main>")!=1:raise ValueError("main marker")
                h=h.replace("</main>",section(title,lead,"<p>"+action+"</p>",True)+"</main>",1)
            f.write_text(h,encoding="utf-8")
        def page(key,body,path):
            h=base.document(key,body).replace('data-portal="public-foundation"','data-portal="profiles-v0.6"' if release else 'data-portal="profiles-preview"')
            if not release:h=h.replace('content="index,follow"','content="noindex,nofollow"')
            if key!="profiles":h=h.replace('<a href="/profiles">Profiles</a>','<a href="/profiles" aria-current="true">Profiles</a>',1)
            path.write_text(h,encoding="utf-8")
        index=base.head("profiles","Robotics compliance profiles","Explore application-specific preparation questions and selected documentary references.")
        index+=section("Choose a profile","Profiles are research starting points, not legal classifications.",base.cards([base.tile(f"{i:02}",p["title"],p["intro"],base.link(p["slug"],"profiles","Explore "+p["title"])) for i,p in enumerate(rows,1)],two=True))
        index+=section("Continue your preparation","",'<p>'+base.link("navigator","profiles","Open Navigator and documentation dossier","btn")+'</p><p>'+base.link("monitor","profiles","Regulatory monitor")+' · '+base.link("standards","profiles","Standards explorer")+'</p>')
        page("profiles",index,out/"profiles.html")
        (out/"profiles").mkdir()
        for p in rows:
            k=p["slug"]
            body=base.head(k,p["title"],p["intro"])
            body=body.replace('<div class="breadcrumb"><a href="/">Home</a> / ', '<div class="breadcrumb"><a href="/">Home</a> / <a href="/profiles">Profiles</a> / ',1)
            body+=section("Start a preparation checklist","",'<p>'+e("Consider the Navigator context: "+p["context"]+". Confirm the actual product and use.")+'</p><p>'+base.link("navigator",k,"Open Navigator","btn")+'</p>')
            body+=section("Preparation questions","Discuss the actual product and use with a qualified reviewer.",items(p["questions"]))
            body+=section("Selected technical references","Catalogue starting points only. Check edition, scope and legal status independently. No applicability list or verified MR citation is implied.",base.cards([base.tile(f"{i:02}",r["designation"],r["topic"]+" · "+catalogue.LIFECYCLE[r["lifecycle"]]+" · Catalogue observation "+r["observed_on"],'<p>'+link("/standards#"+r["slug"],"Catalogue entry: "+r["designation"])+'</p>'+base.ext(r["publisher_url"],"Publisher source: "+r["designation"])) for i,r in enumerate(p["references"],1)],two=True))
            body+=section("Documentation to organise","Examples of records to gather, not an exhaustive technical-file requirement.",items(p["evidence"]))
            body+=section("Regulatory sources and next steps","",'<p>'+link("/regulations","Regulatory catalogue")+' · '+link("/monitor","Regulatory monitor")+'</p><p>In the Navigator, consider the self-declared context: '+e(p["context"])+'. Confirm your own answers before generating a checklist.</p><p>'+link("/navigator","Open Navigator and documentation dossier")+'</p><p>'+link("/profiles","All profiles")+'</p>')
            if k=="humanoid-robots":body+=section("Related research","",'<p>'+link("/humanoids","Humanoid research programme")+'</p>',True)
            page(k,body,out/"profiles"/(k+".html"))
        if release:
            ns="http://www.sitemaps.org/schemas/sitemap/0.9"
            ET.register_namespace("",ns)
            sitemap=ET.parse(out/"sitemap.xml");root=sitemap.getroot()
            locs=[x.text for x in root.iter("{"+ns+"}loc")]
            expected={base.BASE+("/" if k=="home" else "/"+k) for k in routes if k!="404"}
            if len(locs)!=8 or set(locs)!=expected:raise ValueError("baseline sitemap drift")
            for path in ["/profiles",*["/profiles/"+p["slug"] for p in rows]]:
                ET.SubElement(ET.SubElement(root,"{"+ns+"}url"),"{"+ns+"}loc").text=base.BASE+path
            sitemap.write(out/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    finally:
        design.PATHS,design.LABELS,design.MAIN=old_paths,old_labels,old_main
        base.P.clear();base.P.update(old_p)
    print("RC-011A",json.dumps({"mode":"PUBLIC_PROFILES_V0.6" if release else "PREVIEW_ONLY","profiles":len(rows),"files":{f.relative_to(out).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob("*")) if f.is_file()}},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release",action="store_true");a=p.parse_args();generate(a.out,release=a.release)
