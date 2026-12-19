#!/usr/bin/env python3
"""Exercise the actual isolated catalogue and production-boundary separation."""
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from playwright.sync_api import sync_playwright
import json
import xml.etree.ElementTree as ET

class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path!="/" and "/" not in path.strip("/") and "." not in path:
            self.path=path+".html"
        super().do_GET()
    def log_message(self,*a):
        pass

def main():
    p=ArgumentParser()
    p.add_argument("preview",type=Path)
    p.add_argument("--production",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--release", action="store_true")
    a=p.parse_args()
    root=a.preview.resolve()
    production=a.production.resolve()
    checks=0
    def ck(name,condition):
        nonlocal checks
        if not condition: raise AssertionError(name)
        checks+=1
        print("PASS",name)
    expected={"index.html","regulations.html","standards.html","humanoids.html","research.html","navigator.html","about.html","404.html","robots.txt","favicon.svg","catalogue.js"}
    if a.release: expected.add("sitemap.xml")
    ck("exact output",set(x.name for x in root.iterdir())==expected)
    for f in root.glob("*.html"):
        body=f.read_text(encoding="utf-8")
        expected_robots = "index,follow" if a.release and f.name!="404.html" else "noindex,nofollow"
        ck(f.name+" robots",f'content="{expected_robots}"' in body)
        if a.release and f.name!="404.html":
            canonical = "/" if f.name=="index.html" else "/"+f.stem
            ck(f.name+" canonical",f'href="https://robotcompliance.eu{canonical}"' in body)
        ck(f.name+" no research record payload",all(x not in body for x in ("RC-C-","RC-STD-","RC-OJ-","id=\"rc-data\"","RCWorkspace")))
        ck(f.name+" script scope",('<script src="/catalogue.js" defer></script>' in body)==(f.name=="standards.html"))
    if a.release:
        ck("public robots","Allow: /" in (root/"robots.txt").read_text())
        paths={"/","/standards","/regulations","/humanoids","/research","/navigator","/about"}
        ck("public sitemap exact",{x.text for x in ET.parse(root/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}=={"https://robotcompliance.eu"+p for p in paths})
    else:
        ck("candidate robots","Disallow: /" in (root/"robots.txt").read_text())
    ck("production not modified",not (production/"catalogue.js").exists() and "Standards explorer" not in (production/"standards.html").read_text(encoding="utf-8") and (production/"sitemap.xml").exists())
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text(encoding="utf-8"))
    ck("production command exact",cfg["buildCommand"] in {"python3 portal/RC-008A/build.py --out rc-public --release","python3 portal/RC-009A/build.py --out rc-public --release","python3 portal/RC-009B/build.py --out rc-public --release","python3 portal/RC-010A/build.py --out rc-public --release","python3 portal/RC-011A/build.py --out rc-public --release","python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public")
    ck("noncanonical noindex preserved",cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu")
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900})
                blocked=[]
                errors=[]
                def route(r):
                    if r.request.url.startswith(url+"/"): r.continue_()
                    else: blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route)
                pg=ctx.new_page()
                pg.on("pageerror",lambda err:errors.append(str(err)))
                ck(f"{width} page status",pg.goto(url+"/standards").status==200)
                pg.locator("#rc-query").wait_for(state="visible")
                pg.evaluate("document.fonts.ready")
                ck(f"{width} layout fits",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                ck(f"{width} initial results",pg.locator(".rc-entry:visible").count()==14 and pg.locator("#rc-count").inner_text()=="14 of 14 references")
                pg.locator("#rc-query").fill("10218-1:2025")
                ck(f"{width} edition search",pg.locator(".rc-entry:visible").count()==1)
                pg.locator(".rc-entry:visible summary").click()
                ck(f"{width} older edition separate",pg.get_by_text("EN ISO 10218-1:2011",exact=True).is_visible() and pg.locator(".rc-entry:visible details").is_visible())
                pg.locator("#rc-reset").click()
                pg.locator("#rc-topic").select_option("service")
                ck(f"{width} topic filter",pg.locator(".rc-entry:visible").count()==2)
                pg.locator("#rc-lifecycle").select_option("under_publication")
                ck(f"{width} combined lifecycle",pg.locator(".rc-entry:visible h3").inner_text()=="ISO 13482 edition 2")
                pg.locator("#rc-evidence").select_option("exact")
                ck(f"{width} zero state",pg.locator("#rc-empty").is_visible() and pg.locator(".rc-entry:visible").count()==0)
                pg.locator("#rc-reset").click()
                pg.locator("#rc-evidence").select_option("partial")
                ck(f"{width} partial filter",pg.locator(".rc-entry:visible").count()==1 and "60204" in pg.locator(".rc-entry:visible h3").inner_text())
                pg.locator(".rc-entry:visible summary").click()
                ck(f"{width} exact partial reference",pg.get_by_text("EN 60204-1:2018",exact=True).is_visible())
                pg.locator("#rc-reset").click()
                pg.locator("#rc-query").fill("<script>alert(1)</script>")
                ck(f"{width} text-only search",pg.locator("#rc-empty").is_visible())
                pg.locator("#rc-reset").click()
                ck(f"{width} reset and keyboard focus",pg.locator(".rc-entry:visible").count()==14 and pg.locator("#rc-query").evaluate("(el)=>document.activeElement===el"))
                pg.screenshot(path=str(a.evidence/f"standards-{width}.png"),full_page=True)
                pg.get_by_role("link",name="Explore the regulatory catalogue").click()
                ck(f"{width} regulatory navigation",pg.url==url+"/regulations" and pg.get_by_role("heading",name="Decision (EU) 2026/2015").is_visible())
                ck(f"{width} regulatory layout",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                pg.get_by_role("link",name="Open standards explorer").click()
                ck(f"{width} return",pg.url==url+"/standards")
                ck(f"{width} no external requests or JS errors",not blocked and not errors)
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False)
            pg=ctx.new_page()
            pg.goto(url+"/standards")
            ck("no JS all metadata remains readable",pg.locator(".rc-entry:visible").count()==14 and pg.locator("#rc-filters").is_hidden())
            ctx.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    (a.evidence/"report.json").write_text(json.dumps({"checks":checks,"status":"PASS","scope":"local release output" if a.release else "local candidate only"})+"\n")
    print("RC-008A-RELEASE-ACCEPTANCE" if a.release else "RC-008A-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":
    main()
