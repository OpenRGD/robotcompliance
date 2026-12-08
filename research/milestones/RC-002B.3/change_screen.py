"""Research-only tri-state screens; no authorization, legal or safety decision.
Inputs are reviewer propositions, not facts extracted from robot telemetry.
"""
from datetime import date
from collections import deque

def tri(x):
    if x is None or type(x) is bool: return x
    raise ValueError('Expected boolean or null')
def all3(*xs):
    xs=[tri(x) for x in xs]
    return False if False in xs else None if None in xs else True
def any3(*xs):
    xs=[tri(x) for x in xs]
    return True if True in xs else None if None in xs else False

def result(x): return {True:'CANDIDATE_TRIGGER',False:'TEST_NOT_MET',None:'HOLD_UNKNOWN'}[x]
def machinery(c):
    if c.get('regime') != 'MR_REVIEWED': return 'HOLD_REGIME'
    if c.get('kind') not in ('machine','related'): return 'HOLD_PRODUCT_SCOPE'
    if c.get('reviewed') is not True: return 'HOLD_REVIEW'
    k=c.get
    return result(all3(k('post_market_or_service'),k('unplanned'),k('safety_hazard_new_or_increased'),any3(all3(k('additional_guard_or_device'),k('requires_safety_control_change')),k('additional_stability_or_strength_measure'))))
def ai_high_risk(c):
    # Art 6(1) candidate; reviewed scope and health/safety third-party criterion.
    if c.get('reviewed') is not True: return 'HOLD_REVIEW'
    return result(all3(c.get('annex_i_product'),c.get('ai_is_product_or_safety_component'),c.get('required_third_party_assessment_qualifying')))
def ai_change(c):
    # Scope is explicit: never import the general AIA Art 43(4) rule into Section B machinery.
    if c.get('aia_direct_change_route_reviewed') is not True: return 'HOLD_AI_SCOPE'
    if c.get('reviewed') is not True: return 'HOLD_REVIEW'
    if c.get('predetermined_learning_documented') is True:
        if c.get('unplanned_initial_assessment') is True: return 'HOLD_CONFLICT'
        if c.get('learning_exception_applicable_reviewed') is True and c.get('unplanned_initial_assessment') is False: return 'TEST_NOT_MET'
        return 'HOLD_UNKNOWN'
    return result(all3(c.get('post_market_or_service'),c.get('unplanned_initial_assessment'),any3(c.get('section2_compliance_affected'),c.get('assessed_intended_purpose_changed'))))
def certificate(c):
    if c.get('reviewed') is not True: return 'HOLD_REVIEW'
    if c.get('module')=='B+C':
        x=any3(c.get('type_or_file_change_may_affect'),c.get('state_of_art_change_requires_review'),c.get('expiry_review_due'))
        return 'REVIEW_NOTIFIED_BODY_CANDIDATE' if x is True else 'HOLD_UNKNOWN' if x is None else 'NO_TRIGGER_IDENTIFIED'
    if c.get('module')=='H':
        x=tri(c.get('intended_qms_change'))
        return 'REVIEW_NOTIFIED_BODY_CANDIDATE' if x is True else 'HOLD_UNKNOWN' if x is None else 'NO_TRIGGER_IDENTIFIED'
    if c.get('module')=='G': return 'HOLD_UNIT_SCOPE_REVIEW'
    if c.get('module')=='A': return 'INTERNAL_REVIEW_REQUIRED'
    return 'HOLD_MODULE'

def impact(graph, changed, *, inventory_reviewed=False):
    """Graph: dependency -> dependent. Positive reachability is only a review signal.
    All non-reached evidence stays unclassified unless graph completeness was reviewed.
    No output permits real-world evidence reuse or release.
    """
    nodes=graph['nodes']; edges=graph['edges']; ev={k for k,v in nodes.items() if v=='evidence'}
    if any(len(e)!=2 or e[0] not in nodes or e[1] not in nodes for e in edges): raise ValueError('Dangling edge')
    if not isinstance(changed,list) or any(c not in nodes or nodes[c]!='configuration' for c in changed):
        return {'status':'HOLD_UNKNOWN_CHANGE','affected':[], 'unresolved':sorted(ev),'unaffected_candidate':[], 'release':'NOT_AUTHORIZED'}
    adj={k:[] for k in nodes}
    for a,b in edges: adj[a].append(b)
    seen=set(changed); q=deque(changed)
    while q:
        for b in adj[q.popleft()]:
            if b not in seen: seen.add(b);q.append(b)
    reached=ev & seen; rest=ev-reached
    return {'status':'REVIEW_REQUIRED' if inventory_reviewed is True else 'HOLD_INCOMPLETE_GRAPH','affected':sorted(reached),'unresolved':[] if inventory_reviewed is True else sorted(rest),'unaffected_candidate':sorted(rest) if inventory_reviewed is True else [],'release':'NOT_AUTHORIZED'}
