"use strict";
// Explicit, pure carry-forward staging. Never writes the v0.7 application or a database.
const {createHash}=require("node:crypto");
const T=require("../RC-013A.6/documentation.js");
const P=require("../RC-013B.1D/portable.js");
const G=require("./graph.cjs");
const {parse,encode}=P.codec;
const VERSION="rc-documentary-derivation-plan-v1",PROFILE="RC_DOCUMENTARY_DERIVATION_SHA256_V1";
const MEANING="UNREVIEWED_CANDIDATE_DERIVATION_ONLY";
const MAX_SELECTION=64;
const allowed=new Set(["requirement","evidence","hazard","mitigation","document"]);
const hash=v=>"sha256:"+createHash("sha256").update(encode(v),"utf8").digest("hex");
const copy=v=>parse(encode(v)),need=(ok,code)=>{if(!ok)throw Error(code)};
const exact=(v,keys)=>v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
const id=v=>typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v);
function requestShape(raw){
 const x=copy(raw);
 need(exact(x,["source_revision_id","target_revision_id","selection","reason"]),"DERIVATION_REQUEST_INVALID");
 need(id(x.source_revision_id)&&id(x.target_revision_id),"DERIVATION_REQUEST_INVALID");
 need(typeof x.reason==="string"&&x.reason===x.reason.trim()&&[...x.reason].length>=1&&[...x.reason].length<=600&&!/[\u0000-\u001f\u007f-\u009f]/.test(x.reason),"DERIVATION_REASON_REQUIRED");
 need(Array.isArray(x.selection)&&x.selection.length>0&&x.selection.length<=MAX_SELECTION,"DERIVATION_SELECTION_LIMIT");
 for(const ref of x.selection)need(exact(ref,["kind","id"])&&allowed.has(ref.kind)&&id(ref.id),"DERIVATION_SELECTION_INVALID");
 need(new Set(x.selection.map(x=>x.id)).size===x.selection.length,"DERIVATION_DUPLICATE_SELECTION");
 x.selection.sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
 return x;
}
function targetContext(s,request){
 const revisions=s.configuration.revisions,byId=new Map(revisions.map(r=>[r.id,r]));
 const from=byId.get(request.source_revision_id),to=byId.get(request.target_revision_id);
 need(from&&to&&from.id!==to.id,"DERIVATION_CONFIGURATION_INVALID");
 need(from.instance_id===to.instance_id&&from.observation_class===to.observation_class,"DERIVATION_STREAM_MISMATCH");
 need(!revisions.some(r=>r.previous_revision_id===to.id),"DERIVATION_TARGET_NOT_HEAD");
 let cursor=to;
 while(cursor&&cursor.id!==from.id)cursor=byId.get(cursor.previous_revision_id);
 need(cursor?.id===from.id,"DERIVATION_NOT_DESCENDANT");
 return {from,to};
}
function sourceLists(s){return {requirement:s.ledger.requirements,evidence:s.ledger.evidence,hazard:s.risk.hazards,
 mitigation:s.risk.mitigations,document:s.documentation.documents}}
