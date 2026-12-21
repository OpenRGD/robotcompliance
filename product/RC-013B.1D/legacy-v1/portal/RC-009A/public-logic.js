/* RC-009A public preparation model. Shared topic selection; no research graph. */
(function(root,factory){
  const api=factory(typeof module==="object"&&module.exports?require("../../research/navigator/RC-006A/review-topics.js"):root.RCReviewTopics);
  if(typeof module==="object"&&module.exports)module.exports=api;else root.RCPublicPreparation=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(topics){
  "use strict";
  const need=(v,msg)=>{if(!v)throw Error(msg)};
  function defaults(m){return Object.fromEntries(m.fields.map(f=>[f.key,f.options[0][0]]))}
  function plan(m,raw){
    need(m.version==="rc-public-preparation-v1","model version");
    need(raw&&typeof raw==="object"&&!Array.isArray(raw)&&Object.keys(raw).sort().join("|")===m.fields.map(f=>f.key).sort().join("|"),"answer fields");
    for(const f of m.fields)need(f.options.some(([v])=>v===raw[f.key]),"invalid "+f.key);
    const a={...raw,change:"unknown",event_date:"",original_event_date:""};
    const {chosen}=topics.select(a,a.context!=="other");
    const tasks=m.tasks.filter(t=>chosen.has(t.id));
    need(tasks.length===chosen.size,"incomplete topic map");
    return {answers:{...raw},tasks,unresolved:m.fields.filter(f=>raw[f.key]==="unknown"||raw[f.key]==="other").map(f=>f.key)};
  }
  function record(m,raw,marks){
    const p=plan(m,raw);
    need(Array.isArray(marks)&&marks.length<=p.tasks.length&&new Set(marks).size===marks.length&&marks.every(id=>typeof id==="string"&&p.tasks.some(t=>t.id===id)),"invalid marks");
    return {version:m.version,meaning:"SELF_REPORTED_PREPARATION_ONLY",answers:p.answers,marked_task_ids:[...marks].sort()};
  }
  function restore(m,raw){
    need(raw&&typeof raw==="object"&&!Array.isArray(raw)&&Object.keys(raw).sort().join("|")==="answers|marked_task_ids|meaning|version","file fields");
    need(raw.version===m.version&&raw.meaning==="SELF_REPORTED_PREPARATION_ONLY","file version");
    return record(m,raw.answers,raw.marked_task_ids);
  }
  function exportText(m,raw,marks){
    const p=plan(m,raw),r=record(m,raw,marks),done=new Set(r.marked_task_ids);
    const lines=["Robot Compliance — Preparation checklist",m.notice,"","Your declarations"];
    for(const f of m.fields)lines.push(f.label+": "+f.options.find(([v])=>v===p.answers[f.key])[1]);
    lines.push("","Review topics");
    for(const t of p.tasks){lines.push((done.has(t.id)?"[x] ":"[ ] ")+t.title,"  "+t.question,...t.links.map(h=>"  https://robotcompliance.eu"+h))}
    lines.push("","Marks record preparation activity only. All applicable requirements and evidence remain subject to qualified review.");
    return lines.join("\n")+"\n";
  }
  return Object.freeze({defaults,plan,record,restore,exportText});
});
