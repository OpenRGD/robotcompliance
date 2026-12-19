#!/usr/bin/env python3
"""Build the bounded dossier preview or explicit public v0.4 release."""
import argparse
import importlib.util
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
NAV=HERE.parent/"RC-009A"
spec=importlib.util.spec_from_file_location("navigator_build",NAV/"build.py")
navigator=importlib.util.module_from_spec(spec);spec.loader.exec_module(navigator)

def generate(out, release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    bundle=(HERE/"dossier.js").read_text(encoding="utf-8")+"\n"+(HERE/"toolkit.js").read_text(encoding="utf-8")
    navigator.generate(out,release=release,extra_bundle=bundle)
    p=out/"navigator.html"
    page=p.read_text(encoding="utf-8")
    page=page.replace("Public Beta · v0.3","Documentation Toolkit · v0.4" if release else "Documentation Toolkit · v0.4 preview",1)
    marker='data-portal="navigator-beta-v0.3" schema-version="rc-public-preparation-v1"' if release else 'data-portal="navigator-beta-preview"'
    if page.count(marker)!=1:raise ValueError("Navigator identity drift")
    page=page.replace(marker,'data-portal="dossier-v0.4" data-dossier-version="rc-evidence-dossier-v1"' if release else 'data-portal="dossier-preview"',1)
    page=page.replace("Compliance Navigator — Public Beta | Robot Compliance","Compliance Navigator &amp; Documentation Toolkit | Robot Compliance")
    page=page.replace("Prepare a robot compliance review with guided questions, a local checklist and official source links.","Prepare a robot compliance review with guided questions, a local checklist and six documentary registers.")
    page=page.replace("Prepare a review of your robot in three short steps.","Create a preparation checklist in three short steps, then open your documentation dossier.")
    page=page.replace("Answers stay in this browser session. Save or download a local file if you want to keep them.",
        "Answers and dossier entries stay in this browser session. Save a local dossier before leaving. Restore replaces this session.",1)
    page=page.replace("</style>",(HERE/"toolkit.css").read_text(encoding="utf-8")+"\n</style>",1)
    p.write_text(page,encoding="utf-8")
    p=out/"about.html"
    page=p.read_text(encoding="utf-8")
    old="Navigator answers and checklist marks remain in browser memory; exports are local files."
    if page.count(old)!=1:raise ValueError("privacy copy drift")
    p.write_text(page.replace(old,"Navigator answers, checklist marks and dossier entries remain in browser memory; exports are local files. Original evidence documents are not uploaded or embedded."),encoding="utf-8")
    print("RC-009B",json.dumps({"mode":"PUBLIC_DOSSIER_V0.4" if release else "PREVIEW_ONLY","files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,release=a.release)
