"use strict";
const assert=require("node:assert/strict");
const P1=require("../RC-013B.1D/portable.js"),A=require("../RC-013A.4/manager.js"),R=require("./risk.js");
const I=require("../RC-013B.1B/identity.js"),N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),M=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json");
const ids=require("../RC-013B.1B/fixture.json"),cfg=require("../RC-013B.1C/fixture.json"),scope=ids.scope;
const eq=(a,b)=>assert.equal(P1.codec.encode(a),P1.codec.encode(b)),copy=x=>JSON.parse(JSON.stringify(x));
const hazard=(id="hazard-1",over={})=>({id,previous_id:null,revision_id:"rev-001",title:"Synthetic contact hazard",category:"mechanical",scenario:"Illustrative maintenance context",persons:null,harm:"Reported possible injury",legacy_ref:null,notes:null,...over});
const measure=(id="measure-1",over={})=>({id,previous_id:null,hazard_id:"hazard-1",title:"Candidate design measure",description:"Documentary placeholder, not a safety instruction",kind:"design_measure",implementation_state:"planned",review_state:"unreviewed",notes:null,...over});
const assessment=(id="assessment-1",over={})=>({id,previous_id:null,hazard_id:"hazard-1",phase:"initial",method:"Synthetic method reference",severity:null,likelihood:null,exposure:null,estimate:null,rationale:"No verified estimates",mitigation_ids:[],review_state:"needs_review",...over});
const link=(id="risklink-1",over={})=>({id,previous_id:null,mitigation_id:"measure-1",evidence_id:"ev-1",state:"proposed",reason:"Documentary candidate only",...over});
const ev=(id="ev-1",over={})=>({id,previous_id:null,revision_id:"rev-001",title:"Fixture evidence",reference:"Report",kind:"reported_test",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:null,notes:null,...over});
let checks=0;
async function test(name,fn){await fn();checks++;console.log("PASS",name)}
const reject=(fn,code)=>assert.rejects(fn,e=>e instanceof Error&&(!code||e.message===code));
async function importOne(s,raw){const p=await R.previewImport(s,scope,raw);return R.confirmImport(s,scope,raw,p,"confirm")}
(async()=>{
 const v1=await P1.assemble(scope,ids,cfg,[]),raw1=await P1.exportWorkspace(v1,scope);
 let v2=await A.assemble(scope,ids,cfg,[]);
 v2=await A.append(v2,scope,"requirements",{id:"req-1",previous_id:null,revision_id:"rev-001",basis:"navigator_topic",topic_id:"scope",title:"",reference:"",edition:null,locator:null,applicability:"unassessed",notes:null});
 v2=await A.append(v2,scope,"evidence",ev());v2=await A.append(v2,scope,"evidence",ev("ev-other",{revision_id:"rev-002"}));
 const raw2=await A.exportWorkspace(v2,scope),blank=await R.empty(scope);
 let s=await R.restoreSaved(raw2,scope,v2.snapshot_digest);
 await test("v1 and v2 saved slot migration preserves commitments",async()=>{
  const x=await R.restoreSaved(raw1,scope,v1.snapshot_digest);assert.equal(x.core_digest,v1.snapshot_digest);eq(x.risk,R.emptyRisk());
  assert.equal(s.manager_digest,v2.snapshot_digest);eq(s.ledger,v2.ledger);eq(s.risk,R.emptyRisk());
  await reject(()=>R.restoreSaved(raw2,scope,"sha256:"+"0".repeat(64)),"LOCAL_SLOT_INVALID");
  eq((await importOne(blank,raw2)).workspace,s);
 });
 await test("hazards bound to exact configuration revision",async()=>{
  s=await R.append(s,scope,"hazards",hazard());s=await R.append(s,scope,"hazards",hazard("hazard-other",{revision_id:"rev-002"}));
  assert.equal(R.riskCurrent(s).hazards.length,2);
  await reject(()=>R.append(s,scope,"hazards",hazard("bad",{revision_id:"missing"})),"CONFIGURATION_REFERENCE_INVALID");
 });
 await test("unknown risk factors retained without invented numeric score",async()=>{
  s=await R.append(s,scope,"assessments",assessment());const r=s.risk.assessments[0];
  assert.equal(r.severity,null);assert.equal(r.estimate,null);assert.equal(r.review_state,"needs_review");
 });
 await test("mitigation implementation and review independently declared",async()=>{
  s=await R.append(s,scope,"mitigations",measure());assert.equal(s.risk.mitigations[0].implementation_state,"planned");
  assert.equal(s.risk.mitigations[0].review_state,"unreviewed");
 });
 await test("residual candidate needs explicit mitigation versions",async()=>{
  await reject(()=>R.append(s,scope,"assessments",assessment("bad",{phase:"residual_candidate"})),"ASSESSMENT_PHASE_MISMATCH");
  await reject(()=>R.append(s,scope,"assessments",assessment("bad",{mitigation_ids:["measure-1"]})),"ASSESSMENT_PHASE_MISMATCH");
  s=await R.append(s,scope,"assessments",assessment("residual-1",{phase:"residual_candidate",mitigation_ids:["measure-1"],estimate:"Prospective estimate",rationale:"Assumes planned measure; not verified"}));
  eq(s.risk.assessments.at(-1).mitigation_ids,["measure-1"]);
 });
 await test("mitigation references cannot cross hazard",async()=>{
  const x=await R.append(s,scope,"mitigations",measure("measure-other",{hazard_id:"hazard-other"}));
  await reject(()=>R.append(x,scope,"assessments",assessment("bad",{phase:"residual_candidate",mitigation_ids:["measure-other"]})),"HISTORICAL_MITIGATION_TARGET");
  await reject(()=>R.append(s,scope,"assessments",assessment("bad",{phase:"residual_candidate",mitigation_ids:["measure-1","measure-1"]})),"DUPLICATE_MITIGATION_REFERENCE");
 });
 await test("propose evidence link on exact configuration",async()=>{
  s=await R.append(s,scope,"mitigation_links",link());assert.equal(R.riskCurrent(s).mitigation_links[0].historical,false);
  await reject(()=>R.append(s,scope,"mitigation_links",link("bad",{evidence_id:"ev-other"})),"MITIGATION_EVIDENCE_SCOPE");
  await reject(()=>R.append(s,scope,"mitigation_links",link("bad")),"RISK_LINK_TRANSITION_INVALID");
 });
 const first=s;
 await test("reject unqualified authority and forged states",async()=>{
  await reject(()=>R.append(s,scope,"hazards",hazard("bad",{approved:true})),"INVALID_FIELDS");
  await reject(()=>R.append(s,scope,"mitigations",measure("bad",{implementation_state:"verified"})),"INVALID_ENUM");
  await reject(()=>R.append(s,scope,"assessments",assessment("bad",{review_state:"acceptable"})),"INVALID_ENUM");
  await reject(()=>R.append(s,scope,"mitigations",measure("ev-1")),"DUPLICATE_RISK_ID");
 });
 await test("measure correction leaves prior residual and evidence link historical",async()=>{
  s=await R.append(s,scope,"mitigations",measure("measure-2",{previous_id:"measure-1",implementation_state:"reported_implemented"}));
  const c=R.riskCurrent(s);assert(c.assessments.find(a=>a.id==="residual-1").historical);assert(c.mitigation_links[0].historical);
  await reject(()=>R.append(s,scope,"mitigations",measure("bad",{previous_id:"measure-1"})),"RISK_PREDECESSOR_MISMATCH");
  await reject(()=>R.append(s,scope,"assessments",assessment("bad",{phase:"residual_candidate",mitigation_ids:["measure-1"]})),"HISTORICAL_MITIGATION_TARGET");
  await reject(()=>R.append(s,scope,"mitigation_links",link("bad")),"HISTORICAL_MITIGATION_EVIDENCE_TARGET");
 });
 await test("explicit residual reassessment, no automatic transfer",async()=>{
  s=await R.append(s,scope,"assessments",assessment("residual-2",{previous_id:"residual-1",phase:"residual_candidate",mitigation_ids:["measure-2"],estimate:"Unverified candidate"}));
  assert(!R.riskCurrent(s).assessments.find(a=>a.id==="residual-2").historical);
 });
 await test("historical link withdrawal and explicit replacement link",async()=>{
  s=await R.append(s,scope,"mitigation_links",link("risklink-2",{previous_id:"risklink-1",state:"withdrawn",reason:"Superseded measure"}));
  s=await R.append(s,scope,"mitigation_links",link("risklink-3",{mitigation_id:"measure-2"}));
  assert.equal(R.riskCurrent(s).mitigation_links.filter(l=>l.state==="proposed"&&!l.historical).length,1);
 });
 await test("correcting A.4 evidence keeps risk ledger, makes dependent link historical",async()=>{
  const before=s.risk;s=await R.append(s,scope,"evidence",ev("ev-2",{previous_id:"ev-1",title:"Corrected reference"}));
  eq(s.risk,before);assert(R.riskCurrent(s).mitigation_links.find(l=>l.id==="risklink-3").historical);
  await reject(()=>R.append(s,scope,"mitigation_links",link("bad",{mitigation_id:"measure-2"})),"HISTORICAL_MITIGATION_EVIDENCE_TARGET");
 });
 await test("correcting hazard keeps older measures and estimates historical",async()=>{
  s=await R.append(s,scope,"hazards",hazard("hazard-2",{previous_id:"hazard-1",title:"Corrected hazard"}));
  assert(R.riskCurrent(s).mitigations.every(m=>m.historical));assert(R.riskCurrent(s).assessments.every(a=>a.historical));
  await reject(()=>R.append(s,scope,"mitigations",measure("bad")),"HISTORICAL_HAZARD_TARGET");
  await reject(()=>R.append(s,scope,"hazards",hazard("bad",{previous_id:"hazard-2",revision_id:"rev-002"})),"RISK_PREDECESSOR_MISMATCH");
 });
 await test("preserve original archived risk-register lineage",async()=>{
  const nav=N.record(M,N.defaults(M),["scope"]);
  let d=D.restore(M,nav).dossier;d=D.upsert(M,d,{register:"risk",title:"Legacy hazard",reference:"LEGACY",revision:"",date:"2026-12-19",status:"review_needed",task_id:"scope",notes:"Self-reported"});
  const before=s.risk;s=(await importOne(s,JSON.stringify(d))).workspace;eq(s.risk,before);
  const ref={content_digest:s.legacy_imports[0].content_digest,record_id:1};
  s=await R.append(s,scope,"hazards",hazard("legacy-hazard",{legacy_ref:ref,title:"Legacy hazard"}));
  eq(s.risk.hazards.at(-1).legacy_ref,ref);
  await reject(()=>R.append(s,scope,"hazards",hazard("bad",{legacy_ref:{...ref,record_id:99}})),"LEGACY_RISK_RECORD_INVALID");
 });
 await test("A.3A core edits preserve both documentary ledgers",async()=>{
  const newIds=I.renameSubject(s.identity,scope,"instance","unit-001","Renamed fixture");
  const x=await R.assemble(scope,newIds,s.configuration,s.legacy_imports,s.ledger,s.risk);eq(x.risk,s.risk);eq(x.ledger,s.ledger);
 });
 await test("compatible v2 extension preserves risk history",async()=>{
  const newIds=I.addModel(ids,scope,{id:"extra-model",name:"Additional model",manufacturer:null,model_code:null,architecture:null});
  const old=await A.assemble(scope,newIds,cfg,[],v2.ledger);
  const x=await importOne(first,await A.exportWorkspace(old,scope));eq(x.workspace.risk,first.risk);assert.equal(x.workspace.identity.models.length,ids.models.length+1);
 });
 await test("compatible v1 extension preserves both ledgers",async()=>{
  const newIds=I.addModel(ids,scope,{id:"extra-model",name:"Additional model",manufacturer:null,model_code:null,architecture:null});
  const old=await P1.assemble(scope,newIds,cfg,[]);
  const x=await importOne(first,await P1.exportWorkspace(old,scope));eq(x.workspace.risk,first.risk);eq(x.workspace.ledger,first.ledger);
 });
 await test("v3 full restore, byte-identical export and no replay duplication",async()=>{
  const raw=await R.exportWorkspace(s,scope),x=await importOne(blank,raw);eq(x.workspace,s);
  assert.equal(await R.exportWorkspace(x.workspace,scope),raw);assert.equal((await importOne(s,raw)).status,"duplicate");
  assert.equal((await R.previewImport(s,scope,await R.exportWorkspace(first,scope))).status,"conflict");
 });
 await test("v3 stale preview and hostile JSON leave workspace unchanged",async()=>{
  const raw=await R.exportWorkspace(first,scope),p=await R.previewImport(blank,scope,raw);
  await reject(()=>R.confirmImport(s,scope,raw,p,"confirm"),"STALE_OR_CHANGED_PREVIEW");
  await reject(()=>R.previewImport(s,scope,'{"a":1,"a":2}'),"DUPLICATE_KEY");
  eq((await R.confirmImport(blank,scope,raw,p,"cancel")).workspace,blank);
 });
 await test("risk and manager digest tamper fail; no cross-project restore",async()=>{
  const bad=copy(s);bad.risk.hazards[0].title="Changed";
  await reject(()=>R.validate(bad,scope),"WORKSPACE_DIGEST_MISMATCH");
  const nested=copy(s);nested.manager_digest="sha256:"+"0".repeat(64);
  await reject(()=>R.validate(nested,scope),"WORKSPACE_DIGEST_MISMATCH");
  await reject(()=>R.validate(s,{...scope,project_id:"foreign"}),"SCOPE_MISMATCH");
  const {snapshot_digest,...workspace}=s;
  assert.equal(await P1.codec.hashText(P1.codec.encode({profile:R.PROFILE,workspace})),snapshot_digest);
 });
 console.log("RC-013A.5 NODE",JSON.stringify({status:"PASS",checks,hazards:s.risk.hazards.length,assessments:s.risk.assessments.length,mitigations:s.risk.mitigations.length,mitigation_links:s.risk.mitigation_links.length,meaning:"OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY"}));
})().catch(e=>{console.error(e);process.exitCode=1});
