"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),os=require("node:os"),{spawnSync}=require("node:child_process"),{createHash}=require("node:crypto");
const ROOT=path.resolve(__dirname,"../..");
const I=require("../RC-013B.1B/identity.js"),C=require("../RC-013B.1C/configuration.js"),P=require("../RC-013B.1D/portable.js"),A=require("../RC-013A.4/manager.js"),R=require("../RC-013A.5/risk.js"),T=require("../RC-013A.6/documentation.js");
const N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),M=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json"),vectors=require("./historical_vectors.cjs");
const GOLDEN=[
 "9240b4ec981977fdc7a4e0f79804123d18385d9b2cf1852cd2743f161f828f0c",
 "12eb4171a601d81844d126f505c22c8899d09ef6d6511e89ccfc5230e8e6205f",
 "d6ad9cbd1bf2b3da2b21118f45345b69393d07f7a1815b00a3da571b1e36a9f7",
 "db6f1bbdf202d2fa21271716ca203233911cbaac2760daf534aeb5aae5487cb4"];
const sha=s=>createHash("sha256").update(s,"utf8").digest("hex"),eq=(a,b)=>assert.equal(P.codec.encode(a),P.codec.encode(b));
const clone=x=>JSON.parse(JSON.stringify(x));
let count=0;async function check(name,fn){await fn();count++;console.log("PASS",name)}
const reject=(fn,code)=>assert.rejects(fn,e=>e instanceof Error&&(!code||e.message===code));
async function restoreVectors(){
 const {scope,raws}=await vectors(I,C,P,A,R,T,N,D,M);
 await check("accepted A.7 golden v1-v4 bytes reproduced",async()=>assert.deepEqual(raws.map(sha),GOLDEN));
 await check("all original envelopes validated and restored",async()=>{
  for(let i=0;i<raws.length;i++){
   const old=P.codec.parse(raws[i]),api=[P,A,R,T][i],same=await api.validate(old,scope);
   assert.equal(await api.exportWorkspace(same,scope),raws[i]);
   const migrated=await T.restoreSaved(raws[i],scope,old.snapshot_digest),blank=await T.empty(scope);
   const p=await T.previewImport(blank,scope,raws[i]);assert.equal(p.status,"ready");
   const confirmed=await T.confirmImport(blank,scope,raws[i],p,"confirm");eq(confirmed.workspace,migrated);
   assert.equal(migrated.legacy_model_digest,old.legacy_model_digest);
   eq(migrated.legacy_imports,old.legacy_imports);
  }
 });
 return {scope,raws};
}
(async()=>{
 const {scope,raws}=await restoreVectors();
 if(process.argv.includes("--drift-child")){console.log("RC-013A.7.1 DRIFT_CHILD PASS");return}
 await check("public model and normalizer changes isolated from historical workspace",async()=>{
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),"rc-legacy-drift-")),tmp=path.join(temp,"checkout");
  try{
   for(const rel of ["product/RC-013B.1B","product/RC-013B.1C","product/RC-013B.1D","product/RC-013A.4","product/RC-013A.5","product/RC-013A.6","product/RC-013A.7.1","product/RC-013A.3A","portal/RC-009A","portal/RC-009B","research/navigator/RC-006A"]){
    fs.mkdirSync(path.dirname(path.join(tmp,rel)),{recursive:true});fs.cpSync(path.join(ROOT,rel),path.join(tmp,rel),{recursive:true});
   }
   const builder=path.join(tmp,"product/RC-013A.3A/build.py");
   const build=name=>spawnSync("python3",[builder,"--out",path.join(temp,name)],{encoding:"utf8",timeout:60000});
   const before=build("before");assert.equal(before.status,0,before.stdout+"\n"+before.stderr);
   const modelPath=path.join(tmp,"portal/RC-009A/model.json"),changed=JSON.parse(fs.readFileSync(modelPath,"utf8"));
   changed.tasks[0].title+=" changed public copy";fs.writeFileSync(modelPath,JSON.stringify(changed));
   for(const rel of ["portal/RC-009A/public-logic.js","portal/RC-009B/dossier.js","research/navigator/RC-006A/review-topics.js"])fs.writeFileSync(path.join(tmp,rel),"throw new Error('Public copy is not part of the frozen contract');\n");
   const child=spawnSync(process.execPath,[path.join(tmp,"product/RC-013A.7.1/test_custody.cjs"),"--drift-child"],{encoding:"utf8",timeout:60000});
   assert.equal(child.status,0,child.stdout+"\n"+child.stderr);assert(child.stdout.includes("DRIFT_CHILD PASS"));
   const after=build("after");assert.equal(after.status,0,after.stdout+"\n"+after.stderr);
   assert(fs.readFileSync(path.join(temp,"before","robotcompliance-workspace.html")).equals(fs.readFileSync(path.join(temp,"after","robotcompliance-workspace.html"))));
   fs.appendFileSync(path.join(tmp,"product/RC-013B.1D/legacy-v1/portal/RC-009A/model.json")," ");
   const invalid=build("tampered");assert.notEqual(invalid.status,0);assert(!fs.existsSync(path.join(temp,"tampered","robotcompliance-workspace.html")));
  }finally{fs.rmSync(temp,{recursive:true,force:true})}
 });
 const start=await T.validate(P.codec.parse(raws[3]),scope),ids=start.identity;
 let cfg=start.configuration;
 for(let i=2;i<=10;i++){
  const prev=cfg.revisions.at(-1);
  cfg=await C.appendRevision(cfg,ids,scope,{id:"rev-"+i,instance_id:"unit-1",observation_class:"declared_instance",previous_revision_id:prev.id,previous_digest:prev.snapshot_digest,captured_at:null,capture_ref:"Fixture declaration "+i,coverage:Object.fromEntries(C.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}])),commitments:[],source_link_ids:[]});
 }
 cfg=await C.selectRevision(cfg,ids,scope,"unit-1","rev-1");
 const expanded=await T.assemble(scope,ids,cfg,start.legacy_imports,start.ledger,start.risk,start.documentation);
 await check("historical index identifies stream successor and separate selection",async()=>{
  const old=JSON.parse(await T.exportIndex(expanded,scope,"rev-1")),head=JSON.parse(await T.exportIndex(expanded,scope,"rev-10"));
  assert.equal(old.version,"rc-technical-index-v2");assert.equal(old.revision_status.position,"superseded");assert.equal(old.revision_status.superseded_by_revision_id,"rev-2");assert.equal(old.revision_status.head_revision_id,"rev-10");assert.equal(old.revision_status.selected,true);
  assert.equal(head.revision_status.position,"head_of_stream");assert.equal(head.revision_status.superseded_by_revision_id,null);assert.equal(head.revision_status.selected,false);
  const {index_digest,...body}=old;assert.equal(index_digest,"sha256:"+sha(P.codec.encode({profile:T.INDEX_PROFILE,index:body})));
  assert.equal(old.meaning,"DOCUMENTARY_INDEX_ONLY_NOT_CONFORMITY");
 });
 await check("independent observation streams do not supersede each other",async()=>{
  const simIds=I.addInstance(ids,scope,{id:"sim-unit",name:"Fixture sim",model_id:"model-1",kind:"simulated",serial_number:null,architecture:null});
  const base=C.empty(simIds,scope),make=(id,instance_id)=>({id,instance_id,observation_class:"declared_instance",previous_revision_id:null,previous_digest:null,captured_at:null,capture_ref:"Separate subject",coverage:Object.fromEntries(C.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}])),commitments:[],source_link_ids:[]});
  let x=await C.appendRevision(base,simIds,scope,make("physical-first","unit-1"));x=await C.appendRevision(x,simIds,scope,make("sim-first","sim-unit"));
  const value=await T.assemble(scope,simIds,x,[],A.emptyLedger(),R.emptyRisk());
  assert.equal(T.revisionStatus(value,"physical-first").position,"head_of_stream");
  assert.equal(T.revisionStatus(value,"sim-first").position,"head_of_stream");
  const fixtureIds=require("../RC-013B.1B/fixture.json"),fixtureCfg=require("../RC-013B.1C/fixture.json");
  const fixture=await T.assemble(fixtureIds.scope,fixtureIds,fixtureCfg,[],A.emptyLedger(),R.emptyRisk());
  assert.equal(T.revisionStatus(fixture,"rev-001").superseded_by_revision_id,"rev-002");
  assert.equal(T.revisionStatus(fixture,"rev-003").position,"head_of_stream");
  assert.equal(T.revisionStatus(fixture,"rev-003").observation_class,"reported_observation");
 });
 const hazard=(id,revision_id,previous_id=null)=>({id,previous_id,revision_id,title:"Fixture hazard",category:"unknown",scenario:"Fixture scenario",persons:null,harm:"Unknown potential harm",legacy_ref:null,notes:null});
 const risk=R.emptyRisk();
 for(let i=1;i<=10;i++)for(let j=1;j<=30;j++)for(let k=0;k<3;k++)risk.hazards.push(hazard("h-"+i+"-"+j+"-"+k,"rev-"+i,k?"h-"+i+"-"+j+"-"+(k-1):null));
 let large;
 await check("900 hazard versions across 10 revisions retain 300 chain heads",async()=>{
  const t=Date.now();large=await T.assemble(scope,ids,cfg,[],A.emptyLedger(),risk);
  const cap=T.capacity(large),row=cap.rows.find(x=>x.kind==="hazards");
  assert.equal(row.heads,300);assert.equal(row.versions,900);assert.equal(row.head_limit,400);assert.equal(row.version_limit,1000);assert(cap.encoded_bytes<cap.byte_limit);
  assert.equal((await T.validate(large,scope)).risk.hazards.length,900);
  console.log("RC-013A.7.1 CAPACITY",JSON.stringify({heads:row.heads,versions:row.versions,encoded_bytes:cap.encoded_bytes,elapsed_ms:Date.now()-t}));
 });
 await check("chain head and history limits independently enforced",async()=>{
  const tooMany=R.emptyRisk();for(let i=0;i<401;i++)tooMany.hazards.push(hazard("head-"+i,"rev-1"));
  await reject(()=>T.assemble(scope,ids,cfg,[],A.emptyLedger(),tooMany),"RISK_HEAD_LIMIT");
  const history=R.emptyRisk();for(let i=0;i<1001;i++)history.hazards.push(hazard("history-"+i,"rev-1",i?"history-"+(i-1):null));
  await reject(()=>T.assemble(scope,ids,cfg,[],A.emptyLedger(),history),"RISK_LIMIT");
  assert.equal(large.risk.hazards.length,900);
 });
 await check("extended workspace roundtrip preserves all historical hazard versions",async()=>{
  const raw=await T.exportWorkspace(large,scope),blank=await T.empty(scope),preview=await T.previewImport(blank,scope,raw);
  const result=await T.confirmImport(blank,scope,raw,preview,"confirm");assert.equal(await T.exportWorkspace(result.workspace,scope),raw);
  assert.equal(T.capacity(result.workspace).rows.find(r=>r.kind==="hazards").versions,900);
 });
 console.log("RC-013A.7.1 NODE",JSON.stringify({status:"PASS",checks:count,golden_vectors:4,meaning:"OFFLINE_COMPATIBILITY_ACCEPTANCE_ONLY"}));
})().catch(e=>{console.error(e);process.exitCode=1});
