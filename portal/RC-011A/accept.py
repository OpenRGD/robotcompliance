from pathlib import Path
import sys
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit
root=Path(sys.argv[1]);old=Path(sys.argv[2])
slugs=["industrial-robots","autonomous-mobile-robots","humanoid-robots","service-robots","research-robots"]
checks=0
def ck(v,label):
    global checks
    if not v:raise AssertionError(label)
    checks+=1
class Links(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.add(a["id"])
        if tag=="a" and "href" in a:self.links.append(a["href"])
def parse(p):
    x=Links();x.feed(p.read_text(encoding="utf-8"));return x
ck(not (root/"sitemap.xml").exists(),"no sitemap")
ck({p.name for p in (root/"profiles").iterdir()}=={s+".html" for s in slugs},"five profiles")
for p in old.iterdir():
    if p.is_file() and p.suffix!=".html":ck(p.read_bytes()==(root/p.name).read_bytes(),p.name+" unchanged")
for p in root.rglob("*.html"):
    h=p.read_text(encoding="utf-8")
    ck('content="noindex,nofollow"' in h,"noindex "+str(p))
    ck('href="/profiles"' in h,"navigation "+str(p))
for s in slugs:
    p=root/"profiles"/(s+".html");h=p.read_text(encoding="utf-8")
    ck('href="https://robotcompliance.eu/profiles/'+s+'"' in h,"canonical")
    ck(all(x not in h for x in ("RC-C-","RC-STD-","RC-OJ-","graph_sha256")),"no internal data")
    ck("<script" not in h,"static page")
    a=parse(p)
    ck(all(x in a.links for x in ("/navigator","/monitor","/regulations","/profiles")),"next steps")
    refs=[x for x in a.links if x.startswith("/standards#")]
    ck(len(refs)>=4 and all(urlsplit(x).fragment in parse(root/"standards.html").ids for x in refs),"catalogue anchors")
print("RC-011A-ACCEPTANCE",checks,"PASS")
