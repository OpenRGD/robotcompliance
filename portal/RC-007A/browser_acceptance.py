#!/usr/bin/env python3
"""Portal browser acceptance: exact generated shell and research preview, local HTTP only."""
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlparse
from functools import partial
from playwright.sync_api import sync_playwright,expect
import json,hashlib
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def main():
    p=ArgumentParser();p.add_argument("build",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False);root=a.build.resolve()
    manifest=json.loads((root/"build-manifest.json").read_text())
    checks=[]
    def ck(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name);print("PASS",name,flush=True)
    for mode in ("shell","preview"):
        for path,sha in manifest[mode].items():ck(mode+" digest "+path,hashlib.sha256((root/mode/path).read_bytes()).hexdigest()==sha)
    ck("no research data in shell",all('id="rc-data"' not in f.read_text() and "RC-C-" not in f.read_text() and "RC-STD-" not in f.read_text() for f in (root/"shell").rglob("*.html")))
    ck("preview has no deploy config",not (root/"preview/vercel.json").exists())
    ck("both modes disallow indexing",all("noindex,nofollow" in f.read_text() for f in root.rglob("*.html")) and not list(root.rglob("sitemap.xml")))
    config=json.loads((root/"shell/vercel.json").read_text())
    ck("11 host-only permanent redirect rules",len(config["redirects"])==11 and len({r["has"][0]["value"] for r in config["redirects"]})==11 and all(r["permanent"] and r["has"][0]["type"]=="host" for r in config["redirects"]))
    ck("same canonical target",all(r["destination"].startswith("https://robotcompliance.eu/") for r in config["redirects"]))
    ck("indexing header held",any(h["key"]=="X-Robots-Tag" and h["value"]=="noindex, nofollow" for h in config["headers"][0]["headers"]))
    ck("manifest retains HOLD",manifest["authority"]["editorial"]=="HOLD" and manifest["release"]=="HOLD_NO_DEPLOYMENT")
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    t=Thread(target=server.serve_forever,daemon=True);t.start()
    base="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            def context(width,height,mobile=False):
                c=browser.new_context(viewport={"width":width,"height":height},is_mobile=mobile,has_touch=mobile,device_scale_factor=1,accept_downloads=True)
                errors=[];blocked=[]
                def route(r):
                    if r.request.url.startswith(base+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                c.route("**/*",route);pg=c.new_page();pg.on("pageerror",lambda e:errors.append(str(e)));pg.set_default_timeout(7000)
                return c,pg,errors,blocked
            def load(pg,path):
                r=pg.goto(base+path,wait_until="load")
                ck("HTTP 200 "+path,r.status==200)
                ck("no overflow "+path,pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                ck("noindex "+path,pg.locator('meta[name="robots"]').get_attribute("content")=="noindex,nofollow")
                ck("one primary navigation "+path,pg.get_by_role("navigation",name="Main navigation").count()==1)
            c,pg,errors,blocked=context(1440,1000)
            for mode in ("shell","preview"):
                for page in ("","regulations/","standards/","humanoids/","research/","navigator/","about/"):
                    load(pg,"/"+mode+"/"+page+"index.html")
                    ck("single main heading "+mode+"/"+page,pg.locator("h1").count()==1)
                    if page=="":pg.screenshot(path=a.out/(mode+"-desktop-home.png"),full_page=True)
                    if mode=="preview" and page in ("standards/","research/"):pg.screenshot(path=a.out/("preview-"+page.rstrip("/")+".png"),full_page=True)
                    # Verify every internal static link resolves to a generated file, ignoring approved fragment and query.
                    for url in pg.locator('a[href]').evaluate_all("(xs)=>xs.map(x=>x.href)"):
                        if url.startswith(base+"/"):
                            path=urlparse(url).path
                            q=root/path.lstrip("/")
                            ck("local link exists "+path,q.is_file() or (q/"index.html").is_file())
            load(pg,"/preview/humanoids/index.html")
            pg.get_by_role("link",name="Explore this context").first.click()
            expect(pg.locator("#step-title")).to_have_text("Choose the closest research context")
            ck("hospitality context suggested",pg.locator('input[value="F03"]').is_checked())
            ck("suggestion clearly labelled","Suggested context" in pg.locator("#panel").inner_text())
            pg.get_by_role("button",name="Continue",exact=True).click()
            ck("product facts not prefilled",pg.locator("#field-product").input_value()=="unknown" and pg.locator("#field-ai").input_value()=="unknown")
            pg.locator("#field-product").select_option("machinery")
            pg.get_by_role("button",name="Continue",exact=True).click()
            pg.get_by_role("button",name="Edit Product",exact=True).click()
            ck("backward step navigation retains answer",pg.locator("#field-product").input_value()=="machinery")
            pg.get_by_role("button",name="Continue",exact=True).click()
            pg.locator("#field-event").select_option("first_placing")
            pg.get_by_role("button",name="Build review plan",exact=True).click()
            expect(pg.locator("#step-title")).to_have_text("Your research review plan")
            ck("declared answer summary present",pg.locator("#declared-answers").count()==1)
            pg.locator("#declared-answers > summary").click()
            ck("declared product in summary","machinery" in pg.locator("#declared-answers").inner_text())
            pg.locator("#declared-answers > summary").click()
            pg.screenshot(path=a.out/"preview-desktop-navigator-review.png",full_page=True)
            with pg.expect_download() as ev:pg.get_by_role("button",name="Export review plan",exact=True).click()
            export=json.loads(Path(ev.value.path()).read_text())
            ck("export retains research HOLD",export["authority"]["editorial"]=="HOLD" and export["authority"]["product_conformity"]=="NOT_ASSESSED" and export["answers"]["context"]=="F03")
            ck("desktop no script errors or external requests",not errors and not blocked)
            c.close()
            c,pg,errors,blocked=context(360,800,True)
            for page in ("","regulations/","standards/","humanoids/","research/","navigator/","about/"):
                load(pg,"/preview/"+page+"index.html")
                if page=="":pg.screenshot(path=a.out/"preview-mobile-home.png",full_page=True)
            load(pg,"/preview/navigator/index.html?context=F04")
            ck("mobile direct entry uses industrial context",pg.locator('input[value="F04"]').is_checked())
            pg.get_by_role("button",name="Continue",exact=True).click()
            ck("mobile product fits",pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            pg.get_by_role("button",name="Continue",exact=True).click()
            pg.get_by_role("button",name="Build review plan",exact=True).click()
            expect(pg.locator("#step-title")).to_have_text("Your research review plan")
            ck("mobile review fits",pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            pg.screenshot(path=a.out/"preview-mobile-navigator-review.png",full_page=True)
            load(pg,"/preview/navigator/index.html?context=UNSUPPORTED")
            ck("invalid context is ignored",pg.locator('input[value="other"]').is_checked())
            ck("mobile no script errors or external requests",not errors and not blocked)
            c.close()
            report={"checks":checks,"passed":len(checks),"chromium":browser.version,"mode":"local HTTP; headless Chromium; desktop and touch viewport emulation; external network blocked","release":"HOLD_NO_DEPLOYMENT","limitations":"No hosted Vercel acceptance, physical device, legal review, accessibility certification or human usability study."}
            (a.out/"portal-browser-report.json").write_text(json.dumps(report,indent=2)+"\n")
            print("RC-PORTAL-BROWSER",json.dumps({k:report[k] for k in ("passed","chromium","mode","release")}),flush=True)
            browser.close()
    finally:server.shutdown();server.server_close()
if __name__=="__main__":main()
