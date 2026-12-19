#!/usr/bin/env python3
"""Build the bounded regulatory monitor preview or explicit public v0.5 release."""
import argparse
import hashlib
import importlib.util
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import date
HERE=Path(__file__).resolve().parent
# Isolate this projection from RC-008A's module named projection.
pspec=importlib.util.spec_from_file_location("rc_public_monitor_projection",HERE/"projection.py")
monitor_projection=importlib.util.module_from_spec(pspec);pspec.loader.exec_module(monitor_projection)
project,TOPICS,KINDS=monitor_projection.project,monitor_projection.TOPICS,monitor_projection.KINDS
prev=HERE.parent/"RC-009B"/"build.py"
spec=importlib.util.spec_from_file_location("dossier_build",prev)
dossier=importlib.util.module_from_spec(spec);spec.loader.exec_module(dossier)
base=dossier.navigator.base
design=base.design
e=base.e
ext=base.ext
section=base.section
ROUTES={"home":"index.html","regulations":"regulations.html","standards":"standards.html","humanoids":"humanoids.html","research":"research.html","navigator":"navigator.html","about":"about.html","404":"404.html"}

def day(d):
    x=date.fromisoformat(d)
    return f"{x.day} {x.strftime('%b')} {x.year}"

def select(key,label,values):
    return '<div><label for="'+key+'">'+e(label)+'</label><select id="'+key+'"><option value="">All</option>'+''.join('<option value="'+e(k)+'">'+e(v)+'</option>' for k,v in values.items())+'</select></div>'

def entry(r):
    links=''.join(ext(s["url"],s["locator"]) for s in r["sources"])
    label="Standards explorer" if r["route"]=="/standards" else "Regulatory catalogue"
    return ('<article class="monitor-event" id="'+e(r["id"])+'" data-topic="'+e(r["topic"])+'" data-kind="'+e(r["kind"])+'">'
            '<div><time datetime="'+e(r["date"])+'">'+e(day(r["date"]))+'</time><p class="monitor-kind">'+e(TOPICS[r["topic"]])+'</p></div>'
            '<div><span class="monitor-kind">'+e(KINDS[r["kind"]])+'</span><h3>'+e(r["title"])+'</h3><p>'+e(r["summary"])+'</p>'
            '<div class="monitor-sources">'+links+'<a href="'+e(r["route"])+'">'+e(label)+'</a></div></div></article>')

def event_group(title,rows):
    return '<section class="monitor-events"><h2>'+e(title)+'</h2>'+''.join(entry(r) for r in rows)+'<p class="monitor-empty" hidden>No matching entries.</p></section>'

def body(data):
    checked=day(data["reviewed_on"])
    filters=('<div class="monitor-controls" id="monitor-controls" hidden><div><label for="monitor-query">Search updates</label><input id="monitor-query" type="search" maxlength="160" placeholder="e.g. machinery"></div>'
             +select("monitor-topic","Topic",TOPICS)+select("monitor-kind","Event type",KINDS)
             +'<button class="btn secondary" type="button" id="monitor-reset">Reset</button></div><p id="monitor-count" role="status" aria-live="polite" hidden></p>')
    timeline=('<p class="monitor-asof">Regulatory Monitor · v0.5 · Source review: '+e(checked)+' · Selected EU dates and documentary updates.</p>'
              '<p class="monitor-summary">Calendar dates are taken from the cited texts or announcements. An expected publication remains unconfirmed until its authentic act is reviewed. Check the original sources and applicable transition provisions.</p>'
              +filters+event_group("Calendar — from the review date",data["calendar"])+event_group("Documentary timeline — earlier entries",data["history"]))
    s=data["status"]
    summary=('<p><strong>'+str(s["successful_observations"])+' of '+str(s["source_count"])+' sources returned valid observations.</strong> '+("Partial access" if s["outcome"]=="PARTIAL_SOURCE_ACCESS" else "All sources observed" if s["outcome"]=="OBSERVED_ALL" else "No valid observation")+'.</p>'
             '<p class="monitor-asof">Last reviewed run: '+e(s["reported_at"].replace("T"," ").replace("Z"," UTC"))+' · '+e(s["origin_label"])+'. '+ext(s["run_url"],"View the exact workflow run")+'</p>'
             '<p>The daily source monitor detects changes for review. A failed request does not establish that a source was unchanged or unavailable to other readers. The last reviewed technical receipt is displayed here; live monitoring runs separately.</p>')
    for row in s["rows"]:
        summary+='<div class="monitor-source" data-status="'+e(row["status"])+'">'+ext(row["url"],row["label"])+'<span>'+e(row["label_status"])+'</span></div>'
    return base.head("monitor","Regulatory Monitor","Follow selected European regulatory dates, standards announcements and source observations.")+section("Regulatory calendar and updates","",timeline)+section("Source monitoring","Technical observations from the existing scheduled monitor.",summary,True)

