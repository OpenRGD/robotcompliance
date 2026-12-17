(function(){
"use strict";
const D=JSON.parse(document.getElementById("rc-data").textContent), N=globalThis.RCNavigator;
const panel=document.getElementById("panel"), progress=document.getElementById("progress"), error=document.getElementById("error");
let answers={...N.DEFAULTS},step=0;
const labels=["Context","Product","Lifecycle","Review"];
function el(tag,text,cls){const x=document.createElement(tag);if(text!==undefined&&text!==null)x.textContent=String(text);if(cls)x.className=cls;return x;}
function append(parent,...children){children.forEach(c=>parent.append(c));return parent}
function heading(t){const h=el("h2",t);h.id="step-title";h.tabIndex=-1;panel.append(h);}
function link(url,label){
  const u=new URL(url);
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
  select.value=answers[key];select.addEventListener("change",()=>{answers[key]=select.value;if(key==="event"){answers.change="unknown";if(!["later_supply","post_market_change"].includes(answers.event))answers.original_event_date="";render(false);document.getElementById("field-event")?.focus()}});
  append(lab,select);container.append(lab);
}
function inputDate(key,title,container){
  const l=el("label",title,"field"),i=el("input");i.type="date";i.value=answers[key];i.min="1900-01-01";i.addEventListener("input",()=>answers[key]=i.value);append(l,i);container.append(l);
}
function button(t,fn,primary=false){const b=el("button",t,primary?"primary":null);b.type="button";b.addEventListener("click",fn);return b}
function nav(nextLabel="Continue"){
  const row=el("div",null,"actions");if(step>0)row.append(button("Back",()=>{step--;render()}));else row.append(el("span","Step 1 of 3","muted"));
  row.append(button(nextLabel,()=>{try{N.validate(D,answers);step++;render()}catch(e){error.textContent="Check the inputs: "+e.message}},true));panel.append(row);
}
function section(title,build){const d=el("details");d.append(el("summary",title));const b=el("div");build(b);d.append(b);panel.append(d);}
function item(parent,title,body){const div=el("div",null,"item");append(div,el("h3",title),el("p",body));parent.append(div);return div;}
function exportPlan(p){const data=new Blob([JSON.stringify(p,null,2)],{type:"application/json"}),u=URL.createObjectURL(data);const a=el("a");a.href=u;a.download="robot-compliance-review-plan.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function render(focus=true){
  error.textContent="";panel.replaceChildren();progress.replaceChildren();
  labels.forEach((v,i)=>{const a=el("span",(i+1)+". "+v);if(i===step)a.setAttribute("aria-current","step");progress.append(a)});
  if(step===0){
    heading("Choose the closest research context");
    panel.append(el("p","These are fictional analogues, not legal product categories.","muted"));
    const grid=el("div",null,"choices");
    const options=Object.values(D.scenarios).map(s=>[s.id,s.label,s.profile]);
    options.push(["other","Other / Not sure","Start with general review questions without assuming a matching robot type."]);
    for(const [id,title,desc] of options){const l=el("label",null,"choice"),r=el("input");r.type="radio";r.name="context";r.value=id;r.checked=answers.context===id;r.addEventListener("change",()=>{answers.context=id;answers.change="unknown"});const b=el("span");append(b,el("strong",title),el("small",desc));append(l,r,b);grid.append(l)}
    panel.append(grid);nav();
  }else if(step===1){
    heading("Describe the product");
    panel.append(el("p","Select your current understanding. Unknown is a valid answer.","muted"));
    const g=el("div",null,"fields");
    choose("product","Supplied product boundary",[["unknown","Unknown / not reviewed"],["machinery","Complete machinery (declared)"],["related_product","Related product (declared)"],["partly_completed","Partly completed machinery (declared)"]],g);
    choose("exposure","People and operating environment",[["unknown","Unknown"],["controlled","Controlled / restricted access"],["public","Public-facing"],["mixed","Mixed environments"]],g);
    choose("mobility","Mobility and stability",[["unknown","Unknown"],["fixed","Fixed"],["mobile","Mobile"],["dynamic_balance","Active balance / dynamically stable"]],g);
    choose("ai","AI in the product",[["unknown","Unknown"],["none_declared","No AI declared"],["non_safety","AI not declared safety-related"],["safety","Safety-related AI may be present"],["self_evolving_safety","Self-evolving safety function may be present"]],g);
    panel.append(g);nav();
  }else if(step===2){
    heading("Lifecycle and responsibility");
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
    heading("Your research review plan");
    panel.append(el("p",p.analogue?p.analogue.label+" · fictional reference case":"No matching reference scenario selected","muted"));
    panel.append(el("div","Review required — no conformity or operational decision.","notice"));
    const m=el("div",null,"metrics");
    for(const [n,t] of [[p.tasks.length,"Review topics"],[p.standards.length,"Candidate standards"],[p.requirements.length,"Requirement references"]]){const x=el("div");append(x,el("strong",n),el("small",t));m.append(x)}panel.append(m);
    if(p.unresolved_inputs.length)panel.append(el("p","Unresolved declarations: "+p.unresolved_inputs.map(x=>x.replaceAll("_"," ")).join(", ")+".","muted"));
    if(p.flags.length)panel.append(el("p","Input consistency needs review: "+p.flags.map(x=>x.replaceAll("_"," ").toLowerCase()).join("; ")+".","notice"));
    const timing=p.temporal_hint==="EVENT_DATE_UNKNOWN"?"Event date not provided.":p.temporal_hint.startsWith("BEFORE")?"Declared date precedes the historical general application date. Review the applicable regime and transition.":"Declared date is on or after the historical general application date. Review the actual event and current regime.";
    panel.append(el("p",timing,"muted"));
    panel.append(el("h3","Start with these review questions"));
    for(const t of p.tasks.filter(x=>x.priority==="P0")){
      const x=item(panel,t.title,t.question);const d=el("details");d.append(el("summary","Research references ("+t.claim_ids.length+")"));
      t.claim_ids.forEach(id=>{const c=D.claims[id],q=el("div",null,"item");append(q,el("small",id+" · "+c.review_disposition),el("p",c.statement));if(c.limitations)q.append(el("p",c.limitations,"muted"));for(const s of c.source_refs)append(q,link(s.url,s.locator),el("br"));origin(q,c);d.append(q)});x.append(d)
    }
    section("Additional review topics",b=>{p.tasks.filter(t=>t.priority!=="P0").forEach(t=>{const x=item(b,t.title,t.question);list(x,t.claim_ids)})});
    section("Candidate standards ("+p.standards.length+")",b=>{
      if(!p.standards.length)b.append(el("p","No matching analogue. No standards have been excluded."));
      for(const s of [...p.standards,...p.additional_watch]){
        const x=item(b,s.label,s.scope);x.append(el("p","Publisher state: "+s.publication_status.replaceAll("_"," ")+" · MR OJ citation not verified.","muted"));
        if(s.limitations)x.append(el("p",s.limitations,"muted"));
        for(const c of s.oj_observations){append(x,el("p",c.reference_set+" — "+c.relationship.replaceAll("_"," ")+". Directive "+c.legal_act+"; snapshot "+c.snapshot_date+". Coverage unassessed; decision repeal date recorded as "+c.repeal_date+"."),link(c.origins[0].repository_url,"OJ observation "+c.id))}
        if(s.publisher_expectations.length){x.append(el("small","Publisher expectations only — not OJ coverage"));list(x,s.publisher_expectations)}
        origin(x,s)
      }
    });
    if(p.analogue)section("Reference-case risks and unknowns",b=>{b.append(el("p","Examples from a fictional case, not an assessment of your product.","muted"));list(b,p.risks);list(b,D.scenarios[p.analogue.id].unknowns);b.append(el("p",D.scenarios[p.analogue.id].role_question));if(p.change_analogue)b.append(el("p",D.changes[p.change_analogue.id].question))});
    section("Requirement references ("+p.requirements.length+")",b=>{
      if(!p.requirements.length)b.append(el("p","No template-based mapping. Applicability remains unknown."));
      for(const r of p.requirements){const x=item(b,r.id+" — "+r.label,r.question);if(r.evidence_requests.length){x.append(el("small","Candidate evidence requests — not collected"));list(x,r.evidence_requests)}for(const s of r.source_refs){append(x,link(s.url,s.locator),el("br"))}origin(x,r)}
    });
    section("Document review candidates ("+p.documents.length+")",b=>{b.append(el("p","Selected linked slots only; not a complete file checklist or proof of document presence.","muted"));for(const d of p.documents){const x=item(b,d.id+" — "+d.label,"Applicability not determined.");origin(x,d)}});
    section("Assessment boundaries and provenance",b=>{list(b,Object.entries(p.unreviewed_screens).map(([k,v])=>k.replaceAll("_"," ")+": "+v));b.append(el("p","Graph digest: "+p.graph_sha256,"muted"));b.append(el("p","Projection digest: "+p.projection_sha256,"muted"));b.append(el("p","No reviewed facts, authenticated evidence or current-law decision. No document release or certification."))});
    const a=el("div",null,"actions");append(a,button("Edit answers",()=>{step=0;render()}),button("Start over",()=>{answers={...N.DEFAULTS};step=0;render()}),button("Print",()=>window.print()),button("Export review plan",()=>exportPlan(p),true));panel.append(a);
  }
  if(focus)document.getElementById("step-title")?.focus();
}
render(false);
})();
