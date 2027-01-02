"use strict";
// Append an explicit documentary simulation configuration to an EXISTING v4
// workspace. Reuse its model and physical instance; no identity inference.
const fs=require("node:fs");
const T=require("../RC-013A.6/documentation.js");
const I=require("../RC-013B.1B/identity.js");
const C=require("../RC-013B.1C/configuration.js");
const {parse,encode}=require("../RC-013B.1D/portable.js").codec;
const assert=(ok,code)=>{if(!ok)throw Error(code)};
const same=(a,b)=>encode(a)===encode(b);
const ID=/^[a-z0-9][a-z0-9_-]{0,63}$/;
const DIGEST=/^sha256:[0-9a-f]{64}$/;
const fields=["scope","workspace_digest","model_id","physical_instance_id","physical_link","simulation_instance_id","simulation_link_id",
              "generation","experiment_id","revision_id","pins"];
const pinNames=["report","runner","manifest","workcell","custody"];
function exact(obj,keys){
 return obj&&typeof obj==="object"&&!Array.isArray(obj)&&same(Object.keys(obj).sort(),[...keys].sort());
}
async function stage(raw,expected){
 assert(exact(expected,fields),"LAB_SELECTION_INVALID");
 for(const k of ["model_id","physical_instance_id","simulation_instance_id","simulation_link_id","generation","revision_id"])
  assert(typeof expected[k]==="string"&&ID.test(expected[k]),"LAB_SELECTION_INVALID");
 assert(expected.simulation_instance_id!==expected.physical_instance_id,"LAB_SIMULATION_PHYSICAL_ALIAS");
 assert(typeof expected.workspace_digest==="string"&&DIGEST.test(expected.workspace_digest),"LAB_WORKSPACE_PIN_INVALID");
 assert(typeof expected.experiment_id==="string"&&/^S2R-01B\.5-workcell$/.test(expected.experiment_id),"LAB_EXPERIMENT_INVALID");
 assert(exact(expected.pins,pinNames)&&pinNames.every(k=>typeof expected.pins[k]==="string"&&DIGEST.test(expected.pins[k])),"LAB_PINS_INVALID");
 const scope=expected.scope,w=await T.validate(raw,scope);
 assert(w.snapshot_digest===expected.workspace_digest,"LAB_WORKSPACE_PIN_MISMATCH");
 assert(w.legacy_imports.length===0,"LAB_LEGACY_WORKSPACE_UNSUPPORTED");
 const physical=w.identity.instances.find(r=>r.id===expected.physical_instance_id);
 assert(physical&&physical.kind==="physical"&&physical.model_id===expected.model_id,"LAB_EXISTING_PHYSICAL_MODEL_MISMATCH");
 const oldLink=w.identity.links.find(l=>l.id===expected.physical_link?.id);
 assert(oldLink&&same(oldLink,expected.physical_link)&&oldLink.target_kind==="instance"&&
        oldLink.target_id===physical.id&&oldLink.source.subject_kind==="instance"&&
        ["console","openrgd"].includes(oldLink.source.kind),"LAB_EXISTING_SOURCE_LINK_MISMATCH");
 let ids=w.identity,cfg=w.configuration;
 const source={kind:"simulator",namespace:"openrgd-s2r-workcell",generation:expected.generation,
               local_id:expected.experiment_id,subject_kind:"simulated_instance",source_revision:expected.pins.manifest,
               provenance_ref:expected.pins.custody};
 const desired={id:expected.simulation_link_id,target_kind:"instance",target_id:expected.simulation_instance_id,
                source,state:"declared_unverified"};
 const current=ids.instances.find(r=>r.id===expected.simulation_instance_id);
 const sameSource=ids.links.find(l=>l.source.kind===source.kind&&l.source.namespace===source.namespace&&
      l.source.generation===source.generation&&l.source.local_id===source.local_id&&l.source.subject_kind===source.subject_kind);
 if(sameSource)assert(same(sameSource,desired),"LAB_EXISTING_SIM_SOURCE_CONFLICT");
 if(current){
  assert(current.kind==="simulated"&&current.model_id===expected.model_id,"LAB_SIMULATED_MODEL_MISMATCH");
 }else{
  assert(!sameSource,"LAB_SIMULATED_INSTANCE_MISSING");
  ids=I.addInstance(ids,scope,{id:expected.simulation_instance_id,name:"SO-101 Workcell simulation",
             model_id:expected.model_id,kind:"simulated",serial_number:null,architecture:null});
 }
 if(!sameSource){
  assert(!ids.links.some(l=>l.id===desired.id),"LAB_SOURCE_LINK_ID_CONFLICT");
  const {state,...input}=desired;
  ids=I.linkSource(ids,scope,input);
 }
 const commitments=pinNames.map(k=>({kind:k==="custody"?"source_receipt_sha256":"artifact_sha256",
       reference:"S2R-01B.5/"+k,digest:expected.pins[k],source_link_id:desired.id}));
 const unknown={state:"not_collected",entries:[]};
 const coverage={hardware:unknown,software:unknown,firmware:unknown,parameters:unknown,
  bindings_calibration:unknown,context_sources:{state:"partial",entries:[
   {key:"experiment",value:expected.experiment_id,source_link_id:desired.id},
   {key:"physical_equivalence",value:"not established",source_link_id:desired.id}]}};
 const capture_ref="S2R-01B.5/"+expected.pins.report;
 // Reuse an identical existing revision; never overwrite or silently rebase.
 const existing=cfg.revisions.find(r=>r.id===expected.revision_id);
 if(existing){
  assert(existing.instance_id===desired.target_id&&existing.observation_class==="simulation"&&
         existing.capture_ref===capture_ref&&same(existing.commitments,commitments)&&
         same(existing.source_refs,[desired])&&same(existing.coverage,coverage),"LAB_EXISTING_REVISION_CONFLICT");
 }else{
  const prev=cfg.revisions.filter(r=>r.instance_id===desired.target_id&&r.observation_class==="simulation").at(-1);
  cfg=await C.appendRevision(cfg,ids,scope,{id:expected.revision_id,instance_id:desired.target_id,
     observation_class:"simulation",previous_revision_id:prev?.id??null,previous_digest:prev?.snapshot_digest??null,
     captured_at:null,capture_ref,coverage,commitments,source_link_ids:[desired.id]});
 }
 const result=await T.assemble(scope,ids,cfg,w.legacy_imports,w.ledger,w.risk,w.documentation);
 assert(same(result.identity.models,w.identity.models)&&same(result.identity.instances.slice(0,w.identity.instances.length),w.identity.instances)&&
        same(result.identity.links.slice(0,w.identity.links.length),w.identity.links)&&
        same(result.configuration.revisions.slice(0,w.configuration.revisions.length),w.configuration.revisions)&&
        same(result.configuration.selections,w.configuration.selections)&&same(result.ledger,w.ledger)&&
        same(result.risk,w.risk)&&same(result.documentation,w.documentation),"LAB_EXISTING_WORKSPACE_MUTATED");
 const rev=result.configuration.revisions.find(r=>r.id===expected.revision_id);
 return {workspace:result,request:{instance_id:rev.instance_id,configuration_revision_id:rev.id,
          configuration_digest:rev.snapshot_digest,workspace_digest:result.snapshot_digest},
         source_link:desired,meaning:"LOCAL_DOCUMENTARY_BINDING_CANDIDATE_ONLY"};
}
module.exports={stage};
if(require.main===module){
 (async()=>{
  const [workspace,selection,out]=process.argv.slice(2);
  assert(workspace&&selection&&out,"EXISTING_WORKSPACE_SELECTION_OUTPUT_REQUIRED");
  const result=await stage(parse(fs.readFileSync(workspace,"utf8")),parse(fs.readFileSync(selection,"utf8")));
  fs.writeFileSync(out,encode(result),{flag:"wx"});
 })().catch(e=>{console.error(e.message);process.exitCode=1});
}
