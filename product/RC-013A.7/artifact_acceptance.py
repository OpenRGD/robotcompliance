#!/usr/bin/env python3
"""Verify the exact candidate package and reproduce the offline build independently."""
import argparse
import base64
import hashlib
import importlib.util
import json
from html.parser import HTMLParser
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[2]
def sha(data): return hashlib.sha256(data).hexdigest()
def csp_hash(text): return "'sha256-"+base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")+"'"

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.scripts=[];self.styles=[];self.meta={};self.active=None;self.assets=[];self.violations=[];self.tabs=[];self.ids=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
        if "data-tab" in a:self.tabs.append(a["data-tab"])
        if tag=="meta":
            key=a.get("http-equiv",a.get("name","")).lower()
            if key:self.meta[key]=a.get("content","")
        if tag in ("script","style"):
            self.active=tag
            (self.scripts if tag=="script" else self.styles).append("")
        if tag in ("iframe","object","embed","base"):self.violations.append(tag)
        for k,v in attrs:
            if k.startswith("on"):self.violations.append(k)
            if k in ("src","href","action","formaction","srcset") and v:self.assets.append(v)
    def handle_data(self,data):
        if self.active:(self.scripts if self.active=="script" else self.styles)[-1]+=data
    def handle_endtag(self,tag):
        if tag==self.active:self.active=None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo-dir",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    html=(a.demo_dir/"robotcompliance-workspace.html").read_bytes()
    receipt=json.loads((a.evidence/"receipt.json").read_text())
    cross=json.loads((a.evidence/"cross-runtime-receipt.json").read_text())
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(name);print("PASS",name,flush=True)
    check("exact HTML digest equals successful browser and cross-runtime receipts",receipt["status"]==cross["status"]=="PASS" and receipt["html_sha256"]==cross["html_sha256"]==sha(html))
    check("only standalone HTML and start instructions in demo directory",sorted(x.name for x in a.demo_dir.iterdir())==["START.txt","robotcompliance-workspace.html"])
    parser=Page();parser.feed(html.decode("utf-8"));parser.close()
    policy=dict((words[0],words[1:]) for part in parser.meta["content-security-policy"].split(";") if (words:=part.split()))
    check("inline script and style exact CSP hashes",len(parser.scripts)==len(parser.styles)==1 and policy["script-src"]==[csp_hash(parser.scripts[0])] and policy["style-src"]==[csp_hash(parser.styles[0])])
    check("restrictive CSP and no external assets or inline handlers",all(policy.get(k)==["'none'"] for k in ("default-src","connect-src","object-src","base-uri","form-action")) and parser.assets==["data:,"] and not parser.violations)
    check("noindex and ten unique navigation targets",parser.meta["robots"]=="noindex,nofollow,noarchive" and len(parser.tabs)==len(set(parser.tabs))==10 and len(parser.ids)==len(set(parser.ids)))
    spec=importlib.util.spec_from_file_location("workspace_builder",ROOT/"product/RC-013A.3A/build.py")
    builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
    with tempfile.TemporaryDirectory(prefix="rc-a7-rebuild-") as tmp:
        rebuilt=Path(tmp)/"candidate";builder.build(rebuilt)
        check("repeat build byte-identical HTML and instructions",all((a.demo_dir/name).read_bytes()==(rebuilt/name).read_bytes() for name in ("robotcompliance-workspace.html","START.txt")))
    report={"status":"PASS","meaning":"OFFLINE_CANDIDATE_CUSTODY_ONLY","checks":checks,"html_sha256":sha(html),"browser_checks":len(receipt["checks"]),"cross_runtime_checks":len(cross["checks"]),"demo_files":{x.name:sha(x.read_bytes()) for x in sorted(a.demo_dir.iterdir())},"release_gate":"HOLD_INDEPENDENT_SECURITY_AND_OPERATOR_ACCEPTANCE"}
    (a.evidence/"candidate-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("RC-013A.7 CANDIDATE",json.dumps(report,sort_keys=True),flush=True)

if __name__=="__main__":main()
