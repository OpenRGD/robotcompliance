"""Build additive research candidate from RC-002B and hand-curated, original engineering questions.
No legal or product conformity decision engine; numbered navigation coverage is not paragraph completeness.
"""
from pathlib import Path
import csv, json, zipfile, hashlib, sys, re, collections
ROOT=Path(__file__).resolve().parent
DATE='2026-12-07'
VERSION='02023R1230-20260727'
if len(sys.argv)!=3: raise SystemExit('Usage: python build.py RC-002A-research-foundation.zip RC-002B-machinery-research.zip')
prior_a,prior_b=map(Path,sys.argv[1:]); sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
write=lambda n,v:(ROOT/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
with zipfile.ZipFile(prior_a) as a, zipfile.ZipFile(prior_b) as b:
    baseline=json.loads(a.read('seed-claims.json')); old_claims=json.loads(b.read('new-claims.json')); old_maps=json.loads(b.read('requirements-map.json')); old_sources=json.loads(b.read('sources.json')); old_fixtures=json.loads(b.read('scenario-fixtures.json')); schema=json.loads(b.read('research-claim.schema.json'))
    assert schema==json.loads(a.read('research-claim.schema.json'))
    assert old_sources[:len(json.loads(a.read('sources.json')))]==json.loads(a.read('sources.json'))
    for n,h in json.loads(b.read('manifest.sha256.json')).items(): assert hashlib.sha256(b.read(n)).hexdigest()==h,n
(ROOT/'research-claim.schema.json').write_bytes(zipfile.ZipFile(prior_b).read('research-claim.schema.json'))
write('sources.json',old_sources)
write('baseline-lock.json',{'prior_a':{'filename':prior_a.name,'sha256':sha(prior_a)},'prior_b':{'filename':prior_b.name,'sha256':sha(prior_b)},'source_count':len(old_sources),'claim_ids':[x['id'] for x in baseline+old_claims],'prior_requirement_ids':[x['id'] for x in old_maps],'scenario_ids':[x['id'] for x in old_fixtures],'working_text':VERSION,'source_ids':['S02','S17','S19','S03','S20'],'baseline_unchanged':True})
source_ranges={
 'A':'1255–1279','B':'1281–1304','1.1':'1310–1410','1.2':'1414–1578','1.3':'1580–1669','1.4':'1671–1743','1.5':'1745–1833','1.6':'1835–1864','1.7':'1866–1984','2.1':'1986–2012','2.2':'2014–2071','2.3':'2073–2080','2.4':'2085–2155','3.1':'2156–2178','3.2':'2180–2212','3.3':'2214–2295','3.4':'2297–2341','3.5':'2343–2369','3.6':'2371–2423','4.1':'2425–2554','4.2':'2555–2572','4.3':'2574–2614','4.4':'2616–2648','5':'2650–2680','6':'2682–2750'}
# Navigation citations use exact numbered locators; ranges refer to the retrieved PDF text, not legal numbering.
def sr(loc):
    key=loc.split('(')[0] if loc.startswith('A(') else loc.split('.')[0] if loc.startswith('B.') or loc.startswith(('5.','6.')) else '.'.join(loc.split('.')[:2]);return source_ranges[key]
def chapter(loc): return loc[0] if loc[0] in 'AB' else loc.split('.')[0]
def prior_links(loc):
    pairs={'B.1':['RC-MR-028'],'1.1.2':['RC-MR-028'],'1.1.9':['RC-MR-029','RC-MR-030'],'1.2.1':['RC-MR-031','RC-MR-032','RC-MR-033','RC-MR-034'],'1.2.3':['RC-MR-035'],'1.2.4':['RC-MR-035'],'1.3.1':['RC-MR-036'],'1.3.2':['RC-MR-036'],'1.3.7':['RC-MR-036'],'1.3.8':['RC-MR-036'],'1.4':['RC-MR-036'],'1.7.3':['RC-MR-009','RC-MR-024'],'1.7.4':['RC-MR-010','RC-MR-011','RC-MR-012'],'3.2.4':['RC-MR-037']}
    return sorted({x for p,ls in pairs.items() if loc==p or loc.startswith(p+'.') for x in ls})
crit_parents={'B.1','1.1.2','1.1.6','1.1.9','1.2.1','1.2.2','1.2.3','1.2.4.3','1.2.5','1.2.6','1.3.7','1.3.9','1.6.3','1.7.4.2','3.2.4','3.3','3.3.2','3.3.3','3.5.1','4.2.2','6.1.2'}
def get_table(n):
    with (ROOT/n).open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f,delimiter='|'))
