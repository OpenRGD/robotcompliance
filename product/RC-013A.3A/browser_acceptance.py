#!/usr/bin/env python3
"""Exercise the actual standalone artifact in a secure loopback document."""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "http://127.0.0.1:49192/"
PAGE = ORIGIN + "robotcompliance-workspace.html"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--public-output", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    html = args.demo.read_bytes()
    checks, errors, unexpected, requests = [], [], [], []
    def check(name, condition=True):
        assert condition, name
        checks.append(name)
        print("PASS", name, flush=True)
    def navigate(p, tab):
        p.locator('[data-tab="' + tab + '"]').click()
        expect(p.locator("#panel-" + tab)).to_be_visible()
        expect(p.locator("#heading-" + tab)).to_be_focused()
    def fill(p, form, field, value):
        p.locator("#" + form + " [name='" + field + "']").fill(value)
    def choose(p, form, field, value):
        p.locator("#" + form + " [name='" + field + "']").select_option(value)
    def submitted(p, form, message):
        p.locator("#" + form + " button[type=submit]").click()
        expect(p.locator("#status")).to_contain_text(message)
        expect(p.locator("#app")).not_to_have_attribute("aria-busy", "true")
    def add_model(p, name, architecture="OpenRGD"):
        navigate(p, "models")
        fill(p, "model-form", "name", name)
        fill(p, "model-form", "architecture", architecture)
        submitted(p, "model-form", "Model added.")
    def add_robot(p, name, model_id, kind):
        navigate(p, "robots")
        fill(p, "robot-form", "name", name)
        choose(p, "robot-form", "model_id", model_id)
        choose(p, "robot-form", "kind", kind)
        submitted(p, "robot-form", "Robot added.")
    def download(p, locator):
        with p.expect_download() as ev:
            locator.click()
        result = ev.value
        return Path(result.path()).read_bytes()
    def export(p):
        return download(p, p.locator("#export"))
    def import_file(p, data, name="test.json"):
        navigate(p, "documents")
        p.locator("#import-file").set_input_files({"name": name, "mimeType": "application/json", "buffer": data})
        p.locator("#import-form button[type=submit]").click()
        expect(p.locator("#app")).not_to_have_attribute("aria-busy", "true")
    def confirm_import(p, message):
        p.locator("#confirm-import").click()
        expect(p.locator("#status")).to_contain_text(message)
        expect(p.locator("#import-preview")).to_be_hidden()
    def fresh_project(p, org, project):
        navigate(p, "project")
        fill(p, "new-project-form", "organization_id", org)
        fill(p, "new-project-form", "project_id", project)
        p.locator("#new-project-form [name=ack]").check()
        submitted(p, "new-project-form", "Empty workspace created")
    def save(p, message="Workspace saved locally."):
        p.locator("#save").click()
        expect(p.locator("#status")).to_contain_text(message)
    def ready(p):
        expect(p.locator("#panels")).to_be_visible(timeout=15000)
        expect(p.locator("#export")).to_be_enabled()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True, service_workers="block")
        def route(r):
            if r.request.url == PAGE and r.request.is_navigation_request():
                r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            else:
                unexpected.append(r.request.url)
                r.abort()
        ctx.route("**/*", route)
        def newpage(context):
            p = context.new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("request", lambda r: requests.append(r.url) if r.url.startswith(("http:", "https:")) else None)
            p.on("dialog", lambda d: d.accept())
            p.goto(PAGE, wait_until="load")
            ready(p)
            return p
        p = newpage(ctx)
        check("secure Web Crypto and empty project", p.evaluate("isSecureContext && !!crypto.subtle"))
        expect(p.locator("#metrics .metric strong")).to_have_text(["0", "0", "0", "0"])
        expect(p.locator("#save")).to_be_enabled()
        add_model(p, "Research arm")
        model_id = p.locator("#rename-model-target option").nth(1).get_attribute("value")
        add_model(p, "Vendor model", "ROS 2")
        vendor_id = p.locator("#rename-model-target option").nth(2).get_attribute("value")
        add_robot(p, "Physical unit A", model_id, "physical")
        native_id = p.locator("#source-target").input_value()
        add_robot(p, "Simulated unit", model_id, "simulated")
        add_robot(p, "Vendor unit", vendor_id, "physical")
        check("register heterogeneous models and robot instances")
        choose(p, "rename-robot-form", "target", native_id)
        fill(p, "rename-robot-form", "name", "Physical unit A renamed")
        submitted(p, "rename-robot-form", "Name updated")
        expect(p.locator("#robot-list")).to_contain_text("Physical unit A renamed")
        check("rename preserves identity and prior name")
        choose(p, "source-form", "target", native_id)
        choose(p, "source-form", "kind", "console")
        for field, value in [("namespace","fixture-console"),("generation","gen-1"),("local_id","instance-0001"),("provenance_ref","Synthetic reference")]:
            fill(p, "source-form", field, value)
        submitted(p, "source-form", "Source reference added")
        expect(p.locator("#source-list")).to_contain_text("Declared / unverified")
        check("explicit declared source link")
        navigate(p, "configurations")
        choose(p, "revision-form", "instance_id", native_id)
        def append(name, value, observation="declared_instance"):
            choose(p, "revision-form", "observation_class", observation)
            fill(p, "revision-form", "capture_ref", name)
            choose(p, "revision-form", "firmware_state", "known")
            fill(p, "revision-form", "firmware_entries", "Version = " + value)
            p.locator("#revision-sources input").first.check()
            submitted(p, "revision-form", "Revision appended")
        append("Initial declaration","1.0")
        append("Firmware update","1.1")
        append("Reported inspection","1.0","reported_observation")
        expect(p.locator("#revision-list tbody tr")).to_have_count(3)
        check("append independent configuration streams")
        choose(p, "compare-form", "robot", native_id)
        rev_options = p.locator("#compare-left option")
        a = rev_options.nth(2).get_attribute("value")
        b = rev_options.nth(3).get_attribute("value")
        choose(p, "compare-form", "left", a)
        choose(p, "compare-form", "right", b)
        submitted(p, "compare-form", "Comparison completed")
        expect(p.locator("#comparison")).to_contain_text("Differences to review")
        expect(p.locator("#comparison")).to_contain_text("1.1")
        expect(p.locator("#comparison")).to_contain_text("1.0")
        check("compare declaration and reported observation")
        p.locator("#revision-list tbody tr").first.get_by_role("button", name="Select", exact=True).click()
        expect(p.locator("#status")).to_contain_text("Documentary revision selected")
        expect(p.locator("#revision-list tbody tr").first).to_contain_text("Selected")
        check("select documentary revision without changing history")
        p.screenshot(path=str(args.out / "configurations.png"), full_page=True)
        native = export(p)
        native_data = json.loads(native)
        check("portable export contains stable IDs, history and selection",
              len(native_data["identity"]["models"]) == 2 and len(native_data["identity"]["instances"]) == 3 and
              len(native_data["configuration"]["revisions"]) == 3 and len(native_data["configuration"]["selections"]) == 1 and
              any(r["id"] == native_id and r["name_history"] == ["Physical unit A"] for r in native_data["identity"]["instances"]))
        # Use the original public Navigator/dossier format, including literal hostile-looking text.
        model = json.loads((ROOT / "portal/RC-009A/model.json").read_text(encoding="utf-8"))
        answers = {f["key"]: f["options"][0][0] for f in model["fields"]}
        nav = {"version":"rc-public-preparation-v1","meaning":"SELF_REPORTED_PREPARATION_ONLY","answers":answers,"marked_task_ids":["scope"]}
        old = {"version":"rc-evidence-dossier-v1","meaning":"SELF_REPORTED_DOCUMENTARY_PREPARATION_ONLY","workspace":nav,
               "records":[{"id":1,"register":"evidence","title":"Legacy evidence","reference":"fixture","revision":"","date":"2026-12-19","status":"collected","task_id":"scope","notes":"<img src=x onerror=alert(1)>","context":answers}],"next_id":2}
        legacy = json.dumps(old, indent=2, ensure_ascii=False).encode("utf-8")
        import_file(p, json.dumps(nav).encode("utf-8"))
        expect(p.locator("#import-preview")).to_contain_text("Ready to import")
        p.locator("#cancel-import").click()
        expect(p.locator("#status")).to_contain_text("Import cancelled")
        check("cancel keeps current export exact", export(p) == native)
        import_file(p, json.dumps(nav).encode("utf-8"));confirm_import(p, "Import completed")
        import_file(p, legacy);confirm_import(p, "Import completed")
        expect(p.locator("#legacy-list tbody tr")).to_have_count(2)
        p.locator("#legacy-list tbody tr").nth(1).get_by_role("button",name="View",exact=True).click()
        expect(p.locator("#legacy-detail")).to_contain_text("<img src=x onerror=alert(1)>")
        check("legacy literal text and exact original download",
              p.locator("#legacy-detail img").count() == 0 and download(p,p.locator("#legacy-list tbody tr").nth(1).get_by_role("button",name="Download original",exact=True)) == legacy)
        import_file(p, legacy);expect(p.locator("#import-preview")).to_contain_text("Already present")
        confirm_import(p,"Duplicate")
        check("duplicate import does not add records",p.locator("#legacy-list tbody tr").count()==2)
        for data, message in [(b"\xff", "not valid UTF-8"),(b"\xef\xbb\xbf{}", "without a byte-order mark"),(b'{"a":1,"a":2}',"duplicate JSON keys")]:
            import_file(p,data);expect(p.locator("#error")).to_contain_text(message)
            expect(p.locator("#import-preview")).to_be_hidden()
        check("strict UTF-8, BOM and duplicate-key rejection")
        # A newer workspace cannot be silently replaced by an older export.
        import_file(p,native);expect(p.locator("#import-preview")).to_contain_text("Conflicting workspace")
        expect(p.locator("#confirm-import")).to_be_disabled()
        p.locator("#cancel-import").click();expect(p.locator("#status")).to_contain_text("Import cancelled")
        check("conflicting history blocked")
        # A.4: exact revision-bound documentary requirements and evidence.
        navigate(p, "requirements")
        choose(p, "requirement-form", "revision_id", a)
        choose(p, "requirement-form", "topic_id", "scope")
        choose(p, "requirement-form", "applicability", "candidate_for_review")
        submitted(p, "requirement-form", "Requirement version saved")
        req_id = p.locator("#req-previous option").nth(1).get_attribute("value")
        expect(p.locator("#requirement-list")).to_contain_text("Define the product and intended use")
        choose(p, "requirement-form", "revision_id", b)
        choose(p, "requirement-form", "basis", "user_reference")
        fill(p, "requirement-form", "title", "Fixture requirement")
        fill(p, "requirement-form", "reference", "Internal specification")
        fill(p, "requirement-form", "edition", "v1")
        submitted(p, "requirement-form", "Requirement version saved")
        check("A.4 Navigator and manual requirement candidates")
        navigate(p, "evidence")
        choose(p, "evidence-form", "revision_id", a)
        fill(p, "evidence-form", "title", "Manual test reference")
        fill(p, "evidence-form", "reference", "Test report 1")
        choose(p, "evidence-form", "collection_state", "reported_collected")
        choose(p, "evidence-form", "review_state", "needs_review")
        submitted(p, "evidence-form", "Evidence reference saved")
        ev_id = p.locator("#ev-previous option").nth(1).get_attribute("value")
        choose(p, "evidence-form", "revision_id", b)
        choose(p, "evidence-form", "kind", "legacy_record")
        p.locator("#ev-legacy-ref").select_option(index=1)
        submitted(p, "evidence-form", "Evidence reference saved")
        check("A.4 manual and legacy evidence metadata")
        choose(p, "association-form", "requirement_id", req_id)
        expect(p.locator("#association-evidence option")).to_have_count(2)
        choose(p, "association-form", "evidence_id", ev_id)
        fill(p, "association-form", "reason", "Candidate documentary link")
        submitted(p, "association-form", "Evidence association proposed")
        check("A.4 association selector restricts exact revision")
        choose(p, "evidence-form", "previous_id", ev_id)
        expect(p.locator("#ev-previous")).to_have_value(ev_id)
        fill(p, "evidence-form", "title", "Corrected test reference")
        submitted(p, "evidence-form", "Evidence reference saved")
        expect(p.locator("#association-list")).to_contain_text("Historical")
        check("A.4 correction preserves association history")
        choose(p, "association-form", "requirement_id", req_id)
        p.locator("#association-evidence").select_option(index=1)
        fill(p, "association-form", "reason", "Explicit replacement link")
        submitted(p, "association-form", "Evidence association proposed")
        p.locator("#withdraw-association").select_option(index=2)
        fill(p, "withdraw-form", "reason", "Withdraw candidate")
        submitted(p, "withdraw-form", "Association withdrawn")
        expect(p.locator("#association-list")).to_contain_text("withdrawn")
        check("A.4 explicit re-link and withdrawal")
        p.screenshot(path=str(args.out / "evidence.png"),full_page=True)
        navigate(p,"requirements")
        p.screenshot(path=str(args.out / "requirements.png"),full_page=True)
        combined = json.loads(export(p))
        check("A.4 portable v2 retains full documentary history",
              combined["version"] == "rc-portable-workspace-v2" and len(combined["ledger"]["requirements"]) == 2 and
              len(combined["ledger"]["evidence"]) == 3 and len(combined["ledger"]["associations"]) == 3)
        saved = export(p)
        save(p);expect(p.locator("#save-state")).to_have_text("Saved locally")
        p.reload(wait_until="load");ready(p)
        check("real IndexedDB reload preserves exact portable export",export(p)==saved)
        # Fresh same-scope restore, preserving bytes.
        fresh_project(p,"local-org","local-project")
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Ready to import")
        confirm_import(p,"Import completed")
        check("fresh project restore and byte-identical re-export",export(p)==saved)
        # Preview must not survive a local change.
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Already present")
        add_model(p,"After preview")
        navigate(p,"documents")
        expect(p.locator("#import-preview")).to_be_hidden()
        check("local mutation invalidates pending import preview")
        save(p)
        # Two tabs start from same committed record, then conflict in real IDB readwrite transaction.
        q = newpage(ctx)
        add_model(p,"Concurrent winner");save(p)
        add_model(q,"Concurrent stale tab")
        q.locator("#save").click()
        expect(q.locator("#error")).to_contain_text("changed in another tab")
        stale = json.loads(export(q))
        check("stale tab retains unsaved edits",any(x["name"]=="Concurrent stale tab" for x in stale["identity"]["models"]))
        navigate(q,"project");q.locator("#reload").click();expect(q.locator("#status")).to_contain_text("Saved workspace loaded")
        current = json.loads(export(q))
        check("atomic local CAS preserves winner and explicit reload",
              any(x["name"]=="Concurrent winner" for x in current["identity"]["models"]) and
              not any(x["name"]=="Concurrent stale tab" for x in current["identity"]["models"]))
        navigate(p,"overview")
        p.screenshot(path=str(args.out / "overview.png"),full_page=True)
        check("desktop layout fits viewport",p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        # Old A.3A v1 saved slot migrates in memory, then saves only explicitly.
        old_ctx = browser.new_context(service_workers="block",accept_downloads=True)
        old_ctx.route("**/*",route)
        old_page = newpage(old_ctx)
        old_core = {k: combined[k] for k in ("meaning","scope","legacy_model_digest","identity","configuration","legacy_imports")}
        old_core["version"] = "rc-portable-workspace-v1"
        old_core["snapshot_digest"] = combined["core_digest"]
        slot = {"raw":json.dumps(old_core),"organization_id":old_core["scope"]["organization_id"],"project_id":old_core["scope"]["project_id"],"digest":old_core["snapshot_digest"]}
        old_page.evaluate("""slot => new Promise((resolve,reject) => {
          const r=indexedDB.open('robotcompliance-offline-a3a-v1',1);
          r.onsuccess=()=>{const db=r.result,tx=db.transaction('workspace','readwrite');tx.objectStore('workspace').put(slot,'active');tx.oncomplete=()=>{db.close();resolve()};tx.onabort=reject};r.onerror=reject;
        })""",slot)
        old_page.reload(wait_until="load");ready(old_page)
        expect(old_page.locator("#save-state")).to_have_text("Unsaved changes")
        migrated=json.loads(export(old_page))
        check("A.4 old v1 saved slot upgraded without losing core",
              migrated["core_digest"]==old_core["snapshot_digest"] and migrated["ledger"]["requirements"]==[] and migrated["identity"]==old_core["identity"])
        save(old_page)
        old_page.reload(wait_until="load");ready(old_page)
        expect(old_page.locator("#save-state")).to_have_text("Saved locally")
        old_ctx.close()
        # Corrupt a separate browser slot; boot must preserve it and disable writes.
        corrupt_ctx = browser.new_context(service_workers="block",accept_downloads=True)
        corrupt_ctx.route("**/*",route)
        corrupt = newpage(corrupt_ctx)
        corrupt.evaluate("""() => new Promise((resolve,reject) => {
          const r=indexedDB.open('robotcompliance-offline-a3a-v1',1);
          r.onsuccess=()=>{const db=r.result,tx=db.transaction('workspace','readwrite');tx.objectStore('workspace').put({raw:'bad',organization_id:'local-org',project_id:'local-project',digest:'bad'},'active');tx.oncomplete=()=>{db.close();resolve()};tx.onabort=reject};
          r.onerror=reject;
        })""")
        corrupt.reload(wait_until="load");ready(corrupt)
        expect(corrupt.locator("#save")).to_be_disabled();expect(corrupt.locator("#error")).to_contain_text("invalid")
        check("corrupt local slot blocks overwrite")
        corrupt_ctx.close()
        mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,service_workers="block",accept_downloads=True)
        mobile.route("**/*",route)
        mp = newpage(mobile)
        navigate(mp,"models");expect(mp.locator("#model-form")).to_be_visible()
        check("mobile layout fits viewport",mp.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        mp.screenshot(path=str(args.out / "mobile.png"),full_page=True)
        mobile.close();ctx.close();browser.close()
    check("no browser errors",not errors)
    check("no external requests",not unexpected and all(r==PAGE for r in requests))
    public_files=sorted(p for p in args.public_output.rglob("*") if p.is_file())
    assert public_files and (args.public_output/"sitemap.xml").is_file()
    markers=(b"data-rc-workspace",b"robotcompliance-offline-a3a-v1",b"RC-013A.3A",b"rc-portable-workspace-v1",b"rc-portable-workspace-v2",b"RCRequirementsWorkspace")
    for f in public_files:
        raw=f.read_bytes()
        assert not any(m in raw for m in markers),f"offline product marker in public output: {f.name}"
        assert f.name not in ("robotcompliance-workspace.html","workspace.js","workspace.css"),f.name
    check("offline candidate excluded from public release output")
    receipt={"status":"PASS","meaning":"SYNTHETIC_OFFLINE_UI_ACCEPTANCE_ONLY","checks":checks,"html_sha256":hashlib.sha256(html).hexdigest(),
             "public_files_checked":len(public_files),"local_storage":"IndexedDB one-slot CAS on stable loopback origin",
             "unqualified":["LIVE_IAM","AUTHENTICATED_TENANT_STORAGE","SOURCE_OWNER_ADMISSION","PHYSICAL_IDENTITY","LEGAL_REVIEW","PUBLIC_RELEASE"]}
    (args.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("RC-013A.3A BROWSER",json.dumps(receipt,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
