"""RC-002B.2: local, deterministic *research* routing.
Never decides legal compliance, authorises service, signs a declaration or selects a body.
All facts are externally reviewed propositions; this code does not authenticate evidence.
The ordinary route is anchored to the 2026-07-27 consolidation; future changes need review.
"""
from datetime import date

THRESHOLD=date(2027,1,20)
NB_ROUTES=['B+C','H','G']
PRODUCTS={'machinery','related_product','partly_completed','unknown'}
CATEGORIES={f'A{i}' for i in range(1,7)}|{f'B{i}' for i in range(1,20)}|{'B1.1','B1.2','B1.3','B1.4','B4.1','B4.2','B12.1','B12.2'}

def answer(state, reason, **extra):
    return {'state':state,'reason':reason,'conformity':'NOT_ASSESSED','release_authorised':False,**extra}

def is_reviewed(case,key):
    # Nonempty references are required, not authenticated. Real evidence admission is outside scope.
    refs=case.get('review_refs',{})
    return isinstance(refs,dict) and isinstance(refs.get(key),list) and bool(refs[key]) and all(isinstance(s,str) and s.strip() for s in refs[key])

def route_screen(c):
    """Ordinary Article 25 path; no implied applicability from dates or a robot label."""
    if c.get('product_kind') not in PRODUCTS or c.get('scope') not in ('in_scope','out_of_scope','unknown'):
        return answer('HOLD_INVALID_INPUT','Missing or invalid scope/product taxonomy.',routes=[])
    if not is_reviewed(c,'scope') or c['scope']=='unknown':
        return answer('HOLD_SCOPE','Scope and exclusions require product-specific review.',routes=[])
    if c['scope']=='out_of_scope':
        return answer('OUTSIDE_MACHINERY_SCOPE_CANDIDATE','Reviewed exclusion; other laws and use obligations remain.',routes=[])
    if c.get('sectoral_overlap') not in ('none_reviewed','resolved') or not is_reviewed(c,'sectoral_overlap'):
        return answer('HOLD_SECTORAL_OVERLAP','Article 9 and other applicable legal acts require review.',routes=[])
    try:
        event_date=date.fromisoformat(c.get('event_date',''))
    except (TypeError,ValueError):
        return answer('HOLD_REGIME','Missing/invalid market or service event date.',routes=[])
    if c.get('event') not in ('first_placing','first_service','later_supply','post_market_change') or not is_reviewed(c,'regime'):
        return answer('HOLD_REGIME','Event and legal regime must be reviewed.',routes=[])
    if event_date<THRESHOLD or c.get('regime')!='regulation_ordinary':
        return answer('HOLD_TRANSITION','Articles 51-54/legacy regime require separate analysis; date alone is insufficient.',routes=[])
    if c['event'] in ('later_supply','post_market_change') and not is_reviewed(c,'event_specific_transition'):
        return answer('HOLD_TRANSITION','Later supply or modification requires original placement/service and transition review.',routes=[])
    if c['product_kind']=='unknown' or not is_reviewed(c,'product_kind'):
        return answer('HOLD_PRODUCT_CLASS','Review complete/related/partly-completed boundary.',routes=[])
    if c['product_kind']=='partly_completed':
        if c['event']=='first_service':
            return answer('HOLD_INCORPORATION_BOUNDARY','Partly completed machinery is not a standalone service route.',routes=[])
        return answer('INCORPORATION_PATH_CANDIDATE','Articles 11 and 22; Annex IV B, V B and XI. No machinery-law Article 25 route.',routes=[],documents=['IV B','V B','XI'])
    if c.get('crisis_status')!='not_applicable_reviewed' or not is_reviewed(c,'crisis'):
        return answer('HOLD_EMERGENCY_REVIEW','Articles 25a-25e and activation/derogation status require specialist review.',routes=[])
    cats=c.get('annex_i_matches')
    if not isinstance(cats,list) or any(not isinstance(x,str) or x not in CATEGORIES for x in cats) or len(set(cats))!=len(cats):
        return answer('HOLD_INVALID_CATEGORY','Provide a validated Annex I category set.',routes=[])
    if c.get('annex_i_screen_complete') is not True or not is_reviewed(c,'annex_i'):
        return answer('HOLD_ANNEX_I','Absence of a match is not proof of screening all categories.',routes=[])
    if 'A6' in cats:
        return answer('HOLD_A6_SCOPE_SPLIT','Part A6 is confined to the embedded systems concerned. Review separate whole-machine and any overlapping category scope.',routes=[],system_route_candidates=NB_ROUTES,system_scope_only=True)
    if 'A5' in cats and c['product_kind']!='related_product':
        return answer('HOLD_A5_PRODUCT_BOUNDARY','Check separately placed safety component classification under Article 3(3).',routes=[])
    a=any(x.startswith('A') for x in cats);b=any(x.startswith('B') for x in cats)
    if a and b:
        return answer('HOLD_OVERLAP','Review multiple category matches and their scope; no automatic simplification.',routes=[],part_a_route_candidates=NB_ROUTES)
    if a:
        return answer('PART_A_ROUTE_CANDIDATE','Article 25(2), notified-body routes; not completed assessments.',routes=NB_ROUTES,documents=['IV A','V A'])
    if b:
        coverage=c.get('part_b_coverage')
        keys=('instrument_current_and_eligible','category_specific','all_relevant_ehsrs_covered','design_constructed_in_accordance')
        if not isinstance(coverage,dict): coverage={}
        if all(coverage.get(k) is True for k in keys) and is_reviewed(c,'part_b_coverage'):
            return answer('PART_B_A_ELIGIBILITY_CANDIDATE','Article 25(3) conditions asserted as reviewed; scope, instrument and actual design evidence still require approval.',routes=['A',*NB_ROUTES],documents=['IV A','V A'])
        if any(coverage.get(k) is False for k in keys) and is_reviewed(c,'part_b_coverage'):
            return answer('PART_B_NB_ROUTE_CANDIDATE','Module A conditions not met; Article 25(3)(b)-(d) candidates.',routes=NB_ROUTES,documents=['IV A','V A'])
        return answer('PART_B_A_NOT_ESTABLISHED','Module A eligibility unproven. Only notified-body routes are listed as alternatives for review.',routes=NB_ROUTES,documents=['IV A','V A'])
    return answer('OUTSIDE_ANNEX_I_A_CANDIDATE','Article 25(4) internal production control; not automatic conformity.',routes=['A'],documents=['IV A','V A'])

