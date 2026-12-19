#!/usr/bin/env python3
"""Build the bounded semantic preview or explicit v0.6.1 release."""
from argparse import ArgumentParser
from pathlib import Path
from semantic import load_profiles,apply
def generate(out,release=False):
    if out.name=="rc-public" and not release:raise ValueError("reserved production output")
    model=load_profiles()
    model.generate(out,release=release)
    graphs=apply(out,model)
    print("RC-012A.3",len(graphs),"pages",sum(len(g["@graph"]) for g in graphs.values()),"top-level node occurrences","PUBLIC_SEMANTIC_V0.6.1" if release else "PREVIEW_ONLY")
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--release",action="store_true")
    a=p.parse_args();generate(a.out,a.release)
