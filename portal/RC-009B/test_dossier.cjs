"use strict";
const assert=require("node:assert/strict");
const D=require("./dossier.js"),N=require("../RC-009A/public-logic.js"),m=require("../RC-009A/model.json");
const a=N.defaults(m),w=N.record(m,a,["scope"]);
const blank=()=>D.pack(m,w,[],1);
const entry=(over={})=>({register:"technical",title:"Technical file",reference:"DOC-001",revision:"v1",date:"2026-12-19",status:"to_collect",task_id:"scope",notes:"Pending review",...over});
let count=0;function test(name,fn){fn();count++;console.log("PASS",name)}
test("legacy import",()=>{const r=D.restore(m,w);assert(r.legacy);assert.deepEqual(r.dossier.workspace,w);assert.equal(r.dossier.records.length,0)});
test("six registers and stable ids",()=>{let x=blank();for(const register of Object.keys(D.registers))x=D.upsert(m,x,entry({register}));assert.equal(x.records.length,6);assert.deepEqual(x.records.map(r=>r.id),[1,2,3,4,5,6]);assert.deepEqual(D.restore(m,JSON.parse(JSON.stringify(x))).dossier,x)});
test("edit and remove do not reuse ids",()=>{let x=D.upsert(m,blank(),entry());x=D.upsert(m,x,entry({title:"Edited"}),1);assert.equal(x.records[0].title,"Edited");x=D.remove(m,x,1);x=D.upsert(m,x,entry());assert.equal(x.records[0].id,2);assert.equal(x.next_id,3)});
test("context retained after answer change",()=>{let x=D.upsert(m,blank(),entry());const next=N.record(m,{...a,context:"F03"},[]);x=D.pack(m,next,x.records,x.next_id);assert(!D.sameContext(m,x.records[0].context,next.answers));x=D.upsert(m,x,entry({title:"Edited"}),1);assert(!D.sameContext(m,x.records[0].context,next.answers));x=D.upsert(m,x,entry(),1,true);assert(D.sameContext(m,x.records[0].context,next.answers))});
test("reject invalid inputs",()=>{for(const r of [entry({title:""}),entry({title:"x".repeat(101)}),entry({date:"2026-02-30"}),entry({status:"approved"}),entry({task_id:"unknown-task"}),entry({notes:"x".repeat(601)}),{...entry(),authority:"verified"}])assert.throws(()=>D.upsert(m,blank(),r))});
test("reject invalid imports without changing state",()=>{const x=D.upsert(m,blank(),entry());for(const r of [{...x,version:"wrong"},{...x,approved:true},{...x,records:[x.records[0],x.records[0]]},{...x,next_id:1},{...x,records:[{...x.records[0],context:{}}]}])assert.throws(()=>D.restore(m,r));assert.equal(x.records.length,1)});
test("entry limits",()=>{let x=blank();for(let i=0;i<D.MAX_RECORDS;i++)x=D.upsert(m,x,entry({title:"Entry "+i}));assert.throws(()=>D.upsert(m,x,entry()));assert.equal(x.records.length,100)});
test("plain text export all registers and prior context",()=>{let x=D.upsert(m,blank(),entry({notes:"<img src=x onerror=alert(1)>"}));x=D.pack(m,N.record(m,{...a,context:"F03"},[]),x.records,x.next_id);const s=D.report(m,x);assert(s.includes("Earlier declarations"));assert(s.includes("<img src=x"));assert(s.includes("Change history (0)"));assert(s.includes("qualified review"));assert(s.includes("E-1"))});
test("reject non-string register and status in edits and restored files",()=>{
  const x=D.upsert(m,blank(),entry());
  for(const delta of [{register:["technical"]},{status:["to_collect"]}]){
    assert.throws(()=>D.upsert(m,blank(),entry(delta)));
    assert.throws(()=>D.restore(m,{...x,records:[{...x.records[0],...delta}]}));
  }
});
console.log("RC-009B-UNIT",count,"PASS");
