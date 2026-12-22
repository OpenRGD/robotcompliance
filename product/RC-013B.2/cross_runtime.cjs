"use strict";
// Independent canonical/digest reproduction using the existing JS codec and actual B.1 validators.
// Not a second full implementation of JSON Schema validation.
const assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),{parse,encode}=P.codec;
const {fromB1,read}=require("./context.cjs");
const I=require("../RC-013B.1B/fixture.json"),C=require("../RC-013B.1C/fixture.json");
const PROFILE="RC_EVIDENCE_RECORD_SHA256_V1",scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
const hash=s=>"sha256:"+createHash("sha256").update(s,"utf8").digest("hex");
(async()=>{
 const receipt=read(process.argv[2]),ctx=await fromB1(I,C,scope);
 assert.equal(receipt.version,"rc-evidence-vector-receipt-v1");
 assert.equal(receipt.status,"PASS");assert.equal(receipt.vectors.length,6);
 assert.equal(encode(receipt.scope),encode(scope));
 const records=receipt.vectors.map(v=>{
  const r=parse(v.canonical);assert.equal(encode(r),v.canonical);
  const {record_digest,...body}=r;
  assert.equal(record_digest,v.record_digest);
  assert.equal(record_digest,hash(encode({profile:PROFILE,record:body})));
  assert.equal(encode(r.scope),encode(scope));
  const rev=ctx.revisions.find(x=>x.id===r.subject.configuration_revision_id);
  assert(rev);assert.equal(rev.instance_id,r.subject.instance_id);
  assert.equal(rev.snapshot_digest,r.subject.configuration_digest);
  assert(r.observation.class==="assertion"||r.observation.class===rev.observation_class);
  return r;
 });
 assert.equal(records[5].revision,2);assert.equal(records[5].evidence_id,records[0].evidence_id);
 assert.equal(records[5].previous_revision_digest,records[0].record_digest);
 await assert.rejects(()=>fromB1(I,C,{...scope,project_id:"foreign-project"}),/SCOPE_MISMATCH/);
 const corrupted=JSON.parse(JSON.stringify(C));corrupted.revisions[0].snapshot_digest="sha256:"+"0".repeat(64);
 await assert.rejects(()=>fromB1(I,corrupted,scope));
 console.log("RC-013B.2 CROSS_RUNTIME",JSON.stringify({status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",vectors:records.length,canonical_bytes:"identical",context_negative_cases:2,digests:records.map(r=>r.record_digest)}));
})().catch(e=>{console.error(e);process.exitCode=1});
