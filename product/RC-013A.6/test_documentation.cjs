"use strict";
const assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const P1=require("../RC-013B.1D/portable.js"),A=require("../RC-013A.4/manager.js"),R=require("../RC-013A.5/risk.js"),T=require("./documentation.js");
const I=require("../RC-013B.1B/identity.js"),N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),M=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json");
const ids=require("../RC-013B.1B/fixture.json"),cfg=require("../RC-013B.1C/fixture.json"),scope=ids.scope;
const eq=(a,b)=>assert.equal(P1.codec.encode(a),P1.codec.encode(b)),copy=x=>JSON.parse(JSON.stringify(x));
const requirement={id:"req-1",previous_id:null,revision_id:"rev-001",basis:"navigator_topic",topic_id:"scope",title:"",reference:"",edition:null,locator:null,applicability:"unassessed",notes:null};
const evidence=(id="ev-1",over={})=>({id,previous_id:null,revision_id:"rev-001",title:"Fixture evidence",reference:"Report",kind:"reported_test",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:null,notes:null,...over});
const hazard={id:"hazard-1",previous_id:null,revision_id:"rev-001",title:"Synthetic hazard",category:"mechanical",scenario:"Documentary fixture",persons:null,harm:"Reported possible harm",legacy_ref:null,notes:null};
const mitigation=(id="measure-1",over={})=>({id,previous_id:null,hazard_id:"hazard-1",title:"Candidate measure",description:"Documentary placeholder",kind:"design_measure",implementation_state:"planned",review_state:"unreviewed",notes:null,...over});
const assessment={id:"assessment-1",previous_id:null,hazard_id:"hazard-1",phase:"residual_candidate",method:"Fixture method",severity:null,likelihood:null,exposure:null,estimate:null,rationale:"Prospective candidate only",mitigation_ids:["measure-1"],review_state:"needs_review"};
const targets=[{kind:"requirement",id:"req-1"},{kind:"evidence",id:"ev-1"},{kind:"hazard",id:"hazard-1"},{kind:"assessment",id:"assessment-1"},{kind:"mitigation",id:"measure-1"}];
const doc=(id="doc-1",over={})=>({id,previous_id:null,revision_id:"rev-001",title:"Synthetic technical report",category:"test_validation",reference:"DOC-001",document_revision:"v1",document_date:"2026-12-19",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:null,targets:[],notes:null,...over});
let checks=0;
async function test(name,fn){await fn();checks++;console.log("PASS",name)}
const reject=(fn,code)=>assert.rejects(fn,e=>e instanceof Error&&(!code||e.message===code));
async function importOne(s,raw){const p=await T.previewImport(s,scope,raw);return T.confirmImport(s,scope,raw,p,"confirm")}
(async()=>{
 const v1=await P1.assemble(scope,ids,cfg,[]),raw1=await P1.exportWorkspace(v1,scope);
 let v2=await A.assemble(scope,ids,cfg,[]);v2=await A.append(v2,scope,"requirements",requirement);
 v2=await A.append(v2,scope,"evidence",evidence());v2=await A.append(v2,scope,"evidence",evidence("ev-other",{revision_id:"rev-002"}));
 const raw2=await A.exportWorkspace(v2,scope);
 let v3=await R.assemble(scope,ids,cfg,[],v2.ledger);
 v3=await R.append(v3,scope,"hazards",hazard);v3=await R.append(v3,scope,"mitigations",mitigation());v3=await R.append(v3,scope,"assessments",assessment);
 const raw3=await R.exportWorkspace(v3,scope),blank=await T.empty(scope);
 let s=await T.restoreSaved(raw3,scope,v3.snapshot_digest);
 await test("v1 v2 v3 migrations preserve exact prior commitments",async()=>{
  const x=await T.restoreSaved(raw1,scope,v1.snapshot_digest),y=await T.restoreSaved(raw2,scope,v2.snapshot_digest);
  assert.equal(x.core_digest,v1.snapshot_digest);assert.equal(y.manager_digest,v2.snapshot_digest);
  assert.equal(s.risk_digest,v3.snapshot_digest);eq(s.ledger,v3.ledger);eq(s.risk,v3.risk);eq(s.documentation,T.emptyDocumentation());
  await reject(()=>T.restoreSaved(raw3,scope,"sha256:"+"0".repeat(64)),"LOCAL_SLOT_INVALID");
  eq((await importOne(blank,raw3)).workspace,s);
 });
 await test("register document and exact current references to all five record types",async()=>{
  eq(T.availableTargets(s,"rev-001"),targets);
  s=await T.append(s,scope,"documents",doc("doc-1",{targets}));
  const d=T.documentationCurrent(s)[0];assert.equal(d.revision_id,"rev-001");assert.equal(d.target_status.length,5);assert(!d.needs_target_review);
  assert.equal(d.collection_state,"reported_collected");assert.equal(d.review_state,"needs_review");
 });
 await test("independent revision and unknown metadata",async()=>{
  s=await T.append(s,scope,"documents",doc("doc-other",{revision_id:"rev-002",category:"drawings_schematics",document_date:null,document_revision:null,collection_state:"unknown",review_state:"unreviewed",targets:[{kind:"evidence",id:"ev-other"}]}));
  eq(T.availableTargets(s,"rev-002"),[{kind:"evidence",id:"ev-other"}]);
  assert.equal(s.documentation.documents[1].document_date,null);
 });
 await test("reject missing configuration and foreign or mistyped target",async()=>{
  await reject(()=>T.append(s,scope,"documents",doc("bad",{revision_id:"missing"})),"CONFIGURATION_REFERENCE_INVALID");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{targets:[{kind:"evidence",id:"ev-other"}]})),"DOCUMENT_TARGET_NOT_CURRENT");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{targets:[{kind:"hazard",id:"ev-1"}]})),"DOCUMENT_TARGET_NOT_CURRENT");
 });
 await test("validate imported reference scope independent of append API",async()=>{
  const d=copy(s.documentation);d.documents[0].targets=[{kind:"evidence",id:"ev-other"}];
  await reject(()=>T.assemble(scope,s.identity,s.configuration,s.legacy_imports,s.ledger,s.risk,d),"DOCUMENT_TARGET_SCOPE");
 });
 await test("duplicate references and collisions rejected",async()=>{
  await reject(()=>T.append(s,scope,"documents",doc("bad",{targets:[targets[0],targets[0]]})),"DUPLICATE_DOCUMENT_TARGET");
  await reject(()=>T.append(s,scope,"documents",doc("ev-1")),"DUPLICATE_DOCUMENT_ID");
 });
 await test("date and reported digest are bounded and strictly typed",async()=>{
  await reject(()=>T.append(s,scope,"documents",doc("bad",{document_date:"2026-02-30"})),"INVALID_DOCUMENT_DATE");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{reported_digest:"not-a-digest"})),"INVALID_DIGEST");
  const x=await T.append(s,scope,"documents",doc("hash-ref",{reported_digest:"sha256:"+"a".repeat(64)}));
  assert.equal(x.documentation.documents.at(-1).reported_digest,"sha256:"+"a".repeat(64));
 });
 await test("no legal or verification status accepted",async()=>{
  await reject(()=>T.append(s,scope,"documents",doc("bad",{review_state:"approved"})),"INVALID_ENUM");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{collection_state:"verified"})),"INVALID_ENUM");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{conformity:true})),"INVALID_FIELDS");
 });
 const first=s;
 await test("index scoped to one revision and deterministic",async()=>{
  const raw=await T.exportIndex(s,scope,"rev-001"),index=JSON.parse(raw);
  assert.equal(raw,await T.exportIndex(s,scope,"rev-001"));assert.equal(index.documents.length,1);assert.equal(index.documents[0].id,"doc-1");
  assert.equal(index.category_counts.test_validation,1);assert.equal(index.category_counts.drawings_schematics,0);
  assert.equal(index.workspace_digest,s.snapshot_digest);assert.equal(index.configuration_digest,cfg.revisions[0].snapshot_digest);
  assert.equal(index.meaning,"DOCUMENTARY_INDEX_ONLY_NOT_CONFORMITY");
  const {index_digest,...body}=index;
  const independent="sha256:"+createHash("sha256").update(P1.codec.encode({profile:T.INDEX_PROFILE,index:body}),"utf8").digest("hex");
  assert.equal(index_digest,independent);
  await reject(()=>T.exportIndex(s,scope,"missing"),"CONFIGURATION_REFERENCE_INVALID");
 });
 await test("append document correction without overwriting",async()=>{
  s=await T.append(s,scope,"documents",doc("doc-2",{previous_id:"doc-1",document_revision:"v2",targets}));
  assert.equal(s.documentation.documents.length,3);assert.equal(s.documentation.documents[0].document_revision,"v1");
  assert(T.documentationCurrent(s).some(d=>d.id==="doc-2"));assert(!T.documentationCurrent(s).some(d=>d.id==="doc-1"));
  await reject(()=>T.append(s,scope,"documents",doc("bad",{previous_id:"doc-1"})),"DOCUMENT_PREDECESSOR_MISMATCH");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{previous_id:"doc-2",revision_id:"rev-002"})),"DOCUMENT_PREDECESSOR_MISMATCH");
 });
 await test("A.4 evidence correction preserves document links as historical",async()=>{
  const before=s.documentation;s=await T.append(s,scope,"evidence",evidence("ev-2",{previous_id:"ev-1",title:"Corrected evidence"}));
  eq(s.documentation,before);const d=T.documentationCurrent(s).find(d=>d.id==="doc-2");
  assert(d.needs_target_review);assert(d.target_status.find(t=>t.id==="ev-1").historical);
  await reject(()=>T.append(s,scope,"documents",doc("bad",{previous_id:"doc-2",targets})),"DOCUMENT_TARGET_NOT_CURRENT");
 });
 await test("A.5 measure correction marks dependent assessment and measure historical",async()=>{
  const before=s.documentation;s=await T.append(s,scope,"mitigations",mitigation("measure-2",{previous_id:"measure-1",implementation_state:"reported_implemented"}));
  eq(s.documentation,before);const d=T.documentationCurrent(s).find(d=>d.id==="doc-2");
  assert(d.target_status.find(t=>t.id==="measure-1").historical);assert(d.target_status.find(t=>t.id==="assessment-1").historical);
 });
 await test("explicit current references after correction",async()=>{
  const available=T.availableTargets(s,"rev-001");
  assert(available.some(t=>t.id==="ev-2"));assert(!available.some(t=>t.id==="ev-1"||t.id==="assessment-1"));
  s=await T.append(s,scope,"documents",doc("doc-3",{previous_id:"doc-2",document_revision:"v3",targets:available}));
  assert(!T.documentationCurrent(s).find(d=>d.id==="doc-3").needs_target_review);
  assert(s.documentation.documents.find(d=>d.id==="doc-2").targets.some(t=>t.id==="ev-1"));
 });
 await test("legacy reference preserves source context and exact original ID",async()=>{
  const nav=N.record(M,N.defaults(M),["scope"]);
  let d=D.restore(M,nav).dossier;
  d=D.upsert(M,d,{register:"technical",title:"Archived drawing",reference:"DRAW-01",revision:"A",date:"2026-12-19",status:"collected",task_id:"scope",notes:"Self-reported"});
  d=D.upsert(M,d,{register:"risk",title:"Original risk",reference:"RISK-01",revision:"",date:"",status:"review_needed",task_id:"scope",notes:"Original context"});
  const before=s.documentation;s=(await importOne(s,JSON.stringify(d))).workspace;eq(s.documentation,before);
  const ref={content_digest:s.legacy_imports[0].content_digest,record_id:1};
  s=await T.append(s,scope,"documents",doc("legacy-doc",{title:"Archived drawing",reference:"DRAW-01",legacy_ref:ref}));
  eq(s.documentation.documents.at(-1).legacy_ref,ref);
  eq(JSON.parse(s.legacy_imports[0].source_text),d);
  await reject(()=>T.append(s,scope,"documents",doc("bad",{legacy_ref:{...ref,record_id:2}})),"LEGACY_DOCUMENT_INVALID");
  await reject(()=>T.append(s,scope,"documents",doc("bad",{previous_id:"legacy-doc",legacy_ref:null})),"DOCUMENT_PREDECESSOR_MISMATCH");
 });
 await test("ordinary core edits preserve all three ledgers",async()=>{
  const renamed=I.renameSubject(s.identity,scope,"instance","unit-001","Renamed fixture");
  const x=await T.assemble(scope,renamed,s.configuration,s.legacy_imports,s.ledger,s.risk,s.documentation);
  eq(x.ledger,s.ledger);eq(x.risk,s.risk);eq(x.documentation,s.documentation);
 });
 await test("compatible v1 v2 v3 extensions never remove document history",async()=>{
  const newIds=I.addModel(ids,scope,{id:"extra-model",name:"Additional model",manufacturer:null,model_code:null,architecture:null});
  const old1=await P1.assemble(scope,newIds,cfg,[]),old2=await A.assemble(scope,newIds,cfg,[],v2.ledger),old3=await R.assemble(scope,newIds,cfg,[],v3.ledger,v3.risk);
  for(const raw of [await P1.exportWorkspace(old1,scope),await A.exportWorkspace(old2,scope),await R.exportWorkspace(old3,scope)]){
   const x=await importOne(first,raw);eq(x.workspace.documentation,first.documentation);eq(x.workspace.risk,first.risk);eq(x.workspace.ledger,first.ledger);
   assert.equal(x.workspace.identity.models.length,ids.models.length+1);
  }
 });
 await test("v4 exact restore and replay, divergent old document history blocked",async()=>{
  const raw=await T.exportWorkspace(s,scope),x=await importOne(blank,raw);eq(x.workspace,s);
  assert.equal(await T.exportWorkspace(x.workspace,scope),raw);assert.equal((await importOne(s,raw)).status,"duplicate");
  assert.equal((await T.previewImport(s,scope,await T.exportWorkspace(first,scope))).status,"conflict");
 });
 await test("preview invalidation, cancellation and hostile JSON",async()=>{
  const raw=await T.exportWorkspace(first,scope),p=await T.previewImport(blank,scope,raw);
  await reject(()=>T.confirmImport(s,scope,raw,p,"confirm"),"STALE_OR_CHANGED_PREVIEW");
  await reject(()=>T.previewImport(s,scope,'{"a":1,"a":2}'),"DUPLICATE_KEY");
  eq((await T.confirmImport(blank,scope,raw,p,"cancel")).workspace,blank);
 });
 await test("nested commitments, tamper detection and exact scope",async()=>{
  const bad=copy(s);bad.documentation.documents[0].title="Changed";
  await reject(()=>T.validate(bad,scope),"WORKSPACE_DIGEST_MISMATCH");
  const nested=copy(s);nested.risk_digest="sha256:"+"0".repeat(64);
  await reject(()=>T.validate(nested,scope),"WORKSPACE_DIGEST_MISMATCH");
  await reject(()=>T.validate(s,{...scope,project_id:"foreign"}),"SCOPE_MISMATCH");
  const {snapshot_digest,...workspace}=s;
  assert.equal("sha256:"+createHash("sha256").update(P1.codec.encode({profile:T.PROFILE,workspace}),"utf8").digest("hex"),snapshot_digest);
 });
 await test("index cannot be imported as complete workspace",async()=>{
  const raw=await T.exportIndex(s,scope,"rev-001");
  await reject(()=>T.previewImport(s,scope,raw));
 });
 console.log("RC-013A.6 NODE",JSON.stringify({status:"PASS",checks,document_versions:s.documentation.documents.length,current_documents:T.documentationCurrent(s).length,meaning:"OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY"}));
})().catch(e=>{console.error(e);process.exitCode=1});
