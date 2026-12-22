"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),{createHash}=require("node:crypto");
const I=require("../RC-013B.1B/identity.js"),C=require("../RC-013B.1C/configuration.js");
const P=require("../RC-013B.1D/portable.js"),A=require("../RC-013A.4/manager.js"),R=require("../RC-013A.5/risk.js"),T=require("../RC-013A.6/documentation.js");
const N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),M=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json");
const vectors=require("../RC-013A.7.1/historical_vectors.cjs"),G=require("./graph.cjs"),F=require("./carry_forward.cjs");
const {fromB1}=require("../RC-013B.2/context.cjs"),{parse,encode}=P.codec;
const copy=x=>parse(encode(x)),eq=(a,b)=>assert.equal(encode(a),encode(b));
const hash=x=>"sha256:"+createHash("sha256").update(encode(x),"utf8").digest("hex");
const reject=(fn,code)=>assert.rejects(fn,e=>e instanceof Error&&(!code||e.message===code));
const checks=[];
async function check(name,fn){await fn();checks.push(name);console.log("PASS",name)}
const coverage=()=>Object.fromEntries(C.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}]));
async function newRevision(cfg,ids,scope,id,instance,cls,previous){
 return C.appendRevision(cfg,ids,scope,{id,instance_id:instance,observation_class:cls,previous_revision_id:previous?.id??null,
 previous_digest:previous?.snapshot_digest??null,captured_at:null,capture_ref:"Synthetic configuration "+id,coverage:coverage(),commitments:[],source_link_ids:[]});
}
async function fixture(){
 const {scope,raws}=await vectors(I,C,P,A,R,T,N,D,M);
 const origin=await T.validate(parse(raws[3]),scope);
 let s=origin;
 const append=async(kind,row)=>{s=await T.append(s,scope,kind,row)};
 await append("mitigation_links",{id:"mitigation-link-1",previous_id:null,mitigation_id:"measure-1",evidence_id:"ev-1",state:"proposed",reason:"Original synthetic link"});
 await append("evidence",{...s.ledger.evidence[0],id:"ev-2",previous_id:"ev-1",title:"Corrected fixture evidence",reported_digest:"sha256:"+"a".repeat(64)});
 await append("associations",{id:"assoc-2",previous_id:"assoc-1",requirement_id:"req-1",evidence_id:"ev-1",state:"withdrawn",reason:"Original reference superseded"});
 await append("requirements",{...s.ledger.requirements[0],id:"req-2",previous_id:"req-1",applicability:"needs_scope_review",notes:"Review the documentary scope"});
 await append("associations",{id:"assoc-3",previous_id:null,requirement_id:"req-2",evidence_id:"ev-2",state:"proposed",reason:"Candidate link only"});
 await append("requirements",{id:"req-unlinked",previous_id:null,revision_id:"rev-1",basis:"user_reference",topic_id:null,title:"Unlinked fixture requirement",reference:"Synthetic source",edition:null,locator:null,applicability:"unassessed",notes:null});
 await append("mitigations",{...s.risk.mitigations[0],id:"measure-2",previous_id:"measure-1",implementation_state:"reported_implemented",review_state:"needs_review"});
 await append("mitigation_links",{id:"mitigation-link-2",previous_id:null,mitigation_id:"measure-2",evidence_id:"ev-2",state:"proposed",reason:"Re-evaluation candidate"});
 await append("evidence",{id:"ev-manual",previous_id:null,revision_id:"rev-1",title:"Manual fixture — café 🤖",reference:"Synthetic local reference",kind:"reported_test",collection_state:"reported_collected",review_state:"unreviewed",reported_digest:null,legacy_ref:null,notes:"No original test bytes"});
 const ids=I.addInstance(s.identity,scope,{id:"unit-2",name:"Other synthetic unit",model_id:"model-1",kind:"physical",serial_number:null,architecture:null});
 let cfg=s.configuration;
 // The configuration model accepts the expanded identity without changing prior revisions.
 cfg=await newRevision(cfg,ids,scope,"rev-2","unit-1","declared_instance",cfg.revisions.find(r=>r.id==="rev-1"));
 cfg=await newRevision(cfg,ids,scope,"rev-3","unit-1","declared_instance",cfg.revisions.find(r=>r.id==="rev-2"));
 cfg=await newRevision(cfg,ids,scope,"rev-other","unit-2","declared_instance",null);
 s=await T.assemble(scope,ids,cfg,s.legacy_imports,s.ledger,s.risk,s.documentation);
 return {scope,s,origin,originalRaw:raws[3]};
}
(async()=>{
 const out=process.argv[2];if(!out)throw Error("FRESH_OUTPUT_DIRECTORY_REQUIRED");
 const {scope,s,origin,originalRaw}=await fixture(),before=await T.exportWorkspace(s,scope);
 const graph=await G.project(s,scope);
 const node=id=>graph.nodes.find(n=>n.id===id);
 const event=id=>graph.edges.find(e=>e.event?.id===id);
 const req={source_revision_id:"rev-1",target_revision_id:"rev-3",reason:"Synthetic review after declared configuration change",
  selection:[{kind:"requirement",id:"req-2"},{kind:"evidence",id:"ev-2"},{kind:"hazard",id:"hazard-1"},{kind:"mitigation",id:"measure-2"},{kind:"document",id:"doc-1"}]};
 await check("original accepted v4 vector remains byte-identical",async()=>{
  assert.equal(await T.exportWorkspace(origin,scope),originalRaw);
  assert.equal(createHash("sha256").update(originalRaw).digest("hex"),"db6f1bbdf202d2fa21271716ca203233911cbaac2760daf534aeb5aae5487cb4");
 });
 await check("graph deterministic complete exact-version projection",async()=>{
  eq(graph,await G.project(s,scope));eq(graph,await G.verifyProjection(encode(graph),s,scope));
  assert.equal(graph.workspace_digest,s.snapshot_digest);
  assert.equal(graph.nodes.length,s.configuration.revisions.length+s.ledger.requirements.length+s.ledger.evidence.length+
    s.risk.hazards.length+s.risk.assessments.length+s.risk.mitigations.length+s.documentation.documents.length);
  assert.equal(graph.edges.filter(e=>e.event).length,s.ledger.associations.length+s.risk.mitigation_links.length);
  assert.equal(new Set(graph.edges.map(e=>e.edge_digest)).size,graph.edges.length);
  const {graph_digest,...body}=graph;assert.equal(graph_digest,hash({profile:G.PROFILE,graph:body}));
 });
 await check("scope is supplied independently and wrong scope rejected",async()=>reject(()=>G.project(s,{...scope,project_id:"foreign"}),"SCOPE_MISMATCH"));
 await check("tampered source snapshot rejected",async()=>{
  const changed=copy(s);changed.ledger.requirements[0].notes="Uncommitted change";
  await reject(()=>G.project(changed,scope));
 });
 await check("rehashed graph cannot replace exact source projection",async()=>{
  const forged=copy(graph);forged.edges.pop();
  const {graph_digest,...body}=forged;forged.graph_digest=hash({profile:G.PROFILE,graph:body});
  await reject(()=>G.verifyProjection(forged,s,scope),"GRAPH_PROJECTION_MISMATCH");
 });
 await check("record and configuration histories kept separate",async()=>{
  assert.equal(node("req-1").record_position,"superseded");assert.equal(node("req-2").record_position,"head");
  assert.equal(node("req-2").configuration_position,"superseded");
  assert.equal(node("rev-3").configuration_position,"head_of_stream");
  assert.equal(node("rev-other").configuration_position,"head_of_stream");
 });
 await check("old withdrawn and proposed events retained without rebind",async()=>{
  assert.equal(event("assoc-1").status,"historical");assert.equal(event("assoc-1").to.id,"ev-1");
  assert.equal(event("assoc-2").event.state,"withdrawn");assert.equal(event("assoc-2").status,"historical");
  assert.equal(event("assoc-3").status,"proposed_candidate");assert.equal(event("assoc-3").to.id,"ev-2");
 });
 await check("risk ancestry and document target history preserved",async()=>{
  assert.equal(node("assessment-1").dependency_historical,true);
  assert.equal(node("measure-1").record_position,"superseded");
  assert.equal(node("doc-1").needs_target_review,true);
  assert.equal(event("mitigation-link-1").status,"historical");
  assert.equal(event("mitigation-link-2").status,"proposed_candidate");
  assert(graph.edges.some(e=>e.kind==="assessment_assumes_mitigation"&&e.from.id==="assessment-1"&&e.to.id==="measure-1"));
  assert(graph.edges.some(e=>e.kind==="document_references"&&e.from.id==="doc-1"&&e.to.id==="ev-1"));
 });
 await check("requirement inventory counts proposed links not historical or withdrawn ones",async()=>{
  const summary=await G.requirementSummary(s,scope,"rev-1");
  const yes=summary.requirements.find(x=>x.requirement_id==="req-2"),no=summary.requirements.find(x=>x.requirement_id==="req-unlinked");
  assert.deepEqual(yes.candidate_evidence_ids,["ev-2"]);assert.equal(yes.inventory_state,"HAS_PROPOSED_LINK");
  assert.deepEqual(no.candidate_evidence_ids,[]);assert.equal(no.inventory_state,"NO_CURRENT_PROPOSED_LINK");
  assert.equal(summary.requirements.length,2);
  assert.equal((await G.requirementSummary(s,scope,"rev-3")).requirements.length,0);
 });
 await check("B.2 projected evidence exact lineage and conservative trust",async()=>{
  const e=graph.evidence_envelopes.filter(r=>r.evidence_id==="ev-1");
  assert.equal(e.length,2);assert.equal(e[1].previous_revision_digest,e[0].record_digest);
  assert.equal(e[1].source.record_revision,"ev-2");assert.equal(node("ev-2").evidence_envelope_digest,e[1].record_digest);
  assert.equal(e[1].source.kind,"legacy_import");assert.equal(e[1].source.raw_commitment,null);
  assert.equal(e[1].artifact.reported_commitment,null);assert.equal(e[1].observation.class,"assertion");
  assert.equal(e[1].observation.time.value,null);
  assert.equal(node("ev-2").legacy_origin.content_digest,s.ledger.evidence.find(x=>x.id==="ev-2").legacy_ref.content_digest);
  assert.equal(node("ev-2").legacy_origin.record_id,2);
  assert.equal(graph.evidence_envelopes.find(x=>x.evidence_id==="ev-manual").source.kind,"manual");
 });
 await check("legacy source text and original claims never mutated",async()=>assert.equal(await T.exportWorkspace(s,scope),before));
 const preview=await F.previewCarryForward(s,scope,req);
 await check("carry-forward preview deterministic and selection order independent",async()=>{
  eq(preview,await F.previewCarryForward(s,scope,{...req,selection:req.selection.slice().reverse()}));
  assert.equal(preview.entries.length,5);assert.equal(preview.source_workspace_digest,s.snapshot_digest);
  const {plan_digest,...body}=preview;assert.equal(plan_digest,hash({profile:F.PROFILE,plan:body}));
 });
 const confirmed=await F.confirmCarryForward(s,scope,req,preview,"confirm"),result=confirmed.workspace;
 const resultGraph=await G.project(result,scope);
 await check("confirmed candidate preserves all original immutable records",async()=>{
  assert.equal(confirmed.status,"confirmed_candidate");
  assert.equal(result.snapshot_digest,preview.target_workspace_digest);
  assert.equal(resultGraph.graph_digest,preview.target_graph_digest);
  eq(confirmed.derivation_manifest,preview);
  eq(result.identity,s.identity);eq(result.configuration,s.configuration);eq(result.legacy_imports,s.legacy_imports);
  for(const kind of ["requirements","evidence","associations"])eq(result.ledger[kind].slice(0,s.ledger[kind].length),s.ledger[kind]);
  for(const kind of ["hazards","assessments","mitigations","mitigation_links"])eq(result.risk[kind].slice(0,s.risk[kind].length),s.risk[kind]);
  eq(result.documentation.documents.slice(0,s.documentation.documents.length),s.documentation.documents);
  assert.equal(await T.exportWorkspace(s,scope),before);
 });
 const entry=k=>preview.entries.find(x=>x.candidate_kind===k);
 await check("derivation resets review and collection, never inherits artifacts or links",async()=>{
  const r=entry("requirement").candidate_record,e=entry("evidence").candidate_record,h=entry("hazard").candidate_record,
   m=entry("mitigation").candidate_record,d=entry("document").candidate_record;
  assert.equal(r.applicability,"needs_scope_review");
  assert.equal(e.kind,"manual_note");assert.equal(e.collection_state,"to_collect");assert.equal(e.review_state,"needs_review");
  assert.equal(e.reported_digest,null);assert.equal(e.legacy_ref,null);assert.equal(e.notes,null);
  assert.equal(h.legacy_ref,null);assert.equal(h.notes,null);
  assert.equal(m.hazard_id,h.id);assert.equal(m.implementation_state,"planned");assert.equal(m.review_state,"needs_review");
  assert.equal(d.collection_state,"to_collect");assert.equal(d.review_state,"needs_review");assert.equal(d.reported_digest,null);
  assert.equal(d.document_revision,null);assert.equal(d.document_date,null);assert.equal(d.legacy_ref,null);eq(d.targets,[]);
  for(const k of ["associations"])eq(result.ledger[k],s.ledger[k]);
  for(const k of ["assessments","mitigation_links"])eq(result.risk[k],s.risk[k]);
  for(const e of preview.entries){assert.equal(e.review_disposition,"REASSESS_REQUIRED");assert.equal(e.candidate_record.previous_id,null);assert.equal(e.target.configuration_revision_id,"rev-3")}
  const summary=await G.requirementSummary(result,scope,"rev-3");assert.equal(summary.requirements.length,1);eq(summary.requirements[0].candidate_evidence_ids,[]);
 });
 await check("manifest binds every source and staged target exact record digest",async()=>{
  for(const e of preview.entries){
   const f=node(e.derived_from.id),t=resultGraph.nodes.find(x=>x.id===e.target.id);
   assert.equal(e.derived_from.source_record_digest,f.source_record_digest);
   assert.equal(e.derived_from.evidence_envelope_digest,f.evidence_envelope_digest);
   assert.equal(e.target.source_record_digest,t.source_record_digest);
   assert.equal(e.target.evidence_envelope_digest,t.evidence_envelope_digest);
  }
  assert.equal(entry("evidence").derived_from.evidence_envelope_digest,node("ev-2").evidence_envelope_digest);
 });
 await check("cancel returns unchanged validated snapshot and no derivation",async()=>{
  const cancel=await F.confirmCarryForward(s,scope,req,preview,"cancel");
  assert.equal(cancel.status,"cancelled");assert.equal(cancel.derivation_manifest,null);eq(cancel.workspace,s);
 });
 await check("altered preview or selection cannot confirm",async()=>{
  const changed=copy(preview);changed.entries[0].review_disposition="ACCEPTED";
  const {plan_digest,...body}=changed;changed.plan_digest=hash({profile:F.PROFILE,plan:body});
  await reject(()=>F.confirmCarryForward(s,scope,req,changed,"confirm"),"DERIVATION_PREVIEW_MISMATCH");
  await reject(()=>F.confirmCarryForward(s,scope,{...req,selection:req.selection.slice(1)},preview,"confirm"),"DERIVATION_PREVIEW_MISMATCH");
  await reject(()=>F.confirmCarryForward(s,scope,req,preview,"automatic"),"DERIVATION_CONFIRMATION_REQUIRED");
 });
 await check("changed base prevents stale confirmation",async()=>{
  const ids=I.renameSubject(s.identity,scope,"instance","unit-2","Changed other unit");
  const changed=await T.assemble(scope,ids,s.configuration,s.legacy_imports,s.ledger,s.risk,s.documentation);
  await reject(()=>F.confirmCarryForward(changed,scope,req,preview,"confirm"),"DERIVATION_STALE_PREVIEW");
 });
 await check("same exact derivation cannot silently duplicate",async()=>{
  await reject(()=>F.previewCarryForward(result,scope,req),"DERIVATION_ALREADY_PRESENT_OR_ID_COLLISION");
 });
 await check("reject unrelated robot and backwards or historical target",async()=>{
  await reject(()=>F.previewCarryForward(s,scope,{...req,target_revision_id:"rev-other"}),"DERIVATION_STREAM_MISMATCH");
  await reject(()=>F.previewCarryForward(s,scope,{...req,target_revision_id:"rev-2"}),"DERIVATION_TARGET_NOT_HEAD");
  await reject(()=>F.previewCarryForward(s,scope,{...req,target_revision_id:"rev-1"}),"DERIVATION_CONFIGURATION_INVALID");
 });
 await check("reject same-instance different observation stream",async()=>{
  const identity=require("../RC-013B.1B/fixture.json"),configuration=require("../RC-013B.1C/fixture.json"),other=identity.scope;
  const sample=await T.assemble(other,identity,configuration,[],A.emptyLedger(),R.emptyRisk());
  await reject(()=>F.previewCarryForward(sample,other,{...req,source_revision_id:"rev-001",target_revision_id:"rev-003"}),"DERIVATION_STREAM_MISMATCH");
 });
 await check("reject historical record, wrong type, missing parent and assessment selection",async()=>{
  const only=(kind,id)=>({...req,selection:[{kind,id}]});
  await reject(()=>F.previewCarryForward(s,scope,only("evidence","ev-1")),"DERIVATION_SOURCE_NOT_CURRENT");
  await reject(()=>F.previewCarryForward(s,scope,only("hazard","req-2")),"DERIVATION_SOURCE_SCOPE");
  await reject(()=>F.previewCarryForward(s,scope,only("mitigation","measure-2")),"DERIVATION_HAZARD_SELECTION_REQUIRED");
  await reject(()=>F.previewCarryForward(s,scope,only("assessment","assessment-1")),"DERIVATION_SELECTION_INVALID");
 });
 await check("reject duplicate, empty, excess and unsupported requests",async()=>{
  await reject(()=>F.previewCarryForward(s,scope,{...req,selection:[]}),"DERIVATION_SELECTION_LIMIT");
  await reject(()=>F.previewCarryForward(s,scope,{...req,selection:Array(65).fill(req.selection[0])}),"DERIVATION_SELECTION_LIMIT");
  await reject(()=>F.previewCarryForward(s,scope,{...req,selection:[req.selection[0],req.selection[0]]}),"DERIVATION_DUPLICATE_SELECTION");
  await reject(()=>F.previewCarryForward(s,scope,{...req,reason:" "}),"DERIVATION_REASON_REQUIRED");
  await reject(()=>F.previewCarryForward(s,scope,{...req,approved:true}),"DERIVATION_REQUEST_INVALID");
 });
 await check("bounded graph refuses projection instead of truncating history",async()=>{
  const risk=R.emptyRisk();
  for(let i=0;i<1000;i++)risk.hazards.push({id:"limit-h-"+i,previous_id:i?"limit-h-"+(i-1):null,
   revision_id:"rev-1",title:"Synthetic",category:"unknown",scenario:"Synthetic",persons:null,harm:"Unknown",legacy_ref:null,notes:null});
  const large=await T.assemble(scope,s.identity,s.configuration,[],A.emptyLedger(),risk);
  await reject(()=>G.project(large,scope),"GRAPH_NODE_LIMIT");
 });
 await check("bounded graph refuses excess edges independently of node limit",async()=>{
  const risk=R.emptyRisk();
  for(let i=0;i<501;i++)risk.hazards.push({id:"edge-h-"+i,previous_id:i?"edge-h-"+(i-1):null,
   revision_id:"rev-1",title:"Synthetic",category:"unknown",scenario:"Synthetic",persons:null,harm:"Unknown",legacy_ref:null,notes:null});
  const large=await T.assemble(scope,s.identity,s.configuration,[],A.emptyLedger(),risk);
  await reject(()=>G.project(large,scope),"GRAPH_EDGE_LIMIT");
 });
 await check("withdrawal of a current link remains visible but not a candidate",async()=>{
  const changed=await T.append(s,scope,"associations",{id:"assoc-4",previous_id:"assoc-3",requirement_id:"req-2",evidence_id:"ev-2",state:"withdrawn",reason:"Synthetic withdrawal"});
  const p=await G.project(changed,scope),w=p.edges.find(e=>e.event?.id==="assoc-4");
  assert.equal(w.status,"withdrawn");assert.equal(w.event.state,"withdrawn");
  const sum=await G.requirementSummary(changed,scope,"rev-1"),row=sum.requirements.find(r=>r.requirement_id==="req-2");
  eq(row.candidate_evidence_ids,[]);assert.equal(row.withdrawn_event_count,1);
 });
 await check("B.2 per-lineage bound refuses unsupported v4 projection",async()=>{
  const ledger=A.emptyLedger();
  for(let i=0;i<129;i++)ledger.evidence.push({id:"limit-e-"+i,previous_id:i?"limit-e-"+(i-1):null,
   revision_id:"rev-1",title:"Synthetic",reference:"Synthetic",kind:"manual_note",collection_state:"unknown",
   review_state:"unreviewed",reported_digest:null,legacy_ref:null,notes:null});
  const large=await T.assemble(scope,s.identity,s.configuration,[],ledger,R.emptyRisk());
  await reject(()=>G.project(large,scope),"GRAPH_B2_LINEAGE_LIMIT");
 });
 await check("candidate workspace full canonical roundtrip",async()=>{
  const raw=await T.exportWorkspace(result,scope),blank=await T.empty(scope);
  const p=await T.previewImport(blank,scope,raw),restored=await T.confirmImport(blank,scope,raw,p,"confirm");
  assert.equal(await T.exportWorkspace(restored.workspace,scope),raw);
  eq(await G.project(restored.workspace,scope),resultGraph);
 });
 // Preserve original source + projection and the exact staged pair for Python verification.
 fs.mkdirSync(out,{recursive:false});
 const write=(name,value)=>fs.writeFileSync(path.join(out,name),encode(value),{flag:"wx"});
 write("source-workspace.json",s);write("source-graph.json",graph);
 write("target-workspace.json",result);write("target-graph.json",resultGraph);
 write("derivation-manifest.json",preview);write("context.json",await fromB1(s.identity,s.configuration,scope));
 const receipt={status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",checks,
  source:{nodes:graph.nodes.length,edges:graph.edges.length,envelopes:graph.evidence_envelopes.length,graph_digest:graph.graph_digest},
  target:{nodes:resultGraph.nodes.length,edges:resultGraph.edges.length,envelopes:resultGraph.evidence_envelopes.length,graph_digest:resultGraph.graph_digest},
  derived_records:preview.entries.length,plan_digest:preview.plan_digest,unqualified:["LIVE_IAM","SOURCE_OWNER_ADMISSION","SIGNED_PROVENANCE","DURABLE_DERIVATION_CUSTODY","HOSTED_RELEASE","LEGAL_REVIEW"]};
 write("node-receipt.json",receipt);console.log("RC-013B.3 NODE",JSON.stringify(receipt));
})().catch(e=>{console.error(e);process.exitCode=1});
