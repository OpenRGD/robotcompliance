/* RC-009A: browser memory and user-initiated file handling only. */
(function(){
"use strict";
const m=globalThis.RCPublicModel,logic=globalThis.RCPublicPreparation;
const shell=document.getElementById("prep-shell"),fallback=document.getElementById("prep-fallback");
if(!shell||!fallback||!m||!logic)return;
const panel=document.getElementById("prep-panel"),status=document.getElementById("prep-status"),error=document.getElementById("prep-error");
let answers=logic.defaults(m),marks=new Set(),step=0,revision=0;
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!=null)x.textContent=String(text);if(cls)x.className=cls;return x};
function button(text,fn,secondary=false){const b=el("button",text,"btn"+(secondary?" secondary":""));b.type="button";b.addEventListener("click",fn);return b}
function announce(t){status.textContent=t}
function sourceLink(h){const a=el("a",m.links[h]);a.href=h;return a}
function download(name,text,type){const u=URL.createObjectURL(new Blob([text],{type})),a=el("a");a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)}
const toolkit=globalThis.RCEvidenceToolkit?.create({m,logic,el,button,download});
function change(k,v){if(answers[k]===v)return;const had=marks.size;answers={...answers,[k]:v};marks.clear();revision++;if(had)announce("Answers changed. Checklist marks cleared.")}
function render(focus=false){
  revision++;error.textContent="";panel.replaceChildren();
  const review=step===m.steps.length;
  const h=el("h2",review?"Your preparation checklist":m.steps[step].title);h.id="prep-heading";h.tabIndex=-1;
  panel.append(h);
  if(review&&toolkit?.isOpen()){
    h.textContent="Documentation & evidence";
    document.getElementById("prep-step").textContent="Documentation dossier";
    toolkit.mount({panel,answers,marks:[...marks],onBack:()=>{toolkit.close();render(true)},onChange:()=>revision++});
    if(focus)h.focus();return;
  }
  document.getElementById("prep-step").textContent=review?"Step 4 of 4 · Checklist":"Step "+(step+1)+" of 4";
  if(!review){
    for(const key of m.steps[step].keys){
      const f=m.fields.find(x=>x.key===key),id="prep-"+key,label=el("label",f.label,"prep-field"),input=el("select");input.id=id;label.htmlFor=id;
      for(const [v,t] of f.options){const o=el("option",t);o.value=v;input.append(o)}
      input.value=answers[key];input.addEventListener("change",()=>change(key,input.value));label.append(input);panel.append(label);
    }
    const actions=el("div",null,"prep-actions");
    if(step>0)actions.append(button("Back",()=>{step--;render(true)},true));
    actions.append(button(step===2?"Create checklist":"Continue",()=>{step++;render(true)}));panel.append(actions);
  }else{
    const p=logic.plan(m,answers),summary=el("details"),s=el("summary","Your declarations"),dl=el("dl");
    for(const f of m.fields){dl.append(el("dt",f.label),el("dd",f.options.find(([v])=>v===answers[f.key])[1]))}summary.append(s,dl);panel.append(summary);
    if(p.unresolved.length)panel.append(el("p",p.unresolved.length+" unanswered or uncertain fields to clarify.","prep-muted"));
    const progress=el("p");progress.id="prep-count";progress.setAttribute("role","status");panel.append(progress);
    const update=()=>{progress.textContent=marks.size+" of "+p.tasks.length+" topics marked investigated."};update();
    const groups=new Map();
    for(const t of p.tasks){
      if(!groups.has(t.group)){const section=el("section",null,"prep-group");section.append(el("h3",t.group));groups.set(t.group,section);panel.append(section)}
      const row=el("article",null,"prep-topic");row.dataset.topic=t.id;
      const label=el("label",null,"prep-check"),cb=el("input");cb.type="checkbox";cb.checked=marks.has(t.id);cb.setAttribute("aria-label","Mark investigated: "+t.title);
      cb.addEventListener("change",()=>{revision++;if(cb.checked)marks.add(t.id);else marks.delete(t.id);update()});
      label.append(cb,el("strong",t.title));row.append(label,el("p",t.question));
      const links=el("div",null,"prep-links");for(const href of t.links)links.append(sourceLink(href));row.append(links);groups.get(t.group).append(row);
    }
    const actions=el("div",null,"prep-actions");
    actions.append(button("Edit answers",()=>{step=0;render(true)},true),button("Download checklist",()=>download("robot-compliance-checklist.txt",logic.exportText(m,answers,[...marks]),"text/plain;charset=utf-8")),button(toolkit?"Save dossier":"Save workspace",()=>download(toolkit?"robot-compliance-dossier.json":"robot-compliance-workspace.json",JSON.stringify(toolkit?toolkit.record(answers,[...marks]):logic.record(m,answers,[...marks]),null,2),"application/json"),true),button("Print",()=>window.print(),true));
    if(toolkit)actions.append(button("Documentation dossier",()=>{toolkit.open();render(true)}));
    panel.append(actions);
  }
  if(focus)h.focus();
}
const restore=document.getElementById("prep-restore"),input=document.getElementById("prep-file");
restore.addEventListener("click",()=>input.click());
input.addEventListener("change",async()=>{
  const f=input.files&&input.files[0];if(!f)return;
  const request=++revision;restore.disabled=true;error.textContent="";
  try{
    const limit=toolkit?toolkit.maxBytes:32768;
    if(f.size<1||f.size>limit)throw Error("Choose a workspace JSON file within the size limit ("+(limit/1024)+" KiB).");
    const raw=JSON.parse(await f.text());
    const r=toolkit?toolkit.parse(raw):logic.restore(m,raw);
    if(request!==revision)return;
    if(toolkit?.hasEntries()&&!window.confirm("Replace the current dossier with this file? Save your current dossier first if needed.")){announce("Restore cancelled. Current dossier kept.");return;}
    const w=toolkit?toolkit.apply(r):r;
    answers=w.answers;marks=new Set(w.marked_task_ids);step=m.steps.length;render(true);announce("Workspace restored. Checklist marks are self-reported.");
  }catch(e){if(request===revision)error.textContent="Workspace not restored. "+e.message}
  finally{input.value="";restore.disabled=false}
});
document.getElementById("prep-reset").addEventListener("click",()=>{if(toolkit&&!toolkit.reset())return;answers=logic.defaults(m);marks.clear();step=0;render(true);announce("Workspace reset.")});
// Expand declarations for printing and restore the screen state afterwards.
let printDetails=null;
window.addEventListener("beforeprint",()=>{
  if(printDetails!==null)return;
  printDetails=[...panel.querySelectorAll("details")].map(d=>[d,d.open]);
  for(const [d] of printDetails)d.open=true;
});
window.addEventListener("afterprint",()=>{
  if(printDetails!==null){for(const [d,wasOpen] of printDetails)d.open=wasOpen;printDetails=null}
});
render();shell.hidden=false;fallback.hidden=true;
})();
