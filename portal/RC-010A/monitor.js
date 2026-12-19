"use strict";
(()=>{
 const filters=document.getElementById("monitor-controls");if(!filters)return;
 const q=document.getElementById("monitor-query"),topic=document.getElementById("monitor-topic"),kind=document.getElementById("monitor-kind"),count=document.getElementById("monitor-count");
 const rows=[...document.querySelectorAll(".monitor-event")];
 const normalize=v=>v.toLowerCase().replace(/\s+/g," ").trim();
 const items=rows.map(r=>[r,normalize(r.textContent)]);
 function update(){
  const terms=normalize(q.value).split(" ").filter(Boolean);
  for(const [r,t] of items)r.hidden=(!topic.value?false:r.dataset.topic!==topic.value)||(!kind.value?false:r.dataset.kind!==kind.value)||!terms.every(x=>t.includes(x));
  for(const section of document.querySelectorAll(".monitor-events")){
   section.querySelector(".monitor-empty").hidden=[...section.querySelectorAll(".monitor-event")].some(r=>!r.hidden);
  }
  count.textContent=rows.filter(r=>!r.hidden).length+" of "+rows.length+" timeline entries";
 }
 q.addEventListener("input",update);topic.addEventListener("change",update);kind.addEventListener("change",update);
 document.getElementById("monitor-reset").addEventListener("click",()=>{q.value=topic.value=kind.value="";update();q.focus()});
 filters.hidden=false;count.hidden=false;update();
})();
