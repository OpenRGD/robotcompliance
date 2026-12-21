/* RC-013A.6 — candidate technical documentation UI. */
globalThis.RCTechnicalUI=function documentationUI(api){
 "use strict";
 const {$,P,M,D,node,show,table,select,submit,field,optional,fresh,notice,run,download,scopedFilename,subtab,getState,replaceState,robotName}=api;
 const state=()=>getState(),current=()=>P.documentationCurrent(state()),labelState=x=>x.replaceAll("_"," ");
 const find=id=>state().documentation.documents.find(x=>x.id===id);
 const categories={description_design:"Description & design",drawings_schematics:"Drawings & schematics",requirements_standards:"Requirements & standards",risk_assessment:"Risk assessment",software_configuration:"Software & configuration",test_validation:"Test & validation",instructions:"Instructions",declarations:"Declarations",other:"Other"};
 const revLabel=id=>{const r=state().configuration.revisions.find(x=>x.id===id);return r?robotName(r.instance_id)+" / "+r.capture_ref+" · "+id.slice(0,12):"Unknown revision"};
 const label=r=>r.title+" · "+r.id.slice(0,12);
 const legacyValue=r=>r?r.content_digest+"|"+r.record_id:"";
 const targetValue=t=>t.kind+"|"+t.id;
 function targetLabel(t){
  const s=state(),kind=t.kind,rows=kind==="requirement"?s.ledger.requirements:kind==="evidence"?s.ledger.evidence:kind==="hazard"?s.risk.hazards:kind==="assessment"?s.risk.assessments:s.risk.mitigations;
  const r=rows.find(x=>x.id===t.id);
  if(!r)return kind+" · "+t.id;
  const title=r.title??(labelState(r.phase)+" / "+(r.estimate||"Unknown estimate"));
  return kind+" · "+title+" · "+t.id.slice(0,12);
 }
 function legacyChoices(){
  const out=[];
  for(const entry of state().legacy_imports){
   if(entry.kind!=="dossier")continue;
   for(const r of D.restore(M,JSON.parse(entry.source_text)).dossier.records)if(["technical","standards","configuration","evidence"].includes(r.register))out.push({value:entry.content_digest+"|"+r.id,record:r});
  }
  return out;
 }
 function fill(f,values){for(const [k,v] of Object.entries(values)){const x=f.elements.namedItem(k);if(x&&(v===null||typeof v!=="object"))x.value=v??""}}
 function targetInputs(selected){
  const f=$("technical-document-form"),id=field(f,"revision_id"),wanted=new Set(selected??Array.from($("technical-targets").querySelectorAll("input:checked"),x=>x.value));
  const targets=P.availableTargets(state(),id);
  $("technical-targets").replaceChildren(...targets.map(t=>{const l=node("label"),b=node("input");b.type="checkbox";b.value=targetValue(t);b.checked=wanted.has(b.value);l.append(b,node("span",targetLabel(t)));return l}));
  if(!targets.length)$("technical-targets").append(node("p","No current records for this configuration. A document reference may be recorded without links.","muted"));
 }
 function previousChanged(){
  const f=$("technical-document-form"),d=find(field(f,"previous_id"));
  if(d){fill(f,d);f.elements.previous_id.value=d.id;f.elements.legacy_ref.value=legacyValue(d.legacy_ref)}
  targetInputs(d?d.targets.map(targetValue):[]);
  $("technical-correction-note").textContent=d?"Append a new version of this document. Historical targets are not selectable; review the explicit links before saving.":"New document reference.";
 }
 function legacyChanged(){
  const f=$("technical-document-form"),item=legacyChoices().find(x=>x.value===field(f,"legacy_ref"));
  if(item&&!field(f,"previous_id")){
   f.elements.title.value=item.record.title;
   f.elements.reference.value=item.record.reference||"Archived record "+item.record.id;
   f.elements.document_revision.value=item.record.revision||"";
   f.elements.document_date.value=item.record.date||"";
   f.elements.collection_state.value=item.record.status==="collected"?"reported_collected":item.record.status==="to_collect"?"to_collect":"unknown";
   f.elements.review_state.value=item.record.status==="review_needed"?"needs_review":"unreviewed";
  }
 }
 function renderIndex(){
  const revision_id=$("technical-index-revision").value,docs=current().filter(d=>d.revision_id===revision_id);
  $("technical-index-summary").textContent=revision_id?docs.length+" latest document versions for this revision · "+docs.filter(d=>d.needs_target_review).length+" with historical targets":"Select a configuration revision to view its index.";
  const status=revision_id?P.revisionStatus(state(),revision_id):null;
  $("technical-revision-status").textContent=status?(status.position==="superseded"?"Historical configuration: superseded within its documentary stream. Head: "+status.head_revision_id:"Head of its documentary stream.")+(status.selected?" Selected documentary revision.":" Not the selected documentary revision.")+" No physical-state or conformity claim.":"";
  $("technical-revision-status").className=status?.position==="superseded"?"warning":"muted";
  show("technical-index-list",table(["Category","Latest versions for this revision"],P.CATEGORIES.map(c=>[categories[c],docs.filter(d=>d.category===c).length]),"No categories."));
  show("technical-document-list",table(["Document","Category","Reference / edition","Reported collection","Review","Linked records"],docs.map(d=>[label(d),categories[d.category],d.reference+" / "+(d.document_revision||"Unknown"),labelState(d.collection_state),labelState(d.review_state),d.target_status.length?d.target_status.map(t=>targetLabel(t)+(t.historical?" (Historical / review)":"")).join(" · "):"No links"]),"No documents for this configuration revision."));
 }
 function render(){
  const s=state(),docs=current(),revisionOptions=s.configuration.revisions.map(r=>[r.id,revLabel(r.id)]);
  $("technical-summary").textContent=docs.length+" current document versions · "+s.documentation.documents.length+" total historical and current versions";
  select("technical-index-revision",revisionOptions);
  select("technical-revision",revisionOptions);
  select("technical-previous",docs.map(d=>[d.id,label(d)+" / "+revLabel(d.revision_id)]),"New document");
  select("technical-category",P.CATEGORIES.map(c=>[c,categories[c]]));
  select("technical-legacy",legacyChoices().map(x=>[x.value,x.record.title+" · "+x.value.slice(7,19)+" / "+x.record.id]),"No archived reference");
  const history=node("details");history.append(node("summary","Complete document history ("+s.documentation.documents.length+")"),node("pre",JSON.stringify(s.documentation.documents,null,2)));show("technical-history",history);
  renderIndex();targetInputs();
 }
 function wire(){
  $("technical-index-revision").addEventListener("change",renderIndex);
  $("technical-revision").addEventListener("change",()=>targetInputs([]));
  $("technical-previous").addEventListener("change",previousChanged);
  $("technical-legacy").addEventListener("change",legacyChanged);
  submit("technical-document-form",async f=>{
   let legacy_ref=null;if(field(f,"legacy_ref")){const [content_digest,record_id]=field(f,"legacy_ref").split("|");legacy_ref={content_digest,record_id:Number(record_id)}}
   const targets=Array.from($("technical-targets").querySelectorAll("input:checked"),x=>{const [kind,id]=x.value.split("|");return {kind,id}});
   const revision_id=field(f,"revision_id"),s=state();
   const record={id:fresh("doc"),previous_id:optional(f,"previous_id"),revision_id,title:field(f,"title"),category:field(f,"category"),reference:field(f,"reference"),document_revision:optional(f,"document_revision"),document_date:optional(f,"document_date"),collection_state:field(f,"collection_state"),review_state:field(f,"review_state"),reported_digest:optional(f,"reported_digest"),legacy_ref,targets,notes:optional(f,"notes")};
   const next=await P.append(s,s.scope,"documents",record);f.reset();$("technical-targets").replaceChildren();await replaceState(next);$("technical-index-revision").value=revision_id;renderIndex();$("technical-correction-note").textContent="New document reference.";subtab("technical","index",false);notice("Document version saved.");
  });
  $("technical-export-index").addEventListener("click",()=>run(async()=>{
   const s=state(),revision_id=$("technical-index-revision").value;
   if(!revision_id)throw Error("CONFIGURATION_REFERENCE_INVALID");
   const status=P.revisionStatus(s,revision_id);
   if(status.position==="superseded"&&!window.confirm("Export the index of a superseded documentary configuration? The index will explicitly identify the historical revision.")){notice("Index export cancelled.");return}
   const raw=await P.exportIndex(s,s.scope,revision_id);
   download(scopedFilename("technical-index",revision_id),raw);notice("Technical index exported. Metadata only, not a conformity assessment.");
  }));
 }
 return Object.freeze({render,wire});
};
