"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),I=require("../RC-013B.1B/identity.js"),T=require("../RC-013A.6/documentation.js"),G=require("../RC-013B.3/graph.cjs");
const {read}=require("../RC-013B.2/context.cjs"),D=require("./derivation.cjs"),{parse,encode}=P.codec;
const copy=x=>parse(encode(x)),hash=x=>"sha256:"+createHash("sha256").update(encode(x),"utf8").digest("hex");
const checks=[];async function check(name,fn){await fn();checks.push(name);console.log("PASS",name)}
(async()=>{
 const [dir,out]=process.argv.slice(2);if(!dir||!out)throw Error("B3_VECTOR_DIR_AND_FRESH_OUTPUT_REQUIRED");
 const [s,t,sg,tg,plan]=["source-workspace.json","target-workspace.json","source-graph.json","target-graph.json","derivation-manifest.json"].map(f=>read(path.join(dir,f)));
 const scope={organization_id:"fixture-org-legacy",project_id:"fixture-project-legacy"};
 const args=[s,t,sg,tg,plan,scope],receipt=await D.verifyBundle(...args);
 await check("exact complete B.3 bundle is reproducible",async()=>{
  assert.equal(receipt.derived_records,5);assert.equal(receipt.plan_digest,plan.plan_digest);assert.equal(receipt.consistency_state,"recomputed_match");
  assert.equal(receipt.custody_state,"not_established");assert.equal(receipt.operator_authority,"not_evaluated");
  assert.equal(encode(receipt),encode(await D.verifyBundle(...args)));
  const {receipt_digest,...body}=receipt;assert.equal(receipt_digest,hash({profile:D.PROFILE,receipt:body}));
 });
 await check("detached or missing manifest rejected",async()=>assert.rejects(()=>D.verifyBundle(s,t,sg,tg,null,scope),/DERIVATION_MANIFEST_INVALID/));
 await check("changed scope rejected",async()=>assert.rejects(()=>D.verifyBundle(s,t,sg,tg,plan,{...scope,project_id:"foreign"}),/SCOPE_MISMATCH/));
 await check("rehashed forged manifest rejected",async()=>{
  const changed=copy(plan);changed.entries[0].review_disposition="ACCEPTED";const {plan_digest,...body}=changed;
  changed.plan_digest=hash({profile:"RC_DOCUMENTARY_DERIVATION_SHA256_V1",plan:body});
  await assert.rejects(()=>D.verifyBundle(s,t,sg,tg,changed,scope),/DERIVATION_PREVIEW_MISMATCH/);
 });
 await check("rehashed incomplete graph rejected",async()=>{
  const changed=copy(tg);changed.edges.pop();const {graph_digest,...body}=changed;changed.graph_digest=hash({profile:G.PROFILE,graph:body});
  await assert.rejects(()=>D.verifyBundle(s,t,sg,changed,plan,scope),/GRAPH_PROJECTION_MISMATCH/);
 });
 await check("valid but different target workspace cannot replace staged result",async()=>{
  const ids=I.renameSubject(t.identity,scope,"instance","unit-2","Other synthetic name");
  const changed=await T.assemble(scope,ids,t.configuration,t.legacy_imports,t.ledger,t.risk,t.documentation);
  const changedGraph=await G.project(changed,scope);
  await assert.rejects(()=>D.verifyBundle(s,changed,sg,changedGraph,plan,scope),/DERIVATION_TARGET_MISMATCH/);
 });
 const report={status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",checks,receipt};
 fs.writeFileSync(out,encode(report),{flag:"wx"});console.log("RC-013B.4 DERIVATION",JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
