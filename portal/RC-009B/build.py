#!/usr/bin/env python3
"""Build a noindex dossier toolkit candidate using the existing Navigator."""
import argparse
import importlib.util
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
NAV=HERE.parent/"RC-009A"
spec=importlib.util.spec_from_file_location("navigator_build",NAV/"build.py")
navigator=importlib.util.module_from_spec(spec);spec.loader.exec_module(navigator)

def generate(out):
    if out.name=="rc-public":raise ValueError("reserved production output")
    bundle=(HERE/"dossier.js").read_text(encoding="utf-8")+"\n"+(HERE/"toolkit.js").read_text(encoding="utf-8")
    navigator.generate(out,release=False,extra_bundle=bundle)
    p=out/"navigator.html"
    page=p.read_text(encoding="utf-8")
    page=page.replace("Public Beta · v0.3","Documentation Toolkit · v0.4 preview",1)
    page=page.replace('data-portal="navigator-beta-preview"','data-portal="dossier-preview"',1)
    page=page.replace("Answers stay in this browser session. Save or download a local file if you want to keep them.",
        "Answers and dossier entries stay in this browser session. Save a local dossier before leaving. Restore replaces this session.",1)
    page=page.replace("</style>",(HERE/"toolkit.css").read_text(encoding="utf-8")+"\n</style>",1)
    p.write_text(page,encoding="utf-8")
    p=out/"about.html"
    page=p.read_text(encoding="utf-8")
    old="Navigator answers and checklist marks remain in browser memory; exports are local files."
    if page.count(old)!=1:raise ValueError("privacy copy drift")
    p.write_text(page.replace(old,"Navigator answers, checklist marks and dossier entries remain in browser memory; exports are local files. Original evidence documents are not uploaded or embedded."),encoding="utf-8")
    print("RC-009B",json.dumps({"mode":"PREVIEW_ONLY","files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    generate(p.parse_args().out)
