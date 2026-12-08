"""Reproduce structural and illustrative screening checks. Not a legal engine."""
from pathlib import Path
import hashlib, json, zipfile, sys
from jsonschema import Draft202012Validator, FormatChecker
ROOT=Path(__file__).resolve().parent
read=lambda n:json.loads((ROOT/n).read_text())

def route(part, coverage):
    if part=='A': return ['B+C','H','G']
    if part=='B': return ['A','B+C','H','G'] if coverage is True else (['B+C','H','G'] if coverage is False else ['REVIEW'])
    if part=='outside': return ['A']
    return ['REVIEW']

def substantial(post_market_or_service, unplanned, new_hazard_or_increased_risk, guard_control, stability):
    t_or=lambda a,b: True if True in (a,b) else (False if a is False and b is False else None)
    t_and=lambda xs: False if False in xs else (True if all(x is True for x in xs) else None)
    return t_and([post_market_or_service,unplanned,new_hazard_or_increased_risk,t_or(guard_control,stability)])

if len(sys.argv)!=2: raise SystemExit('Usage: python validate.py /path/to/RC-002A-research-foundation.zip')
with zipfile.ZipFile(sys.argv[1]) as z:
    baseline=json.loads(z.read('seed-claims.json')); prior_schema=json.loads(z.read('research-claim.schema.json')); prior_sources=json.loads(z.read('sources.json'))
claims=read('new-claims.json'); sources=read('sources.json'); schema=read('research-claim.schema.json'); mappings=read('requirements-map.json'); fixtures=read('scenario-fixtures.json'); inventory=read('provision-inventory.json')
validator=Draft202012Validator(schema,format_checker=FormatChecker())
assert schema==prior_schema and all(validator.is_valid(x) for x in baseline+claims)
assert sources[:len(prior_sources)]==prior_sources
assert len({x['id'] for x in baseline+claims})==len(baseline+claims)
assert len({x['id'] for x in sources})==len(sources)
assert all(ref['source_id'] in {s['id'] for s in sources} for c in baseline+claims for ref in c['sources'])
assert {r['claim_id'] for r in mappings}=={x['id'] for x in claims} and len(mappings)==len(claims)
assert all(set(r['scenario_ids'])<={f['id'] for f in fixtures} for r in mappings)
assert len(inventory)==71 and len({x['provision'] for x in inventory})==71
assert all(x['review_state']=='candidate' for x in claims)
assert all(x['product_result']=='not_assessed' for x in mappings)
for v in read('screening-vectors.json'):
    f={'route':route,'substantial':substantial}[v['function']]
    assert f(*v['inputs'])==v['expected'],v['name']
for p,h in read('manifest.sha256.json').items(): assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
print('PASS: structural validation, baseline reconciliation, 13 illustrative screening vectors and manifest integrity. Not legal or robot safety validation.')
