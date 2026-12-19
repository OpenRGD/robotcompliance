#!/usr/bin/env python3
"""Static GEO discovery preview or explicit v0.6.2 release."""
import argparse
import json
from pathlib import Path
from build import generate as semantic_generate
from geo import apply
def generate(out,release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    semantic_generate(out,release=release)
    result=apply(out,release)
    result["mode"]="PUBLIC_GEO_V0.6.2" if release else "PREVIEW_ONLY"
    print("RC-012A.4A",json.dumps(result,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,a.release)
