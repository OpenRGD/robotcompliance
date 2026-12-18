#!/usr/bin/env python3
"""Build a noindex portal shell and a separate offline research preview."""
from argparse import ArgumentParser
from pathlib import Path
import importlib.util
import html
import json
import re
import hashlib
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
# ROOT is the repository root; the Navigator remains the sole projection owner.
NAV=ROOT/"research/navigator/RC-006A"
def load_nav():
    spec=importlib.util.spec_from_file_location("rc_portal_navigator",NAV/"build.py")
    nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)
    return nav
C=json.loads((HERE/"site.json").read_text(encoding="utf-8"))
DESIGN=HERE.parent/"RC-007A.1B"
def design_css():
    import base64
    t=json.loads((DESIGN/"tokens.json").read_text(encoding="utf-8"))
    def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    declarations=[]
    for name,color in t["colors"].items():
        if not re.fullmatch(r"[a-z-]+",name) or not re.fullmatch(r"#[a-fA-F0-9]{6}",color):raise ValueError("invalid design token")
        declarations.append("--rc-"+name+":"+color)
    out=[":root{"+";".join(declarations)+"}"]
    for row in t["fonts"]:
        b=(DESIGN/row["file"]).read_bytes()
        if blob(b)!=row["git_blob"] or b[:4]!=b"wOF2":raise ValueError("font source drift")
        out.append('@font-face{font-family:"'+row["family"]+'";font-style:normal;font-weight:'+str(row["weight"])+';font-display:swap;src:url(data:font/woff2;base64,'+base64.b64encode(b).decode("ascii")+') format("woff2")}')
    for row in t["font_license_source"]["files"]:
        notice=(DESIGN/row["file"]).read_text(encoding="utf-8")
        if "SIL OPEN FONT LICENSE" not in notice or "*/" in notice or "</style" in notice.lower():raise ValueError("font license")
        out.append("/* "+notice+" */")
    out.append((HERE/"portal.css").read_text(encoding="utf-8"))
    out.append((DESIGN/"sirio.css").read_text(encoding="utf-8"))
    return "\n".join(out)
CSS=design_css()
GITHUB="https://github.com/OpenRGD/robotcompliance"
LABELS={x[0]:x[2] for x in C["routes"]}
PATHS={x[0]:x[1] for x in C["routes"]}
MAIN=["regulations","standards","humanoids","research","navigator"]
AUTH=C["authority"]
def e(x):return html.escape(str(x),quote=True)
def require(x,msg):
    if not x:raise ValueError(msg)
def href(key,current,mode,query=""):
    require(key in PATHS,"route")
    require(not query or (mode=="preview" and key=="navigator" and re.fullmatch(r"\?context=F0[1-6]",query)),"query scope")
    prefix="../" if current!="home" and current!="404" else "./"
    route=PATHS[key]
    if mode=="public":
        return "/"+route
    if mode=="preview":
        return prefix+(route+"/" if route else "")+"index.html"+query
    return prefix+(route+"/" if route else "")
def link(key,current,mode,label=None,cls="",query=""):
    return '<a'+(' class="'+e(cls)+'"' if cls else '')+' href="'+e(href(key,current,mode,query))+'">'+e(label or LABELS[key])+'</a>'
def external(url,label,cls=""):
    require(url.startswith("https://"),"external URL")
    return '<a'+(' class="'+e(cls)+'"' if cls else '')+' href="'+e(url)+'" target="_blank" rel="noopener noreferrer">'+e(label)+'</a>'
def logo(current,mode):
    mark='<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false"><path d="M3 3h34v34H3z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 28V12h9l7 8-7 8M19 12h10M26 20h4M19 28h10" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="square"/><path d="M30 7v5h5" fill="none" stroke="#18cee7" stroke-width="2"/></svg>'
    return '<a class="brand" aria-label="Robot Compliance home" href="'+e(href("home",current,mode))+'">'+mark+'<span><span class="brand-word">Robot Compliance</span><span class="brand-caption">European robotics research</span></span></a>'
