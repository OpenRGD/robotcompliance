#!/usr/bin/env python3
"""Deliberate tampering tests on temporary copies only; never modify originals."""
from pathlib import Path
import json, shutil, tempfile
from verify_custody import ROOT,verify

def trial(name,mutate,expected):
    with tempfile.TemporaryDirectory(prefix='rc-negative-') as tmp:
        root=Path(tmp);shutil.copytree(ROOT/'research',root/'research');mutate(root)
        try:verify(root,run_inherited=False)
        except ValueError as exc:
            if expected not in str(exc):raise AssertionError(f'{name}: wrong rejection: {exc}') from exc
            print(f'PASS: {name}');return
        raise AssertionError(f'{name}: mutation accepted')

def corrupt_zip(r):
    p=r/'research/archive/RC-002A-research-foundation.zip';p.write_bytes(p.read_bytes()+b'changed')
def corrupt_view(r):
    p=r/'research/milestones/RC-002A/README.md';p.write_bytes(p.read_bytes()+b'changed')
def extra_file(r):
    (r/'research/milestones/RC-002A/extra.txt').write_text('unexpected')
def mutate_index(r,key,value):
    p=r/'research/review/claim-index.json';x=json.loads(p.read_text());x['records'][0][key]=value;p.write_text(json.dumps(x))

if __name__=='__main__':
    trial('archive changed',corrupt_zip,'archive SHA-256')
    trial('snapshot changed',corrupt_view,'byte-identical')
    trial('untracked source injected',extra_file,'exact archive/snapshot/catalog inventory')
    trial('claim ID duplicated',lambda r:mutate_index(r,'id','RC-C-002'),'review index exact IDs')
    trial('claim digest substituted',lambda r:mutate_index(r,'claim_sha256','0'*64),'exact claim content and origin')
    trial('unapproved claim published',lambda r:mutate_index(r,'publication_state','APPROVED'),'publication hold')
    print('PASS: 6/6 negative custody tests')
