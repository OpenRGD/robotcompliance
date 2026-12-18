#!/usr/bin/env python3
"""Build the bounded documentary catalogue, offline preview or explicit v0.2 release."""
from argparse import ArgumentParser
import importlib.util
from pathlib import Path
import json
import hashlib
from projection import project, DOMAINS, LIFECYCLE, RELATION, KINDS, SNAPSHOT, MD_URL, MR_URL

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("public_foundation", HERE.parent / "RC-007A.2" / "build.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
e, ext, section = base.e, base.ext, base.section
EVIDENCE = {"exact": "Exact edition in dated MD snapshot", "partial": "Partial MD reference set", "not_included": "No MD reference included"}
MR_ANNOUNCEMENT = "https://single-market-economy.ec.europa.eu/news/commission-adopts-list-harmonised-standards-simplify-compliance-and-reduce-costs-machinery-2026-12-17_en"

def select(label, key, values):
    return '<div><label for="'+key+'">'+e(label)+'</label><select id="'+key+'"><option value="">All</option>'+''.join('<option value="'+e(k)+'">'+e(v)+'</option>' for k,v in values.items())+'</select></div>'

def entry(r):
    refs = r["references"]
    details = '<p>Machinery Directive 2006/42/EC · Decision (EU) 2023/1586 · consolidated snapshot '+SNAPSHOT+'.</p>'
    if refs:
        details += '<ul>'+''.join('<li><strong>'+e(x["reference"])+'</strong><br>'+e(RELATION[x["relationship"]])+' · '+e(x["locator"])+'</li>' for x in refs)+'</ul>'+ext(MD_URL,"Open the dated decision text")
        details += '<p class="rc-meta">The consolidated text is a documentation aid. Consult authentic acts, restrictions and applicable dates. Decision (EU) 2026/2015 repeals Decision 2023/1586 from 20 January 2027. Earlier editions and partial sets are listed separately.</p>'
    else:
        details = '<p>No MD reference is included for this edition in this selected catalogue. Consult the '+ext(MD_URL,"dated decision text")+' and official sources for a complete investigation.</p>'
    details += '<p>Machinery Regulation (EU) 2023/1230: no individual reference verified in this catalogue. '+ext(MR_URL,"Commission updates")+'</p>'
    month = ' · '+e(r["publication_month"]) if r["publication_month"] else ""
    return ('<article class="rc-entry" id="'+e(r["slug"])+'" data-topic="'+e(r["domain"])+'" data-lifecycle="'+e(r["lifecycle"])+'" data-evidence="'+e(r["md_evidence"])+'">'
            '<div class="rc-entry-top"><div><p class="rc-meta">'+e(DOMAINS[r["domain"]])+'</p><h3>'+e(r["designation"])+'</h3></div><span class="rc-stage">'+e(LIFECYCLE[r["lifecycle"]])+'</span></div>'
            '<p>'+e(r["topic"])+'</p><p class="rc-meta">'+e(r["issuer"])+' · '+e(KINDS[r["kind"]])+month+' · catalogue observation '+e(r["observed_on"])+'</p>'
            '<p>'+ext(r["publisher_url"],"Publisher reference")+'</p>'
            '<details><summary>'+e(EVIDENCE[r["md_evidence"]])+'</summary>'+details+'</details></article>')

def standards(data):
    filters = ('<div class="rc-filters" id="rc-filters" hidden><div><label for="rc-query">Search reference or topic</label><input id="rc-query" type="search" maxlength="160" placeholder="e.g. 10218 or service robots"></div>'
               +select("Topic","rc-topic",{k:v for k,v in DOMAINS.items() if any(r["domain"]==k for r in data)})
               +select("Publisher lifecycle","rc-lifecycle",LIFECYCLE)
               +select("EU reference evidence","rc-evidence",EVIDENCE)
               +'<button class="btn secondary" type="button" id="rc-reset">Reset filters</button></div>')
    return (base.head("standards","Standards explorer","Browse selected editions, projects and European reference evidence.")
            +section("Technical standards catalogue","Selected documentary records · December 2026 edition.",'<p class="catalogue-note">Publisher catalogue observations are dated. Consult the original sources for current status and applicable legal requirements. The consolidated Directive list is a documentation aid; Decision (EU) 2026/2015 provides for its repeal from 20 January 2027. No standards text is reproduced.</p>'
            +filters+'<p id="rc-count" role="status" aria-live="polite" hidden></p><p id="rc-empty" hidden>No matching references. Change or reset the filters.</p>'
            +'<div id="rc-results">'+''.join(entry(r) for r in data)+'</div>')
            +section("European reference updates","",'<p>The Commission reports adoption of a Machinery Regulation standards decision on 16 December 2026, with Official Journal publication planned for 31 December 2026. The announcement does not verify individual citations.</p><p>'+ext(MR_ANNOUNCEMENT,"Commission announcement, 17 December 2026")+'</p><p>'+base.link("regulations","standards","Explore the regulatory catalogue","btn secondary")+'</p>',True))

def regulations():
    records = [
        ("Regulation (EU) 2023/1230","Machinery","https://eur-lex.europa.eu/eli/reg/2023/1230/oj"),
        ("Directive 2006/42/EC","Machinery Directive","https://eur-lex.europa.eu/eli/dir/2006/42/oj"),
        ("Regulation (EU) 2024/1689","Artificial intelligence","https://eur-lex.europa.eu/eli/reg/2024/1689/oj"),
        ("Regulation (EU) 2024/2847","Cyber resilience","https://eur-lex.europa.eu/eli/reg/2024/2847/oj"),
        ("Directive (EU) 2024/2853","Product liability","https://eur-lex.europa.eu/eli/dir/2024/2853/oj"),
    ]
    acts = '<div class="rc-reglist">'+''.join('<article><h3>'+e(ref)+'</h3><p>'+e(topic)+'</p>'+ext(url,"Original act on EUR-Lex")+'</article>' for ref,topic,url in records)+'</div>'
    decisions = '<div class="rc-reglist"><article><h3>Decision (EU) 2023/1586</h3><p>Machinery Directive reference list · selected consolidated snapshot '+SNAPSHOT+'</p>'+ext(MD_URL,"Dated consolidation")+' · '+ext("https://eur-lex.europa.eu/eli/dec_impl/2023/1586/oj","Original decision")+'</article><article><h3>Decision (EU) 2026/2015</h3><p>Amending decision; Article 2 repeals Decision 2023/1586 from 20 January 2027.</p>'+ext("https://eur-lex.europa.eu/eli/dec_impl/2026/2015/oj","Official decision")+'</article><article><h3>Machinery Regulation standards list</h3><p>Official Journal publication announced for 31 December 2026; no individual reference verified here.</p>'+ext(MR_URL,"Commission information")+'</article></div>'
    return (base.head("regulations","European regulatory catalogue","Explore primary legislative sources and selected standards reference decisions.")
            +section("Legislative instruments","Original acts. Check current consolidated texts, subsequent changes and the specific product context.",acts)
            +section("Standards reference decisions","Dated documentary references.",decisions+'<p>'+base.link("standards","regulations","Open standards explorer","btn")+'</p>',True)
            +section("Further research","",'<p>'+ext("https://eur-lex.europa.eu/","EUR-Lex")+' · '+base.link("navigator","regulations","Prepare your review")+'</p>'))

def generate(out, release=False):
    if out.name == "rc-public" and not release:
        raise ValueError("reserved production output")
    data = project()
    base.generate(out)
    if release:
        base.P["standards"].update(title="Robotics standards explorer", description="Search selected robotics standard editions, lifecycle observations and dated European Machinery Directive references with links to official sources.")
        base.P["regulations"].update(title="European robotics regulatory catalogue", description="Explore original EU legislative instruments and dated machinery standards reference decisions.")
    css = (HERE / "catalogue.css").read_text(encoding="utf-8")
    for route, body in (("standards",standards(data)),("regulations",regulations())):
        page = base.document(route,body).replace("</style>",css+"\n</style>",1)
        if route == "standards":
            page = page.replace("connect-src 'none';","connect-src 'none'; script-src 'self';",1)
            page = page.replace("</body>",'<script src="/catalogue.js" defer></script></body>',1)
        (out/(route+".html")).write_text(page,encoding="utf-8")
    for page in out.glob("*.html"):
        body = page.read_text(encoding="utf-8")
        if not release:
            body = body.replace('content="index,follow"','content="noindex,nofollow"')
        body = body.replace('data-portal="public-foundation"', 'data-portal="catalogue-v0.2"' if release else 'data-portal="catalogue-preview"')
        page.write_text(body,encoding="utf-8")
    (out/"catalogue.js").write_bytes((HERE/"catalogue.js").read_bytes())
    if not release:
        (out/"robots.txt").write_text("User-agent: *\nDisallow: /\n",encoding="utf-8")
        (out/"sitemap.xml").unlink()
    files = {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}
    print("RC-008A",json.dumps({"mode":"PUBLIC_DOCUMENTARY_V0.2" if release else "PREVIEW_ONLY","editions":len(data),"md_rows":sum(len(r["references"]) for r in data),"mr_rows":0,"files":files},sort_keys=True))

if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--release", action="store_true")
    args = p.parse_args()
    generate(args.out, release=args.release)
