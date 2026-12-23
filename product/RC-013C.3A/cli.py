#!/usr/bin/env python3
"""Local import of an explicitly supplied report into a new private result file."""
import argparse
import json
from pathlib import Path
import adapter as A

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("workspace","report","binding","out"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    binding=A.E.parse_raw(A.E.read_bounded(args.binding,A.E.MAX_BYTES))
    A.need(A.E.exact(binding,A.BINDING_FIELDS),"SIM_BINDING_INVALID")
    workspace=A.E.read_bounded(args.workspace,A.P.MAX_WORKSPACE)
    raw=A.E.read_bounded(args.report,A.MAX_REPORT)
    result=A.project_report(workspace,binding["scope"],binding["request"],raw,expected_binding=binding)
    with args.out.open("xb") as f:f.write(A.P.canonical(result))
    print(json.dumps({"state":"local_projection_created","intake_state":"not_admitted","simulation_reproduction":"not_executed",
                      "passport_digest":result["passport"]["passport_digest"]}))

if __name__=="__main__":
    try:main()
    except A.E.EvidenceError as exc:raise SystemExit(str(exc))
