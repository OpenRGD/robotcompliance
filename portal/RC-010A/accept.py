#!/usr/bin/env python3
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
import json

class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        p=urlsplit(self.path).path
        if p!="/" and "/" not in p.strip("/") and "." not in p:self.path=p+".html"
        super().do_GET()
    def log_message(self,*a):pass

def main():
    p=ArgumentParser();p.add_argument("preview",type=Path);p.add_argument("--baseline",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True);a=p.parse_args()
    root=a.preview.resolve();old=a.baseline.resolve();checks=0
    def ck(name,v):
        nonlocal checks
        if not v:raise AssertionError(name)
        checks+=1;print("PASS",name)
    ck("only monitor added",set(x.name for x in root.iterdir())==set(x.name for x in old.iterdir())|{"monitor.html","monitor.js"})
    for f in old.iterdir():
        if f.suffix!=".html":ck(f.name+" unchanged",f.read_bytes()==(root/f.name).read_bytes())
    ck("no sitemap","Disallow: /" in (root/"robots.txt").read_text() and not (root/"sitemap.xml").exists())
    for f in root.glob("*.html"):
        body=f.read_text(encoding="utf-8")
        ck(f.name+" noindex",'content="noindex,nofollow"' in body)
        ck(f.name+" monitor navigation",'href="/monitor"' in body)
        ck(f.name+" scoped script",('src="/monitor.js"' in body)==(f.name=="monitor.html"))
    m=(root/"monitor.html").read_text(encoding="utf-8")
    ck("canonical",'href="https://robotcompliance.eu/monitor"' in m)
    ck("no internal data",all(v not in m for v in ("RC-C-","RC-STD-","RC-OJ-","RC-MON-","review_queue","candidate_refs","graph_sha256")))
    ck("no source runtime fetch","connect-src 'none';" in m and "script-src 'self';" in m)
    ck("expected event preserved","Expected event — not confirmed" in m and "Passing the date does not establish publication." in m)
    ck("production unchanged","RC-009B/build.py --out rc-public --release" in (Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900})
                blocked=[];errors=[]
                def route(r):
                    if r.request.url.startswith(url+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route);pg=ctx.new_page();pg.on("pageerror",lambda e:errors.append(str(e)))
                ck(f"{width} home",pg.goto(url+"/").status==200)
                pg.get_by_role("navigation",name="Main navigation").get_by_role("link",name="Monitor",exact=True).click()
                ck(f"{width} monitor route",pg.url==url+"/monitor")
                pg.locator("#monitor-query").wait_for(state="visible")
                pg.evaluate("document.fonts.ready")
                ck(f"{width} initial count",pg.locator(".monitor-event:visible").count()==9 and pg.locator("#monitor-count").inner_text()=="9 of 9 timeline entries")
                ck(f"{width} layout fits",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                ck(f"{width} partial access visible",pg.get_by_text("3 of 10 sources returned valid observations.",exact=True).is_visible() and pg.locator('.monitor-source[data-status="SOURCE_ERROR"]').count()==7)
                pg.locator("#monitor-topic").select_option("standards")
                ck(f"{width} standards filter",pg.locator(".monitor-event:visible").count()==3)
                pg.locator("#monitor-kind").select_option("expected_event")
                ck(f"{width} pending event separate",pg.locator(".monitor-event:visible").count()==1 and pg.locator("#mr-oj-watch").is_visible())
                pg.locator("#monitor-query").fill("<script>alert(1)</script>")
                ck(f"{width} empty safe search",pg.locator(".monitor-event:visible").count()==0 and pg.locator(".monitor-empty:visible").count()==2)
                pg.get_by_role("button",name="Reset",exact=True).click()
                ck(f"{width} reset",pg.locator(".monitor-event:visible").count()==9 and pg.locator("#monitor-query").evaluate("(e)=>document.activeElement===e"))
                pg.screenshot(path=str(a.evidence/f"monitor-{width}.png"),full_page=True)
                pg.locator("#mr-oj-watch").get_by_role("link",name="Standards explorer").click()
                ck(f"{width} standards existing catalogue",pg.url==url+"/standards" and pg.locator(".rc-entry:visible").count()==14)
                pg.get_by_role("link",name="Open regulatory monitor",exact=True).click()
                ck(f"{width} return",pg.url==url+"/monitor")
                pg.locator("#mr-general-application").get_by_role("link",name="Regulatory catalogue").click()
                ck(f"{width} regulations existing",pg.url==url+"/regulations" and pg.get_by_role("heading",name="European regulatory catalogue").is_visible())
                pg.get_by_role("link",name="Open regulatory monitor",exact=True).click()
                ck(f"{width} no external calls or errors",not blocked and not errors)
                ck(f"{width} zero storage",pg.evaluate("localStorage.length===0 && sessionStorage.length===0") and not ctx.cookies())
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False);pg=ctx.new_page();pg.goto(url+"/monitor")
            ck("no-JS timeline and source status",pg.locator(".monitor-event:visible").count()==9 and pg.locator(".monitor-source:visible").count()==10 and pg.locator("#monitor-controls").is_hidden())
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    (a.evidence/"report.json").write_text(json.dumps({"checks":checks,"status":"PASS","scope":"local candidate"})+"\n")
    print("RC-010A-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":main()
