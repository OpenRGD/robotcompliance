/* RC-006A: pure review-plan composition, no legal inference. */
(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports) module.exports=api; else root.RCNavigator=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const UNKNOWN="unknown";
  const ENUMS={
    context:["other","F01","F02","F03","F04","F05","F06"],
    product:[UNKNOWN,"machinery","related_product","partly_completed"],
    exposure:[UNKNOWN,"controlled","public","mixed"],
    mobility:[UNKNOWN,"fixed","mobile","dynamic_balance"],
    ai:[UNKNOWN,"none_declared","non_safety","safety","self_evolving_safety"],
    event:[UNKNOWN,"first_placing","first_service","later_supply","post_market_change","research_only"],
    role:[UNKNOWN,"manufacturer","own_use_builder","integrator","importer","distributor","authorised_representative","user","modifier"],
    change:[UNKNOWN,...Array.from({length:12},(_,i)=>"CH-"+String(i+1).padStart(2,"0"))]
  };
  const dateFields=["event_date","original_event_date"];
  const KEYS=[...Object.keys(ENUMS),...dateFields].sort();
  const DEFAULTS=Object.freeze({context:"other",product:UNKNOWN,exposure:UNKNOWN,mobility:UNKNOWN,ai:UNKNOWN,event:UNKNOWN,role:UNKNOWN,change:UNKNOWN,event_date:"",original_event_date:""});
  const AUTH=Object.freeze({editorial:"HOLD",product_conformity:"NOT_ASSESSED",legal_presumption:"NOT_DETERMINED",operational_authority:"NONE",independent_review:false});
  function need(v,msg){if(!v)throw new Error(msg)}
  function dateOK(x){
    if(x==="")return true;
    if(typeof x!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(x))return false;
    const d=new Date(x+"T00:00:00Z");
    return Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===x&&x.slice(0,4)>="1900";
  }
  function validate(data,raw){
    need(data.version==="rc-navigator-v1"&&data.graph_sha256==="1f144296049ebf4a0cdd3f1befaab3e4656aa76eabbfb1217165de5b37296169","snapshot profile");
    need(raw&&typeof raw==="object"&&!Array.isArray(raw)&&Object.keys(raw).sort().join("|")===KEYS.join("|"),"closed answer fields");
    for(const k of Object.keys(ENUMS))need(ENUMS[k].includes(raw[k]),"invalid "+k);
    for(const k of dateFields)need(dateOK(raw[k]),"invalid "+k);
    if(raw.change!==UNKNOWN){
      need(raw.event==="post_market_change"&&raw.context!=="other","change context required");
      need(data.changes[raw.change]&&data.changes[raw.change].parent===raw.context,"change belongs to another analogue");
    }
    need(["later_supply","post_market_change"].includes(raw.event)||raw.original_event_date==="","unexpected original date");
    return {...raw};
  }
  function distinct(xs){return [...new Set(xs)].sort()}
  function plan(data,raw){
    const a=validate(data,raw);
    const sc=data.scenarios[a.context]||null;
    const change=a.change===UNKNOWN?null:data.changes[a.change];
    const chosen=new Set(["scope","event","actor","annex","risk","current","docs"]);
    if(!sc)chosen.add("other");
    if(a.context==="F05"||a.event==="research_only")chosen.add("lab");
    if(a.product==="partly_completed")chosen.add("pcm");
    if([UNKNOWN,"importer","distributor","modifier"].includes(a.role))chosen.add("role17");
    if(a.role==="authorised_representative")chosen.add("mandate");
    if([UNKNOWN,"own_use_builder","integrator"].includes(a.role))chosen.add("integration");
    if(a.context==="F06"||["later_supply","post_market_change",UNKNOWN].includes(a.event)||a.role==="modifier")chosen.add("change");
    if(a.ai!=="none_declared"||["F02","F03","F04","F06"].includes(a.context))chosen.add("ai");
    if(a.mobility!=="fixed"||["F02","F03","F04"].includes(a.context))chosen.add("mobility");
    if(a.exposure!=="controlled"||a.context==="F03")chosen.add("public");
    if(chosen.has("change")||chosen.has("ai"))chosen.add("integrity");
    const flags=[];
    if(a.original_event_date&&a.event_date&&a.original_event_date>a.event_date)flags.push("ORIGINAL_EVENT_AFTER_CURRENT_EVENT");
    if(a.context==="F06"&&a.event!=="post_market_change")flags.push("CHANGE_ANALOGUE_EVENT_NEEDS_REVIEW");
    if(a.product==="partly_completed"&&a.event==="first_service")flags.push("INCORPORATION_BOUNDARY_NEEDS_REVIEW");
    if(a.context==="F03"&&a.exposure==="controlled")flags.push("PUBLIC_ANALOGUE_EXPOSURE_NEEDS_REVIEW");
    if(a.context==="F05"&&["public","mixed"].includes(a.exposure))flags.push("LAB_ANALOGUE_EXPOSURE_NEEDS_REVIEW");
    if(flags.length)chosen.add("chronology");
    const tasks=data.tasks.filter(t=>chosen.has(t.id));
    const reqIds=distinct([...(sc?sc.ehsrs:[]),...(change?change.ehsrs:[]),...(sc?sc.requirements:[])]);
    const docIds=distinct([...reqIds.flatMap(id=>data.requirements[id].documents),...(change?change.documents:[])]);
    const stdIds=distinct(sc?sc.standards:[]);
    const unknowns=Object.keys(ENUMS).filter(k=>k!=="change"&&a[k]===UNKNOWN);
    if(a.context==="other")unknowns.push("context");
    if(!a.event_date)unknowns.push("event_date");
    if(["later_supply","post_market_change"].includes(a.event)&&!a.original_event_date)unknowns.push("original_event_date");
    if(a.event==="post_market_change"&&a.change===UNKNOWN)unknowns.push("change");
    return {version:"rc-review-plan-v1",graph_sha256:data.graph_sha256,projection_sha256:data.projection_sha256,
      as_of:data.as_of,authority:{...AUTH},state:"REVIEW_REQUIRED",input_status:"SELF_DECLARED_NOT_REVIEWED",
      scope:data.scope,answers:a,analogue:sc?{id:sc.id,label:sc.label,state:sc.state}:null,
      change_analogue:change?{id:change.id,label:change.label,state:change.state}:null,
      unresolved_inputs:distinct(unknowns),flags,
      temporal_hint:!a.event_date?"EVENT_DATE_UNKNOWN":a.event_date<data.historical_transition_date?"BEFORE_HISTORICAL_GENERAL_APPLICATION_DATE_REVIEW_TRANSITION":"ON_OR_AFTER_HISTORICAL_GENERAL_APPLICATION_DATE_REVIEW_REGIME",
      tasks:tasks.map(t=>({...t,claim_ids:[...t.claim_ids],state:"REVIEW_REQUIRED"})),
      risks:sc?[...sc.risks]:[],requirements:reqIds.map(id=>data.requirements[id]),
      documents:docIds.map(id=>data.documents[id]),standards:stdIds.map(id=>data.standards[id]),
      additional_watch:chosen.has("integrity")?[data.standards["RC-STD-035"]]:[],
      unreviewed_screens:{route:data.unreviewed_screens.route.state,role:data.unreviewed_screens.role.state,
        machinery_change:data.unreviewed_screens.machinery_change,ai_change:data.unreviewed_screens.ai_change,
        certificate:data.unreviewed_screens.certificate}};
  }
  return {DEFAULTS,ENUMS,validate,plan,dateOK};
});