def header(current,mode):
    links=[]
    for k in MAIN:
        links.append('<a href="'+e(href(k,current,mode))+'"'+(' aria-current="page"' if k==current else '')+(' class="nav-cta"' if k=="navigator" else '')+'>'+e(LABELS[k])+'</a>')
    text="Research preview · 17 December 2026 snapshot · Candidate information, not legal guidance" if mode=="preview" else "Portal foundation · Editorial admission pending · Independent research initiative"
    return '<a class="skip-link" href="#main-content">Skip to content</a><header class="site-header"><div class="utility"><div class="wrap"><span>Independent European robotics research</span>'+link("about",current,mode,"About this project")+'</div></div><div class="wrap header-inner">'+logo(current,mode)+'<span class="masthead-note">Regulatory knowledge, standards<br>and responsible robot design</span></div><div class="nav-band"><nav class="wrap site-nav" aria-label="Main navigation">'+''.join(links)+'</nav></div></header>'+('' if mode=="public" else '<div class="preview-strip"><div class="wrap">'+e(text)+'</div></div>')
def footer(current,mode):
    return '<footer class="site-footer"><div class="wrap footer-inner"><div>'+logo(current,mode)+'<p>Independent research on European robotics regulation, technical standards and safety. Not an EU institution, notified body or certification service. No legal or operational determination.</p><p class="credit">Design adapted from '+external("https://www.inps.design/","Sirio — INPS Design")+' ('+external("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0")+'); independent identity, no affiliation.</p></div><div class="footer-links">'+link("about",current,mode,"Methodology & scope")+external(GITHUB,"Research repository")+'</div></div></footer>'
def pagehead(key,mode,eyebrow,title,description):
    return '<section class="page-head"><div class="wrap"><div class="breadcrumb">'+link("home",key,mode,"Home")+' / '+e(LABELS[key])+'</div><span class="eyebrow">'+e(eyebrow)+'</span><h1>'+e(title)+'</h1><p>'+e(description)+'</p></div></section>'
def section(title,description,body,alt=False):
    return '<section class="section'+(' alt' if alt else '')+'"><div class="wrap"><div class="section-head"><div><h2>'+e(title)+'</h2>'+('<p>'+e(description)+'</p>' if description else '')+'</div></div>'+body+'</div></section>'
def tile(num,title,description,action="",feature=False):
    return '<article class="tile'+(' feature' if feature else '')+'"><span class="index">'+e(num)+'</span><h3>'+e(title)+'</h3><p>'+e(description)+'</p>'+action+'</article>'
def cards(items,two=False):return '<div class="cards'+(' two' if two else '')+'">'+''.join(items)+'</div>'
def callout(title,body):
    return '<aside class="callout"><h3>'+e(title)+'</h3><p>'+e(body)+'</p></aside>'
def home(mode,stats):
    btn=link("navigator","home",mode,"Start a guided review","btn") if mode=="preview" else link("navigator","home",mode,"Explore the Navigator","btn")
    steps=''.join('<li><span>'+n+'</span><strong>'+e(t)+'</strong></li>' for n,t in [("01","Describe the product and intended use"),("02","Explore references and open questions"),("03","Prepare your research review")])
    hero='<section class="hero"><div class="wrap hero-grid"><div><span class="eyebrow">Knowledge portal / European robotics</span><h1>European robot compliance</h1><p class="deck">A source-linked research resource for understanding European regulations, technical standards and the questions behind responsible robot design.</p><div class="hero-actions">'+link("regulations","home",mode,"Explore regulations","btn")+link("research","home",mode,"Research methodology","btn secondary")+'</div><small class="hero-note">Independent research. Not a certification or legal guidance service.</small></div><aside class="service-intro"><span class="eyebrow">Guided service</span><h2>Plan a compliance review</h2><p>Start from your robot, not a list of regulations.</p>'+btn+'<ol class="service-steps">'+steps+'</ol></aside></div></section>'
    area=[("01","Regulations","Explore the legal framework, product boundaries and lifecycle questions.","regulations"),("02","Standards","Navigate technical standard families, editions and official-reference research.","standards"),("03","Humanoids","Understand how context changes the questions for bipedal and service robots.","humanoids"),("04","Research","Follow the open research programme, methods and source custody.","research"),("05","Navigator","Start from your robot's intended use and prepare a review plan.","navigator")]
    tiles=[tile(n,t,d,link(k,"home",mode,"Explore "+t.lower()),k=="navigator") for n,t,d,k in area]
    body=hero+section("Browse by topic","Find the area relevant to your work.",cards(tiles))
    if mode=="preview":
        counts=[(stats["nodes"],"Graph nodes"),(stats["edges"],"Documentary links"),(stats["node_kinds"]["standard_edition"],"Edition records"),(stats["node_kinds"]["claim"],"Candidate claims")]
        m='<div class="metrics-strip">'+''.join('<div><strong>'+f'{n:,}'+'</strong><small>'+e(t)+'</small></div>' for n,t in counts)+'</div>'
        body+=section("Built on traceable research","Historical snapshot, not approved legal guidance. Counts include candidate and proposed records.",m,True)
    else:
        body+=section("A traceable research programme","The portal is designed around versioned sources and separate editorial review.",callout("Editorial status","Research publications and the interactive candidate Navigator are not admitted to public delivery in this foundation build."),True)
    return body
