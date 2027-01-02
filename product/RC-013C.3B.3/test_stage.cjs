"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict");
const {stage}=require("./stage_simulation.cjs");
const T=require("../RC-013A.6/documentation.js");
const {parse,encode}=require("../RC-013B.1D/portable.js").codec;
const same=(a,b)=>assert.equal(encode(a),encode(b));
(async()=>{
 const file=process.argv[2];if(!file)throw Error("WORKSPACE_FIXTURE_REQUIRED");
 const raw=parse(fs.readFileSync(file,"utf8"));
 const scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
 const w=await T.validate(raw,scope);
 const physical=w.identity.instances.find(x=>x.id==="unit-001");
 const expected={scope,workspace_digest:w.snapshot_digest,model_id:physical.model_id,
  physical_instance_id:physical.id,physical_link:w.identity.links.find(x=>x.id==="link-002"),
  simulation_instance_id:"simulation-existing-model",simulation_link_id:"simulation-workcell-link",
  generation:"fixture-run",experiment_id:"S2R-01B.5-workcell",revision_id:"simulation-workcell-revision",
  pins:Object.fromEntries(["report","runner","manifest","workcell","custody"].map((k,i)=>[k,"sha256:"+String(i+1).repeat(64)]))};
 const a=await stage(w,expected);
 assert.equal(a.workspace.identity.models.length,w.identity.models.length);
 assert.equal(a.workspace.identity.instances.length,w.identity.instances.length+1);
 same(a.workspace.configuration.selections,w.configuration.selections);
 same(a.workspace.ledger,w.ledger);same(a.workspace.risk,w.risk);same(a.workspace.documentation,w.documentation);
 assert.equal(a.request.instance_id,expected.simulation_instance_id);
 assert.equal(a.workspace.configuration.revisions.at(-1).observation_class,"simulation");
 const again=await stage(a.workspace,{...expected,workspace_digest:a.workspace.snapshot_digest});
 same(a,again);
 const old=encode(w);
 for(const [changes,pattern] of [
   [{workspace_digest:"sha256:"+"0".repeat(64)},/LAB_WORKSPACE_PIN_MISMATCH/],
   [{physical_instance_id:"unit-002"},/LAB_EXISTING_SOURCE_LINK_MISMATCH/],
   [{model_id:"model-002"},/LAB_EXISTING_PHYSICAL_MODEL_MISMATCH/],
   [{simulation_instance_id:"unit-001"},/LAB_SIMULATION_PHYSICAL_ALIAS/],
   [{physical_link:{...expected.physical_link,source:{...expected.physical_link.source,namespace:"other"}}},/LAB_EXISTING_SOURCE_LINK_MISMATCH/],
   [{pins:{...expected.pins,report:"invalid"}},/LAB_PINS_INVALID/]
 ])await assert.rejects(()=>stage(w,{...expected,...changes}),pattern);
 await assert.rejects(()=>stage(a.workspace,{...expected,workspace_digest:a.workspace.snapshot_digest,
    simulation_instance_id:"different-instance"}),/LAB_EXISTING_SIM_SOURCE_CONFLICT/);
 await assert.rejects(()=>stage(a.workspace,{...expected,workspace_digest:a.workspace.snapshot_digest,
    pins:{...expected.pins,report:"sha256:"+"f".repeat(64)}}),/LAB_EXISTING_REVISION_CONFLICT/);
 assert.equal(encode(w),old);
 console.log("RC-013C.3B.3 WORKSPACE",JSON.stringify({status:"PASS",meaning:"SYNTHETIC_EXISTING_WORKSPACE_REUSE_ONLY",cases:10,
    existing_models_unchanged:true,existing_physical_instances_unchanged:true,existing_selections_unchanged:true,
    actual_host_binding:"NOT_EXECUTED"}));
})().catch(e=>{console.error(e);process.exitCode=1});
