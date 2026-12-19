#!/usr/bin/env python3
from argparse import ArgumentParser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
from functools import partial
from playwright.sync_api import sync_playwright,expect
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
    ck("same output file set",set(f.name for f in root.iterdir())==set(f.name for f in old.iterdir()))
    for f in old.iterdir():
        if f.name not in {"navigator.html","navigator-beta.js","about.html"}:ck(f.name+" unchanged",f.read_bytes()==(root/f.name).read_bytes())
    for f in root.glob("*.html"):
        body=f.read_text(encoding="utf-8")
        robots="index,follow" if a.release and f.name!="404.html" else "noindex,nofollow"
        ck(f.name+" robots",f'content="{robots}"' in body)
        if a.release and f.name!="404.html":
            canonical="/" if f.name=="index.html" else "/"+f.stem
            ck(f.name+" canonical",f'href="https://robotcompliance.eu{canonical}"' in body)
        ck(f.name+" isolated script",('src="/navigator-beta.js"' in body)==(f.name=="navigator.html"))
    if a.release:
        ck("public robots","Allow: /" in (root/"robots.txt").read_text())
        paths={"/","/standards","/regulations","/humanoids","/research","/navigator","/about"}
        ck("public sitemap exact",{x.text for x in ET.parse(root/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}=={"https://robotcompliance.eu"+p for p in paths})
    else:
        ck("preview robots","Disallow: /" in (root/"robots.txt").read_text() and not (root/"sitemap.xml").exists())
    ck("no research payload",all(x not in (root/"navigator-beta.js").read_text(encoding="utf-8") for x in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256","RCWorkspace","RCNavigator","unreviewed_screens")))
    cfg=json.loads((Path(__file__).resolve().parents[2]/"vercel.json").read_text())
    ck("exact release build",cfg["buildCommand"] in {"python3 portal/RC-009B/build.py --out rc-public --release","python3 portal/RC-010A/build.py --out rc-public --release","python3 portal/RC-011A/build.py --out rc-public --release","python3 portal/RC-012A/build.py --out rc-public --release","python3 portal/RC-012A/geo_build.py --out rc-public --release","python3 portal/RC-012A/links_build.py --out rc-public --release"} and cfg["outputDirectory"]=="rc-public")
    ck("noncanonical noindex preserved",cfg["headers"][1]["missing"][0]["value"]==r"robotcompliance\.eu")
    ck("13 host redirects preserved",len(cfg["redirects"])==13 and all(x["permanent"] and x["destination"].startswith("https://robotcompliance.eu/") for x in cfg["redirects"]))
    page=(root/"navigator.html").read_text(encoding="utf-8")
    ck("v0.4 label","Documentation Toolkit · v0.4" in page and ('data-portal="dossier-v0.4"' if a.release else 'data-portal="dossier-preview"') in page)
    ck("Navigator SEO","Compliance Navigator &amp; Documentation Toolkit | Robot Compliance" in page and "six documentary registers" in page)
    ck("CSP script self only","script-src 'self';" in page and "unsafe-eval" not in page and "connect-src 'none';" in page)
    ck("privacy copy","Original evidence documents are not uploaded or embedded." in (root/"about.html").read_text(encoding="utf-8"))
    ck("local file reminder","Save a local dossier before leaving" in page)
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
                for name in ("Continue","Continue","Create checklist"):pg.get_by_role("button",name=name,exact=True).click()
                pg.locator('[data-topic="scope"] input').check()
                pg.get_by_role("button",name="Documentation dossier",exact=True).click()
                ck(f"{width} six registers",pg.locator("#ev-register option").count()==6)
                pg.get_by_role("button",name="Add entry",exact=True).click()
                pg.get_by_role("button",name="Save entry",exact=True).click()
                expect(pg.locator("#ev-error")).to_contain_text("required")
                pg.locator("#ev-title").fill("Technical file")
                pg.locator("#ev-reference").fill("DOC-001")
                pg.locator("#ev-revision").fill("v1")
                pg.locator("#ev-task_id").select_option("scope")
                pg.locator("#ev-notes").fill("<img src=x onerror=alert(1)>")
                pg.get_by_role("button",name="Save entry",exact=True).click()
                ck(f"{width} safe entry and linkage",pg.get_by_text("Technical file",exact=True).is_visible() and pg.locator(".ev-row img").count()==0 and pg.get_by_text("<img src=x onerror=alert(1)>",exact=True).is_visible())
                pg.locator("#ev-register").select_option("evidence")
                pg.get_by_role("button",name="Add entry",exact=True).click()
                pg.locator("#ev-title").fill("Test report");pg.locator("#ev-status").select_option("collected")
                pg.get_by_role("button",name="Save entry",exact=True).click()
                ck(f"{width} register filter",pg.get_by_text("Test report",exact=True).is_visible() and pg.get_by_text("Technical file",exact=True).count()==0)
                ck(f"{width} fit dossier",pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                with pg.expect_download() as info:pg.get_by_role("button",name="Save dossier",exact=True).click()
                saved=Path(info.value.path()).read_bytes();d=json.loads(saved)
                ck(f"{width} actual dossier export",len(d["records"])==2 and d["workspace"]["marked_task_ids"]==["scope"] and d["records"][0]["task_id"]=="scope")
                with pg.expect_download() as info:pg.get_by_role("button",name="Download dossier report",exact=True).click()
                txt=Path(info.value.path()).read_text()
                ck(f"{width} complete report","Technical file" in txt and "Test report" in txt and "Change history (0)" in txt)
                pg.emulate_media(media="print")
                ck(f"{width} all-register print",pg.locator("#ev-print").is_visible() and "Technical file" in pg.locator("#ev-print").inner_text())
                pg.emulate_media(media="screen")
                pg.get_by_role("button",name="Back to checklist",exact=True).click()
                pg.get_by_role("button",name="Edit answers",exact=True).click()
                pg.locator("#prep-context").select_option("F03")
                for name in ("Continue","Continue","Create checklist"):pg.get_by_role("button",name=name,exact=True).click()
                pg.get_by_role("button",name="Documentation dossier",exact=True).click()
                ck(f"{width} context drift flagged","2 need context review" in pg.locator("#ev-count").inner_text())
                pg.locator("#ev-register").select_option("technical")
                pg.get_by_role("button",name="Edit",exact=True).click()
                pg.get_by_text("Update entry to current declarations",exact=True).click()
                pg.get_by_role("button",name="Save entry",exact=True).click()
                ck(f"{width} explicit rebind","1 need context review" in pg.locator("#ev-count").inner_text())
                pg.locator("#prep-file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":"bad"}'})
                expect(pg.locator("#prep-error")).to_contain_text("not restored")
                ck(f"{width} invalid file preserves dossier","2 / 100" in pg.locator("#ev-count").inner_text())
                pg.once("dialog",lambda d:d.dismiss())
                pg.locator("#prep-file").set_input_files({"name":"dossier.json","mimeType":"application/json","buffer":saved})
                expect(pg.locator("#prep-status")).to_contain_text("Restore cancelled")
                ck(f"{width} cancelled restore preserves context","1 need context review" in pg.locator("#ev-count").inner_text())
                pg.once("dialog",lambda d:d.accept())
                pg.locator("#prep-file").set_input_files({"name":"dossier.json","mimeType":"application/json","buffer":saved})
                expect(pg.locator("#prep-status")).to_contain_text("restored")
                ck(f"{width} restored dossier",pg.get_by_text("Technical file",exact=True).is_visible() and "2 / 100" in pg.locator("#ev-count").inner_text())
                pg.screenshot(path=str(a.evidence/f"dossier-{width}.png"),full_page=True)
                pg.once("dialog",lambda d:d.accept())
                pg.get_by_role("button",name="Remove",exact=True).click()
                ck(f"{width} remove","1 / 100" in pg.locator("#ev-count").inner_text())
                legacy=json.dumps(d["workspace"]).encode()
                pg.once("dialog",lambda d:d.accept())
                pg.locator("#prep-file").set_input_files({"name":"legacy.json","mimeType":"application/json","buffer":legacy})
                expect(pg.locator("#prep-status")).to_contain_text("restored")
                ck(f"{width} legacy restore",pg.locator('[data-topic="scope"] input').is_checked())
                pg.get_by_role("button",name="Documentation dossier",exact=True).click()
                ck(f"{width} legacy empty dossier","0 / 100" in pg.locator("#ev-count").inner_text())
                ck(f"{width} zero storage",pg.evaluate("localStorage.length===0 && sessionStorage.length===0") and not ctx.cookies())
                ck(f"{width} no external calls or errors",not blocked and not errors)
                ctx.close()
            ctx=browser.new_context(java_script_enabled=False);pg=ctx.new_page();pg.goto(url+"/navigator")
            ck("no-JS preparation remains accessible",pg.locator("#prep-fallback").is_visible() and pg.locator("#prep-shell").is_hidden())
            ctx.close();browser.close()
    finally:server.shutdown();server.server_close()
    (a.evidence/"report.json").write_text(json.dumps({"checks":checks,"status":"PASS","scope":"local release" if a.release else "local candidate"})+"\n")
    print("RC-009B-RELEASE-ACCEPTANCE" if a.release else "RC-009B-ACCEPTANCE",checks,"PASS")
if __name__=="__main__":main()
