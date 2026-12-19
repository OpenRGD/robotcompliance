/* RC-009B: closed, local-only dossier model. User-entered metadata, not verification. */
(function(root,factory){
  const api=factory(typeof module==="object"&&module.exports?require("../RC-009A/public-logic.js"):root.RCPublicPreparation);
  if(typeof module==="object"&&module.exports)module.exports=api;else root.RCEvidenceDossier=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(prep){
"use strict";
const VERSION="rc-evidence-dossier-v1",MEANING="SELF_REPORTED_DOCUMENTARY_PREPARATION_ONLY";
const MAX_BYTES=512*1024,MAX_RECORDS=100;
const registers=Object.freeze({
  technical:{label:"Technical documentation",title:"Document title",reference:"Document ID or file reference",notes:"Document scope and open questions"},
  risk:{label:"Risk assessment",title:"Hazard or risk topic",reference:"Risk assessment reference",notes:"Existing assessment, evidence and open questions"},
  standards:{label:"Standards references",title:"Standard or reference title",reference:"Exact designation / edition",notes:"Source, scope and questions for review"},
  configuration:{label:"Software & configuration",title:"Component or configuration",reference:"Model, build or configuration identifier",notes:"Dependencies and configuration details"},
  evidence:{label:"Evidence checklist",title:"Evidence to collect or review",reference:"Evidence ID or file reference",notes:"What is available and what remains open"},
  changes:{label:"Change history",title:"Change description",reference:"Change or baseline identifier",notes:"Previous state, changed state and follow-up"}
});
const statuses=Object.freeze({to_collect:"To collect",collected:"Collected (self-reported)",review_needed:"Needs review",not_known:"Unknown"});
const keys=["context","date","id","notes","reference","register","revision","status","task_id","title"].sort().join("|");
const fields=["date","notes","reference","register","revision","status","task_id","title"].sort().join("|");
const need=(v,msg)=>{if(!v)throw Error(msg)};
function object(v){return v&&typeof v==="object"&&!Array.isArray(v)}
function exact(v,k){return object(v)&&Object.keys(v).sort().join("|")===k}
function text(v,n,label,required=false){
  need(typeof v==="string"&&v.length<=n&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(v),label+" is invalid or too long.");
  need(!required||v.trim().length>0,label+" is required.");
  return v;
}
function date(v){
  need(typeof v==="string"&&(v===""||/^\d{4}-\d{2}-\d{2}$/.test(v)),"Invalid date.");
  if(v){const d=new Date(v+"T00:00:00Z");need(Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===v&&v.slice(0,4)>="1900","Invalid date.")}
  return v;
}
function sameContext(m,a,b){
  return m.fields.every(f=>a[f.key]===b[f.key]);
}
function record(m,r){
  need(exact(r,keys),"Invalid record fields.");
  need(Number.isSafeInteger(r.id)&&r.id>=1&&r.id<1000000,"Invalid record ID.");
  need(typeof r.register==="string"&&Object.hasOwn(registers,r.register),"Unknown register.");
  need(typeof r.status==="string"&&Object.hasOwn(statuses,r.status),"Unknown collection status.");
  const p=prep.plan(m,r.context);
  need(typeof r.task_id==="string"&&(r.task_id===""||p.tasks.some(t=>t.id===r.task_id)),"Topic does not belong to record declarations.");
  return {id:r.id,register:r.register,title:text(r.title,100,"Title",true),reference:text(r.reference,180,"Reference"),
    revision:text(r.revision,80,"Revision"),date:date(r.date),status:r.status,task_id:r.task_id,notes:text(r.notes,600,"Notes"),context:p.answers};
}
function pack(m,workspace,records,nextId){
  const w=prep.restore(m,workspace);
  need(Array.isArray(records)&&records.length<=MAX_RECORDS,"At most "+MAX_RECORDS+" entries are supported.");
  const clean=records.map(r=>record(m,r));
  need(new Set(clean.map(r=>r.id)).size===clean.length,"Duplicate record ID.");
  need(Number.isSafeInteger(nextId)&&nextId>=1&&nextId<=1000000&&clean.every(r=>r.id<nextId),"Invalid next record ID.");
  const out={version:VERSION,meaning:MEANING,workspace:w,records:clean,next_id:nextId};
  need(new TextEncoder().encode(JSON.stringify(out,null,2)).length<=MAX_BYTES,"Dossier exceeds the file size limit.");
  return out;
}
function restore(m,raw){
  need(object(raw),"Invalid workspace file.");
  if(raw.version===m.version)return {dossier:pack(m,prep.restore(m,raw),[],1),legacy:true};
  need(exact(raw,"meaning|next_id|records|version|workspace")&&raw.version===VERSION&&raw.meaning===MEANING,"Unsupported dossier format.");
  return {dossier:pack(m,raw.workspace,raw.records,raw.next_id),legacy:false};
}
function upsert(m,d,raw,id=null,rebind=false){
  const x=restore(m,d).dossier;
  need(exact(raw,fields),"Invalid entry fields.");
  let existing=id===null?null:x.records.find(r=>r.id===id);
  need(id===null||existing,"Entry not found.");
  need(!existing||raw.register===existing.register,"Register cannot change during edit.");
  need(existing||x.records.length<MAX_RECORDS,"Entry limit reached.");
  need(existing||x.next_id<1000000,"Entry ID limit reached.");
  const context=existing&&!rebind?existing.context:x.workspace.answers;
  const entry=record(m,{...raw,id:existing?existing.id:x.next_id,context});
  const rows=existing?x.records.map(r=>r.id===id?entry:r):[...x.records,entry];
  return pack(m,x.workspace,rows,existing?x.next_id:x.next_id+1);
}
function remove(m,d,id){
  const x=restore(m,d).dossier;
  need(x.records.some(r=>r.id===id),"Entry not found.");
  return pack(m,x.workspace,x.records.filter(r=>r.id!==id),x.next_id);
}
function report(m,d){
  const x=restore(m,d).dossier,lines=[prep.exportText(m,x.workspace.answers,x.workspace.marked_task_ids),
    "DOCUMENTATION & EVIDENCE DOSSIER","User-entered records. Collection status and checklist marks are self-reported; evidence and applicable requirements need qualified review.",""];
  for(const [key,def] of Object.entries(registers)){
    const rows=x.records.filter(r=>r.register===key);
    lines.push(def.label+" ("+rows.length+")");
    if(!rows.length)lines.push("  No entries");
    for(const r of rows){
      const topic=m.tasks.find(t=>t.id===r.task_id);
      lines.push("  E-"+r.id+" · "+r.title,"    Collection status: "+statuses[r.status],
      "    Reference: "+(r.reference||"—"),"    Revision: "+(r.revision||"—"),"    Date: "+(r.date||"—"),
      "    Review topic: "+(topic?topic.title:"Not linked"),
      "    Context: "+(sameContext(m,r.context,x.workspace.answers)?"Matches current declarations":"Earlier declarations — context review needed"));
      for(const f of m.fields)lines.push("      "+f.label+": "+f.options.find(([v])=>v===r.context[f.key])[1]);
      if(r.notes)lines.push("    Notes: "+r.notes.replace(/\r?\n/g,"\n      "));
    }
    lines.push("");
  }
  return lines.join("\n")+"\n";
}
return Object.freeze({VERSION,MAX_BYTES,MAX_RECORDS,registers,statuses,pack,restore,upsert,remove,report,sameContext});
});
