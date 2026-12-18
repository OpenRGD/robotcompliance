/* RC-007A.1: local research activity only. No authority, persistence or network. */
(function(){
"use strict";
const W={key:null,marks:new Set(),view:"overview",filter:"all",message:""};
const GROUPS=[
 ["scope","Product & responsibility",["scope","actor","integration","mandate","pcm","lab","other"]],
 ["lifecycle","Lifecycle & legal framework",["event","annex","current","role17","change","chronology"]],
 ["safety","Safety & technology",["risk","ai","mobility","public","integrity"]],
 ["evidence","Documentation",["docs"]]];
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!=null)x.textContent=String(text);if(cls)x.className=cls;return x};
function button(t,fn){const b=el("button",t);b.type="button";b.addEventListener("click",fn);return b}
function key(p){return JSON.stringify([p.graph_sha256,p.projection_sha256,Object.keys(p.answers).sort().map(k=>[k,p.answers[k]])])}
function reset(){W.key=null;W.marks.clear();W.view="overview";W.filter="all";W.message=""}
function sync(p){const k=key(p);if(W.key!==null&&W.key!==k){reset();W.message="Your declarations changed. Previous checklist marks were cleared; review the new plan."}W.key=k}
function save(p){
 const x={version:"rc-workspace-v1",graph_sha256:p.graph_sha256,projection_sha256:p.projection_sha256,answers:{...p.answers},marked_task_ids:[...W.marks].sort()};
 const url=URL.createObjectURL(new Blob([JSON.stringify(x,null,2)],{type:"application/json"})),a=el("a");a.href=url;a.download="robot-compliance-workspace.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function restoreControl(container,D,onRestore,error){
 const row=el("div",null,"ws-restore"),input=el("input");input.type="file";input.accept=".json,application/json";input.hidden=true;input.setAttribute("aria-label","Workspace file");
 const b=button("Restore workspace",()=>input.click());
 input.addEventListener("change",async()=>{
  const f=input.files&&input.files[0];if(!f)return;b.disabled=true;
  try{
   if(f.size<1||f.size>32768)throw Error("Workspace file must be at most 32 KiB.");
   const x=JSON.parse(await f.text());if(!input.isConnected)return;
   if(!x||typeof x!=="object"||Array.isArray(x)||Object.keys(x).sort().join("|")!=="answers|graph_sha256|marked_task_ids|projection_sha256|version")throw Error("Not a workspace file.");
   if(x.version!=="rc-workspace-v1"||x.graph_sha256!==D.graph_sha256||x.projection_sha256!==D.projection_sha256)throw Error("Workspace belongs to a different research snapshot.");
   const p=globalThis.RCNavigator.plan(D,x.answers);
   if(!Array.isArray(x.marked_task_ids)||x.marked_task_ids.length>p.tasks.length||new Set(x.marked_task_ids).size!==x.marked_task_ids.length||!x.marked_task_ids.every(id=>typeof id==="string"&&p.tasks.some(t=>t.id===id)))throw Error("Invalid task marks.");
   reset();W.key=key(p);W.marks=new Set(x.marked_task_ids);W.message="Workspace restored. Marks are self-reported, not verified evidence.";onRestore(p);
  }catch(ex){if(input.isConnected)error.textContent="Workspace not restored: "+ex.message}
  finally{if(input.isConnected){input.value="";b.disabled=false}}
 });
 row.append(b,input,el("small","Open a local JSON file to replace this session. No upload.","muted"));container.append(row);
}
function mount({D,p,panel,renderTask,error,onRestore}){
 const views=[["overview","Overview"],["tasks","Review tasks"],["standards","Standards"],["evidence","Evidence & sources"]],nav=el("nav",null,"ws-nav"),body=el("div",null,"ws-content"),panes={},buttons={};
 nav.setAttribute("aria-label","Workspace sections");
 if(W.message){const msg=el("p",W.message,"context-summary");msg.setAttribute("role","status");panel.append(msg)}
 for(const [id,title] of views){
  const pane=el("section",null,"ws-view");pane.id="ws-view-"+id;pane.dataset.workspacePanel=id;
  const h=el("h3",title,"ws-heading");h.id="ws-heading-"+id;h.tabIndex=-1;pane.setAttribute("aria-labelledby",h.id);pane.append(h);panes[id]=pane;body.append(pane);
  const b=button(title,()=>activate(id,true));b.setAttribute("aria-controls",pane.id);b.dataset.workspaceTab=id;buttons[id]=b;nav.append(b);
 }
 function activate(id,focus=false){W.view=id;for(const [k] of views){panes[k].hidden=k!==id;buttons[k].setAttribute("aria-pressed",String(k===id))}if(focus)panes[id].querySelector(".ws-heading").focus()}
 const meter=el("div",null,"ws-meter"),msg=el("p"),bar=el("progress"),next=el("div",null,"ws-next");
 msg.id="ws-progress-text";msg.setAttribute("role","status");bar.max=p.tasks.length;bar.setAttribute("aria-label","Self-reported investigated topics");
 meter.append(msg,bar,el("small","Only your research activity is counted — never conformity, coverage or approval.","muted"));
 panes.overview.append(meter,next);
 const label=el("label","Show topics","field"),filter=el("select");filter.id="ws-filter";filter.setAttribute("aria-label","Filter review tasks");
 for(const [v,t] of [["all","All topics"],["pending","To investigate"],["marked","Marked investigated"]]){const opt=el("option",t);opt.value=v;filter.append(opt)}
 filter.value=W.filter;label.append(filter);panes.tasks.append(label,el("p","Track your own investigation. Every topic remains a review candidate.","muted"));
 const rows=new Map(),groups=[];
 for(const [id,title,ids] of GROUPS){
  const ts=p.tasks.filter(t=>ids.includes(t.id));if(!ts.length)continue;
  const group=el("section",null,"ws-group");group.dataset.workspaceGroup=id;group.append(el("h3",title));groups.push([group,ts]);
  for(const t of ts){
   const row=el("article",null,"ws-task");row.dataset.workspaceTask=t.id;renderTask(row,t);
   const control=el("label",null,"ws-check"),input=el("input");input.type="checkbox";input.setAttribute("aria-label","Mark investigated: "+t.title);
   control.append(input,el("span","Investigated (self-reported)"));row.append(control);rows.set(t.id,{row,input});group.append(row);
   input.addEventListener("change",()=>{if(input.checked)W.marks.add(t.id);else W.marks.delete(t.id);refresh();if(row.hidden)filter.focus()});
  }
  panes.tasks.append(group);
 }
 if(rows.size!==p.tasks.length)throw Error("Workspace task grouping incomplete");
 const empty=el("p","No topics in this filter.","muted");panes.tasks.append(empty);
 function refresh(){
  msg.textContent=W.marks.size+" of "+p.tasks.length+" topics marked investigated";bar.value=W.marks.size;buttons.tasks.textContent="Review tasks ("+(p.tasks.length-W.marks.size)+")";
  next.replaceChildren(el("h3","Next research questions"));const pending=p.tasks.filter(t=>!W.marks.has(t.id));
  const picks=[...pending.filter(t=>["scope","event","actor"].includes(t.id)),...pending.filter(t=>!["scope","event","actor"].includes(t.id))].slice(0,3);
  for(const t of picks){const line=el("div",null,"ws-next-row");line.append(el("strong",t.title),button("Open",()=>{W.filter="all";filter.value="all";refresh();activate("tasks");const h=rows.get(t.id).row.querySelector("h3");h.tabIndex=-1;h.focus()}));next.append(line)}
  if(!pending.length)next.append(el("p","All selected topics are marked investigated. Independent review, evidence and applicability remain unresolved.","muted"));
  const show=id=>W.filter==="all"||(W.filter==="marked"?W.marks.has(id):!W.marks.has(id));
  for(const [id,x] of rows){x.input.checked=W.marks.has(id);x.row.hidden=!show(id)}
  for(const [g,ts] of groups)g.hidden=!ts.some(t=>show(t.id));
  empty.hidden=[...rows.values()].some(x=>!x.row.hidden);
 }
 filter.addEventListener("change",()=>{W.filter=filter.value;refresh()});
 for(const id of ["declared-answers","case-risks","boundaries"]){const n=document.getElementById(id);if(n)panes.overview.append(n)}
 for(const id of ["standards","watch-standards"]){const n=document.getElementById(id);if(n)panes.standards.append(n)}
 for(const id of ["requirements","documents"]){const n=document.getElementById(id);if(n)panes.evidence.append(n)}
 for(const id of ["start-here","priority-questions","additional-questions"])document.getElementById(id)?.remove();
 restoreControl(panes.overview,D,onRestore,error);panel.append(nav,body);refresh();activate(W.view);
}
let printed=null;
window.addEventListener("beforeprint",()=>{if(printed!==null)return;printed=[...document.querySelectorAll("[data-workspace-panel],[data-workspace-group],[data-workspace-task]")].map(x=>[x,x.hidden]);printed.forEach(([x])=>x.hidden=false)});
window.addEventListener("afterprint",()=>{if(printed!==null){printed.forEach(([x,h])=>x.hidden=h);printed=null}});
globalThis.RCWorkspace={sync,reset,mount,restoreControl,save,exportProgress:()=>({workspace_progress:{marked_task_ids:[...W.marks].sort(),meaning:"SELF_REPORTED_INVESTIGATED_ONLY_NOT_EVIDENCE_OR_APPROVAL"}})};
})();
