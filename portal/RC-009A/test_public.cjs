"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const m=require("./model.json"),N=require("./public-logic.js");
const source=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const privateN=require("../../research/navigator/RC-006A/navigator.js");
let count=0;
function test(name,fn){fn();count++;console.log("PASS",name)}
const a=(over={})=>({...N.defaults(m),...over});
const p=(over={})=>N.plan(m,a(over));
test("unknown preparation",()=>{const r=p();assert.equal(r.unresolved.length,7);assert(r.tasks.some(t=>t.id==="scope"));assert(r.tasks.some(t=>t.id==="risk"))});
test("shared topic parity across combinations",()=>{
 let combinations=0;
 for(const [context] of m.fields[0].options)for(const [role] of m.fields[3].options)for(const [event] of m.fields[4].options)for(const [ai] of m.fields[6].options){
   const raw=a({context,role,event,ai});
   const pub=N.plan(m,raw),priv=privateN.plan(source,{...privateN.DEFAULTS,...raw});
   assert.deepEqual(pub.tasks.map(t=>t.id).sort(),priv.tasks.map(t=>t.id).sort());combinations++;
 }
 console.log("RC-009A-PARITY",combinations);
});
test("declared context changes topics",()=>{assert(p({context:"F05",event:"research_only"}).tasks.some(t=>t.id==="lab"));assert(p({mobility:"dynamic_balance"}).tasks.some(t=>t.id==="mobility"));assert(p({role:"importer"}).tasks.some(t=>t.id==="role17"))});
test("reject unknown fields and enums",()=>{assert.throws(()=>N.plan(m,{...a(),extra:true}));assert.throws(()=>p({role:"approved"}))});
test("restore roundtrip",()=>{const x=N.record(m,a(),["scope"]);assert.deepEqual(N.restore(m,JSON.parse(JSON.stringify(x))),x)});
test("reject tampered workspaces",()=>{const x=N.record(m,a(),["scope"]);for(const y of [{...x,version:"wrong"},{...x,authority:"approved"},{...x,marked_task_ids:["scope","scope"]},{...x,marked_task_ids:["fake"]}])assert.throws(()=>N.restore(m,y))});
test("export no legal verdict",()=>{const text=N.exportText(m,a(),["scope"]);assert(text.includes("[x] Define the product"));assert(text.includes("https://robotcompliance.eu/standards"));assert(text.includes("qualified review"));assert(!text.includes("RC-C-"))});
console.log("RC-009A-UNIT",count,"PASS");
