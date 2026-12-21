/* Shared documentary topic selection from RC-006A. No legal inference or data payload. */
(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;else root.RCReviewTopics=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const UNKNOWN="unknown";
  function select(a,hasScenario){
    const chosen=new Set(["scope","event","actor","annex","risk","current","docs"]);
    if(!hasScenario)chosen.add("other");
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
    return {chosen,flags};
  }
  return Object.freeze({select});
});
