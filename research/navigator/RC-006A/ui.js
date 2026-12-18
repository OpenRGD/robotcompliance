(function(){
"use strict";
const D=JSON.parse(document.getElementById("rc-data").textContent), N=globalThis.RCNavigator;
const panel=document.getElementById("panel"), progress=document.getElementById("progress"), error=document.getElementById("error");
const portalMode=document.body.dataset.portal==="research-preview";
const suggestedContext=portalMode?new URLSearchParams(location.search).get("context"):null;
let answers={...N.DEFAULTS},step=0;
if(suggestedContext&&Object.hasOwn(D.scenarios,suggestedContext))answers.context=suggestedContext;
const labels=["Context","Product","Lifecycle","Review"];
const friendly={F01:"Industrial robot arm",F02:"Mobile warehouse robot",F03:"Hospitality humanoid",F04:"Industrial humanoid",F05:"Research prototype",F06:"Robot after an update",other:"Other / Not sure"};
const descriptions={F01:"Robot arm integrated into a guarded work cell.",F02:"Mobile robot transporting goods in a warehouse.",F03:"Service robot operating near guests and staff.",F04:"Humanoid working in an industrial environment.",F05:"Prototype intended for temporary laboratory research.",F06:"A robot that has already been placed on the market or put into service."};
let printState=null;
window.addEventListener("beforeprint",()=>{if(step!==3||printState!==null)return;printState=[...panel.querySelectorAll("details")].map(d=>[d,d.open]);printState.forEach(([d])=>d.open=true)});
window.addEventListener("afterprint",()=>{if(printState!==null){printState.forEach(([d,open])=>d.open=open);printState=null}});
function exportData(p){
  const taskIds=[...new Set(p.tasks.flatMap(t=>t.claim_ids))].sort();
  const linkedIds=[...new Set(p.requirements.flatMap(r=>r.claim_ids))].sort();
  const present=[...new Set([...taskIds,...linkedIds])].filter(id=>Object.hasOwn(D.claims,id)).sort();
  return {...p,export_version:portalMode?"rc-review-export-v1.2":"rc-review-export-v1.1",...(portalMode?RCWorkspace.exportProgress():{}),
    graph_release_commit:D.graph_release_commit,
    projection_consumer_commit:D.consumer_commit,
    claim_records:present.map(id=>D.claims[id]),
    unresolved_requirement_claim_ids:linkedIds.filter(id=>!Object.hasOwn(D.claims,id)),
    analogue_details:p.analogue?D.scenarios[p.analogue.id]:null,
    change_details:p.change_analogue?D.changes[p.change_analogue.id]:null,
    export_scope:"Selected task claims and available linked claim records only. Missing linked claim details remain unresolved; the versioned research corpus is canonical. No evidence collection, approval, or legal decision."
  };
}
function el(tag,text,cls){const x=document.createElement(tag);if(text!==undefined&&text!==null)x.textContent=String(text);if(cls)x.className=cls;return x;}
function append(parent,...children){children.forEach(c=>parent.append(c));return parent}
function heading(t){const h=el("h2",t);h.id="step-title";h.tabIndex=-1;panel.append(h);}
function link(url,label){
  let u;try{u=new URL(url)}catch{return el("span",label)}
  if(u.protocol!=="https:"||u.username||u.password)return el("span",label);
  const a=el("a",label);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;
}
function origin(parent,record){
  if(record.origins&&record.origins.length){const p=el("p",null,"muted");append(p,link(record.origins[0].repository_url,"Versioned research record"),el("span"," · "+record.id));parent.append(p)}
}
function list(parent,items){if(!items.length){parent.append(el("p","No linked items in this snapshot; not evidence of absence.","muted"));return;}const ul=el("ul");items.forEach(x=>ul.append(el("li",x)));parent.append(ul)}
function choose(key,title,options,container){
  const lab=el("label",title,"field"),select=el("select");select.id="field-"+key;
  options.forEach(([v,t])=>{const o=el("option",t);o.value=v;select.append(o)});
  select.value=answers[key];select.setAttribute("aria-label",title);select.addEventListener("change",()=>{answers[key]=select.value;if(key==="event"){answers.change="unknown";if(!["later_supply","post_market_change"].includes(answers.event))answers.original_event_date="";render(false);document.getElementById("field-event")?.focus()}});
  append(lab,select);container.append(lab);
}
function inputDate(key,title,container){
  const l=el("label",title,"field"),i=el("input");i.type="date";i.id="field-"+key;i.setAttribute("aria-label",title);i.value=answers[key];i.min="1900-01-01";i.addEventListener("input",()=>answers[key]=i.value);append(l,i);container.append(l);
}
function button(t,fn,primary=false){const b=el("button",t,primary?"primary":null);b.type="button";b.addEventListener("click",fn);return b}
function nav(nextLabel="Continue"){
  const row=el("div",null,"actions");if(step>0)row.append(button("Back",()=>{step--;render()}));else row.append(el("span","Step 1 of 4","muted"));
  row.append(button(nextLabel,()=>{try{N.validate(D,answers);step++;render()}catch(e){error.textContent="Check the inputs: "+e.message}},true));panel.append(row);
}
function section(title,build,id){const d=el("details");if(id)d.id=id;d.append(el("summary",title));const b=el("div");build(b);d.append(b);panel.append(d);return d;}
function item(parent,title,body){const div=el("div",null,"item");append(div,el("h3",title),el("p",body));parent.append(div);return div;}
function exportPlan(p){const data=new Blob([JSON.stringify(exportData(p),null,2)],{type:"application/json"}),u=URL.createObjectURL(data);const a=el("a");a.href=u;a.download="robot-compliance-review-plan.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function render(focus=true){
  error.textContent="";panel.replaceChildren();progress.replaceChildren();
  labels.forEach((v,i)=>{const a=el("span",(i+1)+". "+v);if(i===step)a.setAttribute("aria-current","step");if(i<step){a.classList.add("done");if(portalMode){a.textContent="";const b=button((i+1)+". "+v,()=>{step=i;render()});b.setAttribute("aria-label","Edit "+v);a.append(b)}}progress.append(a)});
  if(step===0){
    heading("Choose the closest research context");
    panel.append(el("p","Pick an example close to your use case. You can choose Other if none fits.","muted"));
    if(portalMode&&suggestedContext===answers.context&&D.scenarios[suggestedContext])panel.append(el("p","Suggested context: "+friendly[answers.context]+". You can change this before continuing.","context-summary"));
    const grid=el("div",null,"choices");grid.setAttribute("role","radiogroup");grid.setAttribute("aria-label","Research context");
    const options=Object.values(D.scenarios).map(s=>[s.id,friendly[s.id],descriptions[s.id]]);
    options.push(["other","Other / Not sure","Start with general review questions without assuming a matching robot type."]);
    for(const [id,title,desc] of options){const l=el("label",null,"choice"),r=el("input");r.type="radio";r.name="context";r.value=id;r.setAttribute("aria-label",title);r.checked=answers.context===id;r.addEventListener("change",()=>{answers.context=id;answers.change="unknown"});const b=el("span");append(b,el("strong",title),el("small",desc));append(l,r,b);grid.append(l)}
    panel.append(grid);nav();if(portalMode)RCWorkspace.restoreControl(panel,D,p=>{answers={...p.answers};step=3;render()},error);
  }else if(step===1){
    heading("Describe the product");
    if(portalMode)panel.append(el("p","Reference context: "+friendly[answers.context],"context-summary"));
    panel.append(el("p","Select your current understanding. Unknown is a valid answer.","muted"));
    const g=el("div",null,"fields");
    choose("product","Supplied product boundary",[["unknown","Unknown / not reviewed"],["machinery","Complete machinery (declared)"],["related_product","Related product (declared)"],["partly_completed","Partly completed machinery (declared)"]],g);
    choose("exposure","People and operating environment",[["unknown","Unknown"],["controlled","Controlled / restricted access"],["public","Public-facing"],["mixed","Mixed environments"]],g);
    choose("mobility","Mobility and stability",[["unknown","Unknown"],["fixed","Fixed"],["mobile","Mobile"],["dynamic_balance","Active balance / dynamically stable"]],g);
    choose("ai","AI in the product",[["unknown","Unknown"],["none_declared","No AI declared"],["non_safety","AI not declared safety-related"],["safety","Safety-related AI may be present"],["self_evolving_safety","Self-evolving safety function may be present"]],g);
    panel.append(g);nav();
  }else if(step===2){
    heading("Lifecycle and responsibility");
    if(portalMode)panel.append(el("p","Reference context: "+friendly[answers.context]+". Product: "+answers.product.replaceAll("_"," ")+".","context-summary"));
    const g=el("div",null,"fields");
    choose("event","Relevant event",[["unknown","Unknown"],["first_placing","First placing on the market"],["first_service","First putting into service"],["later_supply","Later supply"],["post_market_change","Post-market change"],["research_only","Laboratory research only (declared)"]],g);
    choose("role","Your possible role",[["unknown","Unknown / multiple roles"],["manufacturer","Manufacturer"],["own_use_builder","Own-use builder"],["integrator","Integrator"],["importer","Importer"],["distributor","Distributor"],["authorised_representative","Authorised representative"],["user","User / operator"],["modifier","Modifier"]],g);
    inputDate("event_date","Event date (optional)",g);
    if(["later_supply","post_market_change"].includes(answers.event))inputDate("original_event_date","Original market / service date (optional)",g);
    if(answers.event==="post_market_change"&&D.scenarios[answers.context]){
      const options=[["unknown","No matching change / unknown"],...D.scenarios[answers.context].changes.map(id=>[id,D.changes[id].label])];
      choose("change","Closest fictional change example",options,g);
    }
    panel.append(g);nav("Build review plan");
  }else{
    let p;try{p=N.plan(D,answers)}catch(e){step=2;render(false);error.textContent=e.message;return}
    if(portalMode)RCWorkspace.sync(p);
    heading("Your research review plan");
    panel.append(el("p",p.analogue?p.analogue.label+" · fictional reference case":"No matching reference scenario selected","muted"));
    panel.append(el("div","Review required — no conformity or operational decision.","notice"));
    const m=el("div",null,"metrics");
    for(const [n,t] of [[p.tasks.length,"Review topics"],[p.standards.length,"Candidate standards"],[p.requirements.length,"Requirement references"]]){const x=el("div");append(x,el("strong",n),el("small",t));m.append(x)}panel.append(m);
    const tools=el("div",null,"result-actions");
    append(tools,button("Export review plan",()=>exportPlan(p),true),button("Edit answers",()=>{step=0;render()}),button("Print",()=>window.print()));
    if(portalMode)tools.append(button("Save workspace",()=>RCWorkspace.save(p)));
    panel.append(tools);
    if(portalMode)section("Your declared answers",b=>{
      b.append(el("p","These are your selections, not reviewed facts.","muted"));
      const dl=el("dl",null,"answers-list");
      for(const [key,label] of [["context","Reference context"],["product","Product boundary"],["exposure","Human exposure"],["mobility","Mobility"],["ai","AI"],["event","Event"],["role","Role"],["event_date","Event date"],["original_event_date","Original event date"],["change","Change example"]]){
        const v=answers[key];const value=key==="context"?friendly[v]:key==="change"&&v!=="unknown"?D.changes[v].label:v?v.replaceAll("_"," "):"Not provided";
        append(dl,el("dt",label),el("dd",value));
      }
      b.append(dl);
    },"declared-answers");
    if(p.unresolved_inputs.length)panel.append(el("p","Still to clarify: "+p.unresolved_inputs.map(x=>x.replaceAll("_"," ")).join(", ")+".","muted"));
    if(p.flags.length)panel.append(el("p","Input consistency needs review: "+p.flags.map(x=>x.replaceAll("_"," ").toLowerCase()).join("; ")+".","notice"));
    const timing=p.temporal_hint==="EVENT_DATE_UNKNOWN"?"Event date not provided.":p.temporal_hint.startsWith("BEFORE")?"Declared date precedes the historical general application date. Review the applicable regime and transition.":"Declared date is on or after the historical general application date. Review the actual event and current regime.";
    panel.append(el("p",timing,"muted"));
    function renderTask(parent,t){
      const x=item(parent,t.title,t.question);const d=el("details");d.className="source-details";d.append(el("summary","Research references ("+t.claim_ids.length+")"));
      t.claim_ids.forEach(id=>{const c=D.claims[id],q=el("div",null,"item");append(q,el("small",id+" · "+c.review_disposition.replaceAll("_"," ")),el("p",c.statement));if(c.limitations)q.append(el("p",c.limitations,"muted"));for(const s of c.source_refs)append(q,link(s.url,s.locator),el("br"));origin(q,c);d.append(q)});x.append(d)
    }
    const priority=p.tasks.filter(t=>t.priority==="P0");
    const first=priority.filter(t=>["scope","event","actor"].includes(t.id));
    const remaining=priority.filter(t=>!first.includes(t));
    const starter=el("div",null,"starter");starter.id="start-here";starter.append(el("h3","Start here"));first.forEach(t=>renderTask(starter,t));panel.append(starter);
    section("More priority review questions ("+remaining.length+")",b=>remaining.forEach(t=>renderTask(b,t)),"priority-questions");
    const extra=p.tasks.filter(t=>t.priority!=="P0");
    section("Additional review topics ("+extra.length+")",b=>extra.forEach(t=>renderTask(b,t)),"additional-questions");
    function standardItem(b,s){
      const x=item(b,s.label,s.scope);x.append(el("p","Publisher state: "+s.publication_status.replaceAll("_"," ")+" · MR OJ citation not verified.","muted"));
      if(s.limitations)x.append(el("p",s.limitations,"muted"));
      for(const c of s.oj_observations){append(x,el("p",c.reference_set+" — "+c.relationship.replaceAll("_"," ")+". Directive "+c.legal_act+"; snapshot "+c.snapshot_date+". Coverage unassessed; decision repeal date recorded as "+c.repeal_date+"."),link(c.origins[0].repository_url,"OJ observation "+c.id))}
      if(s.publisher_expectations.length){x.append(el("small","Publisher expectations only — not OJ coverage"));list(x,s.publisher_expectations)}
      origin(x,s)
    }
    const published=p.standards.filter(s=>s.publication_status==="published");
    const pending=p.standards.filter(s=>s.publication_status!=="published");
    section("Standards to investigate ("+p.standards.length+")",b=>{
      if(!p.standards.length)b.append(el("p","No matching analogue. No standards have been excluded."));
      if(published.length){b.append(el("h3","Published catalogue references ("+published.length+")"));published.forEach(s=>standardItem(b,s))}
      if(pending.length){b.append(el("h3","Unpublished projects / status to refresh ("+pending.length+")"));pending.forEach(s=>standardItem(b,s))}
    },"standards");
    if(p.additional_watch.length)section("Additional standards watch ("+p.additional_watch.length+")",b=>{b.append(el("p","Separate issuer-metadata watch candidates, not scenario standard matches.","muted"));p.additional_watch.forEach(s=>standardItem(b,s))},"watch-standards");
    if(p.analogue)section("Reference-case risks and unknowns",b=>{b.append(el("p","Examples from a fictional case, not an assessment of your product.","muted"));list(b,p.risks);list(b,D.scenarios[p.analogue.id].unknowns);b.append(el("p",D.scenarios[p.analogue.id].role_question));if(p.change_analogue)b.append(el("p",D.changes[p.change_analogue.id].question))},"case-risks");
    section("Requirement references ("+p.requirements.length+")",b=>{
      if(!p.requirements.length)b.append(el("p","No template-based mapping. Applicability remains unknown."));
      for(const r of p.requirements){const x=item(b,r.id+" — "+r.label,r.question);if(r.evidence_requests.length){x.append(el("small","Candidate evidence requests — not collected"));list(x,r.evidence_requests)}for(const s of r.source_refs){append(x,link(s.url,s.locator),el("br"))}origin(x,r)}
    },"requirements");
    section("Document review candidates ("+p.documents.length+")",b=>{b.append(el("p","Selected linked slots only; not a complete file checklist or proof of document presence.","muted"));for(const d of p.documents){const x=item(b,d.id+" — "+d.label,"Applicability not determined.");origin(x,d)}},"documents");
    section("Assessment boundaries and provenance",b=>{list(b,Object.entries(p.unreviewed_screens).map(([k,v])=>k.replaceAll("_"," ")+": "+v));b.append(el("p","Graph digest: "+p.graph_sha256,"muted"));b.append(el("p","Projection digest: "+p.projection_sha256,"muted"));b.append(el("p","No reviewed facts, authenticated evidence or current-law decision. No document release or certification."))},"boundaries");
    if(portalMode)RCWorkspace.mount({D,p,panel,renderTask,error,onRestore:p=>{answers={...p.answers};step=3;render()}});
    const a=el("div",null,"actions");append(a,el("small",portalMode?"Local workspace · save a file before leaving":"Review plan only · no saved session"),button("Start over",()=>{if(portalMode)RCWorkspace.reset();answers={...N.DEFAULTS};step=0;render()}));panel.append(a);
  }
  if(focus)document.getElementById("step-title")?.focus();
}
render(false);
})();
