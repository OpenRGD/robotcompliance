"use strict";
// Reuse v4/B.1/B.3 validators and the technical index. Never resolve external references.
const fs=require("node:fs"),{createHash}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),T=require("../RC-013A.6/documentation.js");
const G=require("../RC-013B.3/graph.cjs"),{fromB1}=require("../RC-013B.2/context.cjs");
const {parse,encode}=P.codec,copy=v=>parse(encode(v)),need=(ok,code)=>{if(!ok)throw Error(code)};
const hash=v=>"sha256:"+createHash("sha256").update(encode(v),"utf8").digest("hex");
const id=v=>typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v);
const digest=v=>typeof v==="string"&&/^sha256:[0-9a-f]{64}$/.test(v);
const exact=(v,keys)=>v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
const PROFILE="RC_PASSPORT_IDENTITY_RECORD_SHA256_V1";
const MAX_VIEW=2*1024*1024;
async function projectView(workspace,expectedScope,rawRequest){
 const scope=copy(expectedScope),request=copy(rawRequest);
 need(exact(scope,["organization_id","project_id"])&&id(scope.organization_id)&&id(scope.project_id),"PASSPORT_SCOPE_INVALID");
 need(exact(request,["instance_id","configuration_revision_id","configuration_digest","workspace_digest"])&&
  id(request.instance_id)&&id(request.configuration_revision_id)&&digest(request.configuration_digest)&&digest(request.workspace_digest),"PASSPORT_SELECTION_INVALID");
 const s=await T.validate(copy(workspace),scope);
 need(s.snapshot_digest===request.workspace_digest,"PASSPORT_WORKSPACE_PIN_MISMATCH");
 const cfg=s.configuration.revisions.find(x=>x.id===request.configuration_revision_id);
 need(cfg&&cfg.instance_id===request.instance_id&&cfg.snapshot_digest===request.configuration_digest,"PASSPORT_CONFIGURATION_PIN_MISMATCH");
 const instance=s.identity.instances.find(x=>x.id===cfg.instance_id);
 const model=cfg.model_id===null?null:s.identity.models.find(x=>x.id===cfg.model_id);
 need(instance&&(cfg.model_id===null||model),"PASSPORT_IDENTITY_INVALID");
 const graph=await G.project(s,scope),nodes=graph.nodes.filter(n=>n.configuration_revision_id===cfg.id);
 const ids=new Set(nodes.map(n=>n.id));
 const edges=graph.edges.filter(e=>ids.has(e.from.id)&&ids.has(e.to.id)).map(e=>{
  // Omit free-text association reasons; the edge digest still refers to the original graph edge.
  const event=e.event===null?null:Object.fromEntries(Object.entries(e.event).filter(([k])=>k!=="reason"));
  return {...e,event};
 });
 const evidence=graph.evidence_envelopes.filter(e=>e.subject.configuration_revision_id===cfg.id).map(record=>{
  const n=nodes.find(x=>x.kind==="evidence"&&x.evidence_envelope_digest===record.record_digest);
  need(n,"PASSPORT_EVIDENCE_PROJECTION_MISMATCH");
  return {source_record_id:n.id,record_position:n.record_position,record};
 });
 need(evidence.length===nodes.filter(n=>n.kind==="evidence").length,"PASSPORT_EVIDENCE_PROJECTION_MISMATCH");
 const summary=await G.requirementSummary(s,scope,cfg.id),index=parse(await T.exportIndex(s,scope,cfg.id));
 const status=T.revisionStatus(s,cfg.id),ctx=await fromB1(s.identity,s.configuration,scope);
 const result={version:"rc-passport-local-source-view-v1",scope,
  subject:{instance_id:cfg.instance_id,configuration_revision_id:cfg.id,configuration_digest:cfg.snapshot_digest},
  identity:{instance_id:instance.id,declared_kind:instance.kind,model_id:cfg.model_id,
   instance_record_digest:hash({profile:PROFILE,scope,kind:"instance",record:instance}),
   model_record_digest:model?hash({profile:PROFILE,scope,kind:"model",record:model}):null},
  configuration:{...status,previous_revision_id:cfg.previous_revision_id,previous_digest:cfg.previous_digest,
   coverage_states:Object.fromEntries(Object.entries(cfg.coverage).map(([k,v])=>[k,v.state]))},
  source:{workspace_digest:s.snapshot_digest,graph_digest:graph.graph_digest,technical_index_digest:index.index_digest},
  inventory:{nodes,edges,requirements:summary.requirements,technical_index:{document_count:index.documents.length,category_counts:index.category_counts}},
  evidence,reserved_evidence_ids:[...new Set(graph.evidence_envelopes.map(e=>e.evidence_id))].sort(),context:ctx};
 need(Buffer.byteLength(encode(result),"utf8")<=MAX_VIEW,"PASSPORT_VIEW_LIMIT");
 return result;
}
function readInput(){
 const data=Buffer.alloc(P.LIMITS.bytes+1);let n=0;
 while(n<data.length){const got=fs.readSync(0,data,n,data.length-n,null);if(!got)break;n+=got}
 need(n<=P.LIMITS.bytes,"RAW_SIZE_LIMIT");
 need(!(n>=3&&data[0]===239&&data[1]===187&&data[2]===191),"BOM_UNSUPPORTED");
 return parse(new TextDecoder("utf-8",{fatal:true}).decode(data.subarray(0,n)));
}
if(require.main===module){
 (async()=>{
  need(process.argv.length===8,"PASSPORT_SELECTION_ARGUMENTS_REQUIRED");
  const [organization_id,project_id,instance_id,configuration_revision_id,configuration_digest,workspace_digest]=process.argv.slice(2);
  const view=await projectView(readInput(),{organization_id,project_id},{instance_id,configuration_revision_id,configuration_digest,workspace_digest});
  process.stdout.write(encode(view));
 })().catch(e=>{console.error(e.message);process.exitCode=1});
}
module.exports=Object.freeze({PROFILE,projectView});
