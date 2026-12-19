#!/usr/bin/env python3
"""Validate the exact static public output and representative browser journeys."""
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlparse
from functools import partial
import xml.etree.ElementTree as ET
import json
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
CFG=json.loads((ROOT/"vercel.json").read_text())
R=json.loads((Path(__file__).parent/"release.json").read_text())
class Page(HTMLParser):
    def __init__(self,body):
        super().__init__();self.tags=[];self.feed(body)
    def handle_starttag(self,t,a):self.tags.append((t,dict(a)))
    def get(self,t):return [a for k,a in self.tags if k==t]
class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        path=urlparse(self.path).path
        if path!="/" and "/" not in path.strip("/") and "." not in path:
            self.path=path+".html"
        if path=="/not-a-page":
            data=(Path(self.directory)/"404.html").read_bytes()
            self.send_response(404);self.send_header("Content-Type","text/html");self.end_headers();self.wfile.write(data);return
        super().do_GET()
    def log_message(self,*a):pass
def main():
    p=ArgumentParser();p.add_argument("out",type=Path);a=p.parse_args();root=a.out.resolve();checks=0
    def ck(name,v):
        nonlocal checks
        if not v:raise AssertionError(name)
        checks+=1;print("PASS",name)
    expected={"index.html","regulations.html","standards.html","humanoids.html","research.html","navigator.html","about.html","404.html","robots.txt","sitemap.xml","favicon.svg"}
    ck("only public files",set(x.name for x in root.iterdir())==expected)
    titles=set();descs=set()
    for path in R["released_paths"]:
        f=root/("index.html" if path=="/" else path[1:]+".html")
        body=f.read_text();q=Page(body)
        ck(path+" no script, form or internal research records",not q.get("script") and not q.get("form") and all(v not in body for v in ('id="rc-data"','RC-C-','RC-STD-','RCWorkspace','EDITORIAL_HOLD','Research preview ·','Editorial admission pending')))
        ck(path+" canonical",q.get("link")[0]["href"]==R["canonical"]+path and q.get("link")[0]["rel"]=="canonical")
        m={x.get("name"):x.get("content") for x in q.get("meta")}
        ck(path+" index and description",m.get("robots")=="index,follow" and bool(m.get("description")) and m["description"] not in descs);descs.add(m["description"])
        title=body.split("<title>")[1].split("</title>")[0];ck(path+" unique title",title not in titles);titles.add(title)
        ck(path+" semantic main and heading",len(q.get("main"))==len(q.get("h1"))==1)
        for link in q.get("a"):
            href=link.get("href","")
            if href.startswith("/") and not href.startswith("//"):ck("local target "+href,href in R["released_paths"])
    target="https://paky.dev/projects/robot-compliance/"
    about=Page((root/"about.html").read_text())
    ck("one exact personal research context reference",sum(a.get("href")==target for a in about.get("a"))==1)
    ck("context reference confined to About",all("paky.dev" not in p.read_text() for p in root.glob("*.html") if p.name!="about.html"))
    ck("no expanded attribution or normative authority","not a statement of individual authorship, legal advice or conformity" in (root/"about.html").read_text())
    ck("404 noindex",'<meta name="robots" content="noindex,nofollow">' in (root/"404.html").read_text())
    ck("robots allows admitted pages","Allow: /" in (root/"robots.txt").read_text())
    ck("sitemap exact",set(x.text for x in ET.parse(root/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"))=={R["canonical"]+p for p in R["released_paths"]})
    ck("only public output in deploy",CFG["outputDirectory"]=="rc-public" and CFG["buildCommand"] in {"python3 portal/RC-007A.2/build.py --out rc-public","python3 portal/RC-008A/build.py --out rc-public --release","python3 portal/RC-009A/build.py --out rc-public --release","python3 portal/RC-009B/build.py --out rc-public --release","python3 portal/RC-010A/build.py --out rc-public --release","python3 portal/RC-011A/build.py --out rc-public --release","python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and "preview" not in CFG["outputDirectory"])
    ck("13 host redirects",len(CFG["redirects"])==13 and all(x["permanent"] and x["destination"].startswith(R["canonical"]+"/") for x in CFG["redirects"]))
    ck("noindex only noncanonical hosts",CFG["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu")
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900})
                blocked=[]
                def route(r):
                    if r.request.url.startswith(url+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route);pg=ctx.new_page()
                for path in R["released_paths"]:
                    resp=pg.goto(url+path,wait_until="load")
                    pg.evaluate("document.fonts.ready")
                    ck(str(width)+" "+path+" HTTP 200 and fit",resp.status==200 and pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    ck(str(width)+" "+path+" actual font",pg.evaluate('document.fonts.check(\'400 18px "Titillium Web"\')'))
                pg.goto(url+"/about")
                context_link=pg.get_by_role("link",name="European Robot Compliance on paky.dev")
                ck(str(width)+" contextual reference visible",context_link.count()==1 and context_link.is_visible() and context_link.get_attribute("href")==target)
                pg.goto(url+"/");pg.get_by_role("navigation",name="Main navigation").get_by_role("link",name="Navigator").click()
                ck(str(width)+" real navigation and availability",url+"/navigator"==pg.url and "Navigator in development" in pg.locator("main").inner_text())
                ck(str(width)+" no external requests",not blocked)
                ck(str(width)+" real 404",pg.goto(url+"/not-a-page").status==404)
                ctx.close()
            browser.close()
    finally:server.shutdown();server.server_close()
    print("RC-PUBLIC-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":main()
