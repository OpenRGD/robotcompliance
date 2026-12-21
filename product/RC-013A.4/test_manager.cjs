"use strict";
const assert=require("node:assert/strict");
const P1=require("../RC-013B.1D/portable.js"),P=require("./manager.js");
const I=require("../RC-013B.1B/identity.js"),C=require("../RC-013B.1C/configuration.js");
const N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),M=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json");
const ids=require("../RC-013B.1B/fixture.json"),cfg=require("../RC-013B.1C/fixture.json"),scope=ids.scope;
const eq=(a,b)=>assert.equal(P1.codec.encode(a),P1.codec.encode(b));
const clone=x=>JSON.parse(JSON.stringify(x));
const req=(id="req-1",over={})=>({id,previous_id:null,revision_id:"rev-001",basis:"navigator_topic",topic_id:"scope",title:"",reference:"",edition:null,locator:null,applicability:"candidate_for_review",notes:null,...over});
const evidence=(id="ev-1",over={})=>({id,previous_id:null,revision_id:"rev-001",title:"Synthetic test report",reference:"fixture-report",kind:"reported_test",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:null,notes:null,...over});
const assoc=(id="assoc-1",over={})=>({id,previous_id:null,requirement_id:"req-1",evidence_id:"ev-1",state:"proposed",reason:"Documentary candidate only",...over});
const passed=[];
async function test(name,fn){await fn();passed.push(name);console.log("PASS",name)}
async function rejects(fn,code){await assert.rejects(fn,e=>e instanceof Error&&(!code||e.message===code))}
async function imported(state,raw){const p=await P.previewImport(state,scope,raw);return P.confirmImport(state,scope,raw,p,"confirm")}
(async()=>{
 const core=await P1.assemble(scope,ids,cfg,[]),v1=await P1.exportWorkspace(core,scope);
 const blank=await P.empty(scope),start=await P.assemble(scope,ids,cfg,[]);
 let s=start;
 await test("v1 migration preserves exact core and old saved digest",async()=>{
  const migrated=await P.restoreSaved(v1,scope,core.snapshot_digest);eq(migrated,start);assert.equal(migrated.core_digest,core.snapshot_digest);
  await rejects(()=>P.restoreSaved(v1,scope,"sha256:"+"0".repeat(64)),"LOCAL_SLOT_INVALID");
  eq((await imported(blank,v1)).workspace,start);
 });
 await test("Navigator source labels derived from existing model",async()=>{
  s=await P.append(s,scope,"requirements",req("req-1",{title:"False label"}));const r=s.ledger.requirements[0];
  assert.equal(r.title,M.tasks.find(t=>t.id==="scope").title);assert.equal(r.reference,"Navigator:scope");assert.equal(r.edition,M.version);
 });
 await test("manual source reference remains unassessed candidate",async()=>{
  s=await P.append(s,scope,"requirements",req("req-manual",{basis:"user_reference",topic_id:null,title:"Fixture specification",reference:"Internal specimen",edition:"v1",locator:"clause 2",applicability:"unassessed"}));
  assert.equal(s.ledger.requirements[1].basis,"user_reference");
 });
 await test("independent collection and review metadata",async()=>{
  s=await P.append(s,scope,"evidence",evidence());assert.equal(s.ledger.evidence[0].collection_state,"reported_collected");assert.equal(s.ledger.evidence[0].review_state,"needs_review");
 });
 await test("same revision association and current inventory",async()=>{
  s=await P.append(s,scope,"associations",assoc());assert.equal(P.current(s).associations[0].historical,false);
 });
 const baseline=s;
 await test("reject missing revision and unknown Navigator topic",async()=>{
  await rejects(()=>P.append(s,scope,"requirements",req("bad",{revision_id:"missing"})),"CONFIGURATION_REFERENCE_INVALID");
  await rejects(()=>P.append(s,scope,"requirements",req("bad",{topic_id:"missing"})),"NAVIGATOR_TOPIC_MISMATCH");
 });
 await test("reject cross revision association",async()=>{
  const x=await P.append(s,scope,"evidence",evidence("ev-other",{revision_id:"rev-002"}));
  await rejects(()=>P.append(x,scope,"associations",assoc("bad",{evidence_id:"ev-other"})),"EVIDENCE_ASSOCIATION_SCOPE");
 });
 await test("reject forged legal approval and trust fields",async()=>{
  await rejects(()=>P.append(s,scope,"requirements",req("bad",{applicability:"applicable"})),"INVALID_ENUM");
  await rejects(()=>P.append(s,scope,"evidence",evidence("bad",{review_state:"verified"})),"INVALID_ENUM");
  await rejects(()=>P.append(s,scope,"evidence",evidence("bad",{physical_verified:true})),"INVALID_FIELDS");
 });
 await test("reject duplicate IDs and repeated proposed link",async()=>{
  await rejects(()=>P.append(s,scope,"evidence",evidence("req-1")),"DUPLICATE_MANAGER_ID");
  await rejects(()=>P.append(s,scope,"associations",assoc("bad")),"ASSOCIATION_TRANSITION_INVALID");
 });
 await test("append evidence correction, retain old association as historical",async()=>{
  s=await P.append(s,scope,"evidence",evidence("ev-2",{previous_id:"ev-1",review_state:"unreviewed"}));
  assert.equal(s.ledger.evidence.length,2);assert.equal(P.current(s).evidence[0].id,"ev-2");assert.equal(P.current(s).associations[0].historical,true);
  await rejects(()=>P.append(s,scope,"associations",assoc("bad")),"HISTORICAL_ASSOCIATION_TARGET");
 });
 await test("reject stale and cross-scope predecessors",async()=>{
  await rejects(()=>P.append(s,scope,"evidence",evidence("bad",{previous_id:"ev-1"})),"MANAGER_PREDECESSOR_MISMATCH");
  await rejects(()=>P.append(s,scope,"evidence",evidence("bad",{previous_id:"ev-2",revision_id:"rev-002"})),"MANAGER_PREDECESSOR_MISMATCH");
 });
 await test("explicit re-association, withdrawal and re-proposal",async()=>{
  s=await P.append(s,scope,"associations",assoc("assoc-2",{evidence_id:"ev-2"}));
  s=await P.append(s,scope,"associations",assoc("assoc-3",{previous_id:"assoc-2",evidence_id:"ev-2",state:"withdrawn",reason:"Correction"}));
  assert.equal(P.current(s).associations.find(x=>x.evidence_id==="ev-2").state,"withdrawn");
  s=await P.append(s,scope,"associations",assoc("assoc-4",{previous_id:"assoc-3",evidence_id:"ev-2"}));
  assert.equal(P.current(s).associations.find(x=>x.evidence_id==="ev-2").state,"proposed");
 });
 await test("requirement revision does not promote or transfer links",async()=>{
  s=await P.append(s,scope,"requirements",req("req-2",{previous_id:"req-1",applicability:"needs_scope_review"}));
  assert(P.current(s).associations.every(a=>a.historical));assert(P.current(s).requirements.some(r=>r.id==="req-2"));
 });
 await test("legacy archive source reference retains original record",async()=>{
  const nav=N.record(M,N.defaults(M),["scope"]);
  let legacy=D.restore(M,nav).dossier;
  legacy=D.upsert(M,legacy,{register:"technical",title:"Legacy document",reference:"DOC-001",revision:"v1",date:"2026-12-19",status:"collected",task_id:"scope",notes:"Self-reported"});
  const before=s.ledger;s=(await imported(s,JSON.stringify(legacy))).workspace;eq(s.ledger,before);
  const ref={content_digest:s.legacy_imports[0].content_digest,record_id:1};
  s=await P.append(s,scope,"evidence",evidence("ev-legacy",{kind:"legacy_record",legacy_ref:ref,title:"Legacy document",reference:"DOC-001"}));
  eq(s.ledger.evidence.at(-1).legacy_ref,ref);
  await rejects(()=>P.append(s,scope,"evidence",evidence("bad",{kind:"legacy_record",legacy_ref:{...ref,record_id:2}})),"LEGACY_RECORD_INVALID");
 });
 await test("ordinary core edits preserve documentary ledger",async()=>{
  const newIds=I.renameSubject(s.identity,scope,"instance","unit-001","Renamed fixture");
  const x=await P.assemble(scope,newIds,s.configuration,s.legacy_imports,s.ledger);eq(x.ledger,s.ledger);
 });
 await test("v2 full fresh restore, byte exact replay",async()=>{
  const raw=await P.exportWorkspace(s,scope),result=await imported(blank,raw);eq(result.workspace,s);
  assert.equal(await P.exportWorkspace(result.workspace,scope),raw);assert.equal((await imported(s,raw)).status,"duplicate");
  assert.equal((await P.previewImport(s,scope,await P.exportWorkspace(baseline,scope))).status,"conflict");
 });
 await test("compatible v1 extension never removes the ledger",async()=>{
  const newIds=I.addModel(ids,scope,{id:"extra-model",name:"Additional model",manufacturer:null,model_code:null,architecture:null});
  const old=await P1.assemble(scope,newIds,cfg,[]);
  const result=await imported(baseline,await P1.exportWorkspace(old,scope));eq(result.workspace.ledger,baseline.ledger);assert.equal(result.workspace.identity.models.length,ids.models.length+1);
  assert.equal((await imported(baseline,v1)).status,"duplicate");
 });
 await test("reject stale preview and hostile raw JSON",async()=>{
  const raw=await P.exportWorkspace(baseline,scope),p=await P.previewImport(blank,scope,raw);
  await rejects(()=>P.confirmImport(start,scope,raw,p,"confirm"),"STALE_OR_CHANGED_PREVIEW");
  await rejects(()=>P.previewImport(s,scope,'{"a":1,"a":2}'),"DUPLICATE_KEY");
  const canceled=await P.confirmImport(blank,scope,raw,p,"cancel");eq(canceled.workspace,blank);
 });
 await test("nested core digest and outer ledger tamper detected",async()=>{
  const bad=clone(s);bad.ledger.evidence[0].title="Changed";
  await rejects(()=>P.validate(bad,scope),"WORKSPACE_DIGEST_MISMATCH");
  const coreBad=clone(s);coreBad.core_digest="sha256:"+"0".repeat(64);
  await rejects(()=>P.validate(coreBad,scope),"WORKSPACE_DIGEST_MISMATCH");
 });
 await test("cross scope rejection and exact independent outer hash",async()=>{
  await rejects(()=>P.validate(s,{...scope,project_id:"foreign"}),"SCOPE_MISMATCH");
  const {snapshot_digest,...workspace}=s;
  assert.equal(await P1.codec.hashText(P1.codec.encode({profile:P.PROFILE,workspace})),snapshot_digest);
 });
 console.log("RC-013A.4 NODE",JSON.stringify({status:"PASS",checks:passed.length,requirements:s.ledger.requirements.length,evidence:s.ledger.evidence.length,associations:s.ledger.associations.length,meaning:"OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY"}));
})().catch(e=>{console.error(e);process.exitCode=1});
