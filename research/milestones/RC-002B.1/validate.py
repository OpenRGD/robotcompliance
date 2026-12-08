"""Structural/workflow validation only. No legal inference or robot safety testing."""
from pathlib import Path
import hashlib, json, zipfile, csv, sys, collections
from jsonschema import Draft202012Validator, FormatChecker
ROOT=Path(__file__).resolve().parent
read=lambda n:json.loads((ROOT/n).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def workflow_state(classification, relevance, reason, integration_dependent=False, mandatory=False):
    """Check review inputs only. 'reason' must be validated independently; function cannot validate a legal conclusion."""
    if classification not in ('complete','related_product','partly_completed') or not isinstance(reason,str) or not reason.strip(): return 'UNDETERMINED'
    if relevance not in (True,False) or type(relevance) is not bool: return 'UNDETERMINED'
    if integration_dependent is None: return 'UNDETERMINED'
    if integration_dependent:
        return 'INTEGRATION_DEPENDENT' if classification=='partly_completed' and relevance is True and not mandatory else 'UNDETERMINED'
    if mandatory and not relevance: return 'UNDETERMINED'
    return 'APPLICABLE' if relevance else 'NOT_APPLICABLE'

def run(a_path,b_path):
    checks=[]
    def ck(name,value): checks.append({'check':name,'passed':bool(value)}); assert value,name
    lock=read('baseline-lock.json'); schema=read('research-claim.schema.json'); src=read('sources.json'); new=read('new-claims.json'); reg=read('ehsr-register.json'); inventory=read('annex-iii-inventory.json'); fixtures=read('scenario-review-queue.json'); vectors=read('workflow-vectors.json')
    with zipfile.ZipFile(a_path) as a, zipfile.ZipFile(b_path) as b:
        old=json.loads(a.read('seed-claims.json'))+json.loads(b.read('new-claims.json')); maps=json.loads(b.read('requirements-map.json')); original_fixtures=json.loads(b.read('scenario-fixtures.json'))
        ck('RC-002A exact archive hash',sha(a_path)==lock['prior_a']['sha256'])
        ck('RC-002B exact archive hash',sha(b_path)==lock['prior_b']['sha256'])
        ck('RC-002B internal manifest integrity',all(hashlib.sha256(b.read(n)).hexdigest()==h for n,h in json.loads(b.read('manifest.sha256.json')).items()))
        ck('Prior schema preserved byte-for-byte',(ROOT/'research-claim.schema.json').read_bytes()==b.read('research-claim.schema.json')==a.read('research-claim.schema.json'))
        ck('Source registry unchanged',src==json.loads(b.read('sources.json')))
    sid={s['id'] for s in src}; cid={c['id'] for c in old+new}; mid={m['id'] for m in maps}; rid={r['id'] for r in reg}; base=[r for r in reg if r['record_kind']!='selected_subclause']; deep=[r for r in reg if r['record_kind']=='selected_subclause']; locs={r['locator'] for r in base}; base_ids={r['id']:r for r in base}
    validator=Draft202012Validator(schema,format_checker=FormatChecker())
    ck('Old and new claims validate against unchanged schema',all(validator.is_valid(x) for x in old+new))
    ck('Prior claim ID inventory preserved',[c['id'] for c in old]==lock['claim_ids'])
    ck('New claim IDs append only',len(cid)==len(old)+len(new) and [c['id'] for c in new]==[f'RC-C-{i:03d}' for i in range(49,64)])
    ck('Source identifiers unique',len(sid)==len(src)==21)
    ck('All claim source references resolve',all(s['source_id'] in sid for c in old+new for s in c['sources']))
    ck('Mapped source, prior requirement and claim references resolve',all(r['source']['source_id'] in sid and set(r['prior_requirement_ids'])<=mid and set(r['linked_claim_ids'])<=cid for r in reg))
    ck('All mapped record IDs unique',len(rid)==len(reg)==243)
    ck('Base and selected deeper counts',len(base)==164 and len(deep)==79)
    ck('Unique base locators',len(locs)==len(base))
    ck('Deep rows have valid same-locator parents',all(r['parent_id'] in base_ids and base_ids[r['parent_id']]['locator']==r['locator'] for r in deep))
    ck('Unique selected subclause keys',len({(r['locator'],r['sub_locator']) for r in deep})==len(deep))
    ck('Every mapping has a specific question, evidence, negative case and source locator',all(all(isinstance(r[k],str) and r[k].strip() for k in ('scope_question','candidate_evidence','negative_or_gap')) and r['source']['locator'] for r in reg))
    ck('All six chapters and both preliminary parts represented',{r['chapter'] for r in base}==set('AB123456'))
    ck('Inventory locators unique and all base entries linked',len({i['locator'] for i in inventory})==len(inventory)==202 and {i['mapping_id'] for i in inventory if i['mapping_id']}==set(base_ids))
    ck('Every numbered ancestor is represented in inventory',all('.'.join(l.split('.')[:n]) in {i['locator'] for i in inventory} for l in locs if l[0].isdigit() for n in range(1,len(l.split('.')))))
    ck('All six scenarios preserve identity', {f['scenario_id'] for f in fixtures}=={f['id'] for f in original_fixtures}==set(lock['scenario_ids']))
    ck('Scenario focus references resolve',all(set(f['linked_requirement_ids'])<=rid and f['linked_requirement_ids'] for f in fixtures))
    ck('No scenario has a product finding',all(f['fictional'] and f['applicability']=='UNDETERMINED' and f['conformity']=='NOT_ASSESSED' for f in fixtures))
    ck('All new claims remain candidates',all(c['review_state']=='candidate' for c in new))
    ck('No mapping has collected evidence or product verdict',all(r['review_state']=='candidate' and r['evidence_state']=='not_collected' and r['product_result']=='not_assessed' for r in reg))
    ck('Every source records exact working consolidation',all(r['source']['working_text']==lock['working_text'] for r in reg))
    with (ROOT/'ehsr-register.csv').open(encoding='utf-8-sig',newline='') as f: exported=list(csv.DictReader(f))
    ck('CSV and JSON match row IDs and order',[r['id'] for r in exported]==[r['id'] for r in reg])
    ck('CSV matches scope/evidence/negative fields',all(all(a[k]==b[k] for k in ('topic','scope_question','candidate_evidence','negative_or_gap','product_result')) for a,b in zip(exported,reg)))
    for v in vectors: ck('Workflow vector: '+v['name'],workflow_state(**v['inputs'])==v['expected'])
    if (ROOT/'manifest.sha256.json').exists(): ck('Current package manifest integrity',all(sha(ROOT/n)==h for n,h in read('manifest.sha256.json').items()))
    return {'as_of':'2026-12-07','checks':checks,'summary':{'passed':len(checks),'failed':0,'inventory_nodes':len(inventory),'base_entries':len(base),'selected_subclause_entries':len(deep),'total_mapping_records':len(reg),'sources':len(src),'new_claims':len(new),'combined_claims':len(old)+len(new),'fictional_scenarios':len(fixtures),'chapter_counts':dict(collections.Counter(r['chapter'] for r in base)),'workflow_vectors':len(vectors)},'limitations':['Structural checks, archive integrity and illustrative workflow vectors only. No legal determination, automatic authoritative completeness proof, or machinery safety testing.','Manual navigation inventory and selected subclause decomposition; independent complete clause audit pending.','No OJ harmonisation evidence admitted; no CMS/DB contract adoption.']}
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: python validate.py RC-002A-research-foundation.zip RC-002B-machinery-research.zip')
    report=run(*map(Path,sys.argv[1:])); print(json.dumps(report,indent=2,ensure_ascii=False))
