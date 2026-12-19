#!/usr/bin/env python3
"""Build the bounded Navigator preview or explicit public v0.3 beta release."""
import argparse
import importlib.util
import json
import hashlib
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAT=HERE.parent/"RC-008A"
sys.path.insert(0,str(CAT))
spec=importlib.util.spec_from_file_location("catalogue_build",CAT/"build.py")
catalogue=importlib.util.module_from_spec(spec);spec.loader.exec_module(catalogue)
base=catalogue.base
e=base.e
TOPICS=ROOT/"research/navigator/RC-006A"
LINKS={"/regulations","/standards","/research","/humanoids"}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def model():
    d=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    internal=json.loads((TOPICS/"review-tasks.json").read_text(encoding="utf-8"))
    require(d["version"]=="rc-public-preparation-v1","version")
    require(len(d["tasks"])==len(internal)==19,"task count")
    require({x["id"] for x in d["tasks"]}=={x["id"] for x in internal},"topic drift")
    require(all(set(x)=={"id","group","title","question","links"} and set(x["links"])<=LINKS for x in d["tasks"]),"public task fields")
    require({x["key"] for x in d["fields"]}=={"context","product","exposure","role","event","mobility","ai"},"field scope")
    require([k for s in d["steps"] for k in s["keys"]]==["context","product","exposure","role","event","mobility","ai"],"step order")
    return d

def generate(out, release=False, extra_bundle=""):
    require(release or out.name!="rc-public","reserved production output")
    d=model()
    catalogue.generate(out,release=release)
    base.P["navigator"].update(title="Compliance Navigator — Public Beta",description="Prepare a robot compliance review with guided questions, a local checklist and official source links.")
    body=base.head("navigator","Compliance Navigator","Prepare a review of your robot in three short steps.")
    fallback=('<div id="prep-fallback"><p>Use the following preparation topics or enable JavaScript for the interactive checklist.</p><ol>'
      +''.join('<li><strong>'+e(t["title"])+'</strong><p>'+e(t["question"])+'</p></li>' for t in d["tasks"] if t["id"] in {"scope","actor","event","risk","docs","current"})
      +'</ol><p>'+base.link("regulations","navigator","Regulatory catalogue")+' · '+base.link("standards","navigator","Standards explorer")+'</p></div>')
    shell=('<div id="prep-shell" class="prep-wrap" hidden><div class="prep-meta"><span id="prep-step"></span><div class="prep-meta-actions">'
       '<button type="button" class="btn secondary" id="prep-restore">Restore workspace</button><input id="prep-file" type="file" accept=".json,application/json" hidden aria-label="Workspace file">'
       '<button type="button" class="btn secondary" id="prep-reset">Reset</button></div></div><p id="prep-status" role="status" aria-live="polite"></p><div id="prep-error" role="alert"></div><section id="prep-panel" aria-labelledby="prep-heading"></section></div>')
    body+=base.section("Prepare your review","",'<p class="prep-beta">Public Beta · v0.3</p><p class="prep-notice">'+e(d["notice"])+'</p>'+shell+fallback+'<p class="prep-muted">Answers stay in this browser session. Save or download a local file if you want to keep them.</p>')
    page=base.document("navigator",body).replace("</style>",(HERE/"navigator.css").read_text(encoding="utf-8")+"\n</style>",1)
    page=page.replace("connect-src 'none';","connect-src 'none'; script-src 'self';",1).replace('data-portal="public-foundation"','data-portal="navigator-beta-v0.3" schema-version="rc-public-preparation-v1"' if release else 'data-portal="navigator-beta-preview"').replace("</body>",'<script src="/navigator-beta.js" defer></script></body>',1)
    if not release:
        page=page.replace('content="index,follow"','content="noindex,nofollow"')
    (out/"navigator.html").write_text(page,encoding="utf-8")
    about=out/"about.html"
    old=about.read_text(encoding="utf-8")
    before="This release contains no accounts, forms, application analytics or interactive workspace storage."
    require(old.count(before)==1,"privacy copy drift")
    about.write_text(old.replace(before,"The site contains no accounts, application analytics or persistent workspace storage. Navigator answers and checklist marks remain in browser memory; exports are local files."),encoding="utf-8")
    bundle=(TOPICS/"review-topics.js").read_text(encoding="utf-8")+"\n"+(HERE/"public-logic.js").read_text(encoding="utf-8")+"\n"+"globalThis.RCPublicModel="+json.dumps(d,ensure_ascii=True,separators=(",",":"))+";\n"+(extra_bundle+"\n" if extra_bundle else "")+(HERE/"ui.js").read_text(encoding="utf-8")
    for marker in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256","RCWorkspace","RCNavigator","unreviewed_screens"):
        require(marker not in bundle and marker not in page,"research payload: "+marker)
    (out/"navigator-beta.js").write_text(bundle,encoding="utf-8")
    print("RC-009A",json.dumps({"mode":"PUBLIC_BETA_V0.3" if release else "PREVIEW_ONLY","topics":len(d["tasks"]),"fields":len(d["fields"]),"files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,release=a.release)
