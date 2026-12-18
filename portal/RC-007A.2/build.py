#!/usr/bin/env python3
"""Build the informational public foundation only. No graph, CMS, runtime or network."""
from argparse import ArgumentParser
from pathlib import Path
import importlib.util
import html
import json
import hashlib
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location("portal_design",HERE.parent/"RC-007A/build.py")
design=importlib.util.module_from_spec(spec);spec.loader.exec_module(design)
C=json.loads((HERE/"release.json").read_text(encoding="utf-8"))
BASE=C["canonical"]
P=C["pages"]
M="public"
e=design.e
section=design.section
tile=design.tile
cards=design.cards
callout=design.callout
def link(k,cur,label=None,cls=""):
    return design.link(k,cur,M,label,cls)
ext=design.external
def head(k,title,lead):
    return design.pagehead(k,M,design.LABELS[k],title,lead)
def directory(k,items):
    return cards([tile(f"{i:02}",t,d,ext(url,label) if url else "") for i,(t,d,url,label) in enumerate(items,1)])
def textp(s):return '<p class="lead">'+e(s)+'</p>'
def home():
    k="home"
    steps=''.join('<li><span>'+str(i).zfill(2)+'</span><strong>'+e(t)+'</strong></li>' for i,t in enumerate(["Describe your robot and its intended use","Identify relevant sources and open questions","Prepare evidence for specialist review"],1))
    hero='<section class="hero"><div class="wrap hero-grid"><div><span class="eyebrow">Independent knowledge portal</span><h1>European robot compliance</h1><p class="deck">Explore the relationship between robotics, European regulation and technical standards. A research resource for people designing, integrating and studying robots.</p><div class="hero-actions">'+link("regulations",k,"Explore regulations","btn")+link("research",k,"Research methodology","btn secondary")+'</div><small class="hero-note">Independent research, not a certification or legal guidance service.</small></div><aside class="service-intro"><span class="eyebrow">Preparing a review</span><h2>Start with your robot</h2><p>Understand what information to collect before a qualified product assessment.</p>'+link("navigator",k,"Prepare your review","btn")+'<ol class="service-steps">'+steps+'</ol></aside></div></section>'
    items=[("Regulations","Official legislative sources and product lifecycle research.","regulations"),("Standards","Standard editions, scope, European references and research collections.","standards"),("Humanoids","Research questions for robots operating alongside people.","humanoids"),("Research","Open methodology, source monitoring and reproducible research.","research"),("Navigator","A practical starting point for preparing a research review.","navigator")]
    return hero+section("Browse by topic","Find the area relevant to your work.",cards([tile(f"{i:02}",t,d,link(route,k,"Explore "+t.lower())) for i,(t,d,route) in enumerate(items,1)]))+section("A traceable research programme","Start with primary sources, then investigate the specific robot and its context.",textp("Robot Compliance develops a structured research corpus linking legal references, standards metadata, research questions and candidate evidence. The open repository preserves versions and limitations so that changes can be traced.")+ext(design.GITHUB,"Explore the open research","btn secondary"),True)
def regulations():
    k="regulations"
    items=[
        ("Machinery legislation","Read the original acts and investigate the relevant product, lifecycle event, transition and applicable requirements.","https://eur-lex.europa.eu/eli/reg/2023/1230/oj","Regulation (EU) 2023/1230"),
        ("Machinery Directive","Consult the directive and its amendments when investigating the historical machinery regime and transition.","https://eur-lex.europa.eu/eli/dir/2006/42/oj","Directive 2006/42/EC"),
        ("Artificial intelligence","Investigate the relationship between AI functions, product safety and other AI-related obligations.","https://eur-lex.europa.eu/eli/reg/2024/1689/oj","Regulation (EU) 2024/1689"),
        ("Cyber resilience","Review the cybersecurity characteristics of connected products and software across their lifecycle.","https://eur-lex.europa.eu/eli/reg/2024/2847/oj","Regulation (EU) 2024/2847"),
        ("Product liability","Explore responsibility, evidence and the applicable legal framework for defective products.","https://eur-lex.europa.eu/eli/dir/2024/2853/oj","Directive (EU) 2024/2853"),
        ("Official updates","Check amendments, corrigenda, implementing acts and dates before relying on an original text.","https://eur-lex.europa.eu/","EUR-Lex")]
    return head(k,"Explore European robotics regulations","Use official sources to orient your research. Applicability depends on the specific product and circumstances, not the word robot alone.")+section("Primary legislative references","Links to official original texts; consult the current consolidated versions and applicable national measures separately.",directory(k,items))+section("Questions before assessment","",textp("Describe the supplied product, intended use and foreseeable misuse. Identify the manufacturer and other parties, the relevant placing or service event, and later changes. A qualified review must determine which legal instruments and requirements apply.")+link("navigator",k,"Prepare your review","btn"),True)
