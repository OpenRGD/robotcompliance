#!/usr/bin/env python3
"""Read-only validation of the frozen RC-RESEARCH-01A candidate corpus.

Checks byte custody, structural consistency and inherited research-only validators.
Does not establish legal correctness, safety, identity of an author or approval.
"""
from pathlib import Path
import argparse, collections, hashlib, importlib.metadata, json, os, subprocess, sys, tempfile, zipfile
import jsonschema

ROOT = Path(__file__).resolve().parents[1]
MILESTONES = ['RC-002A', 'RC-002B', 'RC-002B.1', 'RC-002B.2', 'RC-002B.3']

def sha(b): return hashlib.sha256(b).hexdigest()
def digest_obj(o): return sha(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
def load(p): return json.loads(p.read_text(encoding='utf-8'))

def verify(root, run_inherited=True):
    report={'scope':'Frozen research custody, structure, synthetic logic only. No legal, safety, independent review or publication approval.', 'checks':[], 'inherited':[], 'environment':{'python':sys.version.split()[0], 'jsonschema':importlib.metadata.version('jsonschema')}}
    def ck(name, result):
        report['checks'].append({'name':name,'passed':bool(result)})
        if not result: raise ValueError(name)
    def local(s):
        p=(root/s).resolve(); ck('path inside repository: '+s,p.is_relative_to(root.resolve())); return p
    cat=load(root/'research/corpus/catalog.json')
    queue=load(root/'research/review/claim-index.json')
    packages=cat['packages']; ck('exact milestone order',[p['milestone'] for p in packages]==MILESTONES)
    archive_set={p.name for p in (root/'research/archive').iterdir() if p.is_file()}
    ck('archive set exact',archive_set=={Path(p['archive']).name for p in packages})
    ck('snapshot set exact',{p.name for p in (root/'research/milestones').iterdir() if p.is_dir()}==set(MILESTONES))
    source_registry=load(local(cat['source_registry'])); schema_file=local(cat['claim_schema']); schema=load(schema_file)
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator.check_schema(load(root/'research/review/receipt.schema.json'))
    validator=jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker())
    claims=[]; origins={}; prior_src=[]; paths=[]; counts={}
    for i,p in enumerate(packages):
        name=p['milestone']; arc=local(p['archive']); view=local(p['snapshot']); paths.append(arc)
        ck(name+' archive SHA-256',sha(arc.read_bytes())==p['archive_sha256'])
        with zipfile.ZipFile(arc) as z:
            names=z.namelist(); ck(name+' safe unique archive member names',len(names)==len(set(names)) and all(n not in ('','.','..') and '/' not in n and '\\' not in n for n in names))
            ck(name+' ZIP CRC',z.testzip() is None)
            ck(name+' exact archive/snapshot/catalog inventory',set(names)==set(p['files'])=={str(f.relative_to(view)) for f in view.rglob('*') if f.is_file()} and len(names)==p['file_count'])
            ck(name+' byte-identical tracked reading view',all(sha(z.read(n))==p['files'][n] and (view/n).read_bytes()==z.read(n) for n in names))
            if 'manifest.sha256.json' in names:
                manifest=json.loads(z.read('manifest.sha256.json'))
                ck(name+' exact internal manifest',set(manifest)==set(names)-{'manifest.sha256.json'} and all(sha(z.read(n))==h for n,h in manifest.items()))
            ck(name+' unchanged claim schema',z.read('research-claim.schema.json')==schema_file.read_bytes())
            src=json.loads(z.read('sources.json')); c=json.loads(z.read(p['claims_file']))
            ck(name+' source lineage and count',src[:len(prior_src)]==prior_src and len(src)==p['source_count'])
            ck(name+' source IDs unique',len({s['id'] for s in src})==len(src))
            ck(name+' claim count and schema',len(c)==p['new_claims'] and all(validator.is_valid(x) for x in c))
            ck(name+' candidate-only claims',all(x['review_state']=='candidate' for x in c))
            ck(name+' contemporaneous source references',all(s['source_id'] in {r['id'] for r in src} for x in c for s in x['sources']))
            for x in c:
                origins[x['id']]=(name,str((view/p['claims_file']).relative_to(root)),x)
            claims.extend(c);prior_src=src;counts[name]=len(c)
    ck('final source registry exact',prior_src==source_registry and len(prior_src)==cat['source_count']==21)
    expected=[f'RC-C-{i:03d}' for i in range(1,92)]
    ck('91 unique, stable sequential claim IDs',[c['id'] for c in claims]==expected and len(claims)==cat['claim_count'])
    q=queue['records']; ck('review index exact IDs',[r['id'] for r in q]==expected)
    ck('review index exact claim content and origin',all((r['milestone'],r['origin'],r['claim_sha256'],r['kind'])==(origins[r['id']][0],origins[r['id']][1],digest_obj(origins[r['id']][2]),origins[r['id']][2]['kind']) for r in q))
    ck('publication hold on every claim',queue['status']=='HOLD_ALL' and queue['approved_count']==0 and all(r['review_state']=='candidate' and r['publication_state']=='HOLD' and r['required_review'] for r in q))
    ck('no review receipts or publication manifest in baseline',not (root/'research/review/receipts').exists() and not (root/'research/publication-manifest.json').exists())
    if run_inherited:
        # Execute only the verified original code in disposable extracts. No --record/build.
        with tempfile.TemporaryDirectory(prefix='rc-custody-') as tmp:
            td=Path(tmp)
            for i,(p,arc) in enumerate(zip(packages,paths)):
                if i==0: continue
                dest=td/p['milestone']; dest.mkdir()
                with zipfile.ZipFile(arc) as z:z.extractall(dest)
                args=[str(x) for x in paths[:i]] if i<4 else [str(paths[0].parent)]
                proc=subprocess.run([sys.executable,str(dest/'validate.py'),*args],cwd=dest,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=60)
                ck(p['milestone']+' original validator exit 0',proc.returncode==0)
                try:
                    r=json.loads(proc.stdout)
                    summary=r.get('summary',r)
                    metrics={k:v for k,v in summary.items() if isinstance(v,(int,str,bool)) and k not in ('scope',)}
                except json.JSONDecodeError:metrics={'message':proc.stdout.strip()}
                report['inherited'].append({'milestone':p['milestone'],'exit_code':proc.returncode,'metrics':metrics,'stdout_sha256':sha(proc.stdout.encode())})
    report['inventory']={'packages':len(packages),'snapshot_files':sum(p['file_count'] for p in packages),'claims':len(claims),'sources':len(source_registry),'claim_kinds':dict(collections.Counter(c['kind'] for c in claims)),'claims_by_milestone':counts,'approved':0}
    report['passed']=sum(c['passed'] for c in report['checks']);report['total']=len(report['checks']);report['status']='PASS'; return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--json',action='store_true',help='Print full JSON report to stdout');args=parser.parse_args()
    try:r=verify(ROOT)
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:print('FAIL: '+str(exc),file=sys.stderr);return 1
    if args.json:print(json.dumps(r,indent=2))
    else:
        print(f"PASS: {r['passed']}/{r['total']} custody checks; {len(r['inherited'])}/4 inherited validators; {r['inventory']['claims']} candidate claims; 0 approvals.")
        for p in r['inherited']:print(p['milestone'],p['metrics'])
    return 0
if __name__=='__main__':raise SystemExit(main())