def source(loc,sub=None): return {'source_id':'S02','locator':f'Annex III {"Part " if loc[0] in "AB" else "section "}{loc}'+(f', {sub}' if sub else ''),'retrieved_text_range':sr(loc),'working_text':VERSION}
rows=get_table('section-workbook.psv'); deep_rows=get_table('critical-workbook.psv'); by_loc={}; registry=[]
for i,r in enumerate(rows,1):
    loc=r['locator']; c=chapter(loc); rid=f'RC-EHSR-{i:03d}'; by_loc[loc]=rid
    typ='definition' if c=='A' or loc in ['2.4.1','3.1.1','4.1.1'] else 'general_principle' if c=='B' else 'requirement_section'
    rule='definition_only' if typ=='definition' else 'general_principle_scope' if c=='B' else 'partial_machinery_boundary' if loc=='1.1.1' else 'always_safety_integration' if loc=='1.1.2' else 'complete_product_mandatory' if loc in ('1.7.3','1.7.4') else 'hazard_and_category_screen'
    registry.append({'id':rid,**r,'chapter':c,'record_kind':typ,'applicability_rule':rule,'source':source(loc),'review_state':'candidate','evidence_state':'not_collected','product_result':'not_assessed','priority':'P0' if loc in crit_parents else 'P1' if c in ['A','B','1','3','4'] else 'P2','prior_requirement_ids':prior_links(loc),'scope_note':'Scope question and evidence are research proposals, not verbatim law or sufficient conformity evidence. No automatic exclusion by robot morphology.'})
for i,r in enumerate(deep_rows,1):
    loc=r['parent']; registry.append({'id':f'RC-EHSR-D{i:03d}',**r,'locator':loc,'chapter':chapter(loc),'record_kind':'selected_subclause','parent_id':by_loc[loc],'applicability_rule':'parent_and_subclause_conditions','source':source(loc,r['sub_locator']),'review_state':'candidate','evidence_state':'not_collected','product_result':'not_assessed','priority':'P0','prior_requirement_ids':prior_links(loc),'scope_note':'Selected deeper research mapping; not a complete decomposition of all lettered paragraphs.'})