def standards():
    k="standards"
    fam=[("Risk assessment","Hazard identification, risk estimation and reduction."),("Industrial robots","Robot design, robot systems and integration."),("Service robots","Interaction, intended environments and service operation."),("Mobility and stability","Travel, loads, physical stability and the operating environment."),("Functional safety","Safety-related control functions and their validation."),("Cybersecurity and AI","Integrity, software changes, interfaces and data lifecycle.")]
    refs=[("ISO catalogue","Search international standards and check exact editions and publication status.","https://www.iso.org/standards.html","ISO standards"),("IEC catalogue","Find electrotechnical and control-system standards.","https://webstore.iec.ch/","IEC Webstore"),("European standards","Explore European standardisation and technical committees.","https://www.cencenelec.eu/","CEN-CENELEC"),("Official references","Consult the Commission's harmonised-standards information and verify the actual published act.","https://single-market-economy.ec.europa.eu/single-market/european-standards/harmonised-standards_en","European Commission"),("Official Journal","Check exact decision, edition, restrictions and relevant dates.","https://eur-lex.europa.eu/","EUR-Lex")]
    return head(k,"Technical standards in context","A standard family, a published edition, European adoption and an official citation are distinct research objects.")+section("Research collections","Starting points, not a determination that a standard applies.",cards([tile(f"{i:02}",t,d) for i,(t,d) in enumerate(fam,1)]))+section("Where to check references","Consult publisher metadata and official publications; obtain the actual standard through its lawful distribution channel.",directory(k,refs),True)+section("Edition and evidence","",textp("When investigating a standard, record its precise designation, amendments and source date. Check the actual scope and any restrictions before using it as part of a product-specific review. A catalogue listing alone does not demonstrate product conformity.")+ext(design.GITHUB+"/tree/main/research/standards","Explore standards research","btn secondary"))
def humanoids():
    k="humanoids"
    cases=[("Hospitality and public spaces","Guests, staff, access, proximity, movement, communication and foreseeable misuse."),("Industrial environments","Tools, payloads, other machines, integration, workers and physical constraints."),("Laboratory research","Experimental boundaries, supervised activity and the distinction between laboratory and operational use."),("Adaptation and updates","Changes in behaviour, hardware, software, environment or configuration and the evidence they may affect.")]
    return head(k,"Humanoids: same form, different contexts","Our humanoid research starts from the intended task and physical environment, not from appearance or marketing categories.")+section("Contexts to investigate","These examples are research starting points, not legal classifications.",cards([tile(f"{i:02}",t,d) for i,(t,d) in enumerate(cases,1)]))+section("Design questions","",textp("What happens when the robot loses its balance, encounters an unexpected person or receives an inconsistent observation? Who owns the configuration and evaluates changes? Which protective functions must be independent of higher-level cognition? These questions need product-specific engineering review and evidence.")+link("navigator",k,"Prepare your review","btn"),True)
def research():
    k="research"
    items=[("Source custody","Versioned reference materials, precise source locators, corrections and limitations.",design.GITHUB+"/tree/main/research","Research corpus"),("Knowledge graph","Explicit relationships between research records with documentary provenance. No automatic conformity inference.",design.GITHUB+"/tree/main/research/knowledge","Knowledge research"),("Technical standards","Edition and official-reference research separated from product evidence.",design.GITHUB+"/tree/main/research/standards","Standards research"),("Regulatory monitoring","Source observations and candidate changes to investigate; access failures are reported separately.",design.GITHUB+"/tree/main/research/monitoring","Monitoring method")]
    return head(k,"Open, traceable research","The programme investigates ways to make robotics regulatory research understandable, reproducible and responsive to change.")+section("Research methods","The repository contains working research, not reviewed compliance guidance.",directory(k,items))+section("Editorial approach","",textp("We distinguish primary sources, interpretations, hypotheses and synthetic examples. Research records remain separate from editorial publications. Substantive normative and engineering conclusions require source review and appropriate specialist assessment.")+ext(design.GITHUB,"Visit the research repository","btn secondary"),True)
def navigator():
    k="navigator"
    tasks=[("Describe the product","Document the physical configuration, intended use, environment, users and foreseeable misuse."),("Establish the lifecycle context","Record the relevant market or service event, roles, dates and any subsequent changes."),("Identify open safety questions","Describe hazards to investigate, protective functions, failures and relevant evidence needs."),("Organise documentation","Collect available technical records and precise references; keep unknown or unverified material explicit."),("Prepare for qualified review","Bring the product context, sources and evidence to appropriate legal and engineering specialists.")]
    return head(k,"Prepare a robot compliance review","Start from your robot and its intended use. This page outlines information to prepare before a product-specific review.")+section("Preparation checklist","Use these research questions to organise your own notes; they are not an exhaustive assessment.",cards([tile(f"{i:02}",t,d) for i,(t,d) in enumerate(tasks,1)]))+section("Interactive research tool","",callout("Navigator in development","The interactive workspace is being prepared for public use. This first website release provides an informational preparation guide; no interactive assessment or saved project is available here.")+link("research",k,"Explore the research programme","btn secondary"),True)
