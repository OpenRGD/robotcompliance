"use strict";
// Recompute the B.3 bundle from its exact source, not a detached manifest or target.
const {createHash}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),T=require("../RC-013A.6/documentation.js");
const G=require("../RC-013B.3/graph.cjs"),F=require("../RC-013B.3/carry_forward.cjs");
const {parse,encode}=P.codec,copy=v=>parse(encode(v)),need=(ok,code)=>{if(!ok)throw Error(code)};
const VERSION="rc-derivation-verification-receipt-v1",PROFILE="RC_DERIVATION_BUNDLE_RECEIPT_SHA256_V1";
const hash=x=>"sha256:"+createHash("sha256").update(encode(x),"utf8").digest("hex");
async function verifyBundle(source,target,sourceGraph,targetGraph,manifest,expectedScope){
 const scope=copy(expectedScope),s=await T.validate(copy(source),scope),t=await T.validate(copy(target),scope),plan=copy(manifest);
 need(plan&&typeof plan==="object"&&!Array.isArray(plan)&&plan.version===F.VERSION&&plan.meaning===F.MEANING
 &&plan.source_configuration&&plan.target_configuration&&Array.isArray(plan.entries)&&plan.entries.length>0&&plan.entries.length<=F.MAX_SELECTION,"DERIVATION_MANIFEST_INVALID");
 const sg=await G.verifyProjection(sourceGraph,s,scope),tg=await G.verifyProjection(targetGraph,t,scope);
 const selection=plan.entries.map(e=>{
  need(e&&e.derived_from&&typeof e.derived_from.kind==="string"&&typeof e.derived_from.id==="string","DERIVATION_MANIFEST_INVALID");
  return {kind:e.derived_from.kind,id:e.derived_from.id};
 });
 const req={source_revision_id:plan.source_configuration.id,target_revision_id:plan.target_configuration.id,selection,reason:plan.reason};
 const confirmed=await F.confirmCarryForward(s,scope,req,plan,"confirm");
 need(confirmed.status==="confirmed_candidate"&&encode(confirmed.derivation_manifest)===encode(plan),"DERIVATION_RECOMPUTATION_MISMATCH");
 need(encode(confirmed.workspace)===encode(t),"DERIVATION_TARGET_MISMATCH");
 need(plan.source_graph_digest===sg.graph_digest&&plan.target_graph_digest===tg.graph_digest,"DERIVATION_GRAPH_MISMATCH");
 const body={version:VERSION,meaning:"RECOMPUTED_DERIVATION_BUNDLE_ONLY",scope,
 source_workspace_digest:s.snapshot_digest,target_workspace_digest:t.snapshot_digest,source_graph_digest:sg.graph_digest,target_graph_digest:tg.graph_digest,
 plan_digest:plan.plan_digest,derived_records:plan.entries.length,consistency_state:"recomputed_match",custody_state:"not_established",
 operator_authority:"not_evaluated",review_state:"not_evaluated"};
 return {...body,receipt_digest:hash({profile:PROFILE,receipt:body})};
}
module.exports=Object.freeze({VERSION,PROFILE,verifyBundle});
