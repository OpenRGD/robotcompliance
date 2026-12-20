'use strict';
const api=require('./configuration.js');
const identity=require('../RC-013B.1B/fixture.json');
const fixture=require('./fixture.json');
const {createHash}=require('node:crypto');
function fixtureInputs(api){
  const coverage=()=>Object.fromEntries(api.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}]));
  const first={id:"rev-001",instance_id:"unit-001",observation_class:"declared_instance",previous_revision_id:null,previous_digest:null,captured_at:"2026-12-20T12:00:00.000Z",capture_ref:"synthetic-declaration",coverage:coverage(),commitments:[],source_link_ids:["link-001","link-002"]};
  first.coverage.hardware={state:"partial",entries:[{key:"Controller",value:"Declared module A",source_link_id:"link-001"},{key:"Mass",value:null,source_link_id:null}]};
  first.coverage.firmware={state:"known",entries:[{key:"Version",value:"1.0",source_link_id:null}]};
  first.commitments=[{kind:"archive_sha256",reference:"synthetic-archive-a",digest:"sha256:"+"a".repeat(64),source_link_id:"link-001"},{kind:"openrgd_source_tree_sha256_v1",reference:"synthetic-profile-tree",digest:"sha256:"+"b".repeat(64),source_link_id:"link-001"},{kind:"artifact_sha256",reference:"firmware image",digest:null,source_link_id:null}];
  const second=JSON.parse(JSON.stringify(first));second.id="rev-002";second.capture_ref="synthetic-firmware-change";second.captured_at=null;second.coverage.firmware.entries[0].value="1.1";second.commitments[0].digest="sha256:"+"c".repeat(64);
  const observed={...JSON.parse(JSON.stringify(second)),id:"rev-003",observation_class:"reported_observation",capture_ref:"synthetic-observation-report",source_link_ids:["link-002"]};
  observed.coverage=coverage();observed.coverage.firmware={state:"known",entries:[{key:"Version",value:"1.0",source_link_id:"link-002"}]};observed.commitments=[];
  const simulation={id:"rev-004",instance_id:"sim-001",observation_class:"simulation",previous_revision_id:null,previous_digest:null,captured_at:null,capture_ref:"synthetic-run",coverage:coverage(),commitments:[],source_link_ids:["link-004"]};
  simulation.coverage.software={state:"known",entries:[{key:"Simulator",value:"Synthetic façade",source_link_id:"link-004"}]};
  return [first,second,observed,simulation];
}
async function generateFixture(api,identity){
  const scope=identity.scope,[first,second,observed,simulation]=fixtureInputs(api);
  let s=api.empty(identity,scope);
  s=await api.appendRevision(s,identity,scope,first);
  s=await api.appendRevision(s,identity,scope,{...second,previous_revision_id:s.revisions[0].id,previous_digest:s.revisions[0].snapshot_digest});
  s=await api.appendRevision(s,identity,scope,observed);
  s=await api.appendRevision(s,identity,scope,simulation);
  return api.selectRevision(s,identity,scope,"unit-001","rev-002");
}
async function testSuite(api,identity,fixture){
  const scope=identity.scope,copy=x=>JSON.parse(JSON.stringify(x));
  const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("values differ")};
  const ok=v=>{if(!v)throw Error("assertion failed")};
  async function rejects(fn,code){let actual;try{await fn()}catch(e){actual=e.message}if(actual!==code)throw Error("expected "+code+" got "+actual)}
  const passed=[];
  async function test(name,fn){try{await fn();passed.push(name)}catch(e){throw Error(name+": "+e.message)}}
  const next=()=>({...fixtureInputs(api)[1],id:"rev-next",previous_revision_id:"rev-002",previous_digest:fixture.revisions[1].snapshot_digest});
  await test("fixture round trip",async()=>eq(await api.validate(copy(fixture),identity,scope),fixture));
  await test("CFG-01 append preserves previous revisions and selection",async()=>{const before=copy(fixture),s=await api.appendRevision(fixture,identity,scope,next());eq(s.revisions.slice(0,4),before.revisions);eq(s.selections,before.selections);eq(fixture,before);ok(s.revisions[4].snapshot_digest!==before.revisions[1].snapshot_digest)});
  await test("CFG-02 archive and canonical tree remain separate",()=>{const a=fixture.revisions[0],b=fixture.revisions[1];ok(a.commitments[0].digest!==b.commitments[0].digest);eq(a.commitments[1].digest,b.commitments[1].digest);ok(a.snapshot_digest!==b.snapshot_digest)});
  await test("CFG-03 unknown digest remains null",()=>eq(fixture.revisions[0].commitments[2].digest,null));
  await test("CFG-03 reject malformed digest",async()=>{const n=next();n.commitments[0].digest="abc";await rejects(()=>api.appendRevision(fixture,identity,scope,n),"INVALID_DIGEST")});
  await test("CFG-03 reject snapshot digest as external type",async()=>{const n=next();n.commitments[0].kind="snapshot_digest";await rejects(()=>api.appendRevision(fixture,identity,scope,n),"INVALID_ENUM")});
  await test("CFG-04 declared and reported observation kept separate",async()=>{const x=await api.compareRevisions(fixture,identity,scope,"rev-002","rev-003");ok(x.review_candidate);ok(x.differences.some(d=>d.key==="Version"&&d.kind==="reported_value_difference"));eq(fixture.revisions[2].previous_revision_id,null);eq(x.meaning,"DOCUMENTARY_COMPARISON_ONLY")});
  await test("CFG-05 unknown coverage and time preserved",()=>{eq(fixture.revisions[1].captured_at,null);eq(fixture.revisions[1].coverage.bindings_calibration,{state:"unknown",entries:[]});eq(fixture.revisions[0].coverage.hardware.entries[1].value,null)});
  await test("CFG-06 tampering with historical bytes detected",async()=>{const x=copy(fixture);x.revisions[0].coverage.firmware.entries[0].value="edited";await rejects(()=>api.validate(x,identity,scope),"SNAPSHOT_DIGEST_MISMATCH")});
  await test("CFG-06 unsupported physical readiness claim rejected",async()=>{const n={...next(),physical_verified:true};await rejects(()=>api.appendRevision(fixture,identity,scope,n),"INVALID_FIELDS")});
  await test("reject stale predecessor",async()=>{const n=next();n.previous_revision_id="rev-001";n.previous_digest=fixture.revisions[0].snapshot_digest;await rejects(()=>api.appendRevision(fixture,identity,scope,n),"PREDECESSOR_MISMATCH")});
  await test("reject predecessor from different stream",async()=>{const n=next();n.previous_revision_id="rev-003";n.previous_digest=fixture.revisions[2].snapshot_digest;await rejects(()=>api.appendRevision(fixture,identity,scope,n),"PREDECESSOR_MISMATCH")});
  await test("reject malformed predecessor pair",async()=>{const n=next();n.previous_digest=null;await rejects(()=>api.appendRevision(fixture,identity,scope,n),"PREDECESSOR_PAIR_REQUIRED")});
  await test("detect reordered and missing chain records",async()=>{let x=copy(fixture);[x.revisions[0],x.revisions[1]]=[x.revisions[1],x.revisions[0]];await rejects(()=>api.validate(x,identity,scope),"PREDECESSOR_MISMATCH");x=copy(fixture);x.revisions.shift();await rejects(()=>api.validate(x,identity,scope),"PREDECESSOR_MISMATCH")});
  await test("duplicate revision rejected",async()=>rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),id:"rev-002"}),"DUPLICATE_REVISION"));
  await test("reject foreign local scope",async()=>rejects(()=>api.validate(fixture,identity,{...scope,project_id:"fixture-other"}),"SCOPE_MISMATCH"));
  await test("reject source belonging to another instance",async()=>rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),source_link_ids:["link-003"]}),"SOURCE_SCOPE_MISMATCH"));
  await test("reject uncaptured source used by entry",async()=>{const n=next();n.coverage.firmware.entries[0].source_link_id="link-005";await rejects(()=>api.appendRevision(fixture,identity,scope,n),"SOURCE_NOT_CAPTURED")});
  await test("reject duplicate source link",async()=>rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),source_link_ids:["link-001","link-001"]}),"DUPLICATE_SOURCE"));
  await test("detect modified source reference",async()=>{const x=copy(identity);x.links[0].source.provenance_ref="changed";await rejects(()=>api.validate(fixture,x,scope),"SOURCE_REFERENCE_CHANGED")});
  await test("detect changed instance model binding",async()=>{const x=copy(identity);x.instances[0].model_id=null;await rejects(()=>api.validate(fixture,x,scope),"IDENTITY_BINDING_CHANGED")});
  await test("rename does not invalidate snapshot",async()=>{const x=copy(identity);x.instances[0].name_history=[x.instances[0].name];x.instances[0].name="New label";eq(await api.validate(fixture,x,scope),fixture)});
  await test("simulation cannot be observed as physical",async()=>{const n=fixtureInputs(api)[3];n.id="rev-new";n.observation_class="reported_observation";await rejects(()=>api.appendRevision(fixture,identity,scope,n),"OBSERVATION_CLASS_MISMATCH")});
  await test("reported observation requires instance reference",async()=>{const n=fixtureInputs(api)[2];n.id="rev-new";n.source_link_ids=["link-001"];await rejects(()=>api.appendRevision(fixture,identity,scope,n),"INSTANCE_SOURCE_REQUIRED")});
  await test("unknown instance permits declared configuration",async()=>{const n=fixtureInputs(api)[0];n.id="rev-unknown";n.instance_id="unit-unknown";n.source_link_ids=[];n.commitments=[];n.coverage=Object.fromEntries(api.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}]));const s=await api.appendRevision(fixture,identity,scope,n);eq(s.revisions.at(-1).model_id,null);eq(s.revisions.at(-1).instance_kind,"unknown")});
  await test("selection of historical revision is documentary only",async()=>{const s=await api.selectRevision(fixture,identity,scope,"unit-001","rev-001");eq(s.revisions,fixture.revisions);eq(s.selections,[{instance_id:"unit-001",revision_id:"rev-001"}]);eq(fixture.selections[0].revision_id,"rev-002")});
  await test("reject selection of another instance",async()=>rejects(()=>api.selectRevision(fixture,identity,scope,"unit-001","rev-004"),"SELECTION_SCOPE_MISMATCH"));
  await test("reject cross-instance comparison",async()=>rejects(()=>api.compareRevisions(fixture,identity,scope,"rev-001","rev-004"),"COMPARISON_SCOPE_MISMATCH"));
  await test("compare exact same revision gives no review candidate",async()=>{const x=await api.compareRevisions(fixture,identity,scope,"rev-001","rev-001");eq(x.review_candidate,false);eq(x.differences,[])});
  await test("reject contradictory unknown and known coverage",async()=>{let n=next();n.coverage.firmware.state="unknown";await rejects(()=>api.appendRevision(fixture,identity,scope,n),"COVERAGE_STATE_MISMATCH");n=next();n.coverage.firmware.entries[0].value=null;await rejects(()=>api.appendRevision(fixture,identity,scope,n),"COVERAGE_STATE_MISMATCH")});
  await test("reject duplicate entry and commitment",async()=>{let n=next();n.coverage.firmware.entries.push({...n.coverage.firmware.entries[0]});await rejects(()=>api.appendRevision(fixture,identity,scope,n),"DUPLICATE_ENTRY");n=next();n.commitments.push({...n.commitments[0]});await rejects(()=>api.appendRevision(fixture,identity,scope,n),"DUPLICATE_COMMITMENT")});
  await test("capture date must be real and canonical UTC",async()=>rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),captured_at:"2026-02-30T00:00:00.000Z"}),"INVALID_CAPTURE_TIME"));
  await test("reject unknown fields, controls and invalid Unicode",async()=>{await rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),extra:1}),"INVALID_FIELDS");await rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),capture_ref:"a\nb"}),"INVALID_TEXT");await rejects(()=>api.appendRevision(fixture,identity,scope,{...next(),capture_ref:"\ud800"}),"INVALID_UNICODE")});
  await test("reject array limits and accessors",async()=>{const n=next();n.coverage.firmware.entries=Array.from({length:33},(_,i)=>({key:String(i),value:"v",source_link_id:null}));await rejects(()=>api.appendRevision(fixture,identity,scope,n),"ARRAY_LIMIT");const m=next();Object.defineProperty(m.commitments,"0",{get(){return next().commitments[0]},enumerable:true});await rejects(()=>api.appendRevision(fixture,identity,scope,m),"INVALID_ARRAY")});
  await test("aggregate size bound before digest",async()=>{const n=next();n.coverage=Object.fromEntries(api.CATEGORIES.map(k=>[k,{state:"known",entries:Array.from({length:32},(_,i)=>({key:String(i),value:"é".repeat(240),source_link_id:null}))}]));let s=fixture;for(let i=0;i<20;i++){const prev=s.revisions.at(-1);try{s=await api.appendRevision(s,identity,scope,{...n,id:"large-"+i,previous_revision_id:i===0?"rev-002":prev.id,previous_digest:i===0?fixture.revisions[1].snapshot_digest:prev.snapshot_digest})}catch(e){eq(e.message,"CONFIGURATION_SIZE_LIMIT");return}}throw Error("size limit not enforced")});
  await test("snapshot output independent of input property order",async()=>{const n=next(),a=await api.appendRevision(fixture,identity,scope,n);const reordered=Object.fromEntries(Object.entries(n).reverse());reordered.coverage=Object.fromEntries(Object.entries(n.coverage).reverse());const b=await api.appendRevision(fixture,identity,scope,reordered);eq(a.revisions.at(-1).snapshot_digest,b.revisions.at(-1).snapshot_digest)});
  await test("copy isolation",async()=>{const x=await api.validate(fixture,identity,scope);x.revisions[0].coverage.hardware.entries[0].value="changed";eq(fixture.revisions[0].coverage.hardware.entries[0].value,"Declared module A")});
  await test("source copies isolated across revisions and identity",async()=>{const x=await api.validate(fixture,identity,scope);x.revisions[0].source_refs[0].source.provenance_ref="edited";eq(x.revisions[1].source_refs[0].source.provenance_ref,"synthetic-receipt");eq(identity.links[0].source.provenance_ref,"synthetic-receipt");eq(fixture.revisions[0].source_refs[0].source.provenance_ref,"synthetic-receipt")});
  await test("async operation captures input before digest awaits",async()=>{const n=next();const pending=api.appendRevision(fixture,identity,scope,n);n.coverage.firmware.entries[0].value="changed after call";const s=await pending;eq(s.revisions.at(-1).coverage.firmware.entries[0].value,"1.1")});
  await test("invalid version or meaning fails closed",async()=>{await rejects(()=>api.validate({...fixture,version:"future"},identity,scope),"UNSUPPORTED_CONFIGURATION_FORMAT");await rejects(()=>api.validate({...fixture,meaning:"CERTIFIED"},identity,scope),"UNSUPPORTED_CONFIGURATION_FORMAT")});
  return passed;
}
(async()=>{
 const generated=await generateFixture(api,identity);
 if(JSON.stringify(generated)!==JSON.stringify(fixture))throw Error('fixture regeneration drift');
 const canon=v=>v===null||typeof v==='string'?JSON.stringify(v):Array.isArray(v)?'['+v.map(canon).join(',')+']':'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}';
 for(const r of fixture.revisions){const {snapshot_digest,...revision}=r;const expected='sha256:'+createHash('sha256').update(canon({profile:api.PROFILE,version:api.VERSION,meaning:api.MEANING,scope:fixture.scope,revision}),'utf8').digest('hex');if(expected!==snapshot_digest)throw Error('independent SHA256 mismatch')}
 const passed=await testSuite(api,identity,fixture);
 for(const name of passed)console.log('PASS '+name);
 console.log('RC-013B.1C '+passed.length+' model checks PASS; fixture regeneration and 4 digest vectors PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