def regulations(mode):
    key="regulations"
    return pagehead(key,mode,"01 / Regulations","Explore the regulatory framework","Understand the questions that determine which rules and evidence require review for a robotic product.")+section("Research tracks","A starting point for investigation, not an applicability determination.",cards([
        tile("01","Product scope","Intended use, supplied product boundary and exclusions."),
        tile("02","Market and lifecycle","Placing on the market, putting into service, transition and modifications."),
        tile("03","Economic operators","Manufacturer, integrator, importer and other accountable roles."),
        tile("04","Safety and assessment","Risk-derived requirements, assessment procedures and technical evidence."),
        tile("05","AI and cybersecurity","Safety-function boundaries and overlapping legislative research."),
        tile("06","Source monitoring","Amendments, corrigenda and official-reference changes.",link("research",key,mode,"Research methodology"))
    ]))+section("Plan a contextual review","Do not select a legal regime from a robot label alone.",link("navigator",key,mode,"Explore the Navigator","btn"),True)
def standards(mode):
    key="standards"
    fam=[("01","Risk assessment","General machinery risk identification and reduction."),("02","Industrial robotics","Robot products, applications and integration."),("03","Service robotics","Robots and services in human environments."),("04","Mobility & stability","Mobile machinery, operating environments and physical stability."),("05","Functional safety","Safety-related control functions and validation research."),("06","Cybersecurity & AI","Integrity, configuration changes and model lifecycle research.")]
    return pagehead(key,mode,"02 / Standards","Standards, with their context","An edition, a European adoption and an official-journal reference are distinct research objects.")+section("Research collections","Explore the families that structure our investigation.",cards([tile(*x) for x in fam]))+section("From edition to evidence","",cards([tile("01","Edition","Publisher lifecycle and precise document identity."),tile("02","Official reference","Legal act, exact EN reference, date and restrictions."),tile("03","Product review","Actual scope, applicable requirements and supporting evidence.")]),True)+section("Trace the research","",external(GITHUB+"/tree/main/research/standards","View versioned standards research","btn secondary"))
def humanoids(mode):
    key="humanoids"
    data=[("01","Hospitality and public spaces","Guests, staff, movement, interaction and foreseeable use.","F03"),("02","Industrial environments","Tools, integration, worker exposure and physical constraints.","F04"),("03","Research prototypes","Laboratory scope, experimental use and future field deployment.","F05")]
    tiles=[]
    for num,title,desc,cid in data:
        action=link("navigator",key,mode,"Explore this context","btn secondary","?context="+cid) if mode=="preview" else link("navigator",key,mode,"Explore the approach","btn secondary")
        tiles.append(tile(num,title,desc,action))
    return pagehead(key,mode,"03 / Humanoids","Same form. Different contexts.","The intended use, operating environment and physical configuration matter. Research scenarios are starting points, not legal classifications.")+section("Choose an application context","Fictional research examples; no assumptions about an actual robot.",cards(tiles))+section("Design for review","",callout("Keep the boundaries explicit","Cognitive proposals, execution authority, physical protection and evidence collection must be evaluated separately for the actual system. This is a research design principle, not demonstrated safety."),True)
