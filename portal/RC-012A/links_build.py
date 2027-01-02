#!/usr/bin/env python3
"""Contextual linking preview or explicit v0.6.3 release on exact GEO output."""
import argparse
import json
from pathlib import Path
from geo_build import generate as geo_generate
from topical_links import apply
from semantic import ROUTES,path_for
from runpy import run_path
ROOT=Path(__file__).resolve().parents[2]
def ecosystem_parts():
    helper=run_path(str(ROOT/'scripts/ecosystem_footer.py'))
    return helper['render'](ROOT), '<style data-ecosystem-style="v1">'+helper['CSS']+'</style>'
def add_ecosystem(html):
    nav,style=ecosystem_parts()
    if html.count('</head>')!=1 or 'data-ecosystem-revision=' in html or '</footer>' not in html:
        raise ValueError('Unexpected public footer template')
    before,closing,after=html.rpartition('</footer>')
    return (before+nav+closing+after).replace('</head>',style+'</head>',1)
def generate(out,release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    geo_generate(out,release=release)
    result=apply(out)
    for route in ROUTES:
        path=out/path_for(route)
        path.write_text(add_ecosystem(path.read_text(encoding='utf-8')),encoding='utf-8')
    print('RC_CANONICAL_FOOTER PASS pages='+str(len(ROUTES)))
    result["mode"]="PUBLIC_TOPICAL_V0.6.3" if release else "PREVIEW_ONLY"
    print("RC-012A.5A",json.dumps(result,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,a.release)
