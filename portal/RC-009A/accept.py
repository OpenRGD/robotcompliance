#!/usr/bin/env python3
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from playwright.sync_api import sync_playwright, expect
import json
import xml.etree.ElementTree as ET

class Serve(SimpleHTTPRequestHandler):
    def do_GET(self):
        p=urlsplit(self.path).path
        if p!="/" and "/" not in p.strip("/") and "." not in p:self.path=p+".html"
        super().do_GET()
    def log_message(self,*a):pass

def main():
    p=ArgumentParser();p.add_argument("preview",type=Path);p.add_argument("--baseline",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--release",action="store_true");a=p.parse_args()
    root=a.preview.resolve();old=a.baseline.resolve();checks=0
    def ck(name,v):
        nonlocal checks
        if not v:raise AssertionError(name)
        checks+=1;print("PASS",name)
    ck("only added beta JS",set(x.name for x in root.iterdir())==set(x.name for x in old.iterdir())|{"navigator-beta.js"})
    for f in old.iterdir():
        if f.name not in {"navigator.html","about.html"}:
            ck(f.name+" unchanged",f.read_bytes()==(root/f.name).read_bytes())
    for f in root.glob("*.html"):
        body=f.read_text(encoding="utf-8")
        robots="index,follow" if a.release and f.name!="404.html" else "noindex,nofollow"
        ck(f.name+" robots",f'content="{robots}"' in body)
        if a.release and f.name!="404.html":
            canonical="/" if f.name=="index.html" else "/"+f.stem
            ck(f.name+" canonical",f'href="https://robotcompliance.eu{canonical}"' in body)
        ck(f.name+" isolated script",('src="/navigator-beta.js"' in body)==(f.name=="navigator.html"))
    for name in ("navigator.html","navigator-beta.js"):
        ck(name+" no research payload",all(x not in (root/name).read_text(encoding="utf-8") for x in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256","RCWorkspace","RCNavigator","unreviewed_screens")))
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck("exact release build",cfg["buildCommand"] in {"python3 portal/RC-009A/build.py --out rc-public --release","python3 portal/RC-009B/build.py --out rc-public --release","python3 portal/RC-010A/build.py --out rc-public --release","python3 portal/RC-011A/build.py --out rc-public --release","python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public")
    ck("noncanonical noindex preserved",cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu")
    ck("13 host redirects preserved",len(cfg["redirects"])==13 and all(x["permanent"] and x["destination"].startswith("https://robotcompliance.eu/") for x in cfg["redirects"]))
    ck("beta version label","Public Beta · v0.3" in (root/"navigator.html").read_text(encoding="utf-8"))
    ck("CSP script self only","script-src 'self';" in (root/"navigator.html").read_text(encoding="utf-8") and "unsafe-eval" not in (root/"navigator.html").read_text(encoding="utf-8"))
    ck("privacy copy","Navigator answers and checklist marks remain in browser memory" in (root/"about.html").read_text(encoding="utf-8"))
    if a.release:
        ck("public robots","Allow: /" in (root/"robots.txt").read_text())
        paths={"/","/standards","/regulations","/humanoids","/research","/navigator","/about"}
        ck("public sitemap exact",{x.text for x in ET.parse(root/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}=={"https://robotcompliance.eu"+p for p in paths})
    else:
        ck("preview robots","Disallow: /" in (root/"robots.txt").read_text() and not (root/"sitemap.xml").exists())
    a.evidence.mkdir(parents=True,exist_ok=False)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Serve,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for width in (1440,360,320):
                ctx=browser.new_context(viewport={"width":width,"height":900},accept_downloads=True)
                blocked=[];errors=[]
                def route(r):
                    if r.request.url.startswith(url+"/"):r.continue_()
                    else:blocked.append(r.request.url);r.abort()
                ctx.route("**/*",route);pg=ctx.new_page();pg.on("pageerror",lambda e:errors.append(str(e)))
                ck(f"{width} HTTP",pg.goto(url+"/navigator").status==200)
                pg.locator("#prep-context").wait_for(state="visible")
                pg.evaluate("document.fonts.ready")
                ck(f"{width} fit first step",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                pg.locator("#prep-context").select_option("F03")
                pg.get_by_role("button",name="Continue").click()
                pg.locator("#prep-role").select_option("integrator")
                pg.get_by_role("button",name="Continue").click()
                pg.locator("#prep-mobility").select_option("dynamic_balance")
                pg.get_by_role("button",name="Create checklist").click()
                ck(f"{width} topics",pg.locator('[data-topic="public"]').is_visible() and pg.locator('[data-topic="mobility"]').is_visible() and pg.locator('[data-topic="integration"]').is_visible())
                ck(f"{width} fit checklist",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                pg.locator('[data-topic="scope"] input').check()
                ck(f"{width} self-reported progress",pg.locator("#prep-count").inner_text().startswith("1 of "))
                with pg.expect_download() as info:pg.get_by_role("button",name="Download checklist").click()
                txt=Path(info.value.path()).read_text()
                ck(f"{width} actual text export","[x] Define the product" in txt and "qualified review" in txt)
                with pg.expect_download() as info:pg.get_by_role("button",name="Save workspace").click()
                saved=Path(info.value.path()).read_bytes()
                ck(f"{width} actual workspace export",json.loads(saved)["marked_task_ids"]==["scope"])
                pg.get_by_role("button",name="Edit answers").click()
                pg.locator("#prep-context").select_option("F05")
                pg.get_by_role("button",name="Continue").click();pg.get_by_role("button",name="Continue").click();pg.get_by_role("button",name="Create checklist").click()
                ck(f"{width} changed answers clear marks",pg.locator("#prep-count").inner_text().startswith("0 of ") and pg.locator('[data-topic="lab"]').is_visible())
                pg.locator("#prep-file").set_input_files({"name":"workspace.json","mimeType":"application/json","buffer":saved})
                expect(pg.locator("#prep-status")).to_contain_text("restored")
                ck(f"{width} restored marks",pg.locator('[data-topic="scope"] input').is_checked())
                pg.locator("#prep-file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":"bad"}'})
                expect(pg.locator("#prep-error")).to_contain_text("not restored")
                ck(f"{width} invalid file preserves session",pg.locator('[data-topic="scope"] input').is_checked())
                pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")
                pg.emulate_media(media="print")
                ck(f"{width} print declarations and checklist",pg.locator("#prep-panel details").evaluate("(d)=>d.open") and pg.locator("#prep-panel details dl").is_visible() and pg.locator(".prep-notice").is_visible() and not pg.get_by_role("button",name="Print",exact=True).is_visible())
                pg.emulate_media(media="screen")
                pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
                ck(f"{width} print state restored",not pg.locator("#prep-panel details").evaluate("(d)=>d.open"))
                pg.screenshot(path=str(a.evidence/f"navigator-{width}.png"),full_page=True)
                pg.get_by_role("button",name="Reset",exact=True).click()
                ck(f"{width} reset",pg.locator("#prep-context").input_value()=="other" and pg.locator("#prep-step").inner_text()=="Step 1 of 4")
                ck(f"{width} zero storage",pg.evaluate("localStorage.length===0 && sessionStorage.length===0") and not ctx.cookies())
                ck(f"{width} no external calls or errors",not blocked and not errors)
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False)
            pg=ctx.new_page();pg.goto(url+"/navigator")
            ck("no-JS preparation remains accessible",pg.locator("#prep-fallback").is_visible() and pg.locator("#prep-shell").is_hidden())
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    (a.evidence/"report.json").write_text(json.dumps({"checks":checks,"status":"PASS","scope":"local release" if a.release else "local candidate"})+"\n")
    print("RC-009A-RELEASE-ACCEPTANCE" if a.release else "RC-009A-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":main()
