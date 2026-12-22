"use strict";
// Pure offline projection. The v4 workspace remains the only documentary input.
const {createHash}=require("node:crypto");
const T=require("../RC-013A.6/documentation.js");
const P=require("../RC-013B.1D/portable.js");
const {parse,encode}=P.codec;
const VERSION="rc-requirements-evidence-graph-v1";
const MEANING="UNVERIFIED_DOCUMENTARY_RELATIONSHIPS_ONLY";
const PROFILE="RC_DOCUMENTARY_GRAPH_SHA256_V1";
const SOURCE_PROFILE="RC_GRAPH_SOURCE_RECORD_SHA256_V1";
const EVIDENCE_PROFILE="RC_EVIDENCE_RECORD_SHA256_V1";
const LIMITS=Object.freeze({nodes:1000,edges:1000,evidence:1000,bytes:4*1024*1024,lineage:128});
const need=(v,code)=>{if(!v)throw Error(code)};
const hash=v=>"sha256:"+createHash("sha256").update(encode(v),"utf8").digest("hex");
const copy=v=>parse(encode(v)),equal=(a,b)=>encode(a)===encode(b);
const kindLists=s=>({configuration:s.configuration.revisions,requirement:s.ledger.requirements,
 evidence:s.ledger.evidence,hazard:s.risk.hazards,assessment:s.risk.assessments,
 mitigation:s.risk.mitigations,document:s.documentation.documents});
