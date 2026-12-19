/* RC-009B UI extension: no network, HTML injection, storage or binary attachments. */
(function(){
"use strict";
const D=globalThis.RCEvidenceDossier;
if(!D)return;
function create({m,logic,el,button,download}){
  let rows=[],nextId=1,active=false,selected="technical";
  const record=(a,marks)=>D.pack(m,logic.record(m,a,marks),rows,nextId);
  const parse=raw=>D.restore(m,raw);
  function apply(parsed){
    rows=parsed.dossier.records;nextId=parsed.dossier.next_id;active=!parsed.legacy;
    selected="technical";return parsed.dossier.workspace;
  }
  function reset(){
    if(rows.length&&!window.confirm("Clear all dossier entries and checklist answers? Save your dossier first if needed."))return false;
    rows=[];nextId=1;active=false;selected="technical";return true;
  }
  function mount({panel,answers,marks,onBack,onChange}){
    let editing=null;
    const full=()=>record(answers,marks);
    const select=el("select");select.id="ev-register";
    const label=el("label","Register","ev-field");label.htmlFor=select.id;label.append(select);
    for(const [key,d] of Object.entries(D.registers)){const o=el("option",d.label);o.value=key;select.append(o)}
    select.value=selected;
    const menu=el("div",null,"ev-controls");
    const back=button("Back to checklist",onBack,true);
    const save=button("Save dossier",()=>download("robot-compliance-dossier.json",JSON.stringify(full(),null,2),"application/json"));
    const report=button("Download dossier report",()=>download("robot-compliance-dossier.txt",D.report(m,full()),"text/plain;charset=utf-8"),true);
    const print=button("Print dossier",()=>window.print(),true);
    menu.append(back,save,report,print);
    const notice=el("p","Keep references to your documents here. Original files stay with you; collection status is self-reported.","prep-muted");
    const summary=el("p");summary.id="ev-count";summary.setAttribute("role","status");
    const alert=el("p");alert.id="ev-error";alert.setAttribute("role","alert");
    const controls=el("div",null,"ev-controls"),add=button("Add entry",()=>edit(null));controls.append(label,add);
    const editor=el("section",null,"ev-editor"),list=el("section",null,"ev-list"),paper=el("pre",null,"ev-print");
    paper.id="ev-print";
    panel.append(notice,menu,summary,controls,alert,editor,list,paper);
    function refresh(){
      editor.replaceChildren();editing=null;alert.textContent="";
      select.disabled=false;add.disabled=rows.length>=D.MAX_RECORDS;for(const b of [back,save,report,print])b.disabled=false;
      list.hidden=false;list.replaceChildren();select.value=selected;
      const matching=rows.filter(r=>r.register===selected),stale=rows.filter(r=>!D.sameContext(m,r.context,answers)).length;
      summary.textContent=rows.length+" / "+D.MAX_RECORDS+" entries · "+matching.length+" in this register"+(stale?" · "+stale+" need context review":"");
      if(!matching.length)list.append(el("p","No entries yet.","prep-muted"));
      for(const r of matching){
        const row=el("article",null,"ev-row");row.dataset.entry=String(r.id);
        const heading=el("h3",r.title);row.append(heading,el("p","E-"+r.id+" · "+D.statuses[r.status],"prep-muted"));
        if(!D.sameContext(m,r.context,answers))row.append(el("p","Earlier declarations — context review needed.","ev-context"));
        const dl=el("dl");
        for(const [k,v] of [["Reference",r.reference],["Revision",r.revision],["Date",r.date],["Review topic",m.tasks.find(t=>t.id===r.task_id)?.title],["Notes",r.notes]]){
          if(v)dl.append(el("dt",k),el("dd",v));
        }
        row.append(dl);
        const actions=el("div",null,"ev-controls");
        actions.append(button("Edit",()=>edit(r),true),button("Remove",()=>{
          if(!window.confirm("Remove this dossier entry?"))return;
          const d=D.remove(m,full(),r.id);rows=d.records;nextId=d.next_id;onChange();refresh();
        },true));row.append(actions);list.append(row);
      }
      paper.textContent=D.report(m,full());
    }
    function edit(r){
      editing=r?.id??0;onChange();editor.replaceChildren();alert.textContent="";list.hidden=true;
      select.disabled=true;add.disabled=true;for(const b of [back,save,report,print])b.disabled=true;
      const def=D.registers[selected],h=el("h3",r?"Edit entry":"Add entry");editor.append(h);
      const inputs={};
      const make=(key,title,tag,limit,value,type)=>{
        const id="ev-"+key,lab=el("label",title,"ev-field"),control=el(tag);control.id=id;lab.htmlFor=id;
        if(type)control.type=type;if(limit)control.maxLength=limit;control.value=value??"";
        control.addEventListener("input",onChange);lab.append(control);editor.append(lab);inputs[key]=control;return control;
      };
      make("title",def.title,"input",100,r?.title,"text").required=true;
      make("reference",def.reference,"input",180,r?.reference,"text");
      make("revision","Revision / version","input",80,r?.revision,"text");
      make("date","Date (optional)","input",null,r?.date,"date");
      const st=make("status","Collection status","select",null,"");
      for(const [v,t] of Object.entries(D.statuses)){const o=el("option",t);o.value=v;st.append(o)}st.value=r?.status??"to_collect";
      let rebind=false;
      const topic=make("task_id","Link to a review topic","select",null,"");
      function fillTopics(context,value){
        topic.replaceChildren();const no=el("option","Not linked");no.value="";topic.append(no);
        for(const t of logic.plan(m,context).tasks){const o=el("option",t.title);o.value=t.id;topic.append(o)}
        topic.value=[...topic.options].some(o=>o.value===value)?value:"";
      }
      fillTopics(r?.context??answers,r?.task_id??"");
      if(r&&!D.sameContext(m,r.context,answers)){
        const lab=el("label",null,"ev-rebind"),cb=el("input");cb.type="checkbox";
        lab.append(cb,el("span","Update entry to current declarations"));editor.append(lab);
        cb.addEventListener("change",()=>{rebind=cb.checked;onChange();fillTopics(rebind?answers:r.context,r.task_id)});
      }
      make("notes",def.notes,"textarea",600,r?.notes);
      inputs.notes.rows=4;
      const actions=el("div",null,"ev-controls");
      actions.append(button("Save entry",()=>{
        try{
          const values={register:selected};
          for(const [k,v] of Object.entries(inputs))values[k]=v.value;
          const x=D.upsert(m,full(),values,r?.id??null,rebind);
          rows=x.records;nextId=x.next_id;onChange();refresh();add.focus();
        }catch(e){alert.textContent=e.message;alert.tabIndex=-1;alert.focus()}
      }),button("Cancel",()=>{onChange();refresh();add.focus()},true));editor.append(actions);
      inputs.title.focus();
    }
    select.addEventListener("change",()=>{selected=select.value;onChange();refresh()});
    refresh();
  }
  return {maxBytes:D.MAX_BYTES,hasEntries:()=>rows.length>0,isOpen:()=>active,open:()=>{active=true},close:()=>{active=false},record,parse,apply,reset,mount};
}
globalThis.RCEvidenceToolkit=Object.freeze({create});
})();
