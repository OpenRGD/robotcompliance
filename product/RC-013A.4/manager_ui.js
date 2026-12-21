/* RC-013A.4 — requirements and evidence views, safe text-only rendering. */
 globalThis.RCRequirementsUI=function managerUI(api){
 "use strict";
 const {$,P,M,D,node,button,show,table,select,submit,field,optional,fresh,notice,run,getState,replaceState,robotName}=api;
 const state=()=>getState(),current=()=>P.current(state());
 const revLabel=id=>{const r=state().configuration.revisions.find(x=>x.id===id);return r?robotName(r.instance_id)+" / "+r.capture_ref+" · "+id.slice(0,12):"Unknown revision"};
 const label=(r)=>r.title+" · "+r.id.slice(0,12);
 const labelState=x=>x.replaceAll("_"," ");
 const find=(kind,id)=>state().ledger[kind].find(x=>x.id===id);
 function revisionOptions(){return state().configuration.revisions.map(r=>[r.id,revLabel(r.id)])}
 function countLinks(id,kind){
  const key=kind==="requirements"?"requirement_id":"evidence_id";
  return current().associations.filter(a=>a[key]===id&&a.state==="proposed"&&!a.historical).length;
 }
 function fill(f,values){for(const [k,v] of Object.entries(values)){const x=f.elements.namedItem(k);if(x)x.value=v??""}}
 function history(kind,container){
  const rows=state().ledger[kind];const d=node("details");d.append(node("summary","Complete record history ("+rows.length+")"),node("pre",JSON.stringify(rows,null,2)));show(container,d);
 }
 function reqBasis(){
  const f=$("requirement-form"),isTopic=f.elements.basis.value==="navigator_topic";
  $("req-topic-fields").hidden=!isTopic;$("req-manual-fields").hidden=isTopic;
  f.elements.topic_id.required=isTopic;f.elements.title.required=!isTopic;f.elements.reference.required=!isTopic;
 }
 function reqPrevious(){
  const f=$("requirement-form"),r=find("requirements",f.elements.previous_id.value);
  if(r){fill(f,r);f.elements.previous_id.value=r.id}
  reqBasis();
 }
 function legacyChoices(){
  const items=[];
  for(const entry of state().legacy_imports){
   if(entry.kind!=="dossier")continue;
   const d=D.restore(M,JSON.parse(entry.source_text)).dossier;
   for(const r of d.records)if(["technical","evidence"].includes(r.register))items.push({value:entry.content_digest+"|"+r.id,record:r});
  }
  return items;
 }
 function evidenceKind(){
  const f=$("evidence-form"),legacy=f.elements.kind.value==="legacy_record";
  $("ev-legacy-fields").hidden=!legacy;f.elements.legacy_ref.required=legacy;
 }
 function evidencePrevious(){
  const f=$("evidence-form"),r=find("evidence",f.elements.previous_id.value);
  if(r){fill(f,r);f.elements.previous_id.value=r.id;f.elements.legacy_ref.value=r.legacy_ref?r.legacy_ref.content_digest+"|"+r.legacy_ref.record_id:""}
  evidenceKind();
 }
 function legacyChanged(){
  const f=$("evidence-form"),item=legacyChoices().find(x=>x.value===f.elements.legacy_ref.value);
  if(item&&!f.elements.previous_id.value){
   const r=item.record;
   f.elements.title.value=r.title;f.elements.reference.value=r.reference||"Legacy record "+r.id;
   f.elements.collection_state.value=r.status==="collected"?"reported_collected":r.status==="to_collect"?"to_collect":"unknown";
   f.elements.review_state.value=r.status==="review_needed"?"needs_review":"unreviewed";
  }
 }
 function assocInputs(){
  const r=current().requirements.find(x=>x.id===$("association-requirement").value);
  select("association-evidence",current().evidence.filter(e=>r&&e.revision_id===r.revision_id).map(e=>[e.id,label(e)]));
 }
 function render(){
  const s=state(),c=current();
  $("manager-summary").textContent=c.requirements.length+" current requirements · "+c.evidence.length+" current evidence records · "+c.associations.filter(a=>a.state==="proposed"&&!a.historical).length+" current associations";
  show("requirement-list",table(["Requirement candidate","Configuration revision","Applicability","Evidence links"],c.requirements.map(r=>[label(r),revLabel(r.revision_id),labelState(r.applicability),countLinks(r.id,"requirements")]),"No requirement candidates. Add a Navigator topic or your own source reference."));
  show("evidence-list",table(["Evidence record","Configuration revision","Collection","Review","Requirement links"],c.evidence.map(e=>[label(e),revLabel(e.revision_id),labelState(e.collection_state),labelState(e.review_state),countLinks(e.id,"evidence")]),"No evidence references. Add a document, reported test or archived record."));
  show("association-list",table(["Requirement version","Evidence version","Disposition","Reason"],c.associations.map(a=>[label(find("requirements",a.requirement_id)),label(find("evidence",a.evidence_id)),a.historical?"Historical · "+a.state:labelState(a.state),a.reason]),"No evidence associations."));
  history("requirements","requirement-history");history("evidence","evidence-history");history("associations","association-history");
  select("req-revision",revisionOptions());select("ev-revision",revisionOptions());
  select("req-previous",c.requirements.map(r=>[r.id,label(r)]),"New requirement");
  select("ev-previous",c.evidence.map(r=>[r.id,label(r)]),"New evidence record");
  select("req-topic",M.tasks.map(t=>[t.id,t.title]));
  select("ev-legacy-ref",legacyChoices().map(x=>[x.value,x.record.title+" · "+x.value.slice(7,19)+" / "+x.record.id]));
  select("association-requirement",c.requirements.map(r=>[r.id,label(r)+" / "+revLabel(r.revision_id)]));assocInputs();
  select("withdraw-association",c.associations.filter(a=>a.state==="proposed").map(a=>[a.id,find("requirements",a.requirement_id).title+" ↔ "+find("evidence",a.evidence_id).title+(a.historical?" (historical)":"")]));
  reqBasis();evidenceKind();
 }
 async function append(kind,record,form,success){
  const s=state();const next=await P.append(s,s.scope,kind,record);
  form.reset();await replaceState(next);notice(success);
 }
 function wire(){
  $("requirement-form").elements.basis.addEventListener("change",reqBasis);
  $("req-previous").addEventListener("change",reqPrevious);
  $("ev-previous").addEventListener("change",evidencePrevious);
  $("evidence-form").elements.kind.addEventListener("change",evidenceKind);
  $("ev-legacy-ref").addEventListener("change",legacyChanged);
  $("association-requirement").addEventListener("change",assocInputs);
  submit("requirement-form",async f=>{
   const basis=field(f,"basis"),topic_id=basis==="navigator_topic"?field(f,"topic_id"):null;
   await append("requirements",{id:fresh("req"),previous_id:optional(f,"previous_id"),revision_id:field(f,"revision_id"),basis,topic_id,
    title:basis==="navigator_topic"?"":field(f,"title"),reference:basis==="navigator_topic"?"":field(f,"reference"),edition:basis==="navigator_topic"?null:optional(f,"edition"),locator:basis==="navigator_topic"?null:optional(f,"locator"),applicability:field(f,"applicability"),notes:optional(f,"notes")},f,"Requirement version saved for review.");
  });
  submit("evidence-form",async f=>{
   const kind=field(f,"kind");let legacy_ref=null;
   if(kind==="legacy_record"){const [content_digest,record_id]=field(f,"legacy_ref").split("|");legacy_ref={content_digest,record_id:Number(record_id)}}
   await append("evidence",{id:fresh("ev"),previous_id:optional(f,"previous_id"),revision_id:field(f,"revision_id"),title:field(f,"title"),reference:field(f,"reference"),kind,collection_state:field(f,"collection_state"),review_state:field(f,"review_state"),reported_digest:optional(f,"reported_digest"),legacy_ref,notes:optional(f,"notes")},f,"Evidence reference saved. No verification implied.");
  });
  submit("association-form",async f=>{
   const requirement_id=field(f,"requirement_id"),evidence_id=field(f,"evidence_id");
   const previous=current().associations.find(x=>x.requirement_id===requirement_id&&x.evidence_id===evidence_id);
   await append("associations",{id:fresh("assoc"),previous_id:previous?.id??null,requirement_id,evidence_id,state:"proposed",reason:field(f,"reason")},f,"Evidence association proposed.");
  });
  submit("withdraw-form",async f=>{
   const a=current().associations.find(x=>x.id===field(f,"target"));if(!a)throw Error("ASSOCIATION_TRANSITION_INVALID");
   await append("associations",{id:fresh("assoc"),previous_id:a.id,requirement_id:a.requirement_id,evidence_id:a.evidence_id,state:"withdrawn",reason:field(f,"reason")},f,"Association withdrawn. History preserved.");
  });
 }
 return Object.freeze({render,wire});
};
