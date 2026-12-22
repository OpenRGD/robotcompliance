"use strict";
// Reproduce the actual Python passport bytes and source commitments in Node.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),{createHash,createPublicKey,verify}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),{parse,encode}=P.codec,{read}=require("../RC-013B.2/context.cjs");
const {projectView}=require("./source_view.cjs");
const hashBytes=b=>"sha256:"+createHash("sha256").update(b).digest("hex");
const hash=v=>hashBytes(Buffer.from(encode(v),"utf8")),eq=(a,b)=>assert.equal(encode(a),encode(b));
const SA={organization_id:"fixture-org-a",project_id:"fixture-project-a"},SB={organization_id:"fixture-org-legacy",project_id:"fixture-project-legacy"};
(async()=>{
 const [b3,b4,dir]=process.argv.slice(2);if(!b3||!b4||!dir)throw Error("VECTOR_DIRECTORIES_REQUIRED");
 const vectors=read(path.join(b4,"vectors.json")),summary=[];
 for(const [name,workspacePath,scope] of [
  ["historical",path.join(b3,"source-workspace.json"),SB],["derived",path.join(b3,"target-workspace.json"),SB],
  ["signed",path.join(dir,"adapter-workspace.json"),SA]]){
  const filename=path.join(dir,name+"-passport.json"),m=read(filename),request=read(path.join(dir,name+"-request.json"));
  assert.equal(encode(m),fs.readFileSync(filename,"utf8"));
  const {passport_digest,...body}=m;
  assert.equal(passport_digest,hash({profile:"RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1",passport:body}));
  assert.equal(m.passport_id,hash({profile:"RC_PASSPORT_LOCAL_ID_SHA256_V1",identity:{scope,instance_id:request.instance_id}}));
  const view=await projectView(read(workspacePath),scope,request);
  eq(m.scope,scope);eq(m.subject,view.subject);eq(m.identity,view.identity);eq(m.configuration,view.configuration);eq(m.inventory,view.inventory);
  const policyDigest=name==="signed"?vectors.policy_pin:null;
  eq(m.source,{...view.source,context_digest:hash({profile:"RC_PROVENANCE_CONTEXT_SHA256_V1",context:view.context}),verification_policy_digest:policyDigest});
  assert.equal(m.review_state,"not_evaluated");assert.equal(m.freshness_state,"unknown");assert.equal(m.completeness_state,"not_evaluated");
  const local=m.evidence.filter(e=>e.origin==="workspace_projection"),external=m.evidence.filter(e=>e.origin==="unassociated_exchange_candidate");
  assert.equal(local.length,view.evidence.length);
  for(const entry of local){
   const source=view.evidence.find(x=>x.source_record_id===entry.source_record_id);assert(source);
   const r=source.record;
   eq([entry.evidence_id,entry.revision,entry.previous_revision_digest,entry.record_digest,entry.record_position,entry.source_kind,entry.observation_class,entry.collection_state],
      [r.evidence_id,r.revision,r.previous_revision_digest,r.record_digest,source.record_position,r.source.kind,r.observation.class,r.collection_state]);
   assert.equal(entry.verification.provenance_state,"not_established");
   assert.equal(entry.verification.artifact.state,"not_supplied");
  }
  assert.equal(external.length,name==="signed"?2:0);
  if(name==="signed"){
   const {policy_digest,...policy}=vectors.policy;
   assert.equal(policy_digest,hash({profile:"RC_PROVENANCE_POLICY_SHA256_V1",policy}));
   const admitted=vectors.policy.keys[0],der=Buffer.from(admitted.public_key_spki_hex,"hex"),key=createPublicKey({key:der,format:"der",type:"spki"});
   assert.equal(admitted.key_id,hashBytes(der));
   for(const [i,e] of external.entries()){
    const pair=vectors.pairs[i],r=pair.record,a=pair.attestation,v=e.verification;
    const {record_digest,...recordBody}=r,{attestation_digest,...signed}=a,{signature_hex,...statement}=signed;
    assert.equal(record_digest,hash({profile:"RC_EVIDENCE_RECORD_SHA256_V1",record:recordBody}));
    assert.equal(attestation_digest,hash({profile:"RC_EVIDENCE_ATTESTATION_SHA256_V1",attestation:signed}));
    assert(verify(null,Buffer.from(encode({profile:"RC_EVIDENCE_ATTESTATION_ED25519_V1",attestation:statement})),key,Buffer.from(signature_hex,"hex")));
    assert.equal(e.source_record_id,null);assert.equal(e.record_digest,r.record_digest);assert.equal(v.attestation_digest,a.attestation_digest);
    assert.equal(v.policy_digest,policyDigest);assert.equal(v.signature_state,"valid");assert.equal(v.provenance_state,"local_policy_match");
    assert.equal(v.raw_source.observed_digest,hashBytes(Buffer.from(i===0?vectors.raw_source_hex:vectors.wrong_source_hex,"hex")));
    assert.equal(v.raw_source.state,i===0?"matched_reported_commitment":"mismatch");
    assert.equal(v.artifact.state,i===0?"matched_reported_commitment":"not_supplied");
    assert.equal(v.artifact.observed_digest,i===0?hashBytes(Buffer.from(vectors.artifact_hex,"hex")):null);
   }
  }
  for(const e of m.evidence){
   const {receipt_digest,...receipt}=e.verification;
   assert.equal(receipt_digest,hash({profile:"RC_PROVENANCE_RECEIPT_SHA256_V1",receipt}));
   assert.equal(receipt.record_digest,e.record_digest);eq(receipt.scope,scope);
   assert.equal(receipt.context_digest,m.source.context_digest);assert.equal(receipt.review_state,"not_evaluated");
  }
  summary.push({name,passport_digest,evidence:m.evidence.length,nodes:m.inventory.nodes.length,edges:m.inventory.edges.length});
 }
 const receipt={status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",canonical_bytes:"identical",passports:summary,signed_records:2};
 fs.writeFileSync(path.join(dir,"node-receipt.json"),encode(receipt),{flag:"wx"});
 console.log("RC-013B.5 CROSS_RUNTIME",JSON.stringify(receipt));
})().catch(e=>{console.error(e);process.exitCode=1});