def generate(out, release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    d=project()
    dossier.generate(out,release=release)
    headers={k:design.header(k,"public") for k in ROUTES}
    old_paths,old_labels,old_main=design.PATHS,design.LABELS,design.MAIN
    old_p=base.P.copy()
    try:
        design.PATHS={**old_paths,"monitor":"monitor"}
        design.LABELS={**old_labels,"monitor":"Monitor"}
        design.MAIN=[*old_main[:2],"monitor",*old_main[2:]]
        base.P["monitor"]={"title":"EU Robotics Regulatory Monitor","description":"Track selected EU robotics regulatory dates, standards announcements and dated source-monitor observations."}
        for k,name in ROUTES.items():
            f=out/name
            page=f.read_text(encoding="utf-8")
            if page.count(headers[k])!=1:raise ValueError("shared header drift "+k)
            page=page.replace(headers[k],design.header(k,"public"),1)
            if k in {"regulations","standards","research"}:
                link=section("Regulatory updates","",'<p>View the latest reviewed dates and source observations.</p>'+base.link("monitor",k,"Open regulatory monitor","btn secondary"),True)
                if page.count("</main>")!=1:raise ValueError("main marker")
                page=page.replace("</main>",link+"</main>",1)
            f.write_text(page,encoding="utf-8")
        page=base.document("monitor",body(d)).replace("</style>",(HERE/"monitor.css").read_text(encoding="utf-8")+"\n</style>",1)
        page=page.replace('data-portal="public-foundation"','data-portal="monitor-v0.5"' if release else 'data-portal="monitor-preview"')
        if not release:
            page=page.replace('content="index,follow"','content="noindex,nofollow"')
        page=page.replace("connect-src 'none';","connect-src 'none'; script-src 'self';",1).replace("</body>",'<script src="/monitor.js" defer></script></body>',1)
        for marker in ("RC-C-","RC-STD-","RC-OJ-","RC-MON-","review_queue","candidate_refs","graph_sha256"):
            if marker in page:raise ValueError("internal monitor or research data")
        (out/"monitor.html").write_text(page,encoding="utf-8")
        (out/"monitor.js").write_bytes((HERE/"monitor.js").read_bytes())
        if release:
            ns="http://www.sitemaps.org/schemas/sitemap/0.9"
            ET.register_namespace("",ns)
            sitemap=ET.parse(out/"sitemap.xml")
            root=sitemap.getroot()
            expected={"https://robotcompliance.eu"+("/" if k=="home" else "/"+k) for k in ROUTES if k!="404"}
            locs=[x.text for x in root.iter("{"+ns+"}loc")]
            if len(locs)!=7 or set(locs)!=expected:raise ValueError("baseline sitemap drift")
            ET.SubElement(ET.SubElement(root,"{"+ns+"}url"),"{"+ns+"}loc").text="https://robotcompliance.eu/monitor"
            sitemap.write(out/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    finally:
        design.PATHS,design.LABELS,design.MAIN=old_paths,old_labels,old_main
        base.P.clear();base.P.update(old_p)
    print("RC-010A",json.dumps({"mode":"PUBLIC_MONITOR_V0.5" if release else "PREVIEW_ONLY","events":len(d["calendar"])+len(d["history"]),"source_observations":d["status"]["successful_observations"],"files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,release=a.release)
