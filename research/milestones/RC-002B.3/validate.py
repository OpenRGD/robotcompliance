from pathlib import Path
import json,sys,itertools,zipfile,copy
import jsonschema
from build import ROOT,load_base,sha,read,write
from change_screen import machinery,ai_high_risk,ai_change,certificate,impact

def main(base,record=False):
    checks=[]
    def check(n,b):checks.append({'check':n,'passed':bool(b)})
    zs=load_base(base);za,zb,zc,zd=zs;lock=read('baseline-lock.json')
    check('four locked ZIPs opened',len(zs)==4)
    for i,z in enumerate(zs):
        check(f'ZIP {i} CRC integrity',z.testzip() is None)
        if 'manifest.sha256.json' in z.namelist():
            check(f'ZIP {i} embedded manifest',all(sha(z.read(k))==v for k,v in json.loads(z.read('manifest.sha256.json')).items()))
    prior=sum([json.loads(z.read('seed-claims.json' if i==0 else 'new-claims.json')) for i,z in enumerate(zs)],[])
    ids=lambda rs:[r['id'] for r in rs]
    check('79 prior claims exact IDs and canonical digest',ids(prior)==lock['preserved_claim_ids'] and ids(prior)==[f'RC-C-{i:03d}' for i in range(1,80)] and sha(json.dumps(prior,sort_keys=True).encode())==lock['prior_claims_sha256'])
    for n,v in lock['preserved_registers'].items():
        z=next(z for z in zs if n in z.namelist());check('register '+n,sha(z.read(n))==v['sha256'] and ids(json.loads(z.read(n)))==v['ids'])
    claims=read('new-claims.json');schema=read('research-claim.schema.json');sources=read('sources.json');sids=set(ids(sources));validator=jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker())
    check('source bytes preserved',zd.read('sources.json')==(ROOT/'sources.json').read_bytes() and len(sids)==21)
    check('schema bytes preserved across four packages',all(z.read('research-claim.schema.json')==(ROOT/'research-claim.schema.json').read_bytes() for z in zs))
    check('all claim schema valid',all(validator.is_valid(x) for x in prior+claims))
    check('12 new candidate IDs',ids(claims)==[f'RC-C-{i:03d}' for i in range(80,92)] and all(x['review_state']=='candidate' for x in claims))
    check('sources resolve',all(s['source_id'] in sids for r in prior+claims for s in r['sources']))
    sc=read('change-scenarios.json'); check('12 scenarios all six parents',len(sc)==len(set(ids(sc)))==12 and set(x['parent'] for x in sc)==set(lock['preserved_registers']['scenario-fixtures.json']['ids']))
    for s in sc:
        check(s['id']+' links and no product assessment',all(set(s[key])<=set(lock['preserved_registers'][n]['ids']) for key,n in [('ehsr_ids','ehsr-register.json'),('document_ids','document-register.json'),('operator_ids','operator-register.json'),('module_ids','module-register.json')]) and s['fictional'] and s['conformity']=='NOT_ASSESSED')
    # Oracle: interval completions, independent of tri-state implementation.
    def oracle(xs,formula):
        vals={formula(*ys) for ys in itertools.product(*[([False,True] if x is None else [x]) for x in xs])};return 'CANDIDATE_TRIGGER' if vals=={True} else 'TEST_NOT_MET' if vals=={False} else 'HOLD_UNKNOWN'
    domain=[False,True,None]; n=0
    names=['post_market_or_service','unplanned','safety_hazard_new_or_increased','additional_guard_or_device','requires_safety_control_change','additional_stability_or_strength_measure']
    for xs in itertools.product(domain,repeat=6):
        c={'reviewed':True,'regime':'MR_REVIEWED','kind':'machine'}|dict(zip(names,xs));check(f'MR truth table {xs}',machinery(c)==oracle(xs,lambda a,b,c,d,e,f:a and b and c and ((d and e) or f)));n+=1
    for xs in itertools.product(domain,repeat=3):
        check(f'AI high risk {xs}',ai_high_risk({'reviewed':True}|dict(zip(['annex_i_product','ai_is_product_or_safety_component','required_third_party_assessment_qualifying'],xs)))==oracle(xs,lambda a,b,c:a and b and c));n+=1
    for xs in itertools.product(domain,repeat=4):
        c={'reviewed':True,'aia_direct_change_route_reviewed':True}|dict(zip(['post_market_or_service','unplanned_initial_assessment','section2_compliance_affected','assessed_intended_purpose_changed'],xs));check(f'AI modification {xs}',ai_change(c)==oracle(xs,lambda a,b,c,d:a and b and(c or d)));n+=1
    tests=[('regime unknown',machinery({'reviewed':True,'kind':'machine'})=='HOLD_REGIME'),('PCM excluded from screen',machinery({'reviewed':True,'regime':'MR_REVIEWED','kind':'partly_completed'})=='HOLD_PRODUCT_SCOPE'),('review required',machinery({'regime':'MR_REVIEWED','kind':'machine'})=='HOLD_REVIEW'),('AI scope cannot be inferred',ai_change({'reviewed':True})=='HOLD_AI_SCOPE'),('AI learning conflict',ai_change({'reviewed':True,'aia_direct_change_route_reviewed':True,'predetermined_learning_documented':True,'unplanned_initial_assessment':True})=='HOLD_CONFLICT'),('documented learning exception',ai_change({'reviewed':True,'aia_direct_change_route_reviewed':True,'predetermined_learning_documented':True,'unplanned_initial_assessment':False,'learning_exception_applicable_reviewed':True})=='TEST_NOT_MET'),('AI learning uncertainty',ai_change({'reviewed':True,'aia_direct_change_route_reviewed':True,'predetermined_learning_documented':True})=='HOLD_UNKNOWN'),('type review independent',certificate({'reviewed':True,'module':'B+C','type_or_file_change_may_affect':True})=='REVIEW_NOTIFIED_BODY_CANDIDATE'),('certificate expiry alone',certificate({'reviewed':True,'module':'B+C','expiry_review_due':True})=='REVIEW_NOTIFIED_BODY_CANDIDATE'),('certificate unknown',certificate({'reviewed':True,'module':'B+C'})=='HOLD_UNKNOWN'),('module H change',certificate({'reviewed':True,'module':'H','intended_qms_change':True})=='REVIEW_NOTIFIED_BODY_CANDIDATE'),('module G distinct',certificate({'reviewed':True,'module':'G'})=='HOLD_UNIT_SCOPE_REVIEW'),('module A internal',certificate({'reviewed':True,'module':'A'})=='INTERNAL_REVIEW_REQUIRED'),('module B alone blocked',certificate({'reviewed':True,'module':'B'})=='HOLD_MODULE')]
    for a,b in tests:check(a,b)
    for func,args in [(machinery,{'regime':'MR_REVIEWED','kind':'machine','reviewed':True,'post_market_or_service':1}),(ai_high_risk,{'reviewed':True,'annex_i_product':'true'})]:
        try:func(args);check('non-boolean rejection',False)
        except ValueError:check('non-boolean rejection',True)
    graph=read('graph-fixture.json');vs=read('graph-vectors.json');evidence={k for k,v in graph['nodes'].items() if v=='evidence'}
    for v in vs:
        x=impact(graph,v['changed'],inventory_reviewed=True);y=impact(graph,v['changed'],inventory_reviewed=False);expected=set(v['expected']);check(v['id']+' transitive oracle and no authorization',set(x['affected'])==expected and set(x['unaffected_candidate'])==evidence-expected and x['release']=='NOT_AUTHORIZED');check(v['id']+' unknown completeness preserves unresolved',set(y['affected'])==expected and set(y['unresolved'])==evidence-expected and not y['unaffected_candidate'] and y['release']=='NOT_AUTHORIZED')
    x=impact(graph,['unknown'],inventory_reviewed=True);check('unknown change holds',x['status']=='HOLD_UNKNOWN_CHANGE' and set(x['unresolved'])==evidence)
    cyc=copy.deepcopy(graph);cyc['edges'].append(['stop','perception']);check('cycles terminate',impact(cyc,['model'],inventory_reviewed=True)['affected']==['E-envelope','E-stop'])
    broken=copy.deepcopy(graph);broken['edges'].append(['missing','stop'])
    try:impact(broken,['model']);check('dangling edges rejected',False)
    except ValueError:check('dangling edges rejected',True)
    report=read('experiment-results.json');check('pilot metrics match authored labels',report['methods']['transitive']['missed']==report['methods']['transitive']['unnecessary']==0 and report['methods']['direct_edge_only']['missed']>0 and report['methods']['full_review']['unnecessary']>0)
    check('missing dependency counterexample detected', 'E-stop' in report['hidden_edge']['false_complete']['unaffected_candidate'] and 'E-stop' in report['hidden_edge']['honest_incomplete']['unresolved'])
    if not record:check('package manifest',all(sha((ROOT/n).read_bytes())==h for n,h in read('manifest.sha256.json').items()))
    out={'checks_total':len(checks),'passed':sum(c['passed'] for c in checks),'truth_table_cases':n,'failed':[c for c in checks if not c['passed']],'scope':'Synthetic logic, structure and custody only; no legal or physical qualification.'}
    if record:write('validation-report.json',out)
    print(json.dumps(out,indent=2));return 0 if not out['failed'] else 1
if __name__=='__main__':raise SystemExit(main(sys.argv[1],'--record' in sys.argv))
