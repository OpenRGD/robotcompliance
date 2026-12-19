#!/usr/bin/env python3
"""Build a semantic candidate on v0.6; keep the production entrypoint unchanged."""
from argparse import ArgumentParser
from pathlib import Path
from semantic import load_profiles,apply
def generate(out,release_shape=False):
    if out.name=="rc-public":raise ValueError("reserved production output; release admission pending")
    model=load_profiles()
    model.generate(out,release=release_shape)
    graphs=apply(out,model)
    print("RC-012A.3",len(graphs),"pages",sum(len(g["@graph"]) for g in graphs.values()),"top-level node occurrences","RELEASE_SHAPE" if release_shape else "PREVIEW_ONLY")
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release-shape",action="store_true")
    a=p.parse_args();generate(a.out,a.release_shape)