function allIds(s){
 return new Set([...s.identity.models,...s.identity.instances,...s.identity.links,...s.configuration.revisions,
 ...s.ledger.requirements,...s.ledger.evidence,...s.ledger.associations,...s.risk.hazards,...s.risk.assessments,
 ...s.risk.mitigations,...s.risk.mitigation_links,...s.documentation.documents].map(r=>r.id));
}
function sourceRef(node){
 return {kind:node.kind,id:node.id,configuration_revision_id:node.configuration_revision_id,
 configuration_digest:node.configuration_digest,source_record_digest:node.source_record_digest,
 evidence_envelope_digest:node.evidence_envelope_digest};
}
function deriveId(scope,node,target){
 // Independent of unrelated changes to the workspace. Repeated derivation of the
 // same exact source version into the same target cannot silently create duplicates.
 return "cf-"+hash({profile:"RC_DOCUMENTARY_DERIVED_ID_SHA256_V1",scope,source:sourceRef(node),
 target:{id:target.id,digest:target.snapshot_digest}}).slice(7,63);
}
function candidate(kind,row,newId,target,newIds){
 const base={id:newId,previous_id:null};
 if(kind==="requirement")return {...base,revision_id:target.id,basis:row.basis,topic_id:row.topic_id,
 title:row.title,reference:row.reference,edition:row.edition,locator:row.locator,
 applicability:"needs_scope_review",notes:null};
 if(kind==="evidence")return {...base,revision_id:target.id,title:row.title,reference:row.reference,
 kind:row.kind==="document_reference"?"document_reference":"manual_note",collection_state:"to_collect",
 review_state:"needs_review",reported_digest:null,legacy_ref:null,notes:null};
 if(kind==="hazard")return {...base,revision_id:target.id,title:row.title,category:row.category,
 scenario:row.scenario,persons:row.persons,harm:row.harm,legacy_ref:null,notes:null};
 if(kind==="mitigation"){
  const hazard_id=newIds.get(row.hazard_id);need(hazard_id,"DERIVATION_HAZARD_SELECTION_REQUIRED");
  return {...base,hazard_id,title:row.title,description:row.description,kind:row.kind,
   implementation_state:"planned",review_state:"needs_review",notes:null};
 }
 if(kind==="document")return {...base,revision_id:target.id,title:row.title,category:row.category,reference:row.reference,
 document_revision:null,document_date:null,collection_state:"to_collect",review_state:"needs_review",
 reported_digest:null,legacy_ref:null,targets:[],notes:null};
 throw Error("DERIVATION_SELECTION_INVALID");
}
async function stage(workspace,expectedScope,rawRequest){
 const request=requestShape(rawRequest),s=await T.validate(copy(workspace),copy(expectedScope));
 const {from,to}=targetContext(s,request),graph=await G.project(s,s.scope);
 const nodes=new Map(graph.nodes.map(n=>[n.id,n])),lists=sourceLists(s),used=allIds(s),newIds=new Map();
 const selected=request.selection.map(ref=>{
  const n=nodes.get(ref.id);
  need(n&&n.kind===ref.kind&&n.configuration_revision_id===from.id,"DERIVATION_SOURCE_SCOPE");
  need(n.record_position==="head"&&!n.dependency_historical,"DERIVATION_SOURCE_NOT_CURRENT");
  const row=lists[ref.kind].find(r=>r.id===ref.id);need(row,"DERIVATION_SOURCE_SCOPE");
  const newId=deriveId(s.scope,n,to);
  need(!used.has(newId),"DERIVATION_ALREADY_PRESENT_OR_ID_COLLISION");
  used.add(newId);newIds.set(ref.id,newId);
  return {node:n,row,newId};
 });
 const ledger=copy(s.ledger),risk=copy(s.risk),documentation=copy(s.documentation);
 const destination={requirement:ledger.requirements,evidence:ledger.evidence,hazard:risk.hazards,
 mitigation:risk.mitigations,document:documentation.documents};
 const entries=selected.map(({node,row,newId})=>{
  const record=candidate(node.kind,row,newId,to,newIds);
  destination[node.kind].push(record);
  return {derived_from:sourceRef(node),candidate_kind:node.kind,candidate_record:record,
   review_disposition:"REASSESS_REQUIRED",target:null};
 });
 // Full existing v4 validators enforce all IDs, ledger limits, typed relations,
 // scope and original immutable histories. No approval/association is added.
 const result=await T.assemble(s.scope,s.identity,s.configuration,s.legacy_imports,ledger,risk,documentation);
 const nextGraph=await G.project(result,s.scope),nextNodes=new Map(nextGraph.nodes.map(n=>[n.id,n]));
 for(const entry of entries){
  const n=nextNodes.get(entry.candidate_record.id);
  need(n&&n.configuration_revision_id===to.id,"DERIVATION_TARGET_INVALID");
  entry.target=sourceRef(n);
 }
 const body={version:VERSION,meaning:MEANING,scope:s.scope,source_workspace_digest:s.snapshot_digest,
 source_graph_digest:graph.graph_digest,target_workspace_digest:result.snapshot_digest,target_graph_digest:nextGraph.graph_digest,
 source_configuration:{id:from.id,digest:from.snapshot_digest},target_configuration:{id:to.id,digest:to.snapshot_digest},
 reason:request.reason,entries,
 inherited_association_count:0,inherited_assessment_count:0,inherited_verified_artifact_count:0};
 const preview={...body,plan_digest:hash({profile:PROFILE,plan:body})};
 encode(preview);
 return {preview,result};
}
async function previewCarryForward(workspace,expectedScope,request){
 return (await stage(workspace,expectedScope,request)).preview;
}
async function confirmCarryForward(workspace,expectedScope,request,preview,decision){
 if(decision==="cancel")return {status:"cancelled",workspace:await T.validate(copy(workspace),copy(expectedScope)),derivation_manifest:null};
 need(decision==="confirm","DERIVATION_CONFIRMATION_REQUIRED");
 const presented=copy(preview),s=copy(workspace),scope=copy(expectedScope);
 need(presented&&typeof presented==="object"&&!Array.isArray(presented)&&presented.version===VERSION,"DERIVATION_PREVIEW_MISMATCH");
 need(s&&typeof s==="object"&&!Array.isArray(s),"DERIVATION_WORKSPACE_INVALID");
 // Explicit stale check first; no rebase or retry on changed base.
 need(presented.source_workspace_digest===s.snapshot_digest,"DERIVATION_STALE_PREVIEW");
 const {preview:expected,result}=await stage(s,scope,request);
 need(encode(presented)===encode(expected),"DERIVATION_PREVIEW_MISMATCH");
 return {status:"confirmed_candidate",workspace:result,derivation_manifest:expected};
}
module.exports=Object.freeze({VERSION,PROFILE,MEANING,MAX_SELECTION,previewCarryForward,confirmCarryForward});
