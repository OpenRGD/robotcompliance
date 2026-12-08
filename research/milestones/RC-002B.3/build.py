from pathlib import Path
import hashlib, json, zipfile, csv, sys
from change_screen import impact
ROOT=Path(__file__).resolve().parent
FILES=['RC-002A-research-foundation.zip','RC-002B-machinery-research.zip','RC-002B.1-ehsr-research.zip','RC-002B.2-economic-operators-conformity.zip']
HASHES=['cc1baa187698721920a9e486eebbb2cb46d60fefd6bd07d31b1353c625819e3b','30098a36f01f6ae26878f841aebd8f2ada7325cfb2c635792ed053dc48522496','5768218ef4ce63304e8a22a8513b187382b453de431ecdb3235297125329baba','fa48a21f5358b4621e5ba9a460083f3960ba6809d4750d1cbeb3a6605f416c77']
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda n:json.loads((ROOT/n).read_text())
def write(n,v): (ROOT/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def load_base(d):
    z=[]
    for name,h in zip(FILES,HASHES):
        p=Path(d)/name
        if sha(p.read_bytes())!=h: raise ValueError(f'Baseline hash differs: {name}')
        z.append(zipfile.ZipFile(p))
    return z

def build(d):
    za,zb,zc,zd=load_base(d)
    prior=sum([json.loads(z.read('seed-claims.json' if i==0 else 'new-claims.json')) for i,z in enumerate([za,zb,zc,zd])],[])
    lock={'baseline_packages':[{'filename':n,'sha256':h} for n,h in zip(FILES,HASHES)],'working_texts':['02023R1230-20260727','02024R1689-20260727'],'preserved_claim_ids':[x['id'] for x in prior],'prior_claims_sha256':sha(json.dumps(prior,sort_keys=True).encode()),'preserved_registers':{}}
    for z,ns in [(zb,['requirements-map.json','scenario-fixtures.json']),(zc,['ehsr-register.json']),(zd,['operator-register.json','document-register.json','module-register.json','retention-register.json','annex-i-register.json'])]:
        for n in ns: lock['preserved_registers'][n]={'sha256':sha(z.read(n)),'ids':[r['id'] for r in json.loads(z.read(n))]}
    write('baseline-lock.json',lock)
    for n in ['sources.json','research-claim.schema.json']:(ROOT/n).write_bytes(zd.read(n))
    claims=[]
    with (ROOT/'legal-register.psv').open() as f:
        for r in csv.DictReader(f,delimiter='|'):
            claims.append({k:r[k] for k in ['id','kind','statement','limitations','applicability_condition']}|{'sources':[{'source_id':r['source_id'],'locator':r['locator']}],'as_of':'2026-12-07','review_state':'candidate','applicability_date':None if r['applicability_date']=='null' else r['applicability_date']})
    write('new-claims.json',claims)
    with (ROOT/'scenarios.psv').open() as f:
        sc=[]
        for r in csv.DictReader(f,delimiter='|'):
            sc.append({k:r[k] for k in ('id','parent','change','review_question')}|{k:r[k].split(',') for k in ('ehsr_ids','document_ids','operator_ids','module_ids')}|{'review_state':'candidate','fictional':True,'conformity':'NOT_ASSESSED'})
    write('change-scenarios.json',sc)
    graph=read('graph-fixture.json'); vectors=read('graph-vectors.json'); evidence={k for k,v in graph['nodes'].items() if v=='evidence'}
    methods={k:{'missed':0,'unnecessary':0,'flags':0} for k in ['direct_edge_only','full_review','transitive']}; rows=[]
    for v in vectors:
        expected=set(v['expected']);changed=set(v['changed']); predictions={'direct_edge_only':{b for a,b in graph['edges'] if a in changed and b in evidence},'full_review':evidence,'transitive':set(impact(graph,v['changed'],inventory_reviewed=True)['affected'])};row={'id':v['id'],'expected':sorted(expected),'methods':{}}
        for m,p in predictions.items():
            c={'missed':len(expected-p),'unnecessary':len(p-expected),'flags':len(p)};row['methods'][m]=c
            for k,val in c.items():methods[m][k]+=val
        rows.append(row)
    incomplete={**graph,'edges':[e for e in graph['edges'] if e!=['perception','stop']]}; hidden=impact(incomplete,['model'],inventory_reviewed=True); safe=impact(incomplete,['model'],inventory_reviewed=False)
    write('experiment-results.json',{'method':'Synthetic pilot; labels authored from same fixture, not independent','cases':len(vectors),'evidence_per_case':len(evidence),'methods':methods,'per_case':rows,'hidden_edge':{'removed':['perception','stop'],'expected':['E-envelope','E-stop'],'false_complete':hidden,'honest_incomplete':safe},'conformity':'NOT_ASSESSED'})
if __name__=='__main__':build(sys.argv[1])