function sourceDigest(scope,kind,configuration_digest,record){
 return hash({profile:SOURCE_PROFILE,scope,kind,configuration_digest,record});
}
function heads(rows,previous="previous_id"){
 const old=new Set(rows.map(r=>r[previous]).filter(x=>x!==null));
 return new Set(rows.filter(r=>!old.has(r.id)).map(r=>r.id));
}
function indexWorkspace(s){
 const lists=kindLists(s),configs=new Map(lists.configuration.map(r=>[r.id,r]));
 const hazards=new Map(lists.hazard.map(r=>[r.id,r]));
 const records=new Map();
 for(const [kind,rows] of Object.entries(lists)){
  for(const record of rows){
   const revision_id=kind==="configuration"?record.id:record.revision_id??hazards.get(record.hazard_id)?.revision_id;
   const config=configs.get(revision_id);
   need(config,"GRAPH_CONFIGURATION_INVALID");
   need(!records.has(record.id),"GRAPH_DUPLICATE_ID");
   records.set(record.id,{kind,record,config});
  }
 }
 return {lists,configs,records};
}
function evidenceProjection(s,index){
 const result=[],byId=new Map(),chains=new Map();
 for(const row of index.lists.evidence){
  const predecessor=row.previous_id===null?null:byId.get(row.previous_id);
  need(row.previous_id===null||predecessor,"GRAPH_EVIDENCE_PREDECESSOR_INVALID");
  const config=index.records.get(row.id).config;
  const root=predecessor?predecessor.evidence_id:row.id;
  const revision=predecessor?predecessor.revision+1:1;
  need(revision<=LIMITS.lineage,"GRAPH_B2_LINEAGE_LIMIT");
  // Unknown old digest domains cannot be silently reinterpreted as raw bytes.
  // v4 does not attest a native producer or evidence observation time.
  const body={schema_version:"rc-evidence-envelope-v1",meaning:"UNVERIFIED_DOCUMENTARY_EVIDENCE_ONLY",
   scope:s.scope,evidence_id:root,revision,previous_revision_digest:predecessor?.record_digest??null,
   subject:{instance_id:config.instance_id,configuration_revision_id:config.id,configuration_digest:config.snapshot_digest},
   kind:row.kind,title:row.title,notes:row.notes,
   source:{kind:row.kind==="legacy_record"?"legacy_import":"manual",namespace:"robotcompliance-workspace",
    generation:"workspace-v4-projection-v1",producer_id:"rc-workspace-projector",producer_version:"1",
    record_id:root,record_revision:row.id,normalization:{id:"workspace-v4-evidence-projection",version:"1"},raw_commitment:null},
   observation:{class:"assertion",method:"Projection of declared workspace v4 metadata",time:{basis:"unknown",value:null,uncertainty_ms:null}},
   artifact:{reference:row.reference,media_type:null,reported_commitment:null},collection_state:row.collection_state};
  const record={...body,record_digest:hash({profile:EVIDENCE_PROFILE,record:body})};
  // Every projected envelope obeys the bounded B.2 byte budget; fixture acceptance
  // also invokes the actual Python B.2 reference reader, not a copied schema.
  need(Buffer.byteLength(encode(record),"utf8")<=65536,"GRAPH_B2_RECORD_LIMIT");
  byId.set(row.id,record);
  if(!chains.has(root))chains.set(root,[]);
  chains.get(root).push(record);
  result.push(record);
 }
 need(result.length<=LIMITS.evidence,"GRAPH_EVIDENCE_LIMIT");
 return {envelopes:result,byId,chains};
}
function projectValidated(s){
 const index=indexWorkspace(s),{lists,records}=index;
 need(records.size<=LIMITS.nodes,"GRAPH_NODE_LIMIT");
 const {envelopes,byId:evidenceById}=evidenceProjection(s,index);
 const nodeHeads=new Map(Object.entries(lists).map(([k,v])=>[k,heads(v,k==="configuration"?"previous_revision_id":"previous_id")]));
 const active=T.current(s),risk=T.riskCurrent(s),docs=T.documentationCurrent(s);
 const activeIds={requirement:new Set(active.requirements.map(x=>x.id)),evidence:new Set(active.evidence.map(x=>x.id)),
  hazard:new Set(risk.hazards.map(x=>x.id)),assessment:new Set(risk.assessments.filter(x=>!x.historical).map(x=>x.id)),
  mitigation:new Set(risk.mitigations.filter(x=>!x.historical).map(x=>x.id)),document:new Set(docs.map(x=>x.id))};
 const docReview=new Map(docs.map(x=>[x.id,x.needs_target_review]));
 const archives=new Map(s.legacy_imports.map(x=>[x.content_digest,x]));
 const nodes=[],byNode=new Map();
 for(const [id,{kind,record,config}] of records){
  const position=nodeHeads.get(kind).has(id)?"head":"superseded";
  const configHead=nodeHeads.get("configuration").has(config.id);
  const dependencyHistorical=kind!=="configuration"&&position==="head"&&!activeIds[kind].has(id);
  let legacy_origin=null;
  if(record.legacy_ref){
   const source=archives.get(record.legacy_ref.content_digest);
   need(source&&source.kind==="dossier","GRAPH_LEGACY_REFERENCE_INVALID");
   legacy_origin={content_digest:source.content_digest,source_digest:source.source_digest,record_id:record.legacy_ref.record_id};
  }
  const node={kind,id,configuration_revision_id:config.id,configuration_digest:config.snapshot_digest,
   source_record_digest:sourceDigest(s.scope,kind,config.snapshot_digest,record),
   record_position:position,configuration_position:configHead?"head_of_stream":"superseded",
   dependency_historical:dependencyHistorical,
   needs_target_review:kind==="document"?(docReview.get(id)??null):null,
   evidence_envelope_digest:kind==="evidence"?evidenceById.get(id).record_digest:null,
   legacy_origin};
  nodes.push(node);byNode.set(id,node);
 }
 const edges=[];
 function edge(kind,from,to,event=null){
  const f=byNode.get(from),t=byNode.get(to);
  need(f&&t,"GRAPH_DANGLING_EDGE");
  // Previous configuration is the only structural edge across revisions.
  need(kind==="previous_configuration"||f.configuration_revision_id===t.configuration_revision_id,"GRAPH_EDGE_SCOPE");
  const endpoints_historical=[f,t].some(n=>n.record_position==="superseded"||n.dependency_historical);
  const status=event?(event.record_position==="superseded"||endpoints_historical?"historical":event.state==="withdrawn"?"withdrawn":"proposed_candidate"):"reference";
  const body={kind,from:{kind:f.kind,id:f.id},to:{kind:t.kind,id:t.id},event,endpoints_historical,status};
  edges.push({...body,edge_digest:hash({profile:"RC_DOCUMENTARY_GRAPH_EDGE_SHA256_V1",scope:s.scope,edge:body})});
  need(edges.length<=LIMITS.edges,"GRAPH_EDGE_LIMIT");
 }
 for(const [id,{kind,record,config}] of records){
  if(kind==="configuration"){
   if(record.previous_revision_id!==null)edge("previous_configuration",id,record.previous_revision_id);
   continue;
  }
  edge("bound_to_configuration",id,config.id);
  if(record.previous_id!==null)edge("previous_record",id,record.previous_id);
  if(kind==="assessment"){
   edge("assessment_of_hazard",id,record.hazard_id);
   for(const mid of record.mitigation_ids)edge("assessment_assumes_mitigation",id,mid);
  }
  if(kind==="mitigation")edge("mitigation_of_hazard",id,record.hazard_id);
  if(kind==="document")for(const target of record.targets)edge("document_references",id,target.id);
 }
 for(const [kind,rows,fromKey,toKey] of [
  ["requirement_evidence",s.ledger.associations,"requirement_id","evidence_id"],
  ["mitigation_evidence",s.risk.mitigation_links,"mitigation_id","evidence_id"]]){
  const current=heads(rows);
  for(const row of rows){
   const config=records.get(row[fromKey]).config;
   const event={id:row.id,previous_id:row.previous_id,state:row.state,reason:row.reason,
    record_position:current.has(row.id)?"head":"superseded",
    source_record_digest:sourceDigest(s.scope,kind,config.snapshot_digest,row)};
   edge(kind,row[fromKey],row[toKey],event);
  }
 }
 // Deterministic sorted sets; original order remains in the source snapshot.
 nodes.sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
 edges.sort((a,b)=>a.edge_digest<b.edge_digest?-1:a.edge_digest>b.edge_digest?1:0);
 need(new Set(edges.map(e=>e.edge_digest)).size===edges.length,"GRAPH_DUPLICATE_EDGE");
 envelopes.sort((a,b)=>a.evidence_id<b.evidence_id?-1:a.evidence_id>b.evidence_id?1:a.revision-b.revision);
 const body={version:VERSION,meaning:MEANING,scope:s.scope,workspace_digest:s.snapshot_digest,nodes,edges,evidence_envelopes:envelopes};
 const graph={...body,graph_digest:hash({profile:PROFILE,graph:body})};
 need(Buffer.byteLength(encode(graph),"utf8")<=LIMITS.bytes,"GRAPH_SIZE_LIMIT");
 return graph;
}
async function project(workspace,expectedScope){
 return projectValidated(await T.validate(copy(workspace),copy(expectedScope)));
}
async function verifyProjection(rawGraph,workspace,expectedScope){
 const graph=typeof rawGraph==="string"?parse(rawGraph):copy(rawGraph);
 const expected=await project(workspace,expectedScope);
 need(equal(graph,expected),"GRAPH_PROJECTION_MISMATCH");
 return expected;
}
async function requirementSummary(workspace,expectedScope,revisionId){
 const graph=await project(workspace,expectedScope);
 need(graph.nodes.some(n=>n.kind==="configuration"&&n.id===revisionId),"GRAPH_CONFIGURATION_INVALID");
 const candidates=graph.nodes.filter(n=>n.kind==="requirement"&&n.configuration_revision_id===revisionId&&n.record_position==="head");
 return {meaning:"DOCUMENTARY_LINK_INVENTORY_ONLY",scope:graph.scope,workspace_digest:graph.workspace_digest,graph_digest:graph.graph_digest,
  configuration_revision_id:revisionId,requirements:candidates.map(n=>{
   const linked=graph.edges.filter(e=>e.kind==="requirement_evidence"&&e.from.id===n.id);
   const ids=[...new Set(linked.filter(e=>e.status==="proposed_candidate").map(e=>e.to.id))].sort();
   return {requirement_id:n.id,candidate_evidence_ids:ids,inventory_state:ids.length?"HAS_PROPOSED_LINK":"NO_CURRENT_PROPOSED_LINK",
    historical_event_count:linked.filter(e=>e.status==="historical").length,withdrawn_event_count:linked.filter(e=>e.event.state==="withdrawn").length};
  })};
}
module.exports=Object.freeze({VERSION,MEANING,PROFILE,SOURCE_PROFILE,EVIDENCE_PROFILE,LIMITS,project,verifyProjection,requirementSummary});
