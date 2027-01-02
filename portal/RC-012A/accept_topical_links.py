#!/usr/bin/env python3
"""Validate actual contextual links and unchanged GEO/semantic assets."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from semantic import BASE,ROUTES,path_for,load_profiles,parse
from topical_links import links,body_targets,metrics,associations,EXTERNAL,SECTIONS,PROFILE_ROUTES
from links_build import ecosystem_parts
from geo import canonical_pages,llms
from audit import run as seo_run
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
GRAPH=re.compile(r'<script type="application/ld\+json">([^\n]*)</script>')
class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        p=urlsplit(self.path).path
        if p!="/" and not p.endswith("/") and "." not in p.rsplit("/",1)[-1]:self.path=p+".html"
        super().do_GET()
    def log_message(self,*a):pass
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("baseline",type=Path);p.add_argument("--release",action="store_true");p.add_argument("--evidence",type=Path,required=True);a=p.parse_args()
    root=a.root.resolve();old=a.baseline.resolve();checks=0
    def ck(ok,label):
        nonlocal checks
        if not ok:raise AssertionError(label)
        checks+=1;print("PASS",label)
    files=lambda d:{f.relative_to(d).as_posix() for f in d.rglob("*") if f.is_file()}
    ck(files(root)==files(old),"no new routes or files")
    raw_docs={r:(root/path_for(r)).read_text(encoding="utf-8") for r in ROUTES}
    nav,style=ecosystem_parts()
    for r,html in raw_docs.items():
        ck(html.count(nav)==1 and html.count(style)==1 and html.count('data-ecosystem-revision=')==1,"canonical footer exact "+r)
        ck(html.index(nav)>html.index("</main>") and html.index(nav)<html.rindex("</footer>"),"footer remains outside editorial content "+r)
    # Compare the original topical stage after removing only the exact new
    # canonical navigation/style. Preserve every historical assertion.
    docs={r:html.replace(nav,"",1).replace(style,"",1) for r,html in raw_docs.items()}
    before={r:(old/path_for(r)).read_text(encoding="utf-8") for r in ROUTES}
    expected_changed={"/","/standards",*SECTIONS}
    ck({r for r in ROUTES if docs[r]!=before[r]}==expected_changed,"exact changed page scope")
    normalized={path_for(r):docs[r].encode("utf-8") for r in ROUTES}
    for name in sorted(files(old)-{path_for(r) for r in expected_changed}):
        ck((normalized[name] if name in normalized else (root/name).read_bytes())==(old/name).read_bytes(),"unchanged "+name)
    for r in ROUTES:
        ck(GRAPH.findall(docs[r])==GRAPH.findall(before[r]) and len(GRAPH.findall(docs[r]))==1,"semantic graph unchanged "+r)
        ck(docs[r].split("<main",1)[0]==before[r].split("<main",1)[0] and docs[r].split("</main>",1)[1]==before[r].split("</main>",1)[1],"head/navigation/footer unchanged "+r)
        ck(set(links(before[r]))<=set(links(docs[r])),"existing links preserved "+r)
    profiles,by=associations(load_profiles())
    ck(all(r in body_targets(docs["/"],"/") for r in PROFILE_ROUTES),"five direct home profile links")
    for slug,items in by.items():
        marker='<article class="rc-entry" id="'+slug+'"'
        h=docs["/standards"];start=h.index(marker);end=h.index("</article>",start)
        block=h[start:end]
        ck(block.count('class="rc-profile-links"')==1,"reverse link block "+slug)
        observed=re.findall(r'<a href="(/profiles/[^"]+)">([^<]+)</a>',block)
        ck(observed==[(route,title) for title,route in items],"exact edition-profile relationship "+slug)
        for title,route in items:
            ck(any(u=="/standards#"+slug for u,_ in links(docs[route])),"forward reference exists "+slug+" "+route)
    external_new=[]
    for r,(_,_,items) in SECTIONS.items():
        new=set(links(docs[r]))-set(links(before[r]))
        ck(new=={(target,label) for label,target in items},"exact contextual additions "+r)
        external_new.extend((r,target) for label,target in items if target.startswith("https://"))
    ck(len(external_new)==6 and {u for _,u in external_new}==set(EXTERNAL.values()),"six scoped ecosystem destinations")
    ck(not any("sameAs" in GRAPH.findall(docs[r])[0] for r in ROUTES),"no identity equivalence")
    b=metrics(before);n=metrics(docs)
    ck(n["contextual_edges"]>b["contextual_edges"],"contextual connectivity improved")
    ck(all(x==1 for x in n["profile_depth"].values()),"all profiles one contextual click from home")
    ck(n["contextual_reachable"]==14,"all pages reachable without global navigation")
    ck((root/"llms.txt").read_text()==llms(canonical_pages(root,a.release)),"discovery parity")
    seo=seo_run(root) if a.release else None
    if seo:ck(seo["pages"]==14 and not seo["warnings"],"SEO guard")
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck(cfg["buildCommand"]=="python3 portal/RC-012A/links_build.py --out rc-public --release" and cfg["outputDirectory"]=="rc-public","exact production entrypoint")
    ck(cfg["cleanUrls"] is True and cfg["trailingSlash"] is False and len(cfg["redirects"])==13,"canonical route boundary preserved")
    ck(len(cfg["headers"])==3 and cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu" and cfg["headers"][1]["headers"]==[{"key":"X-Robots-Tag","value":"noindex, nofollow"}],"noncanonical header boundary preserved")
    ck(cfg["headers"][2]=={"source":"/llms.txt","has":[{"type":"host","value":r"robotcompliance\.eu"}],"headers":[{"key":"Content-Type","value":"text/plain; charset=utf-8"},{"key":"X-Robots-Tag","value":"noindex, follow"}]},"canonical discovery header boundary preserved")
    ck(b["contextual_edges"]==55 and n["contextual_edges"]==72 and all(x==2 for x in b["profile_depth"].values()),"exact contextual baseline delta")
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    local="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900})
                blocked=[];errors=[]
                def route(r):
                    if r.request.url.startswith(local+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route);pg=ctx.new_page();pg.on("pageerror",lambda e:errors.append(str(e)))
                ck(pg.goto(local+"/").status==200,f"{width} home")
                pg.locator('.profile-context-links a[href="/profiles/industrial-robots"]').click()
                ck(pg.url==local+"/profiles/industrial-robots",f"{width} direct profile")
                ref=pg.locator('main a[href^="/standards#"]').first
                dest=ref.get_attribute("href");ref.click()
                fragment=urlsplit(dest).fragment
                row=pg.locator('[id="'+fragment+'"]')
                ck(pg.url==local+dest and row.is_visible(),f"{width} exact catalogue anchor")
                row.locator('.rc-profile-links a[href="/profiles/industrial-robots"]').click()
                ck(pg.url==local+"/profiles/industrial-robots",f"{width} reverse profile link")
                for path in ["/","/standards","/research","/profiles","/humanoids","/profiles/research-robots"]:
                    ck(pg.goto(local+path).status==200 and pg.evaluate("document.documentElement.scrollWidth <= innerWidth"),f"{width} layout "+path)
                ck(not blocked and not errors,f"{width} no external calls or errors")
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False);pg=ctx.new_page()
            pg.goto(local+"/standards")
            ck(pg.locator(".rc-profile-links").count()==14 and pg.locator(".rc-profile-links a").count()==27,"no-JS reverse links")
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    report={"checks":checks,"status":"PASS","mode":"release" if a.release else "preview","before":b,"after":n,"changed_pages":len(expected_changed),"reverse_reference_links":27,"external_links":6,"seo":seo,"scope":"local output and browser acceptance; no inbound backlink, ranking or citation claim"}
    (a.evidence/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("RC-012A.5A-RELEASE-ACCEPTANCE" if a.release else "RC-012A.5A-PREVIEW-ACCEPTANCE",json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
