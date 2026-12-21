/* RC-013A.5 — candidate risk management UI. */
globalThis.RCRiskUI=function riskUI(api){
 "use strict";
 const {$,P,M,D,node,button,show,table,select,submit,field,optional,fresh,notice,getState,replaceState,robotName}=api;
 const state=()=>getState(),current=()=>P.riskCurrent(state()),labelState=x=>x.replaceAll("_"," ");
 const find=(kind,id)=>state().risk[kind].find(x=>x.id===id);
 const evidence=id=>state().ledger.evidence.find(x=>x.id===id);
 const title=r=>r.title+" · "+r.id.slice(0,12);
 const revLabel=id=>{const r=state().configuration.revisions.find(x=>x.id===id);return r?robotName(r.instance_id)+" / "+r.capture_ref+" · "+id.slice(0,12):"Unknown revision"};
 const hazardLabel=id=>{const h=find("hazards",id);return title(h)+" / "+revLabel(h.revision_id)};
 const assessmentLabel=r=>labelState(r.phase)+" · "+(r.estimate||"Unknown estimate")+" / "+hazardLabel(r.hazard_id);
 const legacyValue=r=>r?r.content_digest+"|"+r.record_id:"";
 function legacyChoices(){
  const out=[];
  for(const entry of state().legacy_imports){
   if(entry.kind!=="dossier")continue;
   for(const r of D.restore(M,JSON.parse(entry.source_text)).dossier.records)if(r.register==="risk")out.push({value:entry.content_digest+"|"+r.id,record:r});
  }
  return out;
 }
 function fill(f,values){for(const [k,v] of Object.entries(values)){const x=f.elements.namedItem(k);if(x&&typeof v!=="object")x.value=v??"";if(x&&v===null)x.value=""}}
 function history(kind,container){
  const d=node("details"),rows=state().risk[kind];d.append(node("summary","Complete "+kind.replaceAll("_"," ")+" history ("+rows.length+")"),node("pre",JSON.stringify(rows,null,2)));show(container,d);
 }
 function hazardPrevious(){
  const f=$("hazard-form"),h=find("hazards",field(f,"previous_id"));
  if(h){fill(f,h);f.elements.previous_id.value=h.id;f.elements.legacy_ref.value=legacyValue(h.legacy_ref)}
 }
 function legacyChanged(){
  const f=$("hazard-form"),item=legacyChoices().find(x=>x.value===field(f,"legacy_ref"));
  if(item&&!field(f,"previous_id"))f.elements.title.value=item.record.title;
 }
 function assessmentInputs(selected){
  const f=$("assessment-form"),h=field(f,"hazard_id"),residual=field(f,"phase")==="residual_candidate";
  const wanted=new Set(selected??Array.from($("assessment-mitigations").querySelectorAll("input:checked"),x=>x.value));
  $("assessment-mitigation-fields").hidden=!residual;
  const list=current().mitigations.filter(m=>m.hazard_id===h&&!m.historical);
  $("assessment-mitigations").replaceChildren(...list.map(m=>{const l=node("label"),b=node("input");b.type="checkbox";b.value=m.id;b.checked=wanted.has(m.id)&&residual;l.append(b,node("span",title(m)+" · "+labelState(m.implementation_state)));return l}));
  if(!list.length)$("assessment-mitigations").append(node("p","No current mitigation for this hazard. Record a measure first.","muted"));
 }
 function assessmentPrevious(){
  const f=$("assessment-form"),r=find("assessments",field(f,"previous_id"));
  if(r){fill(f,r);f.elements.previous_id.value=r.id;assessmentInputs(r.mitigation_ids)}else assessmentInputs([]);
 }
 function mitigationPrevious(){
  const f=$("mitigation-form"),r=find("mitigations",field(f,"previous_id"));if(r){fill(f,r);f.elements.previous_id.value=r.id}
 }
 function linkInputs(){
  const m=current().mitigations.find(r=>r.id===$("risk-link-mitigation").value&&!r.historical);
  const h=m?find("hazards",m.hazard_id):null;
  select("risk-link-evidence",P.current(state()).evidence.filter(e=>h&&e.revision_id===h.revision_id).map(e=>[e.id,title(e)]));
 }
 function render(){
  const r=current(),s=state();
  $("risk-summary").textContent=r.hazards.length+" current hazards · "+r.assessments.filter(x=>!x.historical).length+" current assessments · "+r.mitigations.filter(x=>!x.historical).length+" current measures · "+r.mitigation_links.filter(x=>!x.historical&&x.state==="proposed").length+" proposed evidence links";
  show("hazard-list",table(["Hazard","Configuration","Category","Situation / potential harm"],r.hazards.map(h=>[title(h),revLabel(h.revision_id),labelState(h.category),h.scenario+" / "+h.harm]),"No hazards recorded. Add a hazard for a configuration revision."));
  show("assessment-list",table(["Hazard version","Phase","Method / reported estimate","Severity / likelihood / exposure","Review","History"],r.assessments.map(a=>[hazardLabel(a.hazard_id),labelState(a.phase),a.method+" / "+(a.estimate??"Unknown"),[a.severity,a.likelihood,a.exposure].map(x=>x??"Unknown").join(" / "),labelState(a.review_state),a.historical?"Historical / reassess":"Current record"]),"No risk estimates."));
  show("mitigation-list",table(["Hazard version","Measure","Type","Implementation","Review","History"],r.mitigations.map(m=>[hazardLabel(m.hazard_id),title(m),labelState(m.kind),labelState(m.implementation_state),labelState(m.review_state),m.historical?"Historical":"Current record"]),"No mitigation measures."));
  show("risk-link-list",table(["Measure version","Evidence version","Disposition","Reason"],r.mitigation_links.map(l=>[title(find("mitigations",l.mitigation_id)),title(evidence(l.evidence_id)),(l.historical?"Historical · ":"")+l.state,l.reason]),"No mitigation–evidence links."));
  for(const [kind,container] of [["hazards","hazard-history"],["assessments","assessment-history"],["mitigations","mitigation-history"],["mitigation_links","risk-link-history"]])history(kind,container);
  select("hazard-revision",s.configuration.revisions.map(x=>[x.id,revLabel(x.id)]));
  select("hazard-previous",r.hazards.map(h=>[h.id,title(h)]),"New hazard");
  select("hazard-legacy",legacyChoices().map(x=>[x.value,x.record.title+" · "+x.value.slice(7,19)+" / "+x.record.id]),"No archived reference");
  select("assessment-hazard",r.hazards.map(h=>[h.id,hazardLabel(h.id)]));
  select("mitigation-hazard",r.hazards.map(h=>[h.id,hazardLabel(h.id)]));
  select("assessment-previous",r.assessments.filter(a=>r.hazards.some(h=>h.id===a.hazard_id)).map(a=>[a.id,assessmentLabel(a)]),"New estimate");
  select("mitigation-previous",r.mitigations.filter(m=>!m.historical).map(m=>[m.id,title(m)]),"New measure");
  select("risk-link-mitigation",r.mitigations.filter(m=>!m.historical).map(m=>[m.id,title(m)+" / "+hazardLabel(m.hazard_id)]));
  select("risk-withdraw-target",r.mitigation_links.filter(l=>l.state==="proposed").map(l=>[l.id,title(find("mitigations",l.mitigation_id))+" ↔ "+title(evidence(l.evidence_id))+(l.historical?" (historical)":"")]));
  assessmentInputs();linkInputs();
 }
 async function append(kind,record,form,success){
  const s=state(),next=await P.append(s,s.scope,kind,record);form.reset();await replaceState(next);notice(success);
 }
 function wire(){
  $("hazard-previous").addEventListener("change",hazardPrevious);
  $("hazard-legacy").addEventListener("change",legacyChanged);
  $("assessment-previous").addEventListener("change",assessmentPrevious);
  $("assessment-hazard").addEventListener("change",()=>assessmentInputs([]));
  $("assessment-form").elements.phase.addEventListener("change",()=>assessmentInputs([]));
  $("mitigation-previous").addEventListener("change",mitigationPrevious);
  $("risk-link-mitigation").addEventListener("change",linkInputs);
  submit("hazard-form",async f=>{
   let legacy_ref=null;if(field(f,"legacy_ref")){const [content_digest,record_id]=field(f,"legacy_ref").split("|");legacy_ref={content_digest,record_id:Number(record_id)}}
   await append("hazards",{id:fresh("hazard"),previous_id:optional(f,"previous_id"),revision_id:field(f,"revision_id"),title:field(f,"title"),category:field(f,"category"),scenario:field(f,"scenario"),persons:optional(f,"persons"),harm:field(f,"harm"),legacy_ref,notes:optional(f,"notes")},f,"Hazard version saved.");
  });
  submit("assessment-form",async f=>{
   const phase=field(f,"phase"),mitigation_ids=phase==="initial"?[]:Array.from($("assessment-mitigations").querySelectorAll("input:checked"),x=>x.value);
   await append("assessments",{id:fresh("assessment"),previous_id:optional(f,"previous_id"),hazard_id:field(f,"hazard_id"),phase,method:field(f,"method"),severity:optional(f,"severity"),likelihood:optional(f,"likelihood"),exposure:optional(f,"exposure"),estimate:optional(f,"estimate"),rationale:field(f,"rationale"),mitigation_ids,review_state:field(f,"review_state")},f,"Risk estimate saved for review.");
  });
  submit("mitigation-form",async f=>{
   await append("mitigations",{id:fresh("mitigation"),previous_id:optional(f,"previous_id"),hazard_id:field(f,"hazard_id"),title:field(f,"title"),description:field(f,"description"),kind:field(f,"kind"),implementation_state:field(f,"implementation_state"),review_state:field(f,"review_state"),notes:optional(f,"notes")},f,"Mitigation version saved.");
  });
  submit("risk-link-form",async f=>{
   const mitigation_id=field(f,"mitigation_id"),evidence_id=field(f,"evidence_id"),previous=current().mitigation_links.find(l=>l.mitigation_id===mitigation_id&&l.evidence_id===evidence_id);
   await append("mitigation_links",{id:fresh("risklink"),previous_id:previous?.id??null,mitigation_id,evidence_id,state:"proposed",reason:field(f,"reason")},f,"Mitigation evidence link proposed.");
  });
  submit("risk-withdraw-form",async f=>{
   const a=current().mitigation_links.find(l=>l.id===field(f,"target"));if(!a)throw Error("RISK_LINK_TRANSITION_INVALID");
   await append("mitigation_links",{id:fresh("risklink"),previous_id:a.id,mitigation_id:a.mitigation_id,evidence_id:a.evidence_id,state:"withdrawn",reason:field(f,"reason")},f,"Mitigation evidence link withdrawn.");
  });
 }
 return Object.freeze({render,wire});
};