# Link prior claims rather than re-issuing old identifiers. Explicit new claims only where this step adds a legal distinction or research hypothesis.
claim_data=[
('legal_fact','Annex III requires screening all six chapters; general safety integration and the specified marking/instruction duties are exceptions to the hazard-relevance rule.','Part B points 2–5; 1.1.1','For complete machinery/related products; partly completed products require separate relevance and incorporation treatment.','Do not automatically assign complete-product marking or instruction obligations to partly completed machinery.'),
('legal_fact','The user must be able to test safety functions where applicable; necessary equipment and, where appropriate, functional-test descriptions accompany the product.','1.1.2(e)','Where relevant to safe testing, adjustment, maintenance and use.','A test function or equipment list does not prove that the underlying safety function meets requirements.'),
('legal_fact','Adaptive interfaces and, where relevant, understandable planned-action communication are addressed under the ergonomics requirements.','1.1.6(f)–(g)','Intended fully or partly self-evolving behavior or logic with varying autonomy; relevance for (g).','No universal requirement for speech or generative explanations.'),
('legal_fact','Supply and communication loss, fluctuation and restoration are covered by control safety requirements.','1.2.6','Relevant risks and failure conditions.','Cutting all power is not necessarily a safe response; consider falling parts and retained energy.'),
('legal_fact','Emergency stop disengagement must not itself restart the product where the emergency-stop requirement applies.','1.2.4.3','Check explicit exceptions and mobility-specific travelling rule.','Emergency stop supplements other safeguarding; the exception for travel is not a blanket exception for every robot function.'),
('legal_fact','Moving-part risk reduction also addresses human-machine coexistence and interaction, including associated psychological stress.','1.3.7','Relevant foreseeable exposure and interaction.','No automatic numerical safe force, speed or distance follows from this clause alone.'),
('legal_fact','Energy isolation must address stored energy, with a specific allowance for certain retained circuits under special protective steps.','1.6.3','Relevant energy sources, lockability conditions, and exception rationale.','Electrical isolation alone does not establish a safe mechanical state.'),
('legal_fact','Supervisory orders for relevant autonomous mobile equipment are limited and gated by visibility and operational protection.','3.2.4 paragraphs 1–2','Autonomous mobile machinery/related product where supervisory function relevant.','Do not equate unrestricted teleoperation with the supervisory function.'),
('legal_fact','A relevant autonomous-mobile supervisory function requires accurate information, alerts and prevention of operation when inactive.','3.2.4 paragraphs 3–5','Applicability of the supervisory function is established.','Dashboard session or heartbeat alone is not proof of active compliant supervision.'),
('legal_fact','Autonomous mobile control must itself perform relevant safety functions even when it receives remote supervisory orders.','3.3 final paragraph','Autonomous mobile machinery/related products within relevant scope.','A remote safety authority cannot be assumed to replace local required functions.'),
('legal_fact','The travelling-function provision disapplies section 1.2.4 for that function and provides autonomous mobility alternatives according to assessed risk.','3.3.3','Relevant travelling function and autonomous mobility risk assessment.','Do not generalize this exception to every function or assume one protective option is sufficient.'),
('legal_fact','Mobile battery charging hazards include autonomous movement to a charging station.','3.5.1 final paragraph','Automatic charging for mobile machinery or related products.','The charging station electrical assessment alone omits travel/contact/collision hazards.'),
('legal_fact','The lifting chapter must be screened by unit-load movement involving level change and associated risk, rather than a marketing product category.','4.1.1(a); Chapter 4 opening paragraph','Relevant lifting risks and actual product function.','Not every grasp automatically requires all of Chapter 4; neither can robotic lifting be categorically excluded.'),
('legal_fact','The special powered people-lifting requirement can extend loading-control duties irrespective of the ordinary load and overturning moment thresholds.','4.2.2; 6.1.2','Persons-lifting scope and whether no overload/overturn risk can be demonstrated.','Do not use the ordinary threshold as a blanket exclusion.'),
('research_hypothesis','A preregistered comparison of planned-action communication and actual action may reveal safety-relevant intent mismatch more reliably than an interface-presence checklist.','1.1.6(g); 1.3.7','Fictional/simulated scenarios; no exposed human participants without ethical and safety review.','Unvalidated hypothesis, not a normative interpretation or demonstrated safety improvement.')]
new=[]
for i,(kind,st,loc,cond,lim) in enumerate(claim_data,49):
    new.append({'id':f'RC-C-{i:03d}','kind':kind,'statement':st,'sources':[{'source_id':'S02','locator':'Annex III '+loc}],'as_of':DATE,'review_state':'candidate','limitations':lim,'applicability_condition':cond,'applicability_date':None if kind=='research_hypothesis' else '2027-01-20'})
