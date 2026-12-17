#!/usr/bin/env python3
"""Real Chromium browser acceptance on the exact generated HTML (local fixture, no network)."""
from argparse import ArgumentParser
from pathlib import Path
from importlib.metadata import version
import hashlib
import json
from playwright.sync_api import sync_playwright, expect

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("html",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--browser-executable")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    raw=args.html.read_bytes(); html=raw.decode("utf-8")
    checks=[]; observations={}
    def check(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name);print("PASS",name,flush=True)
    with sync_playwright() as pw:
        launch={"headless":True}
        if args.browser_executable:launch["executable_path"]=args.browser_executable
        browser=pw.chromium.launch(**launch)
        def newpage(width=1440,height=1000,mobile=False):
            ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=mobile,has_touch=mobile,device_scale_factor=1,offline=True,accept_downloads=True)
            page=ctx.new_page();page.set_default_timeout(6000);errors=[];network=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http:","https:")) else None)
            ctx.route("**/*",lambda route:route.abort())
            # Set the exact artifact HTML bytes as a document. Local policy can disallow file://.
            page.set_content(html,wait_until="load")
            expect(page.locator("#step-title")).to_have_text("Choose the closest research context")
            return ctx,page,errors,network
        def button(p,name):return p.get_by_role("button",name=name,exact=True)
        def focus(p):
            check("focus moved to current heading",p.evaluate("document.activeElement.id")== "step-title")
        def fit(p,label):
            check(label,p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        def choose(p,key,val):
            p.locator("#field-"+key).select_option(val)
        def to_review(p,scenario="other",event="unknown",change=None,full=False):
            p.locator('input[name="context"][value="'+scenario+'"]').check()
            button(p,"Continue").click()
            expect(p.locator("#step-title")).to_have_text("Describe the product")
            if full:
                for k,v in {"product":"machinery","exposure":"public","mobility":"dynamic_balance","ai":"safety"}.items():choose(p,k,v)
            button(p,"Continue").click()
            expect(p.locator("#step-title")).to_have_text("Lifecycle and responsibility")
            choose(p,"event",event)
            if full:
                choose(p,"role","manufacturer")
                p.locator("#field-event_date").fill("2027-01-21")
            if change:choose(p,"change",change)
            button(p,"Build review plan").click()
            expect(p.locator("#step-title")).to_have_text("Your research review plan")
        def download(p):
            with p.expect_download() as ev:button(p,"Export review plan").click()
            file=ev.value
            assert file.suggested_filename=="robot-compliance-review-plan.json"
            return json.loads(Path(file.path()).read_text())
        def healthy(ctx,errs,network,label):
            check(label+" no page errors",not errs)
            check(label+" no outbound requests",not network)
            ctx.close()
        # Real desktop journey plus evidence screenshots.
        ctx,p,err,net=newpage()
        check("four-step progress is consistent","Step 1 of 4" in p.locator(".actions").inner_text() and p.locator("#progress span").count()==4)
        check("one accessible context group",p.get_by_role("radiogroup",name="Research context").count()==1)
        p.screenshot(path=args.out/"desktop-context.png",full_page=True)
        to_review(p,"F03","first_placing",full=True);focus(p);fit(p,"desktop no horizontal overflow")
        check("three starter priorities",p.locator("#start-here > .item").count()==3)
        check("remaining priorities collapsed",not p.locator("#priority-questions").evaluate("(d)=>d.open"))
        check("export action appears before questions",p.locator(".result-actions").evaluate("(a)=>!!(a.compareDocumentPosition(document.getElementById('start-here')) & Node.DOCUMENT_POSITION_FOLLOWING)"))
        check("standard watch separate",p.locator("#watch-standards").count()==1 and p.locator("#standards").count()==1)
        observations["desktop_review_height"]=p.evaluate("document.documentElement.scrollHeight")
        p.screenshot(path=args.out/"desktop-review.png",full_page=True)
        a=download(p)
        check("export authority remains HOLD",a["authority"]["editorial"]=="HOLD" and a["authority"]["product_conformity"]=="NOT_ASSESSED" and a["authority"]["operational_authority"]=="NONE")
        check("export includes selected claim records",set(c for t in a["tasks"] for c in t["claim_ids"])<={c["id"] for c in a["claim_records"]})
        check("export includes original case provenance",a["analogue_details"]["id"]=="F03" and a["analogue_details"]["unknowns"] and a["analogue_details"]["origins"])
        check("unavailable claim details explicit",set(a["unresolved_requirement_claim_ids"])=={c for r in a["requirements"] for c in r["claim_ids"]}-{c["id"] for c in a["claim_records"]})
        check("export is deterministic",a==download(p))
        (args.out/"example-hospitality-review.json").write_text(json.dumps(a,indent=2)+"\n")
        p.locator("#additional-questions > summary").click()
        check("additional references expandable",p.locator("#additional-questions .source-details").count()>0)
        p.locator("#additional-questions .source-details > summary").first.click()
        check("secondary references have source links",p.locator("#additional-questions .source-details[open] a").count()>0)
        p.locator("#standards > summary").click()
        check("published and unpublished labels separated","Unpublished projects" in p.locator("#standards").inner_text() and "Published catalogue references" in p.locator("#standards").inner_text())
        p.locator("#watch-standards > summary").click()
        check("watch contains EN 50742 no inferred OJ","EN 50742:2026" in p.locator("#watch-standards").inner_text() and "MR OJ citation not verified" in p.locator("#watch-standards").inner_text())
        # Exercise the print lifecycle handlers, not a physical printer or PDF rendering.
        state=p.locator("#panel details").evaluate_all("(ds)=>ds.map(d=>d.open)")
        p.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        check("print lifecycle opens all research sections",p.locator("#panel details:not([open])").count()==0)
        p.evaluate("window.dispatchEvent(new Event('afterprint'))")
        check("print lifecycle restores disclosure",p.locator("#panel details").evaluate_all("(ds)=>ds.map(d=>d.open)")==state)
        button(p,"Edit answers").click()
        check("edit retains context",p.locator('input[value="F03"]').is_checked())
        button(p,"Continue").click()
        check("edit retains product answer",p.locator("#field-ai").input_value()=="safety")
        button(p,"Back").click();check("back preserves choice",p.locator('input[value="F03"]').is_checked())
        to_review(p,"F03","first_placing",full=True)
        button(p,"Start over").click()
        check("reset clears context",p.locator('input[value="other"]').is_checked())
        button(p,"Continue").click();check("reset clears product fields",p.locator("#field-product").input_value()=="unknown")
        healthy(ctx,err,net,"desktop")
        # Narrow touch viewport and keyboard focus; not a physical phone.
        ctx,p,err,net=newpage(360,800,True)
        fit(p,"mobile context fits")
        p.screenshot(path=args.out/"mobile-context.png",full_page=True)
        to_review(p,"F03","first_placing",full=True)
        focus(p);fit(p,"mobile review fits")
        observations["mobile_review_height"]=p.evaluate("document.documentElement.scrollHeight")
        p.screenshot(path=args.out/"mobile-review.png",full_page=True)
        check("mobile export works",download(p)["answers"]["context"]=="F03")
        healthy(ctx,err,net,"mobile")
        ctx,p,err,net=newpage(320,800,True)
        to_review(p,"other")
        fit(p,"320px unknown-context review fits")
        r=download(p)
        check("unknown is not exclusion",r["analogue"] is None and r["standards"]==[] and r["state"]=="REVIEW_REQUIRED")
        healthy(ctx,err,net,"narrow")
        # Keyboard-only transitions using real Tab and Enter.
        ctx,p,err,net=newpage()
        p.get_by_role("radio",name="Other / Not sure",exact=True).focus()
        p.keyboard.press("Space");p.keyboard.press("Tab")
        check("keyboard reaches Continue",p.evaluate("document.activeElement.textContent")=="Continue")
        p.keyboard.press("Enter");focus(p)
        check("keyboard reached product step",p.locator("#step-title").inner_text()=="Describe the product")
        p.keyboard.press("Tab")
        check("keyboard reaches first product input",p.evaluate("document.activeElement.id")=="field-product")
        healthy(ctx,err,net,"keyboard")
        # All seven contexts through browser controls.
        for scenario in ["F01","F02","F03","F04","F05","F06","other"]:
            ctx,p,err,net=newpage(900,900)
            to_review(p,scenario)
            r=download(p)
            check("context "+scenario, r["answers"]["context"]==scenario and r["state"]=="REVIEW_REQUIRED" and r["authority"]["legal_presumption"]=="NOT_DETERMINED")
            healthy(ctx,err,net,"context "+scenario)
        # All twelve change cases, using actual select controls and export.
        for i in range(1,13):
            parent=f"F{(i-1)//2+1:02d}" if i<=8 else ("F05" if i==9 else "F06")
            cid=f"CH-{i:02d}"
            ctx,p,err,net=newpage(850,900)
            to_review(p,parent,"post_market_change",cid)
            r=download(p)
            check(cid+" exact scoped change",r["change_details"]["id"]==cid and r["change_details"]["parent"]==parent and r["unreviewed_screens"]["machinery_change"].startswith("HOLD_"))
            healthy(ctx,err,net,cid)
        # Event transition must clear incompatible hidden fields.
        ctx,p,err,net=newpage()
        p.locator('input[value="F06"]').check()
        button(p,"Continue").click();button(p,"Continue").click()
        choose(p,"event","post_market_change");choose(p,"change","CH-10")
        p.locator("#field-original_event_date").fill("2027-03-01")
        p.locator("#field-event_date").fill("2027-02-01")
        button(p,"Build review plan").click()
        check("contradictory chronology surfaced","ORIGINAL_EVENT_AFTER_CURRENT_EVENT" in download(p)["flags"])
        button(p,"Edit answers").click();button(p,"Continue").click();button(p,"Continue").click()
        check("editing retains change and original date",p.locator("#field-change").input_value()=="CH-10" and p.locator("#field-original_event_date").input_value()=="2027-03-01")
        choose(p,"event","first_placing")
        check("incompatible controls removed",p.locator("#field-change").count()==0 and p.locator("#field-original_event_date").count()==0)
        button(p,"Build review plan").click()
        r=download(p);check("incompatible values cleared in export",r["answers"]["change"]=="unknown" and r["answers"]["original_event_date"]=="")
        healthy(ctx,err,net,"lifecycle")
        info={"playwright":version("playwright"),"chromium":browser.version,"mode":"real headless Chromium; set_content exact generated HTML; desktop and touch viewport emulation; network denied",
              "html_sha256":hashlib.sha256(raw).hexdigest(),"checks":checks,"passed":len(checks),"observations":observations,
              "limitations":"No physical mobile/Safari/Firefox/assistive technology or human user study. Print lifecycle events only. Not a legal or robot safety assessment."}
        (args.out/"browser-report.json").write_text(json.dumps(info,indent=2)+"\n")
        print("RC-BROWSER",json.dumps({k:info[k] for k in ("playwright","chromium","html_sha256","passed","observations")}),flush=True)
        browser.close()
if __name__=="__main__":main()
