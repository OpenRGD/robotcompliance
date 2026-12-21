/* RC-013A.5 — offline hazard, assessment, mitigation and evidence metadata; no safety authority. */
(function(root,factory){
 const node=typeof module==='object'&&module.exports;
 if(node)module.exports=factory(require('../RC-013A.4/manager.js'),require('../RC-013B.1D/portable.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009A/model.json'));
 else root.RCRiskWorkspace=Object.freeze({create:model=>factory(root.RCRequirementsWorkspace.create(model),root.RCPortableWorkspace.create(model),root.RCEvidenceDossier,model)});
})(typeof globalThis!=='undefined'?globalThis:this,function riskFactory(A,P,D,model){
 "use strict";
 const VERSION="rc-portable-workspace-v3",PROFILE="RC_PORTABLE_WORKSPACE_SHA256_V3",RISK="rc-risk-workspace-v1";
 const LIMITS=Object.freeze({...A.LIMITS,hazards:1000,assessments:1000,mitigations:1000,mitigation_links:1000});
 const HEAD_LIMITS=Object.freeze({hazards:400,assessments:600,mitigations:600,mitigation_links:600});
 const {parse,encode,hashText}=P.codec,copy=x=>parse(encode(x)),eq=(a,b)=>encode(a)===encode(b);
 const need=(v,code)=>{if(!v)throw Error(code)};
 const enumValue=(v,values)=>{need(values.includes(v),"INVALID_ENUM");return v};
 function exact(v,keys){need(v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k)),"INVALID_FIELDS")}
 function id(v){need(typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v)&&v===v.trim(),"INVALID_ID");return v}
 function text(v,n){need(typeof v==="string"&&v.length>0&&v===v.trim()&&[...v].length<=n&&!/[\u0000-\u001f\u007f-\u009f]/.test(v),"INVALID_TEXT");return v}
 const nullable=(v,n)=>v===null?null:text(v,n),nullId=v=>v===null?null:id(v);
 function digest(v){need(typeof v==="string"&&v.length===71&&/^sha256:[0-9a-f]{64}$/.test(v),"INVALID_DIGEST");return v}
 const hazardFields=["id","previous_id","revision_id","title","category","scenario","persons","harm","legacy_ref","notes"];
 const assessmentFields=["id","previous_id","hazard_id","phase","method","severity","likelihood","exposure","estimate","rationale","mitigation_ids","review_state"];
 const mitigationFields=["id","previous_id","hazard_id","title","description","kind","implementation_state","review_state","notes"];
 const linkFields=["id","previous_id","mitigation_id","evidence_id","state","reason"];
 const kinds=["hazards","assessments","mitigations","mitigation_links"];
 model=copy(model);
 function emptyRisk(){return {version:RISK,meaning:"DOCUMENTARY_RISK_CANDIDATES_ONLY",hazards:[],assessments:[],mitigations:[],mitigation_links:[]}}
 function managerOf(s){return {version:A.VERSION,meaning:s.meaning,scope:s.scope,legacy_model_digest:s.legacy_model_digest,identity:s.identity,configuration:s.configuration,legacy_imports:s.legacy_imports,core_digest:s.core_digest,ledger:s.ledger,snapshot_digest:s.manager_digest}}
 function heads(rows){const used=new Set(rows.map(r=>r.previous_id).filter(x=>x!==null));return rows.filter(r=>!used.has(r.id))}
 function bounded(rows,limit){need(Array.isArray(rows)&&rows.length<=limit,"RISK_LIMIT");return rows}
 function riskValidate(raw,core){
  const value=copy(raw);exact(value,["version","meaning",...kinds]);need(value.version===RISK&&value.meaning==="DOCUMENTARY_RISK_CANDIDATES_ONLY","UNSUPPORTED_RISK_LEDGER");
  const configs=new Map(core.configuration.revisions.map(r=>[r.id,r]));
  const evs=new Map(core.ledger.evidence.map(e=>[e.id,e]));
  const archives=new Map(core.legacy_imports.map(r=>[r.content_digest,r])),legacyRows=new Map();
  const allIds=new Set([...core.identity.models,...core.identity.instances,...core.identity.links,...core.configuration.revisions,...core.ledger.requirements,...core.ledger.evidence,...core.ledger.associations].map(r=>r.id));
  function legacyReference(v){
   if(v===null)return null;
   exact(v,["content_digest","record_id"]);const d=digest(v.content_digest);
   need(Number.isSafeInteger(v.record_id)&&v.record_id>=1,"LEGACY_RISK_RECORD_INVALID");const entry=archives.get(d);
   need(entry&&entry.kind==="dossier","LEGACY_RISK_RECORD_INVALID");
   if(!legacyRows.has(d))legacyRows.set(d,D.restore(model,parse(entry.source_text)).dossier.records);
   need(legacyRows.get(d).some(r=>r.id===v.record_id&&r.register==="risk"),"LEGACY_RISK_RECORD_INVALID");return {content_digest:d,record_id:v.record_id};
  }
  function stream(rows,max,fields,read,same){
   const out=[],byId=new Map(),used=new Set();
   for(const v of bounded(rows,max)){
    exact(v,fields);const r=read(v);need(!allIds.has(r.id),"DUPLICATE_RISK_ID");allIds.add(r.id);
    if(r.previous_id!==null){const p=byId.get(r.previous_id);need(p&&!used.has(p.id)&&same(p,r),"RISK_PREDECESSOR_MISMATCH");used.add(p.id)}
    byId.set(r.id,r);out.push(r);
   }
   return {out,byId};
  }
  const hazards=stream(value.hazards,LIMITS.hazards,hazardFields,v=>{
   const revision_id=id(v.revision_id);need(configs.has(revision_id),"CONFIGURATION_REFERENCE_INVALID");
   return {id:id(v.id),previous_id:nullId(v.previous_id),revision_id,title:text(v.title,160),
    category:enumValue(v.category,["mechanical","electrical","thermal","noise_vibration","ergonomic","control_software","environmental","other","unknown"]),
    scenario:text(v.scenario,600),persons:nullable(v.persons,240),harm:text(v.harm,600),legacy_ref:legacyReference(v.legacy_ref),notes:nullable(v.notes,600)};
  },(a,b)=>a.revision_id===b.revision_id&&eq(a.legacy_ref,b.legacy_ref));
  function hazardId(v){id(v);need(hazards.byId.has(v),"HAZARD_REFERENCE_INVALID");return v}
  const mitigations=stream(value.mitigations,LIMITS.mitigations,mitigationFields,v=>({
   id:id(v.id),previous_id:nullId(v.previous_id),hazard_id:hazardId(v.hazard_id),title:text(v.title,160),description:text(v.description,600),
   kind:enumValue(v.kind,["design_measure","protective_measure","information_training","other"]),
   implementation_state:enumValue(v.implementation_state,["planned","reported_implemented","unknown"]),
   review_state:enumValue(v.review_state,["unreviewed","needs_review"]),notes:nullable(v.notes,600)
  }),(a,b)=>a.hazard_id===b.hazard_id);
  const assessments=stream(value.assessments,LIMITS.assessments,assessmentFields,v=>{
   const hazard_id=hazardId(v.hazard_id),phase=enumValue(v.phase,["initial","residual_candidate"]);
   const mitigation_ids=bounded(v.mitigation_ids,50).map(id);
   need(new Set(mitigation_ids).size===mitigation_ids.length,"DUPLICATE_MITIGATION_REFERENCE");
   need(phase==="initial"?mitigation_ids.length===0:mitigation_ids.length>0,"ASSESSMENT_PHASE_MISMATCH");
   need(mitigation_ids.every(m=>mitigations.byId.get(m)?.hazard_id===hazard_id),"ASSESSMENT_MITIGATION_SCOPE");
   return {id:id(v.id),previous_id:nullId(v.previous_id),hazard_id,phase,method:text(v.method,240),
    severity:nullable(v.severity,120),likelihood:nullable(v.likelihood,120),exposure:nullable(v.exposure,120),estimate:nullable(v.estimate,160),
    rationale:text(v.rationale,600),mitigation_ids,review_state:enumValue(v.review_state,["unreviewed","needs_review"])};
  },(a,b)=>a.hazard_id===b.hazard_id&&a.phase===b.phase);
  const pairs=new Map();
  const mitigationLinks=stream(value.mitigation_links,LIMITS.mitigation_links,linkFields,v=>{
   const m=mitigations.byId.get(id(v.mitigation_id)),e=evs.get(id(v.evidence_id));need(m&&e&&hazards.byId.get(m.hazard_id).revision_id===e.revision_id,"MITIGATION_EVIDENCE_SCOPE");
   const key=encode([m.id,e.id]),prev=pairs.get(key),previous_id=nullId(v.previous_id),state=enumValue(v.state,["proposed","withdrawn"]);
   need(prev?previous_id===prev.id&&state!==prev.state:previous_id===null&&state==="proposed","RISK_LINK_TRANSITION_INVALID");
   const row={id:id(v.id),previous_id,mitigation_id:m.id,evidence_id:e.id,state,reason:text(v.reason,600)};pairs.set(key,row);return row;
  },(a,b)=>a.mitigation_id===b.mitigation_id&&a.evidence_id===b.evidence_id);
  const result={version:RISK,meaning:"DOCUMENTARY_RISK_CANDIDATES_ONLY",hazards:hazards.out,assessments:assessments.out,mitigations:mitigations.out,mitigation_links:mitigationLinks.out};
  for(const [kind,max] of Object.entries(HEAD_LIMITS))need(heads(result[kind]).length<=max,"RISK_HEAD_LIMIT");
  return result;
 }
 async function seal(core,rawRisk){
  const risk=riskValidate(rawRisk,core),{snapshot_digest:manager_digest,...body}=core,data={...body,version:VERSION,manager_digest,risk};
  const snapshot_digest=await hashText(encode({profile:PROFILE,workspace:data})),result={...data,snapshot_digest};encode(result);return result;
 }
 async function assemble(scope,ids,cfg,legacy,ledger=A.emptyLedger(),risk=emptyRisk()){
  const args=copy({scope,ids,cfg,legacy,ledger,risk});return seal(await A.assemble(args.scope,args.ids,args.cfg,args.legacy,args.ledger),args.risk);
 }
 async function validate(raw,scope){
  const s=copy(raw),expected=copy(scope);
  exact(s,["version","meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","core_digest","ledger","manager_digest","risk","snapshot_digest"]);
  need(s.version===VERSION&&s.meaning===P.MEANING,"UNSUPPORTED_WORKSPACE");need(eq(s.scope,expected),"SCOPE_MISMATCH");digest(s.manager_digest);digest(s.snapshot_digest);
  const core=await A.validate(managerOf(s),expected),result=await seal(core,s.risk);need(eq(result,s),"WORKSPACE_DIGEST_MISMATCH");return result;
 }
 async function empty(scope){return seal(await A.empty(copy(scope)),emptyRisk())}
 async function restoreSaved(raw,scope,storedDigest){
  const doc=parse(raw);need(doc&&doc.snapshot_digest===storedDigest,"LOCAL_SLOT_INVALID");
  if(doc.version===P.VERSION||doc.version===A.VERSION)return seal(await A.restoreSaved(raw,scope,storedDigest),emptyRisk());
  return validate(doc,scope);
 }
 function current(s){return A.current(managerOf(s))}
 function riskCurrent(s){
  const hazards=heads(s.risk.hazards),hazardIds=new Set(hazards.map(r=>r.id)),evidenceIds=new Set(current(s).evidence.map(r=>r.id));
  const mitigations=heads(s.risk.mitigations).map(r=>({...r,historical:!hazardIds.has(r.hazard_id)})),mitigationIds=new Set(mitigations.filter(r=>!r.historical).map(r=>r.id));
  const assessments=heads(s.risk.assessments).map(r=>({...r,historical:!hazardIds.has(r.hazard_id)||r.mitigation_ids.some(id=>!mitigationIds.has(id))}));
  const mitigation_links=heads(s.risk.mitigation_links).map(r=>({...r,historical:!mitigationIds.has(r.mitigation_id)||!evidenceIds.has(r.evidence_id)}));
  return {hazards,assessments,mitigations,mitigation_links};
 }
 function counts(s){
  const c=current(s),r=riskCurrent(s);
  return {models:s.identity.models.length,instances:s.identity.instances.length,links:s.identity.links.length,revisions:s.configuration.revisions.length,selections:s.configuration.selections.length,legacy_imports:s.legacy_imports.length,requirements:c.requirements.length,evidence:c.evidence.length,associations:c.associations.filter(a=>a.state==="proposed"&&!a.historical).length,hazards:r.hazards.length,assessments:r.assessments.filter(a=>!a.historical).length,mitigations:r.mitigations.filter(m=>!m.historical).length,mitigation_links:r.mitigation_links.filter(a=>a.state==="proposed"&&!a.historical).length};
 }
 const prefix=(a,b)=>a.length<=b.length&&a.every((r,i)=>eq(r,b[i]));
 async function plan(rawCurrent,scope,raw){
  const doc=parse(raw),expected=copy(scope),s=await validate(rawCurrent,expected),input_digest=await hashText(raw);
  let result=s,status,format,reason,legacy_records=null;
  if(doc&&doc.version===VERSION){
   format="native";const incoming=await validate(doc,expected);
   if(eq(s,incoming)){status="duplicate";reason="ALREADY_PRESENT"}
   else{
    const preview=await A.previewImport(managerOf(s),expected,await A.exportWorkspace(managerOf(incoming),expected));
    const consistent=kinds.every(k=>prefix(s.risk[k],incoming.risk[k]));
    if(preview.status==="conflict"||!consistent){status="conflict";reason="DIVERGENT_OR_REMOVED_HISTORY"}
    else{status="ready";reason="APPEND_ONLY_EXTENSION";result=incoming}
   }
  }else{
   const preview=await A.previewImport(managerOf(s),expected,raw);
   ({status,format,reason,legacy_records}=preview);
   if(status==="ready"){const confirmed=await A.confirmImport(managerOf(s),expected,raw,preview,"confirm");result=await seal(confirmed.workspace,s.risk)}
  }
  return {preview:{version:"rc-import-preview-v3",status,format,reason,base_digest:s.snapshot_digest,input_digest,result_digest:status==="conflict"?null:result.snapshot_digest,before:counts(s),after:counts(result),legacy_records},result};
 }
 async function previewImport(s,scope,raw){return (await plan(s,scope,raw)).preview}
 async function confirmImport(s,scope,raw,preview,decision){
  if(decision==="cancel")return {status:"cancelled",workspace:await validate(s,scope)};
  need(decision==="confirm","CONFIRMATION_REQUIRED");const expected=copy(preview),p=await plan(s,scope,raw);
  need(eq(expected,p.preview),"STALE_OR_CHANGED_PREVIEW");need(p.preview.status!=="conflict","IMPORT_CONFLICT");
  return {status:p.preview.status==="duplicate"?"duplicate":"imported",workspace:p.result};
 }
 async function exportWorkspace(s,scope){return encode(await validate(s,scope))}
 async function append(raw,scope,kind,input){
  const record=copy(input),s=await validate(raw,scope);
  if(["requirements","evidence","associations"].includes(kind))return seal(await A.append(managerOf(s),s.scope,kind,record),s.risk);
  need(kinds.includes(kind),"INVALID_RISK_KIND");const c=riskCurrent(s);
  if(kind==="assessments"||kind==="mitigations"){
   need(c.hazards.some(h=>h.id===record.hazard_id),"HISTORICAL_HAZARD_TARGET");
   if(kind==="assessments"&&Array.isArray(record.mitigation_ids))need(record.mitigation_ids.every(id=>c.mitigations.some(m=>m.id===id&&!m.historical&&m.hazard_id===record.hazard_id)),"HISTORICAL_MITIGATION_TARGET");
  }
  if(kind==="mitigation_links"&&record.state==="proposed"){
   need(c.mitigations.some(m=>m.id===record.mitigation_id&&!m.historical)&&current(s).evidence.some(e=>e.id===record.evidence_id),"HISTORICAL_MITIGATION_EVIDENCE_TARGET");
  }
  return seal(managerOf(s),{...s.risk,[kind]:[...s.risk[kind],record]});
 }
 return Object.freeze({VERSION,PROFILE,LIMITS,HEAD_LIMITS:Object.freeze({...A.HEAD_LIMITS,...HEAD_LIMITS}),emptyRisk,empty,assemble,validate,restoreSaved,previewImport,confirmImport,exportWorkspace,append,current,riskCurrent});
});