write('new-claims.json',new)
# Explicit claim links: existing broad claims remain the canonical previous claims; delta is additive.
new_links={'B.2':['RC-C-049'],'B.4':['RC-C-049'],'1.1.1':['RC-C-049'],'1.1.2':['RC-C-050'],'1.1.6':['RC-C-051','RC-C-063'],'1.2.6':['RC-C-052'],'1.2.4.3':['RC-C-053'],'1.3.7':['RC-C-054','RC-C-063'],'1.6.3':['RC-C-055'],'3.2.4':['RC-C-056','RC-C-057'],'3.3':['RC-C-058'],'3.3.3':['RC-C-059'],'3.5.1':['RC-C-060'],'4.1.1':['RC-C-061'],'4.2.2':['RC-C-062'],'6.1.2':['RC-C-062']}
old_by_map={x['id']:x['claim_id'] for x in old_maps}
for r in registry: r['linked_claim_ids']=sorted({old_by_map[x] for x in r['prior_requirement_ids']}|set(new_links.get(r['locator'],[])))
write('ehsr-register.json',registry)
# Include non-operative containers in navigation inventory; direct text-bearing parents already in registry.
parents={'1':'General EHSRs','1.1':'General design','1.2':'Controls','1.2.4':'Stopping family','1.3':'Mechanical risks','1.4':'Guarding and protection','1.4.2':'Guard types','1.5':'Other hazards','1.6':'Maintenance','1.7':'Information','2':'Specific machinery categories','2.1':'Hygienic machinery','2.2':'Portable or hand-guided machinery','2.2.2':'Portable impact machinery','2.4':'Plant protection','2.4.5':'Application','2.4.6':'Maintenance','3':'Mobility risks','3.1':'Definitions','3.2':'Working positions','3.4':'Mechanical mobility risks','3.5':'Other mobility risks','3.6':'Mobility information','3.6.3':'Mobility instructions','4':'Lifting','4.1':'General lifting','4.1.2':'Mechanical lifting risks','4.1.2.8':'Fixed landings','4.2':'Powered lifting','4.3':'Lifting markings','4.4':'Lifting instructions','5':'Underground machinery','6':'People lifting','6.1':'General','6.3':'Carrier occupants','6.4':'Fixed landings','A':'Definitions','B':'General principles'}
inventory=[{'locator':k,'title':v,'kind':'container_heading','mapping_id':None} for k,v in parents.items()]+[{'locator':r['locator'],'title':r['topic'],'kind':r['record_kind'],'mapping_id':r['id']} for r in registry if r['record_kind']!='selected_subclause']
# Explicit scope-bearing chapter introductions map to B.4 and chapter screen; heading entries are not separate legal verdicts.
for row in inventory:
    if row['locator'] in '123456' and len(row['locator'])==1: row['scope_screen_ref']=by_loc['B.4']
