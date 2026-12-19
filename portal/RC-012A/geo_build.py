#!/usr/bin/env python3
"""Static GEO discovery projection on the exact semantic build."""
import argparse
import json
from pathlib import Path
from build import generate as semantic_generate
from geo import apply
def generate(out,release_shape=False):
    if out.name=="rc-public":raise ValueError("reserved production output; release qualification pending")
    semantic_generate(out,release=release_shape)
    print("RC-012A.4",json.dumps(apply(out,release_shape),sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release-shape",action="store_true")
    a=p.parse_args();generate(a.out,a.release_shape)
