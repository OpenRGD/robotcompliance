"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),A=require("../RC-013A.4/manager.js"),R=require("../RC-013A.5/risk.js"),T=require("../RC-013A.6/documentation.js");
const dir=process.argv[2];if(!dir)throw Error("Provide Chromium evidence directory");
const raw=fs.readFileSync(path.join(dir,"workspace-synthetic.json"),"utf8"),indexRaw=fs.readFileSync(path.join(dir,"technical-index-synthetic.json"),"utf8");
const {parse,encode}=P.codec,eq=(a,b)=>assert.equal(encode(a),encode(b));
const sha=s=>"sha256:"+createHash("sha256").update(s,"utf8").digest("hex");
const receipt=JSON.parse(fs.readFileSync(path.join(dir,"receipt.json"),"utf8"));
let checks=[];
async function check(name,fn){await fn();checks.push(name);console.log("PASS",name)}
(async()=>{
 assert.equal(receipt.status,"PASS");assert.equal(receipt.meaning,"SYNTHETIC_OFFLINE_UI_ACCEPTANCE_ONLY");
 const original=parse(raw),scope=original.scope,s=await T.validate(original,scope),idx=parse(indexRaw);
 const baseFields=["meaning","scope","legacy_model_digest","identity","configuration","legacy_imports"];
 const project=(version,fields,digest)=>({...Object.fromEntries(fields.map(k=>[k,s[k]])),version,snapshot_digest:digest});
 const v1=project(P.VERSION,baseFields,s.core_digest);
 const v2=project(A.VERSION,[...baseFields,"core_digest","ledger"],s.manager_digest);
 const v3=project(R.VERSION,[...baseFields,"core_digest","ledger","manager_digest","risk"],s.risk_digest);
 await check("Chromium v4 export validates and re-exports byte exactly in Node",async()=>{
  assert.equal(s.version,T.VERSION);assert.equal(await T.exportWorkspace(s,scope),raw);
  assert.equal(s.identity.instances.length,3);assert.equal(s.configuration.revisions.length,3);assert.equal(s.legacy_imports.length,2);
  assert.equal(s.ledger.requirements.length,2);assert.equal(s.ledger.evidence.length,4);
  assert.equal(s.risk.hazards.length,2);assert.equal(s.risk.mitigations.length,2);
  assert.equal(s.documentation.documents.length,3);
 });
 await check("browser technical index reproduced byte exactly from same v4 snapshot",async()=>{
  assert.equal(idx.workspace_digest,s.snapshot_digest);
  assert.equal(await T.exportIndex(s,scope,idx.revision_id),indexRaw);
  const {index_digest,...body}=idx;assert.equal(index_digest,sha(encode({profile:T.INDEX_PROFILE,index:body})));
 });
 await check("all four nested commitments independently recomputed",async()=>{
  for(const [doc,profile] of [[v1,P.PROFILE],[v2,A.PROFILE],[v3,R.PROFILE],[s,T.PROFILE]]){
   const {snapshot_digest,...body}=doc;assert.equal(snapshot_digest,sha(encode({profile,workspace:body})));
  }
 });
 await check("actual previous validators admit reconstructed exact v1-v3 projections",async()=>{
  eq(await P.validate(v1,scope),v1);eq(await A.validate(v2,scope),v2);eq(await R.validate(v3,scope),v3);
 });
 await check("v1-v3 migration preserves each original digest and does not invent later records",async()=>{
  for(const doc of [v1,v2,v3]){
   const migrated=await T.restoreSaved(encode(doc),scope,doc.snapshot_digest);
   assert.equal(migrated.core_digest,v1.snapshot_digest);eq(migrated.identity,s.identity);eq(migrated.configuration,s.configuration);eq(migrated.legacy_imports,s.legacy_imports);
   if(doc.version!==P.VERSION){assert.equal(migrated.manager_digest,v2.snapshot_digest);eq(migrated.ledger,s.ledger)}
   if(doc.version===R.VERSION){assert.equal(migrated.risk_digest,v3.snapshot_digest);eq(migrated.risk,s.risk)}
   assert.equal(migrated.documentation.documents.length,0);
  }
 });
 await check("older exports cannot remove richer v4 ledgers",async()=>{
  for(const doc of [v1,v2,v3]){
   const data=encode(doc),p=await T.previewImport(s,scope,data);assert.equal(p.status,"duplicate");
   eq((await T.confirmImport(s,scope,data,p,"confirm")).workspace,s);
  }
 });
 await check("full v4 fresh restore and replay preserve all historic references",async()=>{
  const empty=await T.empty(scope),p=await T.previewImport(empty,scope,raw),res=await T.confirmImport(empty,scope,raw,p,"confirm");
  assert.equal(res.status,"imported");assert.equal(await T.exportWorkspace(res.workspace,scope),raw);
  assert.equal((await T.previewImport(res.workspace,scope,raw)).status,"duplicate");
  assert(T.documentationCurrent(res.workspace).every(d=>!d.needs_target_review));
 });
 await check("unknown version, malformed raw and foreign scope fail closed",async()=>{
  for(const bad of ['{"version":"future"}','{"x":1,"\\u0078":2}','{"__proto__":{}}','[1e9]'])await assert.rejects(()=>T.previewImport(s,scope,bad));
  await assert.rejects(()=>T.previewImport(s,{...scope,project_id:"foreign"},raw),/SCOPE_MISMATCH/);
  await assert.rejects(()=>T.previewImport(s,scope,indexRaw));
  assert.equal(await T.exportWorkspace(s,scope),raw);
 });
 const report={status:"PASS",meaning:"SYNTHETIC_CROSS_RUNTIME_ACCEPTANCE_ONLY",checks,workspace_sha256:sha(raw),technical_index_sha256:sha(indexRaw),workspace_digest:s.snapshot_digest,html_sha256:receipt.html_sha256};
 fs.writeFileSync(path.join(dir,"cross-runtime-receipt.json"),JSON.stringify(report,null,2)+"\n",{flag:"wx"});console.log("RC-013A.7 CROSS_RUNTIME",JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
