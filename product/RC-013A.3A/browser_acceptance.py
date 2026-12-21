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
    dialog_policy, dialog_messages, download_names = {}, [], []
    tabs = ('overview','models','robots','configurations','requirements','evidence','risk','technical','documents','project')
    def check(name, condition=True):
        assert condition, name
        checks.append(name)
        print("PASS", name, flush=True)
    def navigate(p, tab):
        p.locator('[data-tab="' + tab + '"]').click()
        expect(p.locator("#panel-" + tab)).to_be_visible()
        expect(p.locator("#heading-" + tab)).to_be_focused()
    def subnav(p, group, key):
        panel=p.locator("#panel-"+group)
        panel.locator('[data-subtab="'+key+'"]').click()
        expect(panel.locator("[data-subpanel]:visible")).to_have_count(1)
        expect(panel.locator('[data-subpanel="'+key+'"]')).to_be_visible()
        expect(panel.locator('[data-subtab="'+key+'"]')).to_have_attribute("aria-pressed","true")
    def ensure_form(p, form):
        mapping={"hazard-form":("risk","hazards"),"assessment-form":("risk","estimates"),"mitigation-form":("risk","measures"),"risk-link-form":("risk","links"),"risk-withdraw-form":("risk","links"),"technical-document-form":("technical","editor")}
        if form in mapping and not p.locator("#"+form).is_visible():subnav(p,*mapping[form])
    def fill(p, form, field, value):
        ensure_form(p,form)
        p.locator("#" + form + " [name='" + field + "']").fill(value)
    def choose(p, form, field, value):
        ensure_form(p,form)
        p.locator("#" + form + " [name='" + field + "']").select_option(value)
    def submitted(p, form, message):
        ensure_form(p,form)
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
        download_names.append(result.suggested_filename)
        return Path(result.path()).read_bytes()
    def export(p):
        raw=download(p, p.locator("#export"))
        expect(p.locator("#app")).not_to_have_attribute("aria-busy","true",timeout=30000)
        return raw
    def import_file(p, data, name="test.json"):
        navigate(p, "documents")
        p.locator("#import-file").set_input_files({"name": name, "mimeType": "application/json", "buffer": data})
        p.locator("#import-form button[type=submit]").click()
        expect(p.locator("#app")).not_to_have_attribute("aria-busy", "true", timeout=30000)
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
            def dialog(d):
                dialog_messages.append(d.message)
                if dialog_policy.get(p, True): d.accept()
                else: d.dismiss()
            p.on("dialog", dialog)
            p.goto(PAGE, wait_until="load")
            ready(p)
            return p
        p = newpage(ctx)
        check("secure Web Crypto and empty project", p.evaluate("isSecureContext && !!crypto.subtle"))
        expect(p.locator("#metrics .metric strong")).to_have_text(["0"]*8)
        expect(p.locator("#coordination-info")).to_contain_text("single editing tab")
        expect(p.locator("#save")).to_be_enabled()
        expect(p.locator(".guide button")).to_have_count(10)
        expect(p.locator("#next-action")).to_contain_text("Register a model")
        p.locator("#next-action button").click();expect(p.locator("#heading-models")).to_be_focused()
        check("A.7.2 empty dashboard and ten-area operator guide")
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
        model = json.loads((ROOT / "product/RC-013B.1D/legacy-v1/portal/RC-009A/model.json").read_text(encoding="utf-8"))
        answers = {f["key"]: f["options"][0][0] for f in model["fields"]}
        nav = {"version":"rc-public-preparation-v1","meaning":"SELF_REPORTED_PREPARATION_ONLY","answers":answers,"marked_task_ids":["scope"]}
        old = {"version":"rc-evidence-dossier-v1","meaning":"SELF_REPORTED_DOCUMENTARY_PREPARATION_ONLY","workspace":nav,
               "records":[{"id":1,"register":"evidence","title":"Legacy evidence","reference":"fixture","revision":"","date":"2026-12-19","status":"collected","task_id":"scope","notes":"<img src=x onerror=alert(1)>","context":answers},{"id":2,"register":"risk","title":"Archived hazard","reference":"legacy-risk","revision":"","date":"2026-12-19","status":"review_needed","task_id":"scope","notes":"Original reported hazard","context":answers},{"id":3,"register":"technical","title":"Archived technical drawing","reference":"DRAW-001","revision":"A","date":"2026-12-19","status":"collected","task_id":"scope","notes":"Original drawing reference","context":answers}],"next_id":4}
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
        check("A.4 ledger preserved in portable v4",
              combined["version"] == "rc-portable-workspace-v4" and len(combined["ledger"]["requirements"]) == 2 and
              len(combined["ledger"]["evidence"]) == 3 and len(combined["ledger"]["associations"]) == 3)
        # A.5: risk candidates, exact mitigation evidence scope and history.
        navigate(p, "risk")
        choose(p,"hazard-form","revision_id",a)
        p.locator("#hazard-legacy").select_option(index=1)
        fill(p,"hazard-form","scenario","Synthetic reported task")
        fill(p,"hazard-form","harm","Illustrative possible harm")
        subnav(p,"risk","estimates");subnav(p,"risk","hazards")
        expect(p.locator("#hazard-form [name=harm]")).to_have_value("Illustrative possible harm")
        expect(p.locator("#draft-info")).to_contain_text("Unsubmitted form entries")
        check("A.7.2 risk subnavigation preserves unfinished form entries")
        choose(p,"hazard-form","category","mechanical")
        submitted(p,"hazard-form","Hazard version saved")
        hazard_id=p.locator("#hazard-previous option").nth(1).get_attribute("value")
        expect(p.locator("#hazard-list")).to_contain_text("Archived hazard")
        choose(p,"hazard-form","revision_id",b)
        fill(p,"hazard-form","title","Other hazard")
        fill(p,"hazard-form","scenario","Second configuration")
        fill(p,"hazard-form","harm","Unknown possible harm")
        submitted(p,"hazard-form","Hazard version saved")
        check("A.5 create hazards including original archived reference")
        choose(p,"assessment-form","hazard_id",hazard_id)
        fill(p,"assessment-form","method","Fixture method")
        fill(p,"assessment-form","rationale","Inputs intentionally unknown")
        submitted(p,"assessment-form","Risk estimate saved")
        expect(p.locator("#assessment-list")).to_contain_text("Unknown")
        check("A.5 initial estimate permits explicit unknown factors")
        choose(p,"mitigation-form","hazard_id",hazard_id)
        fill(p,"mitigation-form","title","Candidate measure")
        fill(p,"mitigation-form","description","Documentary placeholder")
        submitted(p,"mitigation-form","Mitigation version saved")
        measure_id=p.locator("#mitigation-previous option").nth(1).get_attribute("value")
        choose(p,"risk-link-form","mitigation_id",measure_id)
        expect(p.locator("#risk-link-evidence option")).to_have_count(2)
        p.locator("#risk-link-evidence").select_option(index=1)
        fill(p,"risk-link-form","reason","Candidate evidence link")
        submitted(p,"risk-link-form","Mitigation evidence link proposed")
        check("A.5 mitigation link selector restricts evidence to exact configuration")
        choose(p,"assessment-form","hazard_id",hazard_id)
        choose(p,"assessment-form","phase","residual_candidate")
        fill(p,"assessment-form","method","Fixture method")
        fill(p,"assessment-form","estimate","Prospective estimate only")
        fill(p,"assessment-form","rationale","Assumes candidate measure")
        p.locator("#assessment-form button[type=submit]").click()
        expect(p.locator("#error")).to_contain_text("needs at least one current mitigation")
        p.locator("#assessment-mitigations input").check()
        submitted(p,"assessment-form","Risk estimate saved")
        check("A.5 residual candidate requires explicit mitigation versions")
        choose(p,"mitigation-form","previous_id",measure_id)
        expect(p.locator("#mitigation-previous")).to_have_value(measure_id)
        choose(p,"mitigation-form","implementation_state","reported_implemented")
        submitted(p,"mitigation-form","Mitigation version saved")
        subnav(p,"risk","estimates");expect(p.locator("#assessment-list")).to_contain_text("Historical / reassess")
        subnav(p,"risk","links");expect(p.locator("#risk-link-list")).to_contain_text("Historical")
        check("A.5 measure correction leaves old estimate and links historical")
        p.locator("#risk-withdraw-target").select_option(index=1)
        fill(p,"risk-withdraw-form","reason","Prior measure superseded")
        submitted(p,"risk-withdraw-form","Mitigation evidence link withdrawn")
        p.locator("#risk-link-mitigation").select_option(index=1)
        p.locator("#risk-link-evidence").select_option(index=1)
        fill(p,"risk-link-form","reason","Explicit replacement link")
        submitted(p,"risk-link-form","Mitigation evidence link proposed")
        check("A.5 historical withdrawal and explicit re-link")
        p.screenshot(path=str(args.out/"risk.png"),full_page=True)
        for area in ("hazards","estimates","measures","links"):
            subnav(p,"risk",area)
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        check("A.7.2 all risk subpanels use compact single-panel navigation")
        risk_data=json.loads(export(p))
        check("A.5 v4 preserves both ledgers and exact risk history",
              risk_data["ledger"]==combined["ledger"] and len(risk_data["risk"]["hazards"])==2 and
              len(risk_data["risk"]["assessments"])==2 and len(risk_data["risk"]["mitigations"])==2 and
              len(risk_data["risk"]["mitigation_links"])==3 and risk_data["risk"]["hazards"][0]["legacy_ref"]["record_id"]==2)
        # A.6: technical document index over existing exact record versions.
        navigate(p,"technical")
        choose(p,"technical-document-form","revision_id",a)
        fill(p,"technical-document-form","title","Candidate technical report")
        choose(p,"technical-document-form","category","test_validation")
        fill(p,"technical-document-form","reference","REPORT-001")
        fill(p,"technical-document-form","document_revision","v1")
        fill(p,"technical-document-form","document_date","2026-12-19")
        choose(p,"technical-document-form","collection_state","reported_collected")
        choose(p,"technical-document-form","review_state","needs_review")
        for box in p.locator("#technical-targets input").all():
            box.check()
        expect(p.locator("#technical-targets input:checked")).to_have_count(5)
        submitted(p,"technical-document-form","Document version saved")
        doc_id=p.locator("#technical-previous option").nth(1).get_attribute("value")
        expect(p.locator("#panel-technical [data-subpanel=index]")).to_be_visible()
        expect(p.locator("#technical-document-list")).to_contain_text("Candidate technical report")
        check("A.6 document references exactly five current record types")
        choose(p,"technical-document-form","revision_id",b)
        legacy_option=p.locator("#technical-legacy option").filter(has_text="Archived technical drawing").get_attribute("value")
        p.locator("#technical-legacy").select_option(legacy_option)
        choose(p,"technical-document-form","category","drawings_schematics")
        submitted(p,"technical-document-form","Document version saved")
        expect(p.locator("#technical-document-list")).to_contain_text("Archived technical drawing")
        check("A.6 archived document reference preserves original lineage")
        p.locator("#technical-index-revision").select_option(a)
        idx=json.loads(download(p,p.locator("#technical-export-index")))
        check("A.6 index scopes exact revision and metadata",
              idx["version"]=="rc-technical-index-v2" and idx["revision_status"]["position"]=="head_of_stream" and idx["meaning"]=="DOCUMENTARY_INDEX_ONLY_NOT_CONFORMITY" and idx["revision_id"]==a and
              len(idx["documents"])==1 and idx["documents"][0]["id"]==doc_id and idx["category_counts"]["test_validation"]==1 and
              idx["category_counts"]["drawings_schematics"]==0 and len(idx["index_digest"])==71)
        docs_before=json.loads(export(p))
        check("A.6 index export preserves existing ledgers and original document references",
              docs_before["ledger"]==risk_data["ledger"] and docs_before["risk"]==risk_data["risk"] and
              len(docs_before["documentation"]["documents"])==2 and docs_before["documentation"]["documents"][1]["legacy_ref"]["record_id"]==3)
        old_evidence=next(t["id"] for t in docs_before["documentation"]["documents"][0]["targets"] if t["kind"]=="evidence")
        navigate(p,"evidence")
        choose(p,"evidence-form","previous_id",old_evidence)
        fill(p,"evidence-form","title","Corrected supporting report")
        submitted(p,"evidence-form","Evidence reference saved")
        navigate(p,"technical")
        expect(p.locator("#technical-document-list")).to_contain_text("Historical / review")
        expect(p.locator("#technical-index-summary")).to_contain_text("1 with historical targets")
        check("A.6 evidence correction flags document target for review")
        choose(p,"technical-document-form","previous_id",doc_id)
        fill(p,"technical-document-form","document_revision","v2")
        for box in p.locator("#technical-targets input").all():
            box.check()
        submitted(p,"technical-document-form","Document version saved")
        expect(p.locator("#technical-index-summary")).to_contain_text("0 with historical targets")
        final_docs=json.loads(export(p))
        check("A.6 append correction and re-link while preserving history",
              len(final_docs["documentation"]["documents"])==3 and final_docs["documentation"]["documents"][-1]["previous_id"]==doc_id and
              final_docs["documentation"]["documents"][0]["targets"]==docs_before["documentation"]["documents"][0]["targets"] and
              not any(t["id"]==old_evidence for t in final_docs["documentation"]["documents"][-1]["targets"]))
        # A.7.1: index state is derived from the exact observation stream.
        old_revision=native_data["configuration"]["revisions"][0]["id"]
        p.locator("#technical-index-revision").select_option(old_revision)
        expect(p.locator("#technical-revision-status")).to_contain_text("Historical configuration")
        dialog_policy[p]=False
        p.locator("#technical-export-index").click()
        expect(p.locator("#status")).to_contain_text("Index export cancelled")
        dialog_policy[p]=True
        historical=json.loads(download(p,p.locator("#technical-export-index")))
        expect(p.locator("#app")).not_to_have_attribute("aria-busy","true")
        assert download_names[-1].startswith("robotcompliance-technical-index-local-org-local-project-")
        check("A.7.1 historical index requires confirmation and exports supersession",
              historical["revision_status"]["position"]=="superseded" and historical["revision_status"]["superseded_by_revision_id"]==a and
              historical["revision_status"]["head_revision_id"]==a and historical["revision_status"]["selected"] is False)
        p.locator("#technical-index-revision").select_option(a)
        expect(p.locator("#technical-revision-status")).to_contain_text("Head of its documentary stream.")
        p.screenshot(path=str(args.out/"technical-file.png"),full_page=True)
        saved = export(p)
        assert download_names[-1].startswith("robotcompliance-workspace-local-org-local-project-")
        check("A.7.2 exports use scope and version-qualified filenames")
        p.locator("#technical-index-revision").select_option(a)
        index_bytes = download(p,p.locator("#technical-export-index"))
        expect(p.locator("#app")).not_to_have_attribute("aria-busy","true")
        assert json.loads(index_bytes)["workspace_digest"] == json.loads(saved)["snapshot_digest"]
        (args.out/"workspace-synthetic.json").write_bytes(saved)
        (args.out/"technical-index-synthetic.json").write_bytes(index_bytes)
        check("A.7 custody captures exact browser workspace and matching derived index")
        save(p);expect(p.locator("#save-state")).to_have_text("Saved locally")
        navigate(p,"project")
        actual_persistent=p.evaluate("navigator.storage.persisted()")
        expect(p.locator("#persistence-info")).to_contain_text("Persistent storage granted" if actual_persistent else "Best-effort storage")
        expect(p.locator("#persistence-info")).to_contain_text("Origin: "+ORIGIN.rstrip("/"))
        expect(p.locator("#backup-info")).to_contain_text("Export requested for this version")
        expect(p.locator("#capacity-table tbody tr")).to_have_count(8)
        check("A.7.1 native StorageManager status and registry capacity visible")
        p.reload(wait_until="load");ready(p)
        expect(p.locator("#backup-info")).to_contain_text("Export requested for this version")
        navigate(p,"project")
        expect(p.locator("#backup-detail")).to_contain_text(json.loads(saved)["snapshot_digest"])
        check("A.7.1 backup request receipt survives local reload")
        check("real IndexedDB reload preserves exact portable export",export(p)==saved)
        # Fresh same-scope restore, preserving bytes.
        fresh_project(p,"local-org","local-project")
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Ready to import")
        confirm_import(p,"Import completed")
        check("fresh project restore and byte-identical re-export",export(p)==saved)
        # Entire populated application; native keyboard navigation and a single active panel.
        for tab in tabs:
            nav = p.locator('[data-tab="' + tab + '"]')
            nav.focus()
            nav.press("Enter")
            expect(p.locator("#heading-"+tab)).to_be_focused()
            expect(p.locator("[data-panel]:visible")).to_have_count(1)
            expect(nav).to_have_attribute("aria-current","page")
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"),tab
        check("A.7 all ten populated desktop sections keyboard navigation and layout")
        navigate(p,"models");fill(p,"model-form","name","UNSENT_DRAFT_SYNTHETIC")
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Already present")
        confirm_import(p,"Duplicate")
        expect(p.locator("#model-form [name=name]")).to_have_value("UNSENT_DRAFT_SYNTHETIC")
        check("A.7 duplicate import retains unfinished forms")
        fresh_project(p,"local-org","local-project")
        expect(p.locator("#model-form [name=name]")).to_have_value("")
        navigate(p,"models");fill(p,"model-form","name","NEW_EMPTY_DRAFT")
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Ready to import")
        confirm_import(p,"Import completed")
        expect(p.locator("#model-form [name=name]")).to_have_value("")
        check("A.7 whole workspace restore clears unfinished forms",export(p)==saved)
        # Preview must not survive a local change.
        import_file(p,saved);expect(p.locator("#import-preview")).to_contain_text("Already present")
        add_model(p,"After preview")
        expect(p.locator("#backup-info")).to_contain_text("Backup recommended")
        navigate(p,"documents")
        expect(p.locator("#import-preview")).to_be_hidden()
        check("local mutation invalidates pending import preview")
        save(p)
        expect(p.locator("#backup-info")).to_contain_text("Backup recommended")
        check("A.7.1 saved newer version warns until matching full backup request")
        # Real Web Locks: one editor, other tab reads the same saved slot.
        committed_writer=export(p)
        viewer=newpage(ctx)
        expect(viewer.locator("#coordination-info")).to_contain_text("Read-only")
        expect(viewer.locator("#save")).to_be_disabled()
        navigate(viewer,"models");expect(viewer.locator("#model-form button[type=submit]")).to_be_disabled()
        navigate(viewer,"configurations");expect(viewer.locator("#revision-form button[type=submit]")).to_be_disabled()
        expect(viewer.locator("#revision-list [data-write]")).not_to_have_count(0)
        assert viewer.locator("#revision-list [data-write]").first.is_disabled()
        navigate(viewer,"documents");expect(viewer.locator("#import-file")).to_be_disabled()
        navigate(viewer,"project");expect(viewer.locator("#new-project-form button[type=submit]")).to_be_disabled()
        assert export(viewer)==committed_writer
        # A forced submit event must still be rejected by the mutation guard.
        viewer.evaluate("""() => document.querySelector('#model-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))""")
        expect(viewer.locator("#error")).to_contain_text("read-only")
        assert export(viewer)==committed_writer
        check("A.7.2 second same-origin tab is read-only and can export")
        add_model(p,"Locked writer update");save(p)
        expect(viewer.locator("#external-change")).to_contain_text("changed in another tab",timeout=15000)
        assert export(viewer)==committed_writer
        navigate(viewer,"project");viewer.locator("#reload").click();expect(viewer.locator("#status")).to_contain_text("Saved workspace loaded")
        expect(viewer.locator("#external-change")).to_be_hidden()
        expect(viewer.locator("#save")).to_be_disabled()
        updated_writer=export(p);assert export(viewer)==updated_writer
        check("A.7.2 cross-tab update notification preserves snapshot until explicit reload")
        # Older/unsupported browsers retain the actual transactional CAS regression.
        fallback_ctx=browser.new_context(viewport={"width":1440,"height":1000},accept_downloads=True,service_workers="block")
        fallback_ctx.route("**/*",route)
        fallback_ctx.add_init_script("Object.defineProperty(navigator, 'locks', {configurable:true,value:undefined})")
        w=newpage(fallback_ctx);expect(w.locator("#coordination-info")).to_contain_text("Web Locks unavailable")
        import_file(w,saved);confirm_import(w,"Import completed");save(w)
        q=newpage(fallback_ctx)
        add_model(w,"Concurrent winner");save(w)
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
        # No destructive save without a fresh explicit confirmation, even for the same scope.
        committed=export(q)
        navigate(q,"models");fill(q,"model-form","name","RELOAD_DRAFT_SYNTHETIC")
        navigate(q,"project")
        dialog_policy[q]=False
        q.locator("#reload").click();expect(q.locator("#status")).to_contain_text("Reload cancelled")
        expect(q.locator("#model-form [name=name]")).to_have_value("RELOAD_DRAFT_SYNTHETIC")
        dialog_policy[q]=True
        q.locator("#reload").click();expect(q.locator("#status")).to_contain_text("Saved workspace loaded")
        expect(q.locator("#model-form [name=name]")).to_have_value("")
        check("A.7 reload confirmation preserves drafts on cancellation",export(q)==committed)
        fresh_project(q,"local-org","local-project")
        dialog_policy[q]=False
        q.locator("#save").click();expect(q.locator("#status")).to_contain_text("Save cancelled")
        assert any("including its previous history" in m for m in dialog_messages)
        dialog_policy[q]=True
        navigate(q,"project");q.locator("#reload").click();expect(q.locator("#status")).to_contain_text("Saved workspace loaded")
        check("A.7 same-scope replacement cancellation preserves committed history",export(q)==committed)
        # New local scope must not inherit any pending form values.
        navigate(q,"models");fill(q,"model-form","name","PREVIOUS_SCOPE_DRAFT")
        fresh_project(q,"other-org","other-project")
        expect(q.locator("#model-form [name=name]")).to_have_value("")
        import_file(q,saved);expect(q.locator("#error")).to_contain_text("different local organisation or project")
        expect(q.locator("#import-scope-hint")).to_contain_text("organisation local-org and project local-project")
        assert json.loads(export(q))["scope"]["project_id"]=="other-project"
        check("A.7 different scope refuses restore and clears old drafts")
        check("A.7.2 restore guidance shows declared scope without changing it")
        fallback_ctx.close()
        navigate(p,"overview")
        expect(p.locator("#metrics .metric strong")).to_have_count(8)
        expect(p.locator("#review-queue")).to_contain_text("Documents needing review or historical targets")
        check("A.7.2 populated dashboard displays documentary counts and review queue")
        p.screenshot(path=str(args.out / "overview.png"),full_page=True)
        check("desktop layout fits viewport",p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        p.close();viewer.locator("#retry-editor").click();ready(viewer)
        expect(viewer.locator("#coordination-info")).to_contain_text("single editing tab")
        expect(viewer.locator("#save")).to_be_enabled()
        assert export(viewer)==updated_writer
        add_model(viewer,"Explicit takeover fixture");save(viewer)
        check("A.7.2 closing editor and reloading viewer permits explicit takeover")
        viewer.close()
        failed_ctx=browser.new_context(service_workers="block",accept_downloads=True);failed_ctx.route("**/*",route)
        failed_ctx.add_init_script("Object.defineProperty(navigator, 'locks', {configurable:true,value:{request:()=>Promise.reject(Error('fixture lock failure'))}})")
        failed=newpage(failed_ctx);expect(failed.locator("#coordination-info")).to_contain_text("Read-only")
        expect(failed.locator("#save")).to_be_disabled();export(failed)
        check("A.7.2 supported lock API failure fails closed without blocking export")
        failed_ctx.close()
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
        # A.5: restore a genuine v2 envelope from the committed manager digest.
        v2_ctx=browser.new_context(service_workers="block",accept_downloads=True)
        v2_ctx.route("**/*",route)
        v2_page=newpage(v2_ctx)
        old_v2={k:combined[k] for k in ("meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","core_digest","ledger")}
        old_v2["version"]="rc-portable-workspace-v2"
        old_v2["snapshot_digest"]=combined["manager_digest"]
        slot2={"raw":json.dumps(old_v2),"organization_id":old_v2["scope"]["organization_id"],"project_id":old_v2["scope"]["project_id"],"digest":old_v2["snapshot_digest"]}
        v2_page.evaluate("""slot => new Promise((resolve,reject) => {
          const r=indexedDB.open('robotcompliance-offline-a3a-v1',1);
          r.onsuccess=()=>{const db=r.result,tx=db.transaction('workspace','readwrite');tx.objectStore('workspace').put(slot,'active');tx.oncomplete=()=>{db.close();resolve()};tx.onabort=reject};r.onerror=reject;
        })""",slot2)
        v2_page.reload(wait_until="load");ready(v2_page)
        expect(v2_page.locator("#save-state")).to_have_text("Unsaved changes")
        migrated_v2=json.loads(export(v2_page))
        check("A.5 old v2 saved slot migration preserves documentary ledger",
              migrated_v2["manager_digest"]==old_v2["snapshot_digest"] and migrated_v2["ledger"]==old_v2["ledger"] and migrated_v2["risk"]["hazards"]==[])
        save(v2_page)
        v2_ctx.close()
        # A.6: migrate genuine prior v3 envelope after validating its old digest.
        v3_ctx=browser.new_context(service_workers="block",accept_downloads=True)
        v3_ctx.route("**/*",route)
        v3_page=newpage(v3_ctx)
        old_v3={k:risk_data[k] for k in ("meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","core_digest","ledger","manager_digest","risk")}
        old_v3["version"]="rc-portable-workspace-v3"
        old_v3["snapshot_digest"]=risk_data["risk_digest"]
        slot3={"raw":json.dumps(old_v3),"organization_id":old_v3["scope"]["organization_id"],"project_id":old_v3["scope"]["project_id"],"digest":old_v3["snapshot_digest"]}
        v3_page.evaluate("""slot => new Promise((resolve,reject) => {
          const r=indexedDB.open('robotcompliance-offline-a3a-v1',1);
          r.onsuccess=()=>{const db=r.result,tx=db.transaction('workspace','readwrite');tx.objectStore('workspace').put(slot,'active');tx.oncomplete=()=>{db.close();resolve()};tx.onabort=reject};r.onerror=reject;
        })""",slot3)
        v3_page.reload(wait_until="load");ready(v3_page)
        expect(v3_page.locator("#save-state")).to_have_text("Unsaved changes")
        migrated_v3=json.loads(export(v3_page))
        check("A.6 old v3 saved slot preserves prior risk and evidence",
              migrated_v3["risk_digest"]==old_v3["snapshot_digest"] and migrated_v3["risk"]==old_v3["risk"] and
              migrated_v3["ledger"]==old_v3["ledger"] and migrated_v3["documentation"]["documents"]==[])
        save(v3_page)
        v3_ctx.close()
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
        # Deterministic API branch tests; actual IndexedDB saves remain real.
        for mode,expected in [("grant","Persistent storage granted"),("deny","Best-effort storage"),("error","could not be determined"),("unavailable","API unavailable")]:
            storage_ctx=browser.new_context(service_workers="block",accept_downloads=True)
            storage_ctx.route("**/*",route)
            storage_ctx.add_init_script("""(() => {
              const mode=MODE;let granted=false;
              globalThis.fixturePersistCalls=0;
              const fake=mode==="unavailable"?{}:{
                persisted:async()=>granted,
                persist:async()=>{globalThis.fixturePersistCalls++;if(mode==="error")throw Error("fixture rejection");granted=mode==="grant";return granted}
              };
              Object.defineProperty(navigator,"storage",{configurable:true,value:fake});
            })()""".replace("MODE",json.dumps(mode)))
            sp=newpage(storage_ctx);add_model(sp,"Storage fixture");save(sp)
            navigate(sp,"project")
            expect(sp.locator("#persistence-info")).to_contain_text(expected)
            assert sp.evaluate("fixturePersistCalls")== (0 if mode=="unavailable" else 1)
            expect(sp.locator("#save-state")).to_have_text("Saved locally")
            storage_ctx.close()
        check("A.7.1 storage grant denial failure and unsupported API do not invalidate real saves")
        # Populate a bounded history near its limit; render the capacity warning.
        capacity_ctx=browser.new_context(service_workers="block",accept_downloads=True)
        capacity_ctx.route("**/*",route)
        cp=newpage(capacity_ctx)
        large_raw=cp.evaluate("""async raw=>{
          const T=RCTechnicalWorkspace.create(RCPublicModel),R=RCRiskWorkspace.create(RCPublicModel),A=RCRequirementsWorkspace.create(RCPublicModel);
          const s=JSON.parse(raw),risk=R.emptyRisk(),revision_id=s.configuration.revisions[0].id;
          for(let i=0;i<810;i++)risk.hazards.push({id:"capacity-h-"+i,previous_id:i?"capacity-h-"+(i-1):null,revision_id,title:"Capacity fixture",category:"unknown",scenario:"Synthetic",persons:null,harm:"Unknown",legacy_ref:null,notes:null});
          const full=await T.assemble(s.scope,s.identity,s.configuration,[],A.emptyLedger(),risk);
          return T.exportWorkspace(full,s.scope);
        }""",saved.decode("utf-8"))
        import_file(cp,large_raw.encode("utf-8"));expect(cp.locator("#import-preview")).to_contain_text("Ready to import",timeout=30000)
        cp.locator("#confirm-import").click();expect(cp.locator("#status")).to_contain_text("Import completed",timeout=30000)
        navigate(cp,"project");expect(cp.locator("#capacity-warning")).to_contain_text("Hazards")
        row=cp.locator("#capacity-table tbody tr").filter(has_text="Hazards")
        expect(row).to_contain_text("1 / 400");expect(row).to_contain_text("810 / 1000")
        check("A.7.1 capacity warning shows heads separately from retained history")
        capacity_ctx.close()
        mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,service_workers="block",accept_downloads=True)
        mobile.route("**/*",route)
        mp = newpage(mobile)
        import_file(mp,saved);expect(mp.locator("#import-preview")).to_contain_text("Ready to import")
        confirm_import(mp,"Import completed")
        for tab in tabs:
            navigate(mp,tab)
            expect(mp.locator("[data-panel]:visible")).to_have_count(1)
            assert mp.evaluate("document.documentElement.scrollWidth <= innerWidth"),tab
        check("A.7 all ten populated mobile sections fit viewport")
        navigate(mp,"risk")
        for area in ("hazards","estimates","measures","links"):
            subnav(mp,"risk",area);assert mp.evaluate("document.documentElement.scrollWidth <= innerWidth")
        navigate(mp,"technical")
        for area in ("index","editor"):
            subnav(mp,"technical",area);assert mp.evaluate("document.documentElement.scrollWidth <= innerWidth")
        check("A.7.2 populated mobile subpanels fit viewport")
        navigate(mp,"models");expect(mp.locator("#model-form")).to_be_visible()
        check("mobile layout fits viewport",mp.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        mp.screenshot(path=str(args.out / "mobile.png"),full_page=True)
        mobile.close();ctx.close();browser.close()
    check("no browser errors",not errors)
    check("no external requests",not unexpected and all(r==PAGE for r in requests))
    public_files=sorted(p for p in args.public_output.rglob("*") if p.is_file())
    assert public_files and (args.public_output/"sitemap.xml").is_file()
    markers=(b"data-rc-workspace",b"robotcompliance-offline-a3a-v1",b"RC-013A.3A",b"rc-portable-workspace-v1",b"rc-portable-workspace-v2",b"RCRequirementsWorkspace",b"rc-portable-workspace-v3",b"RCRiskWorkspace",b"rc-portable-workspace-v4",b"RCTechnicalWorkspace")
    for f in public_files:
        raw=f.read_bytes()
        assert not any(m in raw for m in markers),f"offline product marker in public output: {f.name}"
        assert f.name not in ("robotcompliance-workspace.html","workspace.js","workspace.css"),f.name
    check("offline candidate excluded from public release output")
    receipt={"status":"PASS","meaning":"SYNTHETIC_OFFLINE_UI_ACCEPTANCE_ONLY","checks":checks,"html_sha256":hashlib.sha256(html).hexdigest(),
             "public_files_checked":len(public_files),"local_storage":"IndexedDB one-slot CAS; cooperative same-origin Web Locks and advisory BroadcastChannel",
             "unqualified":["LIVE_IAM","AUTHENTICATED_TENANT_STORAGE","SOURCE_OWNER_ADMISSION","PHYSICAL_IDENTITY","LEGAL_REVIEW","PUBLIC_RELEASE"]}
    (args.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("RC-013A.3A BROWSER",json.dumps(receipt,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