def about():
    k="about"
    return head(k,"About Robot Compliance","An independent research initiative exploring European robotics regulation, technical standards and safety. Not an EU authority, notified body or certification provider.")+section("Our method","",textp("The project develops versioned documentary research. Original sources, candidate interpretations and hypothetical scenarios are kept distinct. We aim to support informed research questions, not to provide legal decisions or certify products.")+ext(design.GITHUB,"Open research repository","btn secondary"))+section("Related research context","",textp("The personal research atlas of Pasquale Ranieri (Paky) places robotics governance in the broader context of responsible technology. This reference is contextual, not a statement of individual authorship, legal advice or conformity.")+ext("https://paky.dev/projects/robot-compliance/","European Robot Compliance on paky.dev","btn secondary"))+section("Scope, data and feedback","",cards([tile("01","Research limitations","This website is informational. A reference, publication or research result does not establish product conformity or permission to operate."),tile("02","Website data handling","This release contains no accounts, forms, application analytics or interactive workspace storage. Hosting and delivery may involve technical request logs. External websites apply their own terms and privacy policies."),tile("03","Feedback and corrections","Report research issues through the public repository. Do not include confidential product information or personal data in a public issue.",ext(design.GITHUB+"/issues","Research feedback")),tile("04","Design attribution","Independent adaptation of the Sirio design reference. The repository records source design tokens, typography and attribution.",ext(design.GITHUB+"/blob/main/DESIGN.md","Design reference"))]),True)

def document(k,body):
    is_page=k in P
    title=P[k]["title"]+" | Robot Compliance" if is_page and k!="home" else "Robot Compliance — European robotics research" if is_page else "Page not found | Robot Compliance"
    desc=P[k]["description"] if is_page else "Page not found."
    canonical=BASE+design.href(k,k,M) if is_page else None
    tags='<meta name="description" content="'+e(desc)+'"><meta name="robots" content="'+("index,follow" if is_page else "noindex,nofollow")+'">'
    if canonical:
        tags+='<link rel="canonical" href="'+e(canonical)+'"><meta property="og:type" content="website"><meta property="og:site_name" content="Robot Compliance"><meta property="og:title" content="'+e(title)+'"><meta property="og:description" content="'+e(desc)+'"><meta property="og:url" content="'+e(canonical)+'">'
    return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+tags+'<link rel="icon" href="/favicon.svg" type="image/svg+xml"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src \'self\'; font-src data:; connect-src \'none\'; base-uri \'none\'; form-action \'none\'"><title>'+e(title)+'</title><style>'+design.CSS+'</style></head><body data-portal="public-foundation">'+design.header(k,M)+'<main id="main-content" class="portal-main">'+body+'</main>'+design.footer(k,M)+'</body></html>\n'

def generate(out):
    out.mkdir(parents=True,exist_ok=False)
    bodies={k:fn() for k,fn in [("home",home),("regulations",regulations),("standards",standards),("humanoids",humanoids),("research",research),("navigator",navigator),("about",about)]}
    if set(bodies)!=set(P):raise ValueError("release pages")
    for k,body in bodies.items():
        name="index.html" if k=="home" else k+".html"
        (out/name).write_text(document(k,body),encoding="utf-8")
    (out/"404.html").write_text(document("404",head("home","Page not found","The requested page is not part of this website.")+section("Return to the portal","",link("home","404","Home","btn"))),encoding="utf-8")
    (out/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
    sitemap=ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in C["released_paths"]:
        ET.SubElement(ET.SubElement(sitemap,"url"),"loc").text=BASE+path
    ET.ElementTree(sitemap).write(out/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (out/"favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><path fill="#00368f" d="M0 0h40v40H0z"/><path d="M5 5h30v30H5zM10 28V12h9l7 8-7 8M19 12h10M26 20h4M19 28h10" stroke="#fff" fill="none" stroke-width="2"/><path d="M30 7v5h5" stroke="#18cee7" fill="none" stroke-width="2"/></svg>\n',encoding="utf-8")
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}
    print("RC-PUBLIC",json.dumps({"version":C["version"],"pages":len(P),"files":files,"interactive_navigator":"NOT_PUBLIC","cms":"NOT_ADMITTED"},sort_keys=True))
    return files

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args();generate(a.out)
