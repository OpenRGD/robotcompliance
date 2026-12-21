#!/usr/bin/env python3
"""Build a standalone offline candidate; never write into the repository or public output."""
import argparse
import base64
import hashlib
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPTS = (
    "product/RC-013B.1D/legacy-v1/research/navigator/RC-006A/review-topics.js",
    "product/RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js",
    "product/RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js",
    "product/RC-013B.1B/identity.js",
    "product/RC-013B.1C/configuration.js",
    "product/RC-013B.1D/portable.js",
    "product/RC-013A.4/manager.js",
    "product/RC-013A.4/manager_ui.js",
    "product/RC-013A.5/risk.js",
    "product/RC-013A.5/risk_ui.js",
    "product/RC-013A.6/documentation.js",
    "product/RC-013A.6/documentation_ui.js",
)

def csp_hash(text):
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")

def build(out):
    out = out.resolve()
    if out == ROOT or ROOT in out.parents or out.name == "rc-public":
        raise ValueError("offline output must be a fresh directory outside the repository")
    runpy.run_path(str(ROOT / "product/RC-013A.7.1/verify_legacy.py"))["verify"]()
    model = json.loads((ROOT / "product/RC-013B.1D/legacy-v1/portal/RC-009A/model.json").read_text(encoding="utf-8"))
    model_js = json.dumps(model, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    script = "\n".join((ROOT / p).read_text(encoding="utf-8") for p in SCRIPTS)
    script += "\nglobalThis.RCPublicModel=" + model_js + ";\n" + (HERE / "workspace.js").read_text(encoding="utf-8")
    css = (HERE / "workspace.css").read_text(encoding="utf-8")
    if "</script" in script.lower() or "</style" in css.lower():
        raise ValueError("unsafe inline closing tag")
    policy = ("default-src 'none'; script-src '" + csp_hash(script) +
              "'; style-src '" + csp_hash(css) +
              "'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
    html = (HERE / "shell.html").read_text(encoding="utf-8")
    for marker, value in (("@@CSP@@", policy), ("@@CSS@@", css), ("@@JS@@", script)):
        if html.count(marker) != 1:
            raise ValueError("template marker drift")
        html = html.replace(marker, value)
    out.mkdir(parents=True, exist_ok=False)
    path = out / "robotcompliance-workspace.html"
    path.write_bytes(html.encode("utf-8"))
    print("RC-013A.3A BUILD", json.dumps({"file": path.name, "bytes": path.stat().st_size,
          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "scope": "OFFLINE_PREVIEW_ONLY"}, sort_keys=True))
    (out / "START.txt").write_text(
        "RobotCompliance offline candidate. Use synthetic or intentionally non-sensitive local data.\n"
        "Extract this folder. From it, start a local server with:\n"
        "Windows: py -3 -m http.server 8765 --bind 127.0.0.1\n"
        "Linux/macOS: python3 -m http.server 8765 --bind 127.0.0.1\n"
        "Open http://127.0.0.1:8765/robotcompliance-workspace.html\n"
        "Keep the same browser profile and origin for local saves. Export JSON backups.\n"
        "Do not publish this candidate or use it for conformity decisions.\n", encoding="utf-8")
    return path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
