#!/usr/bin/env python3
"""Discovery presentation over existing public pages; no second content store."""
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from semantic import BASE,HOME,ROUTES,path_for,parse,load_profiles,need

# Reference: Italia Robotica lib/site/discovery-policy.mjs
# commit 9c84dc299320e9aa2a52cf40b8066649ba873c7a, blob e51c4ad75f67e2293aa821de403fee1a422b2636.
# RC is a static public-only site, without the institutional API/auth routes.
SEARCH_AGENTS=("Googlebot","bingbot","OAI-SearchBot","ChatGPT-User","Claude-SearchBot","Claude-User","PerplexityBot","Perplexity-User")
PUBLIC_ROBOTS="User-agent: *\nAllow: /\nSitemap: "+BASE+"/sitemap.xml\n"
PREVIEW_ROBOTS="User-agent: *\nDisallow: /\n"
GROUPS=(
    ("Core pages",("/", "/regulations","/standards","/monitor","/navigator")),
    ("Robot application profiles",tuple(r for r in ROUTES if r=="/profiles" or r.startswith("/profiles/"))),
    ("Research and scope",("/humanoids","/research","/about")),
)
GUIDE_TITLE="Citing this resource"
GUIDE_LEAD="Use the canonical page and the precise reference or section relevant to your question."
GUIDE_ITEMS=(
    "For legislation, cite the original act, article, applicable version and date; check amendments and transition provisions.",
    "For technical standards, record the exact designation, edition, publisher and observed date. Publisher publication and an Official Journal citation are different observations.",
    "For the regulatory timeline, distinguish an announced event from an authenticated act and a technical source-access observation.",
    "For research, distinguish documentary references, candidate interpretations and synthetic results. Public repository records are not automatically reviewed portal publications.",
    "For preparation checklists and dossiers, treat user entries as self-reported information. A qualified review determines applicable requirements and conformity."
)
def robots(text,release_shape):
    expected=PUBLIC_ROBOTS if release_shape else PREVIEW_ROBOTS
    need(text==expected,"robots baseline drift: reconcile policy with shared owner")
    if not release_shape:return text
    # The wildcard group and effective permissions stay unchanged.
    return text+"\n# Search and user-directed retrieval\n"+"".join("User-agent: "+agent+"\n" for agent in SEARCH_AGENTS)+"Allow: /\n"
def inline(value):
    need(type(value) is str and bool(value.strip()),"empty discovery metadata")
    s=" ".join(value.split())
    need(len(s)<=1000 and not any(ord(c)<32 or ord(c)==127 for c in s),"invalid metadata")
    return "".join(chr(92)+c if c in (chr(92)+"[]<>"+chr(96)+"*_") else c for c in s)
def canonical_pages(out,release_shape):
    docs={route:parse((out/path_for(route)).read_text(encoding="utf-8")) for route in ROUTES}
    expected={BASE+r for r in ROUTES}
    actual={BASE+("/" if f.relative_to(out).as_posix()=="index.html" else "/"+f.relative_to(out).as_posix().removesuffix(".html")) for f in out.rglob("*.html") if f.relative_to(out).as_posix()!="404.html"}
    need(actual==expected,"public HTML inventory drift")
    if release_shape:
        root=ET.parse(out/"sitemap.xml").getroot()
        locs=[x.text for x in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        need(len(locs)==len(expected) and set(locs)==expected,"canonical sitemap drift")
    else:need(not (out/"sitemap.xml").exists(),"preview sitemap")
    for route,p in docs.items():
        need(p.canon==[BASE+route],"canonical "+route)
        need(p.meta.get("robots")==["index,follow" if release_shape else "noindex,nofollow"],"robots meta "+route)
        need(len(p.meta.get("description",[]))==1,"description "+route)
        need(len(p.jsonld)==1,"missing semantic graph "+route)
    return docs
def llms(docs):
    need(set(docs)==set(ROUTES),"public page scope")
    order=[r for _,rs in GROUPS for r in rs]
    need(len(order)==len(set(order)) and set(order)==set(ROUTES),"group coverage")
    lines=["# Robot Compliance","","> "+inline(docs["/"].meta["description"][0]),"",
           "Canonical site: "+HOME,"Language: English (en)","Sitemap: "+BASE+"/sitemap.xml","",
           "An independent documentary research resource. It does not provide certification, legal decisions or permission to operate.",""]
    for title,rs in GROUPS:
        lines.extend(["## "+title,""])
        for route in rs:
            p=docs[route]
            need(p.canon==[BASE+route],"noncanonical discovery URL")
            lines.append("- ["+inline(p.name)+"]("+p.canon[0]+"): "+inline(p.meta["description"][0]))
        lines.append("")
    lines.extend(["## Evidence and citation notes","",
                  "Original legislative texts, publisher metadata, dated observations and the project's research material have different evidentiary roles. See the relevant source links and the citation guidance on the research page.",
                  "Only the public page index is included here. The HTML pages remain the authoritative public presentation; this index does not publish manuscripts or establish source rights, conformity or independent review.",""])
    return "\n".join(lines)
def citation_section(model):
    e=model.base.e
    return model.base.section(GUIDE_TITLE,GUIDE_LEAD,'<ul>'+''.join('<li>'+e(x)+'</li>' for x in GUIDE_ITEMS)+'</ul><p>'+model.base.link("standards","research","Standards explorer")+' · '+model.base.link("regulations","research","Regulatory catalogue")+' · '+model.base.link("about","research","Research scope and corrections")+'</p>',True)
def apply(out,release_shape):
    model=load_profiles()
    p=out/"research.html"
    raw=p.read_text(encoding="utf-8")
    need(raw.count("</main>")==1 and GUIDE_TITLE not in raw,"research presentation drift")
    p.write_text(raw.replace("</main>",citation_section(model)+"</main>",1),encoding="utf-8")
    docs=canonical_pages(out,release_shape)
    (out/"robots.txt").write_text(robots((out/"robots.txt").read_text(encoding="utf-8"),release_shape),encoding="utf-8")
    target=out/"llms.txt"
    need(not target.exists(),"discovery output already exists")
    target.write_text(llms(docs),encoding="utf-8")
    return {"pages":len(docs),"search_agents":len(SEARCH_AGENTS) if release_shape else 0,"llms_bytes":target.stat().st_size,"mode":"RELEASE_SHAPE" if release_shape else "PREVIEW_ONLY"}
