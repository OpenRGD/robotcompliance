"""Build-time canonical ecosystem navigation. Public data only, no network."""
import hashlib
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

GROUPS = (("foundation","Foundations"),("wam","World Action Models"),("specialist","Research"),("resources","Resources"))
KINDS = {"site","overview","archive","source"}
CSS = """
footer .ecosystem-footer{display:block;width:min(calc(100% - 3rem),1184px);margin-inline:auto;padding-block:32px;border-top:1px solid var(--rule,var(--line,#a0a9ab));font-size:.875rem}
.ecosystem-footer-heading{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:24px}
.ecosystem-footer-heading strong{font-size:1.15rem}.ecosystem-footer-heading p{margin:4px 0}
.ecosystem-footer-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:20px}
footer .ecosystem-footer-grid h2{font:650 .875rem/1.5 system-ui,sans-serif;letter-spacing:normal;margin:0 0 8px}
.ecosystem-footer-grid ul{list-style:none;padding:0;margin:0}
footer .ecosystem-footer-grid a{display:inline-block;font-size:.875rem;padding-block:4px;line-height:1.5;overflow-wrap:anywhere}
.ecosystem-footer-grid small{font-size:.75rem}
@media(max-width:700px){.ecosystem-footer-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:360px){.ecosystem-footer-grid{grid-template-columns:1fr}}
"""
def load(root):
    path=Path(root)/"data/ecosystem"
    raw=(path/"directory.v1.json").read_bytes()
    receipt=json.loads((path/"directory.v1.receipt.json").read_text(encoding="utf-8"))
    digest=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if not 0<len(raw)<=65536 or receipt!={"version":1,"repository":"OpenRGD/openrgd.org","branch":"main","path":"data/ecosystem/directory.v1.json","blob":digest}:
        raise ValueError("Invalid canonical footer receipt")
    data=json.loads(raw)
    if set(data)!={"version","scope","entries"} or data["version"]!=1 or not 6<=len(data["entries"])<=60:
        raise ValueError("Invalid canonical footer directory")
    keys=set();urls=set();groups={k for k,_ in GROUPS}
    for e in data["entries"]:
        if set(e)!={"key","group","name","url","kind","en","it"} or e["group"] not in groups or e["kind"] not in KINDS or e["key"] in keys or e["url"] in urls:
            raise ValueError("Invalid canonical footer resource")
        if not all(isinstance(e[k],str) and e[k] and e[k].strip()==e[k] and not re.search(r"[\x00-\x1f\x7f]",e[k]) for k in ("key","name","url","en","it")):
            raise ValueError("Invalid canonical footer text")
        u=urlsplit(e["url"]);host=u.hostname or ""
        if u.scheme!="https" or u.username or u.password or u.port or u.query or u.fragment or re.search(r"[\\\s]",e["url"]) or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*",host) or re.search(r"(?:^|\.)(?:localhost|local|internal|test|invalid|example|onion|vercel\.app|pages\.dev|netlify\.app)$",host):
            raise ValueError("Unsafe canonical footer URL")
        if host=="github.com" and not re.fullmatch(r"/OpenRGD/[A-Za-z0-9._-]+/?",u.path):
            raise ValueError("Unadmitted source URL")
        keys.add(e["key"]);urls.add(e["url"])
    if {e["group"] for e in data["entries"]}!=groups:raise ValueError("Missing canonical footer group")
    return data,hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()

def render(root):
    data,revision=load(root)
    sections=[]
    for group,label in GROUPS:
        links=[]
        for entry in data["entries"]:
            if entry["group"]!=group:continue
            kind=entry["kind"]
            suffix="<small> · "+kind+"</small>" if kind in ("archive","source") else ""
            links.append('<li><a href="'+escape(entry["url"],quote=True)+'">'+escape(entry["name"])+suffix+'</a></li>')
        sections.append('<section><h2>'+label+'</h2><ul>'+''.join(links)+'</ul></section>')
    return '<nav class="ecosystem-footer" aria-label="OpenRGD ecosystem" data-ecosystem-revision="'+revision+'"><div class="ecosystem-footer-heading"><div><strong>OpenRGD Ecosystem</strong><p>Open standards, robotics research and shared resources.</p></div><a href="https://openrgd.org/ecosystem">Explore the ecosystem ↗</a></div><div class="ecosystem-footer-grid">'+''.join(sections)+'</div></nav>'