def role_screen(c):
    """Separates Article 17 from Article 18, with reviewed tri-state inputs."""
    kind=c.get('product_kind')
    role=c.get('base_role')
    if kind not in PRODUCTS-{'unknown'} or not is_reviewed(c,'product_kind') or not is_reviewed(c,'base_role'):
        return answer('HOLD_ROLE','Product and role classification must be reviewed.',articles=[])
    manufacturer=11 if kind=='partly_completed' else 10
    if role=='manufacturer':
        return answer('MANUFACTURER_DUTIES_CANDIDATE','Manufacturer role as reviewed; confirm applicable events.',articles=[manufacturer])
    if role=='own_use_builder':
        if kind!='partly_completed' and c.get('manufactures_and_puts_into_service_own_use') is True and is_reviewed(c,'own_use'):
            return answer('OWN_USE_MANUFACTURER_CANDIDATE','Article 3(18)(b); own-use manufacture is not an exemption.',articles=[10])
        return answer('HOLD_OWN_USE','Review manufacture, product and first use facts.',articles=[])
    if role=='integrator':
        if kind!='partly_completed' and c.get('integral_assembly') is True and c.get('manufacturer_event') is True and is_reviewed(c,'integration'):
            return answer('ASSEMBLY_MANUFACTURER_CANDIDATE','Article 3(1)(d),(18); integrated whole and manufacturer event reviewed.',articles=[10])
        return answer('HOLD_INTEGRATOR_ROLE','Installation alone does not establish a new assembly or manufacturer role.',articles=[])
    if role=='authorised_representative':
        if c.get('written_mandate_valid') is True and is_reviewed(c,'mandate'):
            return answer('MANDATED_TASKS_CANDIDATE','Article 12; design/construction and technical-file drafting remain excluded.',articles=[12])
        return answer('HOLD_MANDATE','Written mandate and lawful scope are not established.',articles=[])
    base=[]
    if role in ('importer','distributor'):
        base=[(14 if manufacturer==11 else 13) if role=='importer' else (16 if manufacturer==11 else 15)]
        a=c.get('own_brand_placing');b=c.get('modifies_placed_product_might_affect_compliance')
        if not is_reviewed(c,'article17') or any(x is not True and x is not False and x is not None for x in (a,b)):
            return answer('HOLD_ARTICLE_17','Independent Article 17 review is required.',articles=base)
        if a is True or b is True:
            return answer('ARTICLE_17_MANUFACTURER_CANDIDATE','Article 17 trigger; do not require Article 18 threshold.',articles=[17,manufacturer],baseline_articles=base)
        if a is not False or b is not False:
            return answer('HOLD_ARTICLE_17','Missing own-brand or compliance-affecting change determination.',articles=base)
    elif role not in ('modifier','user'):
        return answer('HOLD_ROLE','No supported reviewed role.',articles=[])
    # Article 18 applies to machinery and related products, not a generic PCM route.
    if kind=='partly_completed':
        if base:
            return answer('BASE_OPERATOR_DUTIES_CANDIDATE','Ordinary importer/distributor path; Article 17 reviewed negative.',articles=base)
        return answer('HOLD_PCM_CHANGE','Partly completed machinery change requires separate classification and Article 11/17 review.',articles=[])
    s=c.get('substantial_modification')
    if not is_reviewed(c,'article18') or (s is not True and s is not False):
        return answer('HOLD_ARTICLE_18','Substantial modification test not established.',articles=base)
    if s is False:
        return answer('NO_ARTICLE_18_TRANSFER_CANDIDATE','No Article 18 transfer on reviewed facts; other duties remain.',articles=base)
    own=[c.get(k) for k in ('nonprofessional','owns_product','for_own_use')]
    if not is_reviewed(c,'article18_exception') or any(x is not True and x is not False for x in own):
        return answer('HOLD_ARTICLE_18_EXCEPTION','Check narrow nonprofessional own-product own-use exception.',articles=base)
    if all(x is True for x in own):
        return answer('ARTICLE_18_NONPROFESSIONAL_EXCEPTION_CANDIDATE','Only the specified Article 18 manufacturer-duty exception; no safety or other-law clearance.',articles=base)
    return answer('ARTICLE_18_MANUFACTURER_CANDIDATE','Substantial modifier assumes Article 10 duties; affected assembly scope requires risk assessment.',articles=[18,10],scope_review_required=True,baseline_articles=base)


def release_evidence_guard(route, evidence):
    """Document-presence guard, not a legal decision. No signatures or release outputs."""
    if not isinstance(evidence,dict) or route not in ('A','B+C','H','G','INCORPORATION'):
        return answer('HOLD_UNSUPPORTED_ROUTE','B alone and C alone are not complete ordinary Article 25 paths.',missing=[])
    required=['product_scope','risk_assessment','applicable_ehsr_review','responsible_manufacturer','technical_file']
    required+= ['incorporation_declaration','assembly_instructions'] if route=='INCORPORATION' else ['route_eligibility','production_control','declaration_review','ce_marking_review','instructions']
    required+= {'B+C':['valid_type_certificate','type_configuration_match','module_c_production_evidence'],'H':['approved_qms','qms_scope_match','surveillance_review'],'G':['unit_certificate','unit_identity_match']}.get(route,[])
    missing=[k for k in required if evidence.get(k) is not True]
    return answer('HOLD_EVIDENCE_GAPS' if missing else 'DOCUMENT_PRESENCE_CANDIDATE_ONLY','Presence flags are not authenticated or sufficient to demonstrate conformity.',missing=missing)
