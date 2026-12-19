#!/usr/bin/env python3
"""Contextual linking preview or explicit v0.6.3 release on exact GEO output."""
import argparse
import json
from pathlib import Path
from geo_build import generate as geo_generate
from topical_links import apply
def generate(out,release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    geo_generate(out,release=release)
    result=apply(out)
    result["mode"]="PUBLIC_TOPICAL_V0.6.3" if release else "PREVIEW_ONLY"
    print("RC-012A.5A",json.dumps(result,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,a.release)