def research(mode,topics):
    key="research"
    body=pagehead(key,mode,"04 / Research","Open, traceable research","Explore the methodology, research questions and reproducible source-linked work behind the portal.")
    body+=section("How the research is built","The underlying source corpus remains versioned on GitHub.",cards([tile("01","Source custody","Preserve original snapshots, provenance and corrections.",external(GITHUB,"Browse the corpus")),tile("02","Knowledge graph","Explicit relationships and bounded queries, not automatic conformity inference."),tile("03","Monitoring","Detect source changes and identify research records for review.")]))
    if mode=="preview":
        rows='<div class="research-list">'+''.join('<div class="research-row"><span class="code">'+e(r["id"])+'</span><div><h3>'+e(r["title"])+'</h3><p>Editorial outline · candidate / HOLD · '+e(len(r["claims"]))+' claim references</p></div></div>' for r in topics)+'</div>'
        body+=section("Editorial preparation","Seven working outlines, not published articles or reviewed legal guidance.",rows,True)
    else:body+=section("Publications","",callout("Editorial review pending","The research programme is public on GitHub. Portal articles will be admitted separately through the shared editorial workflow."),True)
    return body
def navigator_shell(mode):
    key="navigator"
    return pagehead(key,mode,"05 / Navigator","Plan a compliance research review","Start from the product, its intended use and lifecycle. The research tool helps identify questions and candidate references to investigate.")+section("The guided experience","",cards([tile("01","Context","Choose the closest example or an unknown context."),tile("02","Product and lifecycle","Describe boundaries, environment and declared role."),tile("03","Review plan","Identify references and questions for qualified review.")]))+section("Availability","",callout("Research preview not publicly admitted","The interactive research implementation is held for separate delivery and editorial acceptance. No user data is collected on this foundation page."),True)
def about(mode):
    return pagehead("about",mode,"About / Methodology","Research with explicit boundaries","Robot Compliance is an independent research initiative, not an EU authority, notified body or certification provider.")+section("What the portal does","",cards([tile("01","Preserve sources","Versioned documentary references and explicit corrections."),tile("02","Connect knowledge","Research relationships, candidate mappings and limitations."),tile("03","Support review","Prepare questions for qualified legal and engineering assessment.")]))+section("What it does not do","",callout("No automatic approval","A citation, standard edition, graph link, review plan or research test is not a conformity certificate, risk assessment, safety rating or authority to operate."),True)
def document(key,mode,body):
    title=LABELS.get(key,"Page not found")
    return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src \'none\'; font-src data:; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>'+e(title+' | Robot Compliance')+'</title><style>'+CSS+'</style></head><body data-portal="'+e("research-preview" if mode=="preview" else "public-shell")+'">'+header(key,mode)+'<main id="main-content" class="portal-main">'+body+'</main>'+footer(key,mode)+'</body></html>\n'
def replace_one(s,old,new):
    require(s.count(old)==1,"template anchor "+old[:50])
    return s.replace(old,new)
def integrated(data):
    h=load_nav().render(data)
    h=replace_one(h,'<body><main>','<body data-portal="research-preview">'+header("navigator","preview")+'<main id="main-content" class="nav-main">')
    h=replace_one(h,'<header><strong>ROBOT COMPLIANCE <span class="muted"> / Navigator</span></strong><small>Research preview · RC-006A.1</small></header>','<div class="breadcrumb">'+link("home","navigator","preview","Home")+' / Navigator</div><span class="eyebrow">05 / Guided research</span>')
    h=replace_one(h,"<h1>Explore robot compliance</h1>","<h1>Plan a compliance review</h1>")
    h=replace_one(h,'<footer class="muted">','<footer class="navigator-note">')
    h=replace_one(h,'</main>\n<script type="application/json"', '</main>'+footer("navigator","preview")+'\n<script type="application/json"')
    h=replace_one(h,"</style>","</style><style>"+CSS+"</style>")
    h=replace_one(h,"connect-src 'none';","connect-src 'none'; font-src data:;")
    workspace=(HERE.parent/"RC-007A.1/workspace.js").read_text(encoding="utf-8")
    require("</script" not in workspace.lower(),"workspace script delimiter")
    h=replace_one(h,'<script type="application/json" id="rc-data">','<script>'+workspace+'</script>\n<script type="application/json" id="rc-data">')
    return h
