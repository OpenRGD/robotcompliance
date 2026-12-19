#!/usr/bin/env python3
"""Contextual linking candidate on exact GEO v0.6.2 output."""
import argparse
import json
from pathlib import Path
from geo_build import generate as geo_generate
from topical_links import apply
def generate(out,release_shape=False):
    if out.name=="rc-public":raise ValueError("reserved production output; release qualification pending")
    geo_generate(out,release=release_shape)
    print("RC-012A.5",json.dumps(apply(out),sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release-shape",action="store_true")
    a=p.parse_args();generate(a.out,a.release_shape)
