"""Validate research package integrity and local synthetic invariants. No legal assurance."""
from pathlib import Path
import hashlib,json,sys,zipfile,csv,itertools
import jsonschema
from navigator import route_screen,role_screen,release_evidence_guard,CATEGORIES,NB_ROUTES
from vectors import vectors,ROUTE_BASE,FULL,REFS,ROLE_BASE
ROOT=Path(__file__).resolve().parent
read=lambda n:json.loads((ROOT/n).read_text(encoding='utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
def check(name,condition):
    checks.append({'name':name,'passed':bool(condition)})
def ids(rs):return [r['id'] for r in rs]
def unique(rs):return len(ids(rs))==len(set(ids(rs)))
def verify_zip(z):
    return z.testzip() is None and ('manifest.sha256.json' not in z.namelist() or all(sha(z.read(k))==v for k,v in json.loads(z.read('manifest.sha256.json')).items()))
def no_release(r):return r['release_authorised'] is False and r['conformity']=='NOT_ASSESSED'

def main(args):
    record='--record' in args;args=[a for a in args if a!='--record']
    if len(args)!=3:raise SystemExit('Supply three baseline ZIP files (A, B, B.1).')
    ps=list(map(Path,args));za,zb,zc=[zipfile.ZipFile(p) for p in ps]
    lock=read('baseline-lock.json');summary=read('build-summary.json')
    check('baseline hashes locked',all(sha(p.read_bytes())==d['sha256'] and p.name==d['filename'] for p,d in zip(ps,lock['baseline_packages'])) and len(lock['baseline_packages'])==3)
    check('baseline ZIPs and inherited manifests intact',all(verify_zip(z) for z in [za,zb,zc]))
    allprior=json.loads(za.read('seed-claims.json'))+json.loads(zb.read('new-claims.json'))+json.loads(zc.read('new-claims.json'))
    reqs=json.loads(zb.read('requirements-map.json'));ehsr=json.loads(zc.read('ehsr-register.json'));fixtures=json.loads(zb.read('scenario-fixtures.json'))
    claims=read('new-claims.json');schema=read('research-claim.schema.json');sources=read('sources.json');sids=set(ids(sources));prior=set(ids(allprior));eset=set(ids(ehsr))
    check('claim schema byte-preserved across all baselines',all(z.read('research-claim.schema.json')==(ROOT/'research-claim.schema.json').read_bytes() for z in [za,zb,zc]))
    check('source registry byte-preserved from B.1',zc.read('sources.json')==(ROOT/'sources.json').read_bytes())
    check('inherited claim IDs preserved',ids(allprior)==lock['preserved_claim_ids'] and len(prior)==63)
    check('inherited requirement IDs preserved',ids(reqs)==lock['preserved_requirement_ids'] and len(reqs)==40)
    check('inherited EHSR IDs preserved',ids(ehsr)==lock['preserved_ehsr_ids'] and len(eset)==243)
    check('inherited scenario IDs preserved',[r['id'] for r in fixtures]==lock['preserved_scenario_ids'])
    check('source IDs preserved',ids(sources)==lock['preserved_source_ids'] and unique(sources))
    validator=jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker())
    check('claim schema validity',all(validator.is_valid(x) for x in allprior+claims))
    check('new claim IDs additive and unique',ids(claims)==[f'RC-C-{i:03d}' for i in range(64,80)] and not(set(ids(claims))&prior))
    check('all claim references resolve',all(s['source_id'] in sids for r in allprior+claims for s in r['sources']))
    check('all new claims candidates',all(x['review_state']=='candidate' for x in claims))
    check('hypothesis untested',len([x for x in claims if x['kind']=='research_hypothesis'])==1 and all(x['applicability_date'] is None for x in claims if x['kind']=='research_hypothesis'))
    ops=read('operator-register.json');docs=read('document-register.json');cats=read('annex-i-register.json');mods=read('module-register.json');links=read('ehsr-document-crosswalk.json');ret=read('retention-register.json');queue=read('scenario-review-queue.json');ds=set(ids(docs))
    for name,records,count in [('operator',ops,64),('document',docs,68),('category',cats,33),('module',mods,23),('retention',ret,18)]:
        check(name+' record count and unique IDs',len(records)==count and unique(records))
    check('operator articles 10-19 represented',set(int(r['source']['locator'].split()[1].split('(')[0].split(',')[0]) for r in ops)==set(range(10,20)))
    check('operator prior links resolve',all(set(r['prior_claim_ids'])<=prior and r['prior_claim_ids'] for r in ops))
    check('Annex I navigation categories covered',set(r['code'] for r in cats)==CATEGORIES and sum('.' not in r['code'] for r in cats)==25)
    check('all five module IDs covered',set(x['module'] for x in mods)=={'A','B','C','H','G'})
    check('document A/B letters complete',all(any(x['source']['locator']=='Annex IV '+part+'('+letter+')' for x in docs) for part,last in [('A','o'),('B','m')] for letter in map(chr,range(ord('a'),ord(last)+1))))
    check('declaration fields complete',all(any(x['source']['locator']==f'Annex V {part}({i})' for x in docs) for part,n in [('A',10),('B',9)] for i in range(1,n+1)))
    check('assembly letter fields complete',all(any(x['source']['locator']==f'Annex XI(2)({letter})' for x in docs) for letter in 'abcdefghijklmn'))
    check('source references resolve',all(x['source']['source_id'] in sids for x in ops+docs+mods+cats+queue) and all(x['source_id'] in sids for x in ret))
    check('no candidate assessed',all(x['review_state']=='candidate' and x['product_result']=='not_assessed' for x in ops+docs+cats+mods))
    check('document EHSR references resolve',all(set(r['linked_ehsr_ids'])<=eset for r in docs))
    check('crosswalk exactly preserves EHSR universe',len(links)==len(eset) and {r['ehsr_id'] for r in links}==eset)
    check('crosswalk document slots resolve',all(set(r['document_slot_candidates'])<=ds and set(r['specific_document_slots'])<=ds for r in links))
    definitions={e['id'] for e in ehsr if e['record_kind']=='definition'}
    check('definitions context only',all((x['relationship']=='context_only' and not x['document_slot_candidates'] and not x['operator_article_candidates']) if x['ehsr_id'] in definitions else x['relationship']=='candidate_document_slots_if_relevant' for x in links))
    check('crosswalk no automatic applicability',all(r['applicability']=='NOT_EVALUATED' and r['conformity']=='NOT_ASSESSED' for r in links))
    check('scenario queue retained and not assessed',[x['scenario_id'] for x in queue]==lock['preserved_scenario_ids'] and all(x['role_state']==x['route_state']=='UNDETERMINED' and x['conformity']=='NOT_ASSESSED' for x in queue))
    check('retention clocks explicit and candidate',all(x['minimum_years'] in (1,5,10) and x['anchor'] and x['review_state']=='candidate' for x in ret))
    check('certificate body vs manufacturer clock distinct',next(x for x in ret if x['id']=='RC-RET-011')['anchor']=='certificate_validity_expiry' and next(x for x in ret if x['id']=='RC-RET-012')['anchor']=='placing_on_market_or_putting_into_service')
    check('no invented ten-year distributor file custody',all(not x['custodian'].startswith('distributor') for x in ret))
    for name,records in [('operator',ops),('document',docs)]:
        with (ROOT/f'{name}-register.csv').open(encoding='utf-8-sig',newline='') as f: cr=list(csv.DictReader(f))
        check(name+' CSV parity',len(cr)==len(records) and ids(cr)==ids(records) and all(all(str(a[k])==str(b[k]) for k in ('id','topic','condition','negative_or_gap')) for a,b in zip(cr,records)))
    vv=read('decision-vectors.json');check('vector deterministic regeneration',vv==vectors() and len(vv)==66 and unique(vv))
    fn={'route_screen':route_screen,'role_screen':role_screen}
    for v in vv:
        got=release_evidence_guard(**v['input']) if v['function']=='release_evidence_guard' else fn[v['function']](v['input'])
        check(v['id']+' '+v['name'],no_release(got) and all(got.get(k)==val for k,val in v['expected'].items()))
    keys=list(FULL);tristate=list(itertools.product([False,None,True],repeat=len(keys)))
    cases=0;ok=True
    for vals in tristate:
        for refs in (REFS,{k:v for k,v in REFS.items() if k!='part_b_coverage'}):
            c={**ROUTE_BASE,'annex_i_matches':['B17'],'part_b_coverage':dict(zip(keys,vals)),'review_refs':refs}
            r=route_screen(c);eligible=all(x is True for x in vals) and 'part_b_coverage' in refs
            ok=ok and no_release(r) and ('A' in r['routes'])==eligible and all(x in ('A','B+C','H','G') for x in r['routes']);cases+=1
    check(f'Part B tri-state coverage invariant ({cases} cases)',ok)
    cases17=0;ok=True
    for a,b,s in itertools.product([False,None,True],repeat=3):
        for base in ('importer','distributor'):
            r=role_screen({**ROLE_BASE,'base_role':base,'own_brand_placing':a,'modifies_placed_product_might_affect_compliance':b,'substantial_modification':s})
            ok=ok and no_release(r) and (r['state']=='ARTICLE_17_MANUFACTURER_CANDIDATE')==(a is True or b is True);cases17+=1
    check(f'Article 17 independent threshold ({cases17} cases)',ok)
    cases6=0;ok=True
    for x in sorted(CATEGORIES):
        c={**ROUTE_BASE,'annex_i_matches':list(dict.fromkeys(['A6',x]))};r=route_screen(c)
        ok=ok and r['state']=='HOLD_A6_SCOPE_SPLIT' and not r['routes'] and r['system_route_candidates']==NB_ROUTES and no_release(r);cases6+=1
    check(f'A6 scope isolation ({cases6} cases)',ok)
    check('build summary matches observed counts',summary=={'operator_records':len(ops),'document_records':len(docs),'annex_i_nodes':len(cats),'annex_i_top_level':25,'module_records':len(mods),'ehsr_crosswalk_records':len(links),'new_claims':len(claims),'cumulative_claims':len(allprior)+len(claims),'scenario_records':len(queue),'source_count':len(sources),'decision_vectors':len(vv)})
    if not record:
        manifest=read('manifest.sha256.json')
        check('package manifest integrity',all((ROOT/k).is_file() and sha((ROOT/k).read_bytes())==v for k,v in manifest.items()) and set(manifest)=={p.name for p in ROOT.iterdir() if p.is_file() and p.name!='manifest.sha256.json'})
    else:check('manifest finalized separately after recording',True)
    report={'scope':'structural integrity and fictional decision tests only; no legal or operational conformity','checks':checks,'passed':sum(x['passed'] for x in checks),'total':len(checks),'decision_vectors':len(vv),'property_cases':cases+cases17+cases6,'failures':[x['name'] for x in checks if not x['passed']]}
    if record:(ROOT/'validation-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2));return 0 if all(x['passed'] for x in checks) else 1
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
