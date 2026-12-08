"""Synthetic inputs and independent expected outcomes. No real product evidence."""
from copy import deepcopy
REVIEW_KEYS=['scope','sectoral_overlap','regime','product_kind','crisis','annex_i','part_b_coverage','event_specific_transition','base_role','article17','article18','article18_exception','own_use','integration','mandate']
REFS={k:[f'FICTIONAL-REVIEW-{k}'] for k in REVIEW_KEYS}
ROUTE_BASE={'product_kind':'machinery','scope':'in_scope','sectoral_overlap':'none_reviewed','event':'first_placing','event_date':'2027-01-21','regime':'regulation_ordinary','crisis_status':'not_applicable_reviewed','annex_i_screen_complete':True,'annex_i_matches':[],'review_refs':REFS}
FULL={'instrument_current_and_eligible':True,'category_specific':True,'all_relevant_ehsrs_covered':True,'design_constructed_in_accordance':True}
ROLE_BASE={'product_kind':'machinery','base_role':'importer','own_brand_placing':False,'modifies_placed_product_might_affect_compliance':False,'substantial_modification':False,'review_refs':REFS}
NB=['B+C','H','G']

def vectors():
    out=[]
    def add(fn,base,name,changes,state,**expect):
        c=deepcopy(base);c.update(changes)
        out.append({'id':f'RC-V-{len(out)+1:03d}','function':fn,'name':name,'input':c,'expected':{'state':state,**expect}})
    def r(name,changes,state,routes,**expect):add('route_screen',ROUTE_BASE,name,changes,state,routes=routes,**expect)
    r('Ordinary outside Annex I after affirmative screening',{},'OUTSIDE_ANNEX_I_A_CANDIDATE',['A'])
    r('Unknown scope',{'scope':'unknown'},'HOLD_SCOPE',[])
    r('Claimed exclusion without review',{'scope':'out_of_scope','review_refs':{}},'HOLD_SCOPE',[])
    r('Reviewed exclusion',{'scope':'out_of_scope'},'OUTSIDE_MACHINERY_SCOPE_CANDIDATE',[])
    r('Unresolved more specific law',{'sectoral_overlap':'unresolved'},'HOLD_SECTORAL_OVERLAP',[])
    r('Earlier event',{'event_date':'2027-01-19'},'HOLD_TRANSITION',[])
    r('Boundary date',{'event_date':'2027-01-20'},'OUTSIDE_ANNEX_I_A_CANDIDATE',['A'])
    r('Invalid date',{'event_date':'2027-02-31'},'HOLD_REGIME',[])
    r('Legacy product resold after threshold',{'event':'later_supply','regime':'legacy_or_transition'},'HOLD_TRANSITION',[])
    r('Later supply lacks transition review',{'event':'later_supply','review_refs':{k:v for k,v in REFS.items() if k!='event_specific_transition'}},'HOLD_TRANSITION',[])
    r('Unknown product class',{'product_kind':'unknown'},'HOLD_PRODUCT_CLASS',[])
    r('Partly completed machinery placement',{'product_kind':'partly_completed'},'INCORPORATION_PATH_CANDIDATE',[],documents=['IV B','V B','XI'])
    r('Partly completed machinery put into service alone',{'product_kind':'partly_completed','event':'first_service'},'HOLD_INCORPORATION_BOUNDARY',[])
    r('Emergency derogation not presumed',{'crisis_status':'active'},'HOLD_EMERGENCY_REVIEW',[])
    r('Unknown emergency status',{'crisis_status':'unknown'},'HOLD_EMERGENCY_REVIEW',[])
    r('Empty category list but no exhaustive review',{'annex_i_screen_complete':False},'HOLD_ANNEX_I',[])
    r('Fabricated category',{'annex_i_matches':['B99']},'HOLD_INVALID_CATEGORY',[])
    r('Repeated category',{'annex_i_matches':['A5','A5']},'HOLD_INVALID_CATEGORY',[])
    r('Part A independent safety component',{'product_kind':'related_product','annex_i_matches':['A5']},'PART_A_ROUTE_CANDIDATE',NB)
    r('A5 misclassified as complete machinery',{'annex_i_matches':['A5']},'HOLD_A5_PRODUCT_BOUNDARY',[])
    r('Embedded learning safety system',{'annex_i_matches':['A6']},'HOLD_A6_SCOPE_SPLIT',[],system_route_candidates=NB,system_scope_only=True)
    r('A6 and B17 overlap',{'annex_i_matches':['A6','B17']},'HOLD_A6_SCOPE_SPLIT',[],system_scope_only=True)
    r('Mixed A and B classifications',{'product_kind':'related_product','annex_i_matches':['A5','B17']},'HOLD_OVERLAP',[])
    r('Part B coverage documented',{'product_kind':'related_product','annex_i_matches':['B17'],'part_b_coverage':FULL},'PART_B_A_ELIGIBILITY_CANDIDATE',['A',*NB])
    r('Part B partial EHSR coverage',{'annex_i_matches':['B14'],'part_b_coverage':{**FULL,'all_relevant_ehsrs_covered':False}},'PART_B_NB_ROUTE_CANDIDATE',NB)
    r('Part B standards used in design not verified',{'annex_i_matches':['B17'],'part_b_coverage':{**FULL,'design_constructed_in_accordance':None}},'PART_B_A_NOT_ESTABLISHED',NB)
    r('Part B ISO publication but OJ eligibility absent',{'annex_i_matches':['B17'],'part_b_coverage':{**FULL,'instrument_current_and_eligible':False}},'PART_B_NB_ROUTE_CANDIDATE',NB)
    r('Part B asserted coverage lacks evidence references',{'annex_i_matches':['B17'],'part_b_coverage':FULL,'review_refs':{k:v for k,v in REFS.items() if k!='part_b_coverage'}},'PART_B_A_NOT_ESTABLISHED',NB)
    def role(name,changes,state,articles):add('role_screen',ROLE_BASE,name,changes,state,articles=articles)
    role('Reviewed original manufacturer',{'base_role':'manufacturer'},'MANUFACTURER_DUTIES_CANDIDATE',[10])
    role('PCM manufacturer',{'base_role':'manufacturer','product_kind':'partly_completed'},'MANUFACTURER_DUTIES_CANDIDATE',[11])
    role('Own-use manufacture',{'base_role':'own_use_builder','manufactures_and_puts_into_service_own_use':True},'OWN_USE_MANUFACTURER_CANDIDATE',[10])
    role('Own-use without actual manufacture evidence',{'base_role':'own_use_builder'},'HOLD_OWN_USE',[])
    role('Integrator creates reviewed integral assembly',{'base_role':'integrator','integral_assembly':True,'manufacturer_event':True},'ASSEMBLY_MANUFACTURER_CANDIDATE',[10])
    role('Installation only',{'base_role':'integrator','integral_assembly':False},'HOLD_INTEGRATOR_ROLE',[])
    role('Representative with mandate',{'base_role':'authorised_representative','written_mandate_valid':True},'MANDATED_TASKS_CANDIDATE',[12])
    role('Representative without valid written mandate',{'base_role':'authorised_representative','written_mandate_valid':False},'HOLD_MANDATE',[])
    role('Importer ordinary route',{},'NO_ARTICLE_18_TRANSFER_CANDIDATE',[13])
    role('PCM importer ordinary route',{'product_kind':'partly_completed'},'BASE_OPERATOR_DUTIES_CANDIDATE',[14])
    role('Distributor ordinary route',{'base_role':'distributor'},'NO_ARTICLE_18_TRANSFER_CANDIDATE',[15])
    role('PCM distributor ordinary route',{'base_role':'distributor','product_kind':'partly_completed'},'BASE_OPERATOR_DUTIES_CANDIDATE',[16])
    role('Own-brand placing triggers Article 17 despite Art18 negative',{'own_brand_placing':True},'ARTICLE_17_MANUFACTURER_CANDIDATE',[17,10])
    role('PCM white label',{'base_role':'distributor','product_kind':'partly_completed','own_brand_placing':True},'ARTICLE_17_MANUFACTURER_CANDIDATE',[17,11])
    role('Compliance-affecting importer modification despite Art18 negative',{'modifies_placed_product_might_affect_compliance':True},'ARTICLE_17_MANUFACTURER_CANDIDATE',[17,10])
    role('Unknown Article 17 not converted to false',{'own_brand_placing':None},'HOLD_ARTICLE_17',[13])
    role('Article 17 positive overrides unknown other trigger',{'own_brand_placing':True,'modifies_placed_product_might_affect_compliance':None},'ARTICLE_17_MANUFACTURER_CANDIDATE',[17,10])
    role('Article 18 independent modifier substantial',{'base_role':'modifier','substantial_modification':True,'nonprofessional':False,'owns_product':True,'for_own_use':True},'ARTICLE_18_MANUFACTURER_CANDIDATE',[18,10])
    role('Nonprofessional own product and use exception',{'base_role':'user','substantial_modification':True,'nonprofessional':True,'owns_product':True,'for_own_use':True},'ARTICLE_18_NONPROFESSIONAL_EXCEPTION_CANDIDATE',[])
    role('Nonprofessional but other person product',{'base_role':'modifier','substantial_modification':True,'nonprofessional':True,'owns_product':False,'for_own_use':True},'ARTICLE_18_MANUFACTURER_CANDIDATE',[18,10])
    role('Exception facts missing',{'base_role':'modifier','substantial_modification':True,'nonprofessional':True,'owns_product':None,'for_own_use':True},'HOLD_ARTICLE_18_EXCEPTION',[])
    role('Substantial classification unknown',{'base_role':'modifier','substantial_modification':None},'HOLD_ARTICLE_18',[])
    role('PCM modification not routed as Art18 by default',{'base_role':'modifier','product_kind':'partly_completed','substantial_modification':True},'HOLD_PCM_CHANGE',[])
    role('Role label without review',{'review_refs':{}},'HOLD_ROLE',[])
    # Separate evidence guard. All flags synthetic; even success never authorises release.
    full={k:True for k in ['product_scope','risk_assessment','applicable_ehsr_review','responsible_manufacturer','technical_file','route_eligibility','production_control','declaration_review','ce_marking_review','instructions','valid_type_certificate','type_configuration_match','module_c_production_evidence','approved_qms','qms_scope_match','surveillance_review','unit_certificate','unit_identity_match','incorporation_declaration','assembly_instructions']}
    def g(name,route,evidence,state,**expect):out.append({'id':f'RC-V-{len(out)+1:03d}','function':'release_evidence_guard','name':name,'input':{'route':route,'evidence':evidence},'expected':{'state':state,**expect}})
    g('B certificate alone','B',full,'HOLD_UNSUPPORTED_ROUTE')
    g('Module C without B','C',full,'HOLD_UNSUPPORTED_ROUTE')
    g('B+C missing C production evidence','B+C',{**full,'module_c_production_evidence':False},'HOLD_EVIDENCE_GAPS',missing=['module_c_production_evidence'])
    g('Type mismatch','B+C',{**full,'type_configuration_match':False},'HOLD_EVIDENCE_GAPS',missing=['type_configuration_match'])
    g('Expired/unverified type certificate','B+C',{**full,'valid_type_certificate':None},'HOLD_EVIDENCE_GAPS',missing=['valid_type_certificate'])
    g('QMS no surveillance review','H',{**full,'surveillance_review':False},'HOLD_EVIDENCE_GAPS',missing=['surveillance_review'])
    g('Unit certificate scope mismatch','G',{**full,'unit_identity_match':False},'HOLD_EVIDENCE_GAPS',missing=['unit_identity_match'])
    g('PCM needs incorporation not conformity declaration','INCORPORATION',{**full,'incorporation_declaration':False},'HOLD_EVIDENCE_GAPS',missing=['incorporation_declaration'])
    g('Self declaration without risk assessment','A',{**full,'risk_assessment':False},'HOLD_EVIDENCE_GAPS',missing=['risk_assessment'])
    for route in ['A','B+C','H','G','INCORPORATION']:
        g('All synthetic presence flags set, never release '+route,route,full,'DOCUMENT_PRESENCE_CANDIDATE_ONLY',missing=[])
    return out
