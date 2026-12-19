#!/usr/bin/env python3
"""Verify the exact profile output and real browser navigation."""
import argparse
import json
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
SLUGS=["industrial-robots","autonomous-mobile-robots","humanoid-robots","service-robots","research-robots"]
BASE="https://robotcompliance.eu"
class Links(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.links=[];self.title=None;self._title=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.add(a["id"])
        if tag=="a" and "href" in a:self.links.append(a["href"])
        if tag=="title":self._title=True
    def handle_endtag(self,tag):
        if tag=="title":self._title=False
    def handle_data(self,d):
        if self._title:self.title=(self.title or "")+d
def parse(p):
    x=Links();x.feed(p.read_text(encoding="utf-8"));return x
class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        p=urlsplit(self.path).path
        if p!="/" and not p.endswith("/") and "." not in p.rsplit("/",1)[-1]:self.path=p+".html"
        super().do_GET()
    def log_message(self,*a):pass
def main():
    p=argparse.ArgumentParser();p.add_argument("preview",type=Path);p.add_argument("baseline",type=Path);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--release",action="store_true");a=p.parse_args()
    root=a.preview.resolve();old=a.baseline.resolve();checks=0
    def ck(v,label):
        nonlocal checks
        if not v:raise AssertionError(label)
        checks+=1;print("PASS",label)
    additions={"profiles.html",*["profiles/"+s+".html" for s in SLUGS]}
    ck({x.relative_to(root).as_posix() for x in root.rglob("*") if x.is_file()}=={x.relative_to(old).as_posix() for x in old.rglob("*") if x.is_file()}|additions,"exact output files")
    if a.release:
        locs=[x.text for x in ET.parse(root/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        expected={BASE+p for p in ["/","/regulations","/standards","/humanoids","/research","/navigator","/about","/monitor","/profiles",*["/profiles/"+s for s in SLUGS]]}
        ck(len(locs)==14 and set(locs)==expected,"14 canonical sitemap URLs")
        ck("Allow: /" in (root/"robots.txt").read_text(),"public robots")
    else:
        ck(not (root/"sitemap.xml").exists() and "Disallow: /" in (root/"robots.txt").read_text(),"preview robots")
    for f in old.iterdir():
        if f.is_file() and f.suffix!=".html" and f.name!="sitemap.xml":ck(f.read_bytes()==(root/f.name).read_bytes(),f.name+" unchanged")
        if f.suffix==".html" and f.name not in {"index.html","humanoids.html"}:ck((root/f.name).read_text().replace('<a href="/profiles">Profiles</a>',"",1)==f.read_text(),f.name+" content preserved")
    titles=[]
    for f in root.rglob("*.html"):
        h=f.read_text(encoding="utf-8")
        robots="index,follow" if a.release and f.name!="404.html" else "noindex,nofollow"
        ck(f'content="{robots}"' in h,"robots "+f.name)
        ck('href="/profiles"' in h,"navigation "+f.name)
        if f.name!="404.html":
            path="/" if f.name=="index.html" else "/"+f.relative_to(root).as_posix().removesuffix(".html")
            ck(f'href="{BASE+path}"' in h,"canonical "+path)
        if f.relative_to(root).as_posix() in additions:
            titles.append(parse(f).title)
            ck(all(x not in h for x in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256")),"no internal data "+f.name)
            ck("<script" not in h and "connect-src 'none';" in h,"static page "+f.name)
            ck(('data-portal="profiles-v0.6"' if a.release else 'data-portal="profiles-preview"') in h,"profile release mode "+f.name)
    ck(len(set(titles))==6 and None not in titles,"unique new page titles")
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck(cfg["buildCommand"] in {"python3 portal/RC-011A/build.py --out rc-public --release","python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public","exact build")
    ck(cfg["cleanUrls"] is True and cfg["trailingSlash"] is False,"clean nested URLs")
    ck(cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu" and len(cfg["redirects"])==13,"redirect/noindex boundary")
    catalogue_ids=parse(root/"standards.html").ids
    hub=parse(root/"profiles.html")
    for s in SLUGS:
        path="/profiles/"+s;f=root/(path[1:]+".html");x=parse(f)
        ck(path in hub.links,"hub route "+s)
        ck(all(xp in x.links for xp in ("/navigator","/monitor","/regulations","/profiles")),"next steps "+s)
        refs=[v for v in x.links if v.startswith("/standards#")]
        ck(len(refs)>=4 and all(urlsplit(v).fragment in catalogue_ids for v in refs),"catalogue anchors "+s)
    ck("Under publication" in (root/"profiles/service-robots.html").read_text(),"draft lifecycle")
    ck("Issuer announcement" in (root/"profiles/humanoid-robots.html").read_text(),"issuer lifecycle")
    ck("Draft project" in (root/"profiles/research-robots.html").read_text(),"research draft lifecycle")
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900});blocked=[];errors=[]
                def route(r):
                    if r.request.url.startswith(url+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route);pg=ctx.new_page();pg.on("pageerror",lambda e:errors.append(str(e)))
                ck(pg.goto(url+"/").status==200,f"{width} home")
                pg.get_by_role("navigation",name="Main navigation").get_by_role("link",name="Profiles",exact=True).click()
                ck(pg.url==url+"/profiles",f"{width} hub navigation")
                pg.evaluate("document.fonts.ready")
                ck(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"),f"{width} hub layout")
                pg.screenshot(path=str(a.evidence/f"hub-{width}.png"),full_page=True)
                for s in SLUGS:
                    pg.locator('main a[href="/profiles/'+s+'"]').click()
                    ck(pg.url==url+"/profiles/"+s,f"{width} nested {s}")
                    pg.evaluate("document.fonts.ready")
                    ck(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"),f"{width} layout {s}")
                    ck(pg.get_by_role("heading",name="Preparation questions",exact=True).is_visible() and pg.get_by_role("heading",name="Documentation to organise",exact=True).is_visible(),f"{width} content {s}")
                    ref=pg.locator('main a[href^="/standards#"]').first
                    dest=ref.get_attribute("href");ref.click()
                    ck(pg.url==url+dest and pg.locator('[id="'+urlsplit(dest).fragment+'"]').is_visible(),f"{width} catalogue anchor {s}")
                    pg.go_back()
                    ck(pg.url==url+"/profiles/"+s,f"{width} back {s}")
                    if width in (1440,360):pg.screenshot(path=str(a.evidence/f"{s}-{width}.png"),full_page=True)
                    pg.get_by_role("link",name="All profiles",exact=True).click()
                pg.locator('main a[href="/profiles/industrial-robots"]').click()
                pg.get_by_role("link",name="Open Navigator",exact=True).click()
                pg.locator("#prep-context").wait_for(state="visible")
                ck(pg.locator("#prep-context").input_value()=="other",f"{width} no automatic context")
                ck(not blocked and not errors,f"{width} no external calls or errors")
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False);pg=ctx.new_page()
            ck(pg.goto(url+"/profiles/service-robots").status==200 and pg.get_by_role("heading",name="Selected technical references",exact=True).is_visible(),"no JS content")
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    (a.evidence/"report.json").write_text(json.dumps({"checks":checks,"status":"PASS","scope":"local release" if a.release else "local candidate"})+"\n")
    print("RC-011A-RELEASE-ACCEPTANCE" if a.release else "RC-011A-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":main()
