/* RC-013A.6 — offline technical documentation index; no artifact or approval authority. */
(function(root,factory){
 const node=typeof module==='object'&&module.exports;
 if(node)module.exports=factory(require('../RC-013A.5/risk.js'),require('../RC-013B.1D/portable.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js'),require('../RC-013B.1D/legacy-v1/portal/RC-009A/model.json'));
 else root.RCTechnicalWorkspace=Object.freeze({create:model=>factory(root.RCRiskWorkspace.create(model),root.RCPortableWorkspace.create(model),root.RCEvidenceDossier,model)});
})(typeof globalThis!=='undefined'?globalThis:this,function documentationFactory(R,P,D,model){
 "use strict";
 const VERSION="rc-portable-workspace-v4",PROFILE="RC_PORTABLE_WORKSPACE_SHA256_V4",DOCS="rc-technical-documentation-v1",INDEX_PROFILE="RC_TECHNICAL_INDEX_SHA256_V2";
 const LIMITS=Object.freeze({...R.LIMITS,documents:1000,document_targets:50});
 const HEAD_LIMITS=Object.freeze({...R.HEAD_LIMITS,documents:400});
 const CATEGORIES=Object.freeze(["description_design","drawings_schematics","requirements_standards","risk_assessment","software_configuration","test_validation","instructions","declarations","other"]);
 const {parse,encode,hashText}=P.codec,copy=x=>parse(encode(x)),eq=(a,b)=>encode(a)===encode(b);
 const need=(v,code)=>{if(!v)throw Error(code)};
 function exact(v,keys){need(v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k)),"INVALID_FIELDS")}
 const enumValue=(v,values)=>{need(values.includes(v),"INVALID_ENUM");return v};
 function id(v){need(typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v)&&v===v.trim(),"INVALID_ID");return v}
 function text(v,n){need(typeof v==="string"&&v.length>0&&v===v.trim()&&[...v].length<=n&&!/[\u0000-\u001f\u007f-\u009f]/.test(v),"INVALID_TEXT");return v}
 const nullable=(v,n)=>v===null?null:text(v,n),nullId=v=>v===null?null:id(v);
 function digest(v){need(typeof v==="string"&&v.length===71&&/^sha256:[0-9a-f]{64}$/.test(v),"INVALID_DIGEST");return v}
 const documentFields=["id","previous_id","revision_id","title","category","reference","document_revision","document_date","collection_state","review_state","reported_digest","legacy_ref","targets","notes"];
 const targetKinds=Object.freeze(["requirement","evidence","hazard","assessment","mitigation"]);
 model=copy(model);
 function date(v){
  if(v===null)return null;
  need(typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v),"INVALID_DOCUMENT_DATE");
  const d=new Date(v+"T00:00:00.000Z");need(Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===v&&v.slice(0,4)>="1900","INVALID_DOCUMENT_DATE");return v;
 }
 function emptyDocumentation(){return {version:DOCS,meaning:"DOCUMENTARY_INDEX_CANDIDATES_ONLY",documents:[]}}
 function riskOf(s){return {version:R.VERSION,meaning:s.meaning,scope:s.scope,legacy_model_digest:s.legacy_model_digest,identity:s.identity,configuration:s.configuration,legacy_imports:s.legacy_imports,core_digest:s.core_digest,ledger:s.ledger,manager_digest:s.manager_digest,risk:s.risk,snapshot_digest:s.risk_digest}}
 function heads(rows){const used=new Set(rows.map(r=>r.previous_id).filter(x=>x!==null));return rows.filter(r=>!used.has(r.id))}
 function bounded(rows,limit){need(Array.isArray(rows)&&rows.length<=limit,"DOCUMENTATION_LIMIT");return rows}
 function targetIndex(core){
  const hazards=new Map(core.risk.hazards.map(h=>[h.id,h]));
  const all={requirement:core.ledger.requirements,evidence:core.ledger.evidence,hazard:core.risk.hazards,assessment:core.risk.assessments,mitigation:core.risk.mitigations};
  const c=R.current(core),r=R.riskCurrent(core);
  const current={requirement:c.requirements,evidence:c.evidence,hazard:r.hazards,assessment:r.assessments.filter(x=>!x.historical),mitigation:r.mitigations.filter(x=>!x.historical)};
  const map=new Map();
  for(const kind of targetKinds){
   const active=new Set(current[kind].map(x=>x.id));
   for(const row of all[kind]){
    const revision_id=row.revision_id??hazards.get(row.hazard_id)?.revision_id;
    map.set(encode([kind,row.id]),{kind,id:row.id,revision_id,historical:!active.has(row.id)});
   }
  }
  return map;
 }
 function documentationValidate(raw,core){
  const v=copy(raw);exact(v,["version","meaning","documents"]);need(v.version===DOCS&&v.meaning==="DOCUMENTARY_INDEX_CANDIDATES_ONLY","UNSUPPORTED_DOCUMENTATION");
  const configs=new Set(core.configuration.revisions.map(r=>r.id)),targets=targetIndex(core);
  const allIds=new Set([...core.identity.models,...core.identity.instances,...core.identity.links,...core.configuration.revisions,...core.ledger.requirements,...core.ledger.evidence,...core.ledger.associations,...core.risk.hazards,...core.risk.assessments,...core.risk.mitigations,...core.risk.mitigation_links].map(r=>r.id));
  const archives=new Map(core.legacy_imports.map(r=>[r.content_digest,r])),legacyRows=new Map();
  function legacyReference(ref){
   if(ref===null)return null;
   exact(ref,["content_digest","record_id"]);const d=digest(ref.content_digest);
   need(Number.isSafeInteger(ref.record_id)&&ref.record_id>=1,"LEGACY_DOCUMENT_INVALID");
   const entry=archives.get(d);need(entry&&entry.kind==="dossier","LEGACY_DOCUMENT_INVALID");
   if(!legacyRows.has(d))legacyRows.set(d,D.restore(model,parse(entry.source_text)).dossier.records);
   need(legacyRows.get(d).some(r=>r.id===ref.record_id&&["technical","standards","configuration","evidence"].includes(r.register)),"LEGACY_DOCUMENT_INVALID");
   return {content_digest:d,record_id:ref.record_id};
  }
  const out=[],byId=new Map(),used=new Set();
  for(const rawDoc of bounded(v.documents,LIMITS.documents)){
   exact(rawDoc,documentFields);
   const revision_id=id(rawDoc.revision_id);need(configs.has(revision_id),"CONFIGURATION_REFERENCE_INVALID");
   const docTargets=[],seen=new Set();
   for(const t of bounded(rawDoc.targets,LIMITS.document_targets)){
    exact(t,["kind","id"]);const kind=enumValue(t.kind,targetKinds),target_id=id(t.id),key=encode([kind,target_id]),target=targets.get(key);
    need(target&&target.revision_id===revision_id,"DOCUMENT_TARGET_SCOPE");need(!seen.has(key),"DUPLICATE_DOCUMENT_TARGET");seen.add(key);docTargets.push({kind,id:target_id});
   }
   const doc={id:id(rawDoc.id),previous_id:nullId(rawDoc.previous_id),revision_id,title:text(rawDoc.title,160),
    category:enumValue(rawDoc.category,CATEGORIES),reference:text(rawDoc.reference,240),document_revision:nullable(rawDoc.document_revision,120),
    document_date:date(rawDoc.document_date),collection_state:enumValue(rawDoc.collection_state,["to_collect","reported_collected","unknown","unavailable"]),
    review_state:enumValue(rawDoc.review_state,["unreviewed","needs_review"]),reported_digest:rawDoc.reported_digest===null?null:digest(rawDoc.reported_digest),
    legacy_ref:legacyReference(rawDoc.legacy_ref),targets:docTargets,notes:nullable(rawDoc.notes,600)};
   need(!allIds.has(doc.id),"DUPLICATE_DOCUMENT_ID");allIds.add(doc.id);
   if(doc.previous_id!==null){const p=byId.get(doc.previous_id);need(p&&!used.has(p.id)&&p.revision_id===doc.revision_id&&eq(p.legacy_ref,doc.legacy_ref),"DOCUMENT_PREDECESSOR_MISMATCH");used.add(p.id)}
   byId.set(doc.id,doc);out.push(doc);
  }
  need(heads(out).length<=HEAD_LIMITS.documents,"DOCUMENTATION_HEAD_LIMIT");
  return {version:DOCS,meaning:"DOCUMENTARY_INDEX_CANDIDATES_ONLY",documents:out};
 }
 async function seal(core,rawDocs){
  const documentation=documentationValidate(rawDocs,core),{snapshot_digest:risk_digest,...body}=core,data={...body,version:VERSION,risk_digest,documentation};
  const snapshot_digest=await hashText(encode({profile:PROFILE,workspace:data})),result={...data,snapshot_digest};encode(result);return result;
 }
 async function assemble(scope,ids,cfg,legacy,ledger,risk,documentation=emptyDocumentation()){
  const args=copy({scope,ids,cfg,legacy,ledger,risk,documentation});
  return seal(await R.assemble(args.scope,args.ids,args.cfg,args.legacy,args.ledger,args.risk),args.documentation);
 }
 async function validate(raw,scope){
  const s=copy(raw),expected=copy(scope);
  exact(s,["version","meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","core_digest","ledger","manager_digest","risk","risk_digest","documentation","snapshot_digest"]);
  need(s.version===VERSION&&s.meaning===P.MEANING,"UNSUPPORTED_WORKSPACE");need(eq(s.scope,expected),"SCOPE_MISMATCH");digest(s.risk_digest);digest(s.snapshot_digest);
  const core=await R.validate(riskOf(s),expected),result=await seal(core,s.documentation);need(eq(result,s),"WORKSPACE_DIGEST_MISMATCH");return result;
 }
 async function empty(scope){return seal(await R.empty(copy(scope)),emptyDocumentation())}
 async function restoreSaved(raw,scope,storedDigest){
  const doc=parse(raw);need(doc&&doc.snapshot_digest===storedDigest,"LOCAL_SLOT_INVALID");
  if([P.VERSION,"rc-portable-workspace-v2",R.VERSION].includes(doc.version))return seal(await R.restoreSaved(raw,scope,storedDigest),emptyDocumentation());
  return validate(doc,scope);
 }
 function current(s){return R.current(riskOf(s))}
 function riskCurrent(s){return R.riskCurrent(riskOf(s))}
 function documentationCurrent(s){
  const targets=targetIndex(riskOf(s));
  return heads(s.documentation.documents).map(d=>({...d,target_status:d.targets.map(t=>({...t,historical:targets.get(encode([t.kind,t.id])).historical})),needs_target_review:d.targets.some(t=>targets.get(encode([t.kind,t.id])).historical)}));
 }
 function availableTargets(s,revision_id){return [...targetIndex(riskOf(s)).values()].filter(t=>t.revision_id===revision_id&&!t.historical).map(t=>({kind:t.kind,id:t.id}))}
 function counts(s){
  const c=current(s),r=riskCurrent(s),docs=documentationCurrent(s);
  return {models:s.identity.models.length,instances:s.identity.instances.length,links:s.identity.links.length,revisions:s.configuration.revisions.length,selections:s.configuration.selections.length,legacy_imports:s.legacy_imports.length,requirements:c.requirements.length,evidence:c.evidence.length,associations:c.associations.filter(a=>a.state==="proposed"&&!a.historical).length,hazards:r.hazards.length,assessments:r.assessments.filter(a=>!a.historical).length,mitigations:r.mitigations.filter(m=>!m.historical).length,mitigation_links:r.mitigation_links.filter(a=>a.state==="proposed"&&!a.historical).length,documents:docs.length,document_target_review:docs.filter(d=>d.needs_target_review).length};
 }
 const prefix=(a,b)=>a.length<=b.length&&a.every((r,i)=>eq(r,b[i]));
 async function plan(rawCurrent,scope,raw){
  const doc=parse(raw),expected=copy(scope),s=await validate(rawCurrent,expected),input_digest=await hashText(raw);
  let result=s,status,format,reason,legacy_records=null;
  if(doc&&doc.version===VERSION){
   format="native";const incoming=await validate(doc,expected);
   if(eq(s,incoming)){status="duplicate";reason="ALREADY_PRESENT"}
   else{
    const preview=await R.previewImport(riskOf(s),expected,await R.exportWorkspace(riskOf(incoming),expected));
    if(preview.status==="conflict"||!prefix(s.documentation.documents,incoming.documentation.documents)){status="conflict";reason="DIVERGENT_OR_REMOVED_HISTORY"}
    else{status="ready";reason="APPEND_ONLY_EXTENSION";result=incoming}
   }
  }else{
   const preview=await R.previewImport(riskOf(s),expected,raw);
   ({status,format,reason,legacy_records}=preview);
   if(status==="ready"){const confirmed=await R.confirmImport(riskOf(s),expected,raw,preview,"confirm");result=await seal(confirmed.workspace,s.documentation)}
  }
  return {preview:{version:"rc-import-preview-v4",status,format,reason,base_digest:s.snapshot_digest,input_digest,result_digest:status==="conflict"?null:result.snapshot_digest,before:counts(s),after:counts(result),legacy_records},result};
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
  if(["requirements","evidence","associations","hazards","assessments","mitigations","mitigation_links"].includes(kind))return seal(await R.append(riskOf(s),s.scope,kind,record),s.documentation);
  need(kind==="documents","INVALID_DOCUMENTATION_KIND");
  exact(record,documentFields);
  // A new document version can explicitly link current targets only. Restored historical records retain original references.
  const allowed=new Set(availableTargets(s,record.revision_id).map(t=>encode([t.kind,t.id])));
  for(const t of bounded(record.targets,LIMITS.document_targets)){exact(t,["kind","id"]);need(allowed.has(encode([t.kind,t.id])),"DOCUMENT_TARGET_NOT_CURRENT")}
  return seal(riskOf(s),{...s.documentation,documents:[...s.documentation.documents,record]});
 }
 // Derived display data; not a new workspace ledger and never an authority claim.
 function revisionStatus(s,revisionId){
  const revision_id=id(revisionId),revision=s.configuration.revisions.find(r=>r.id===revision_id);
  need(revision,"CONFIGURATION_REFERENCE_INVALID");
  const stream=s.configuration.revisions.filter(r=>r.instance_id===revision.instance_id&&r.observation_class===revision.observation_class);
  const successor=stream.find(r=>r.previous_revision_id===revision_id);
  const selected_revision_id=s.configuration.selections.find(x=>x.instance_id===revision.instance_id)?.revision_id??null;
  return {instance_id:revision.instance_id,observation_class:revision.observation_class,position:successor?"superseded":"head_of_stream",superseded_by_revision_id:successor?.id??null,head_revision_id:stream.at(-1).id,selected:selected_revision_id===revision_id,selected_revision_id};
 }
 function capacity(s){
  const groups={...Object.fromEntries(["requirements","evidence","associations"].map(k=>[k,s.ledger[k]])),...Object.fromEntries(["hazards","assessments","mitigations","mitigation_links"].map(k=>[k,s.risk[k]])),documents:s.documentation.documents};
  const rows=Object.entries(groups).map(([kind,records])=>({kind,heads:heads(records).length,head_limit:HEAD_LIMITS[kind],versions:records.length,version_limit:LIMITS[kind]}));
  return {encoded_bytes:new TextEncoder().encode(encode(s)).length,byte_limit:LIMITS.bytes,rows};
 }
 async function exportIndex(raw,scope,revisionId){
  const s=await validate(raw,scope),revision_id=id(revisionId),revision=s.configuration.revisions.find(r=>r.id===revision_id);
  need(revision,"CONFIGURATION_REFERENCE_INVALID");
  const documents=documentationCurrent(s).filter(d=>d.revision_id===revision_id);
  const body={version:"rc-technical-index-v2",meaning:"DOCUMENTARY_INDEX_ONLY_NOT_CONFORMITY",scope:s.scope,workspace_digest:s.snapshot_digest,revision_id,configuration_digest:revision.snapshot_digest,revision_status:revisionStatus(s,revision_id),documents,category_counts:Object.fromEntries(CATEGORIES.map(c=>[c,documents.filter(d=>d.category===c).length]))};
  const index_digest=await hashText(encode({profile:INDEX_PROFILE,index:body}));
  return encode({...body,index_digest});
 }
 return Object.freeze({VERSION,PROFILE,INDEX_PROFILE,LIMITS,HEAD_LIMITS,CATEGORIES,targetKinds,emptyDocumentation,empty,assemble,validate,restoreSaved,previewImport,confirmImport,exportWorkspace,append,current,riskCurrent,documentationCurrent,availableTargets,revisionStatus,capacity,exportIndex});
});