def vercel_config():
    redirects=[]
    for host,target in C["aliases"]:
        dest="https://"+C["canonical_host"]+("/"+":path*" if target=="preserve_path" else target)
        redirects.append({"source":"/:path*","has":[{"type":"host","value":re.escape(host)}],"destination":dest,"permanent":True})
    return {"$schema":"https://openapi.vercel.sh/vercel.json","cleanUrls":True,"redirects":redirects,"headers":[{"source":"/:path*","headers":[{"key":"X-Robots-Tag","value":"noindex, nofollow"},{"key":"Referrer-Policy","value":"no-referrer"},{"key":"X-Content-Type-Options","value":"nosniff"}]}]}
def write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(content,encoding="utf-8")
def generate(out,mode,data=None,stats=None,topics=None):
    require(mode in ("shell","preview"),"mode")
    require((mode=="preview")== (data is not None),"preview data isolation")
    require((mode=="preview")== (stats is not None and topics is not None),"preview summaries isolation")
    out.mkdir(parents=True,exist_ok=False)
    bodies={"home":home(mode,stats),"regulations":regulations(mode),"standards":standards(mode),"humanoids":humanoids(mode),"research":research(mode,topics),"about":about(mode),"navigator":navigator_shell(mode)}
    for key in PATHS:
        path=out/PATHS[key]/"index.html"
        content=integrated(data) if key=="navigator" and mode=="preview" else document(key,mode,bodies[key])
        write(path,content)
    write(out/"404.html",document("404",mode,pagehead("home",mode,"404","Page not found","The requested page is not part of this portal.")+section("Return to the portal","",link("home","404",mode,"Home","btn"))))
    write(out/"robots.txt","User-agent: *\nDisallow: /\n")
    if mode=="shell":write(out/"vercel.json",json.dumps(vercel_config(),indent=2)+"\n")
    files={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file()}
    return files
def main():
    parser=ArgumentParser(description=__doc__);parser.add_argument("--out",type=Path,required=True);args=parser.parse_args()
    nav=load_nav()
    require(C["authority"]==nav.graph.AUTHORITY and C["indexing"]=="HOLD","portal authority")
    args.out.mkdir(parents=True,exist_ok=False)
    shell=generate(args.out/"shell","shell")
    data=nav.project();s=nav.semantic.ResearchQuery()
    require(data["graph_sha256"]==s.g["content_sha256"] and data["projection_sha256"]=="3b30f497f0b1162da37c9788e095f51ca8d6756f9534be798e2bd3a780dc2abf","projection drift")
    topics=sorted([n["attributes"] for n in s.g["nodes"] if n["kind"]=="editorial_outline"],key=lambda r:r["id"])
    preview=generate(args.out/"preview","preview",data,s.g["stats"],topics)
    manifest={"version":C["version"],"authority":AUTH,"graph_sha256":data["graph_sha256"],"projection_sha256":data["projection_sha256"],"shell":shell,"preview":preview,"release":"HOLD_NO_DEPLOYMENT","cms":"OWNER_REVIEW_PENDING","preview_access":"LOCAL_ARTIFACT_ONLY_NOINDEX_NOT_ACCESS_CONTROL"}
    write(args.out/"build-manifest.json",json.dumps(manifest,indent=2)+"\n")
    print("RC-PORTAL",json.dumps({"shell_files":len(shell),"preview_files":len(preview),"routes":len(PATHS),"aliases":len(C["aliases"]),"projection_sha256":data["projection_sha256"],"graph_sha256":data["graph_sha256"]},sort_keys=True))
if __name__=="__main__":main()
