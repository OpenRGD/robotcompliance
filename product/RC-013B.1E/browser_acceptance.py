#!/usr/bin/env python3
"""Same offline integration journey in genuine Chromium; no external access."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = (
    "product/RC-013B.1D/legacy-v1/research/navigator/RC-006A/review-topics.js",
    "product/RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js",
    "product/RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js",
    "product/RC-013B.1B/identity.js",
    "product/RC-013B.1C/configuration.js",
    "product/RC-013B.1D/portable.js",
    "product/RC-013B.1E/integrated.js",
)
ORIGIN = "http://127.0.0.1:49191/"
MARKERS = (b"B1E_PRIVATE_FIXTURE_20261220", b"rc-portable-workspace-v1",
           b"RCRobotIdentity", b"RCRobotConfiguration", b"RCIntegratedAcceptance")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--public-output", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    model = json.loads((ROOT / "product/RC-013B.1D/legacy-v1/portal/RC-009A/model.json").read_text(encoding="utf-8"))
    errors, unexpected, requests = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(service_workers="block")
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        def route(r):
            if r.request.url == ORIGIN and r.request.is_navigation_request():
                r.fulfill(status=200, content_type="text/html", body="<!doctype html><html><title>Offline acceptance</title><link rel='icon' href='data:,'><body>Synthetic test only</body></html>")
            else:
                unexpected.append(r.request.url)
                r.abort()
        ctx.route("**/*", route)
        page.goto(ORIGIN, wait_until="load")
        assert page.evaluate("isSecureContext && !!crypto.subtle"), "secure Web Crypto unavailable"
        for path in SCRIPTS:
            page.add_script_tag(content=(ROOT / path).read_text(encoding="utf-8"))
        receipt = page.evaluate("""async model => {
          const P=RCPortableWorkspace.create(model);
          const hash=async s=>"sha256:"+Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s))),n=>n.toString(16).padStart(2,"0")).join("");
          return RCIntegratedAcceptance(RCRobotIdentity,RCRobotConfiguration,P,RCPublicPreparation,RCEvidenceDossier,model,hash);
        }""", model)
        assert not errors, errors
        assert not unexpected, unexpected
        assert all(r == ORIGIN for r in requests), requests
        ctx.close()
        browser.close()
    assert receipt["status"] == "PASS"
    assert receipt["counts"] == {"models": 2, "instances": 5, "links": 5, "revisions": 5, "legacy_imports": 2, "legacy_records": 6}
    assert args.public_output.is_dir()
    files = sorted(p for p in args.public_output.rglob("*") if p.is_file())
    assert files and (args.public_output / "sitemap.xml").is_file()
    for path in files:
        raw = path.read_bytes()
        assert not any(m in raw for m in MARKERS), f"private candidate marker in public output: {path.name}"
        assert not path.name.startswith(("portable.", "configuration.", "identity.", "integrated.")), f"private library in public output: {path.name}"
    receipt["browser_checks"] = ["secure_webcrypto", "no_page_errors", "no_external_requests", "SAFE-03 public build isolation"]
    receipt["public_files_checked"] = len(files)
    (args.out / "browser-receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("RC-013B.1E CHROMIUM", json.dumps(receipt, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
