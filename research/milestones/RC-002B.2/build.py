"""Reproducible additive transformation from curated workbooks and previous research ZIPs."""
import csv, hashlib, json, sys, zipfile
from pathlib import Path
from vectors import vectors
ROOT=Path(__file__).resolve().parent
NAMES=['RC-002A-research-foundation.zip','RC-002B-machinery-research.zip','RC-002B.1-ehsr-research.zip']

def sha(b):return hashlib.sha256(b).hexdigest()
def load(z,n):return json.loads(z.read(n))
def write(n,v): (ROOT/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def rows(name,count):
    with (ROOT/name).open(encoding='utf-8') as f:
        for line in f:
            if not line.strip() or line.startswith('#'):continue
            values=line.rstrip('\n').split('|')
            if len(values)!=count:raise ValueError((name,line,len(values),count))
            yield values

def flat_csv(name,records):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader()
        for r in records:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def source(locator):return {'source_id':'S02','locator':locator,'working_text':'02023R1230-20260727'}

def main(paths):
    if len(paths)!=3:raise SystemExit('Usage: python build.py <RC-002A.zip> <RC-002B.zip> <RC-002B.1.zip>')
    paths=list(map(Path,paths)); za,zb,zc=[zipfile.ZipFile(p) for p in paths]
    prior=load(za,'seed-claims.json')+load(zb,'new-claims.json')+load(zc,'new-claims.json')
    ehsr=load(zc,'ehsr-register.json'); fixtures=load(zb,'scenario-fixtures.json'); reqs=load(zb,'requirements-map.json')
    sources=load(zc,'sources.json'); schema=zc.read('research-claim.schema.json')
    (ROOT/'research-claim.schema.json').write_bytes(schema);(ROOT/'sources.json').write_bytes(zc.read('sources.json'))
    lock={'baseline_packages':[{ 'filename':p.name,'sha256':sha(p.read_bytes())} for p in paths], 'working_text':'02023R1230-20260727','preserved_claim_ids':[x['id'] for x in prior],'preserved_requirement_ids':[x['id'] for x in reqs],'preserved_ehsr_ids':[x['id'] for x in ehsr],'preserved_scenario_ids':[x['id'] for x in fixtures],'preserved_source_ids':[x['id'] for x in sources]}
    write('baseline-lock.json',lock)
    ops=[]
    for i,(loc,role,phase,topic,condition,evidence,gap,links) in enumerate(rows('operators.psv',8),1):
        ops.append({'id':f'RC-EO-{i:03d}','role':role,'phase':phase,'topic':topic,'condition':condition,'source':source('Article '+loc),'candidate_evidence':evidence,'negative_or_gap':gap,'prior_claim_ids':['RC-C-'+n for n in links.split(',') if n],'review_state':'candidate','product_result':'not_assessed'})
    write('operator-register.json',ops);flat_csv('operator-register.csv',ops)
    def ehsr_matches(prefixes):
        return [r['id'] for r in ehsr if any(r['locator']==p or r['locator'].startswith(p+'.') or r['locator'].startswith(p+'(') for p in prefixes if p)]
    docs=[]
    for i,(loc,kind,topic,condition,evidence,gap,prefixes) in enumerate(rows('documentation.psv',7),1):
        docs.append({'id':f'RC-DOC-{i:03d}','document_class':kind,'topic':topic,'condition':condition,'source':source('Annex '+loc),'candidate_evidence':evidence,'negative_or_gap':gap,'ehsr_reference_prefixes':[p for p in prefixes.split(',') if p],'linked_ehsr_ids':ehsr_matches(prefixes.split(',')),'review_state':'candidate','product_result':'not_assessed'})
    write('document-register.json',docs);flat_csv('document-register.csv',docs)
    cats=[]
    for code,label,screen in rows('annex-i.psv',3):
        cats.append({'id':'RC-CAT-'+code,'code':code,'label':label,'source':source('Annex I Part '+code[0]+' point '+code[1:]),'review_prompt':screen,'route_reference':'Article 25('+('2' if code.startswith('A') else '3')+')','review_state':'candidate','product_result':'not_assessed'})
    write('annex-i-register.json',cats)
    mods=[]
    for i,(m,loc,actor,topic,evidence,gap) in enumerate(rows('modules.psv',6),1):
        mods.append({'id':f'RC-MOD-{i:03d}','module':m,'participant':actor,'topic':topic,'source':source('Annex '+loc),'candidate_evidence':evidence,'negative_or_gap':gap,'review_state':'candidate','product_result':'not_assessed'})
    write('module-register.json',mods)
    claims=[]
    for i,(loc,kind,statement,condition,limitation) in enumerate(rows('claims.psv',5),64):
        claims.append({'id':f'RC-C-{i:03d}','kind':kind,'statement':statement,'sources':[{'source_id':'S02','locator':loc}],'as_of':'2026-12-07','review_state':'candidate','limitations':limitation,'applicability_condition':condition,'applicability_date':None if kind=='research_hypothesis' else '2027-01-20'})
    write('new-claims.json',claims)
    # Broad routing only, never automatic applicability or satisfaction. Definitions are context, not duties.
    links=[]
    for e in ehsr:
        definition=e['record_kind']=='definition'
        specific=[] if definition else [d['id'] for d in docs if e['id'] in d['linked_ehsr_ids']]
        general=[] if definition else [d['id'] for d in docs if d['source']['locator'] in ('Annex IV A(b)(i)','Annex IV A(b)(ii)','Annex IV A(g)','Annex IV B(b)(i)','Annex IV B(b)(ii)','Annex IV B(g)')]
        links.append({'ehsr_id':e['id'],'locator':e['source']['locator'],'relationship':'context_only' if definition else 'candidate_document_slots_if_relevant','operator_article_candidates':[] if definition else [10,11],'document_slot_candidates':sorted(set(specific+general)),'specific_document_slots':specific,'applicability':'NOT_EVALUATED','conformity':'NOT_ASSESSED','limitation':'General file links are navigation hints, not proof of relevance, document presence or requirement fulfilment. Complete and PCM paths are alternatives.'})
    write('ehsr-document-crosswalk.json',links)
    # Preserve the six fixtures; add questions rather than fabricate scenario decisions.
    questions={
      'F01':('Which actor supplies which boundary? Is the final cell an integral assembly?','Manufacturer or PCM manufacturer; possible final assembly manufacturer','Article 3(1)(d),(10),(18); Articles 10-11,25','IV A or IV B; V A or V B+XI; interface risk evidence'),
      'F02':('Who first places/uses the AMR? Are independently supplied protective devices or safety logic units in scope?','Manufacturer/importer; review component suppliers independently','Articles 3,10,13,25; Annex I B15/B17; Annex III chapter 3','IV A; safety-function component declarations as relevant; validated mobility evidence'),
      'F03':('Who imports/markets the hotel humanoid and who uses it? Could non-professional users foreseeably use it? Is learning safety-related?','Manufacturer/importer/distributor; hotel may be operator rather than manufacturer','Articles 10(7),13,15,17,25; Annex I A5/A6','IV A, V A; paper safety information if required; system boundary'),
      'F04':('Does tooling and cell integration create an integral assembly? Who assumes final product role?','Manufacturer/integrator; separate upstream product identities','Articles 3(1)(d),10,11,17,25','Final machine risk assessment and component incorporation/declaration links'),
      'F05':('Is it specially designed and constructed for research and temporary laboratory use? What changes if field-tested or built for own operational use?','Scope exclusion candidate or own-use manufacturer, never inferred from prototype label','Articles 2(2)(m),3(18),10; 51-54','Purpose, time and location evidence; first service review; separate national law'),
      'F06':('Which actor changed the placed product? Article 17 trigger separately from Article 18? Does a type certificate require additional approval?','Original manufacturer/importer/distributor/modifier depending on facts','Articles 3(16),17,18,25; Annex VII 7.2,7.4','Before/after configuration, risk assessment, role record, type review; no automatic reuse')}
    queue=[]
    for f in fixtures:
        q,role,loc,evidence=questions[f['id']]
        queue.append({'scenario_id':f['id'],'title':f['title'],'question':q,'role_candidates':role,'source':source(loc),'required_review_evidence':evidence,'prior_unknowns':f['unknowns'],'role_state':'UNDETERMINED','route_state':'UNDETERMINED','conformity':'NOT_ASSESSED'})
    write('scenario-review-queue.json',queue)
    write('decision-vectors.json',vectors())
    summary={'operator_records':len(ops),'document_records':len(docs),'annex_i_nodes':len(cats),'annex_i_top_level':sum('.' not in x['code'] for x in cats),'module_records':len(mods),'ehsr_crosswalk_records':len(links),'new_claims':len(claims),'cumulative_claims':len(prior)+len(claims),'scenario_records':len(queue),'source_count':len(sources),'decision_vectors':len(vectors())}
    write('build-summary.json',summary);print(json.dumps(summary,indent=2))
if __name__=='__main__':main(sys.argv[1:])
