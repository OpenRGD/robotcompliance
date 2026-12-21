/* RC-013A.4 — versioned documentary requirements/evidence; no legal or operational authority. */
(function(root,factory){
 const node=typeof module==='object'&&module.exports;
 if(node)module.exports=factory(require('../RC-013B.1D/portable.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009A/model.json'));
 else root.RCRequirementsWorkspace=Object.freeze({create:model=>factory(root.RCPortableWorkspace.create(model),root.RCEvidenceDossier,model)});
})(typeof globalThis!=='undefined'?globalThis:this,function managerFactory(P,D,model){
 "use strict";
 const VERSION="rc-portable-workspace-v2",PROFILE="RC_PORTABLE_WORKSPACE_SHA256_V2",LEDGER="rc-requirements-evidence-v1";
 const LIMITS=Object.freeze({...P.LIMITS,requirements:1000,evidence:1000,associations:1000});
 const HEAD_LIMITS=Object.freeze({requirements:400,evidence:400,associations:600});
 const {parse,encode,hashText}=P.codec;
 const copy=x=>parse(encode(x)),eq=(a,b)=>encode(a)===encode(b);
 const need=(v,code)=>{if(!v)throw Error(code)};
 const enumValue=(v,values)=>{need(values.includes(v),"INVALID_ENUM");return v};
 function exact(v,keys){need(v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k)),"INVALID_FIELDS")}
 function id(v){need(typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v)&&v===v.trim(),"INVALID_ID");return v}
 function text(v,n){need(typeof v==="string"&&v.length>0&&v===v.trim()&&[...v].length<=n&&!/[\u0000-\u001f\u007f-\u009f]/.test(v),"INVALID_TEXT");return v}
 const nullable=(v,n)=>v===null?null:text(v,n),nullId=v=>v===null?null:id(v);
 function digest(v){need(typeof v==="string"&&/^sha256:[0-9a-f]{64}$/.test(v)&&v.length===71,"INVALID_DIGEST");return v}
 const reqFields=["id","previous_id","revision_id","basis","topic_id","title","reference","edition","locator","applicability","notes"];
 const evidenceFields=["id","previous_id","revision_id","title","reference","kind","collection_state","review_state","reported_digest","legacy_ref","notes"];
 const assocFields=["id","previous_id","requirement_id","evidence_id","state","reason"];
 model=copy(model);
 const topicMap=new Map(model.tasks.map(t=>[t.id,t]));
 function emptyLedger(){return {version:LEDGER,meaning:"DOCUMENTARY_CANDIDATES_ONLY",requirements:[],evidence:[],associations:[]}}
 function coreOf(state){
  return {version:P.VERSION,meaning:P.MEANING,scope:state.scope,legacy_model_digest:state.legacy_model_digest,identity:state.identity,configuration:state.configuration,legacy_imports:state.legacy_imports,snapshot_digest:state.core_digest};
 }
 function heads(list){const old=new Set(list.map(r=>r.previous_id).filter(x=>x!==null));return list.filter(r=>!old.has(r.id))}
 function bounded(list,max){need(Array.isArray(list)&&list.length<=max,"MANAGER_LIMIT");return list}
 function ledgerValidate(raw,core){
  const value=copy(raw);exact(value,["version","meaning","requirements","evidence","associations"]);
  need(value.version===LEDGER&&value.meaning==="DOCUMENTARY_CANDIDATES_ONLY","UNSUPPORTED_LEDGER");
  const configs=new Map(core.configuration.revisions.map(r=>[r.id,r]));
  const legacy=new Map(core.legacy_imports.map(r=>[r.content_digest,r]));
  const legacyRecords=new Map();
  function revision(v){id(v);need(configs.has(v),"CONFIGURATION_REFERENCE_INVALID");return v}
  function legacyReference(v){
   if(v===null)return null;
   exact(v,["content_digest","record_id"]);const d=digest(v.content_digest);
   need(Number.isSafeInteger(v.record_id)&&v.record_id>=1,"LEGACY_RECORD_INVALID");
   const entry=legacy.get(d);need(entry&&entry.kind==="dossier","LEGACY_RECORD_INVALID");
   if(!legacyRecords.has(d))legacyRecords.set(d,D.restore(model,parse(entry.source_text)).dossier.records);
   const record=legacyRecords.get(d).find(r=>r.id===v.record_id);
   need(record&&["technical","evidence"].includes(record.register),"LEGACY_RECORD_INVALID");
   return {content_digest:d,record_id:v.record_id};
  }
  const allIds=new Set([...core.identity.models,...core.identity.instances,...core.identity.links,...core.configuration.revisions].map(r=>r.id));
  const claimId=v=>{id(v);need(!allIds.has(v),"DUPLICATE_MANAGER_ID");allIds.add(v);return v};
  function stream(rows,max,fields,read,same){
   const byId=new Map(),used=new Set(),out=[];
   for(const v of bounded(rows,max)){
    exact(v,fields);const r=read(v);claimId(r.id);
    if(r.previous_id!==null){const p=byId.get(r.previous_id);need(p&&!used.has(p.id)&&same(p,r),"MANAGER_PREDECESSOR_MISMATCH");used.add(p.id)}
    byId.set(r.id,r);out.push(r);
   }
   return {out,byId,used};
  }
  const req=stream(value.requirements,LIMITS.requirements,reqFields,v=>{
   const basis=enumValue(v.basis,["navigator_topic","user_reference"]);
   const topic_id=nullId(v.topic_id),title=text(v.title,160),reference=text(v.reference,240),edition=nullable(v.edition,120),locator=nullable(v.locator,120);
   if(basis==="navigator_topic"){
    const t=topicMap.get(topic_id);
    need(t&&title===t.title&&reference==="Navigator:"+topic_id&&edition===model.version&&locator===topic_id,"NAVIGATOR_TOPIC_MISMATCH");
   }else need(topic_id===null,"NAVIGATOR_TOPIC_MISMATCH");
   return {id:id(v.id),previous_id:nullId(v.previous_id),revision_id:revision(v.revision_id),basis,topic_id,title,reference,edition,locator,
    applicability:enumValue(v.applicability,["unassessed","candidate_for_review","needs_scope_review"]),notes:nullable(v.notes,600)};
  },(a,b)=>a.revision_id===b.revision_id&&a.basis===b.basis&&a.topic_id===b.topic_id);
  const ev=stream(value.evidence,LIMITS.evidence,evidenceFields,v=>{
   const kind=enumValue(v.kind,["document_reference","reported_test","manual_note","legacy_record"]);
   const legacy_ref=legacyReference(v.legacy_ref);
   need((kind==="legacy_record")===(legacy_ref!==null),"LEGACY_RECORD_INVALID");
   return {id:id(v.id),previous_id:nullId(v.previous_id),revision_id:revision(v.revision_id),title:text(v.title,160),reference:text(v.reference,240),kind,
    collection_state:enumValue(v.collection_state,["to_collect","reported_collected","unknown","unavailable"]),
    review_state:enumValue(v.review_state,["unreviewed","needs_review"]),reported_digest:v.reported_digest===null?null:digest(v.reported_digest),legacy_ref,notes:nullable(v.notes,600)};
  },(a,b)=>a.revision_id===b.revision_id&&a.kind===b.kind&&eq(a.legacy_ref,b.legacy_ref));
  const pairs=new Map();
  const assoc=stream(value.associations,LIMITS.associations,assocFields,v=>{
   const r=req.byId.get(id(v.requirement_id)),e=ev.byId.get(id(v.evidence_id));need(r&&e&&r.revision_id===e.revision_id,"EVIDENCE_ASSOCIATION_SCOPE");
   const key=encode([r.id,e.id]),prev=pairs.get(key),previous_id=nullId(v.previous_id);
   const state=enumValue(v.state,["proposed","withdrawn"]);
   need(prev?previous_id===prev.id&&state!==prev.state:previous_id===null&&state==="proposed","ASSOCIATION_TRANSITION_INVALID");
   const row={id:id(v.id),previous_id,requirement_id:r.id,evidence_id:e.id,state,reason:text(v.reason,600)};
   pairs.set(key,row);return row;
  },(a,b)=>a.requirement_id===b.requirement_id&&a.evidence_id===b.evidence_id);
  const result={version:LEDGER,meaning:"DOCUMENTARY_CANDIDATES_ONLY",requirements:req.out,evidence:ev.out,associations:assoc.out};
  for(const [kind,max] of Object.entries(HEAD_LIMITS))need(heads(result[kind]).length<=max,"MANAGER_HEAD_LIMIT");
  return result;
 }
 async function seal(core,rawLedger){
  const ledger=ledgerValidate(rawLedger,core),{snapshot_digest:core_digest,...body}=core;
  const data={...body,version:VERSION,core_digest,ledger};
  const snapshot_digest=await hashText(encode({profile:PROFILE,workspace:data}));
  const state={...data,snapshot_digest};encode(state);return state;
 }
 async function assemble(scope,ids,cfg,legacy,rawLedger=emptyLedger()){
  const args=copy({scope,ids,cfg,legacy,rawLedger});
  return seal(await P.assemble(args.scope,args.ids,args.cfg,args.legacy),args.rawLedger);
 }
 async function validate(raw,scope){
  const x=copy(raw),expected=copy(scope);
  exact(x,["version","meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","core_digest","ledger","snapshot_digest"]);
  need(x.version===VERSION&&x.meaning===P.MEANING,"UNSUPPORTED_WORKSPACE");need(eq(x.scope,expected),"SCOPE_MISMATCH");
  digest(x.core_digest);digest(x.snapshot_digest);
  const core=await P.validate(coreOf(x),expected),result=await seal(core,x.ledger);
  need(eq(result,x),"WORKSPACE_DIGEST_MISMATCH");return result;
 }
 async function empty(scope){return seal(await P.empty(copy(scope)),emptyLedger())}
 async function restoreSaved(raw,scope,storedDigest){
  const doc=parse(raw);need(doc&&doc.snapshot_digest===storedDigest,"LOCAL_SLOT_INVALID");
  if(doc.version===P.VERSION)return seal(await P.validate(doc,scope),emptyLedger());
  return validate(doc,scope);
 }
 function counts(s){return {models:s.identity.models.length,instances:s.identity.instances.length,links:s.identity.links.length,revisions:s.configuration.revisions.length,selections:s.configuration.selections.length,legacy_imports:s.legacy_imports.length,requirements:heads(s.ledger.requirements).length,evidence:heads(s.ledger.evidence).length,associations:heads(s.ledger.associations).filter(a=>a.state==="proposed").length}}
 const prefix=(a,b)=>a.length<=b.length&&a.every((r,i)=>eq(r,b[i]));
 async function plan(rawCurrent,scope,raw){
  const doc=parse(raw),expected=copy(scope),current=await validate(rawCurrent,expected);
  const input_digest=await hashText(raw);let result=current,status,format,reason,legacy_records=null;
  if(doc&&doc.version===VERSION){
   format="native";const incoming=await validate(doc,expected);
   if(eq(current,incoming)){status="duplicate";reason="ALREADY_PRESENT"}
   else{
    const preview=await P.previewImport(coreOf(current),expected,await P.exportWorkspace(coreOf(incoming),expected));
    const consistent=["requirements","evidence","associations"].every(k=>prefix(current.ledger[k],incoming.ledger[k]));
    if(preview.status==="conflict"||!consistent){status="conflict";reason="DIVERGENT_OR_REMOVED_HISTORY"}
    else{status="ready";reason="APPEND_ONLY_EXTENSION";result=incoming}
   }
  }else{
   const preview=await P.previewImport(coreOf(current),expected,raw);
   ({status,format,reason,legacy_records}=preview);
   if(status==="ready"){
    const confirmed=await P.confirmImport(coreOf(current),expected,raw,preview,"confirm");
    result=await seal(confirmed.workspace,current.ledger);
   }
  }
  return {preview:{version:"rc-import-preview-v2",status,format,reason,base_digest:current.snapshot_digest,input_digest,result_digest:status==="conflict"?null:result.snapshot_digest,before:counts(current),after:counts(result),legacy_records},result};
 }
 async function previewImport(current,scope,raw){return (await plan(current,scope,raw)).preview}
 async function confirmImport(current,scope,raw,preview,decision){
  if(decision==="cancel")return {status:"cancelled",workspace:await validate(current,scope)};
  need(decision==="confirm","CONFIRMATION_REQUIRED");const expected=copy(preview),p=await plan(current,scope,raw);
  need(eq(expected,p.preview),"STALE_OR_CHANGED_PREVIEW");need(p.preview.status!=="conflict","IMPORT_CONFLICT");
  return {status:p.preview.status==="duplicate"?"duplicate":"imported",workspace:p.result};
 }
 async function exportWorkspace(state,scope){return encode(await validate(state,scope))}
 function current(s){const requirements=heads(s.ledger.requirements),evidence=heads(s.ledger.evidence),associations=heads(s.ledger.associations);const req=new Set(requirements.map(r=>r.id)),ev=new Set(evidence.map(e=>e.id));return {requirements,evidence,associations:associations.map(a=>({...a,historical:!req.has(a.requirement_id)||!ev.has(a.evidence_id)}))}}
 async function append(raw,scope,kind,input){
  const record=copy(input),s=await validate(raw,scope);need(["requirements","evidence","associations"].includes(kind),"INVALID_MANAGER_KIND");
  if(kind==="requirements"&&record.basis==="navigator_topic"){
   const t=topicMap.get(record.topic_id);need(t,"NAVIGATOR_TOPIC_MISMATCH");
   // Exact input fields still required; derive labels from the existing trusted public model.
   exact(record,reqFields);record.title=t.title;record.reference="Navigator:"+t.id;record.edition=model.version;record.locator=t.id;
  }
  if(kind==="associations"&&record.state==="proposed"){
   const active=current(s);need(active.requirements.some(r=>r.id===record.requirement_id)&&active.evidence.some(e=>e.id===record.evidence_id),"HISTORICAL_ASSOCIATION_TARGET");
  }
  const ledger={...s.ledger,[kind]:[...s.ledger[kind],record]};
  return seal(coreOf(s),ledger);
 }
 return Object.freeze({VERSION,PROFILE,LIMITS,HEAD_LIMITS,emptyLedger,empty,assemble,validate,restoreSaved,previewImport,confirmImport,exportWorkspace,append,current});
});