write('annex-iii-inventory.json',inventory)
# CSV review work queue: bilingual explanatory document and English canonical records.
with (ROOT/'ehsr-register.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['id','chapter','locator','sub_locator','record_kind','topic','scope_question','candidate_evidence','negative_or_gap','priority','prior_requirement_ids','linked_claim_ids','source_id','source_locator','review_state','evidence_state','product_result'])
    for r in registry: w.writerow([r['id'],r['chapter'],r['locator'],r.get('sub_locator',''),r['record_kind'],r['topic'],r['scope_question'],r['candidate_evidence'],r['negative_or_gap'],r['priority'],';'.join(r['prior_requirement_ids']),';'.join(r['linked_claim_ids']),r['source']['source_id'],r['source']['locator'],r['review_state'],r['evidence_state'],r['product_result']])
# Scenario-specific questions, not applicability declarations. Keep all six identities and prior content unchanged.
focus={
 'F01':('Industrial arm / final cell integration',['1.1.1','1.1.2','1.2.1','1.2.4.4','1.3.7','1.3.8','1.4.2.2','1.6.3','4.1.1'],'Complete or partly completed? Which supplier can meet each requirement before incorporation? Is lifting scope relevant to final application?'),
 'F02':('Autonomous mobile warehouse unit',['3.1.1','3.2.4','3.3','3.3.2','3.3.3','3.3.5','3.5.1','3.6.3.3','4.1.1'],'Travel area, actual supervisory role, obstacle exposure, docking and goods lifting: determine function boundaries and relevant exceptions.'),
 'F03':('Hospitality humanoid',['1.1.6','1.2.2','1.3.1','1.3.7','1.7.4.1','2.1.1','3.1.1','3.3.3','4.1.1','6.1.1'],'Identify guest/bystander exposure, intended food contact, mobility, manipulation and any intended people lifting; none inferred from venue alone.'),
 'F04':('Industrial humanoid',['1.2.1','1.2.5','1.3.2','1.3.7','1.6.3','3.3.3','3.5.1','4.1.2.1','4.1.2.6'],'Establish load, tools, industrial cell interactions, protected access, safe maintenance and actual lifting functions.'),
 'F05':('Laboratory prototype',['B.1','1.1.1','1.2.1','1.2.6','1.3.1','1.6.3'],'Establish exclusion conditions under Article 2(2)(m) separately; no assumption that research prototype equals exemption. Engineering safety remains a research concern.'),
 'F06':('Post-market software change',['B.1','1.1.9','1.2.1','1.2.6','1.3.6','1.7.4.2','3.3.3'],'Resolve actual installed version, safety-role changes, scope changes, post-market/service chronology and substantial-modification review under Articles 3(16), 18.')}
scenario=[]
for f in old_fixtures:
    name,locs,q=focus[f['id']]; scenario.append({'scenario_id':f['id'],'prior_title':f['title'],'focus':name,'linked_requirement_ids':[by_loc[x] for x in locs],'review_question':q,'applicability':'UNDETERMINED','conformity':'NOT_ASSESSED','fictional':True})
write('scenario-review-queue.json',scenario)
# Use a minimal workflow model; never issue a product verdict. Tests in validate.py.
write('workflow-vectors.json',[
 {'name':'missing facts','inputs':{'classification':'unknown','relevance':None,'reason':None},'expected':'UNDETERMINED'},
 {'name':'unreasoned exclusion','inputs':{'classification':'complete','relevance':False,'reason':None},'expected':'UNDETERMINED'},
 {'name':'documented proposed exclusion','inputs':{'classification':'complete','relevance':False,'reason':'Qualified reviewer documents absent laser equipment and relevant scope facts'},'expected':'NOT_APPLICABLE'},
 {'name':'relevance established','inputs':{'classification':'complete','relevance':True,'reason':'Safety function is within documented product scope'},'expected':'APPLICABLE'},
 {'name':'affirmative without rationale','inputs':{'classification':'complete','relevance':True,'reason':None},'expected':'UNDETERMINED'},
 {'name':'integration dependence','inputs':{'classification':'partly_completed','relevance':True,'reason':'Documented incorporation-dependent condition','integration_dependent':True},'expected':'INTEGRATION_DEPENDENT'},
 {'name':'no false integration dependence','inputs':{'classification':'complete','relevance':True,'reason':'Complete product','integration_dependent':True},'expected':'UNDETERMINED'},
 {'name':'mandatory safety integration cannot be excluded','inputs':{'classification':'partly_completed','relevance':False,'reason':'No known hazard','mandatory':True},'expected':'UNDETERMINED'},
 {'name':'mandatory complete product retained','inputs':{'classification':'complete','relevance':True,'reason':'Mandatory duty','mandatory':True},'expected':'APPLICABLE'},
 {'name':'unknown scope despite affirmative','inputs':{'classification':'unknown','relevance':True,'reason':'Possible relevant hazard'},'expected':'UNDETERMINED'},
 {'name':'unresolved partial supply boundary','inputs':{'classification':'partly_completed','relevance':True,'reason':'Possible relevant hazard','integration_dependent':None},'expected':'UNDETERMINED'},
 {'name':'mandatory cannot be deferred','inputs':{'classification':'partly_completed','relevance':True,'reason':'Safety integration','mandatory':True,'integration_dependent':True},'expected':'UNDETERMINED'}])
print('Built',len(rows),'base entries;',len(deep_rows),'deep entries;',len(inventory),'inventory nodes;',len(new),'new candidate claims')
