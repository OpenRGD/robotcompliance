"use strict";
// Reproduce the Python vectors in Node, independently from the bridge protocol.
const assert=require("node:assert/strict"),fs=require("node:fs"),{createHash,createPublicKey,verify}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),{parse,encode}=P.codec,{fromB1,read}=require("../RC-013B.2/context.cjs");
const I=require("../RC-013B.1B/fixture.json"),C=require("../RC-013B.1C/fixture.json");
const hashBytes=b=>"sha256:"+createHash("sha256").update(b).digest("hex");
const hash=v=>hashBytes(Buffer.from(encode(v),"utf8"));
(async()=>{
 const path=process.argv[2];if(!path)throw Error("VECTOR_FILE_REQUIRED");
 const v=read(path,65536),scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
 assert.equal(encode(v),fs.readFileSync(path,"utf8"));
 assert.equal(v.version,"rc-provenance-synthetic-vectors-v1");assert.equal(v.status,"PASS");
 assert.equal(encode(v.context),encode(await fromB1(I,C,scope)));
 const {policy_digest,...policy}=v.policy;
 assert.equal(policy_digest,hash({profile:"RC_PROVENANCE_POLICY_SHA256_V1",policy}));
 assert.equal(policy_digest,v.policy_pin);
 const admitted=v.policy.keys[0],der=Buffer.from(admitted.public_key_spki_hex,"hex");
 assert.equal(admitted.key_id,hashBytes(der));
 const key=createPublicKey({key:der,format:"der",type:"spki"});assert.equal(key.asymmetricKeyType,"ed25519");
 let prev=null;
 for(const [i,pair] of v.pairs.entries()){
  const {record,attestation}=pair,{record_digest,...body}=record;
  assert.equal(record_digest,hash({profile:"RC_EVIDENCE_RECORD_SHA256_V1",record:body}));
  const {attestation_digest,...signed}=attestation,{signature_hex,...statement}=signed;
  assert.equal(attestation_digest,hash({profile:"RC_EVIDENCE_ATTESTATION_SHA256_V1",attestation:signed}));
  assert.equal(attestation.record_digest,record_digest);assert.equal(attestation.sequence,i+1);assert.equal(attestation.previous_attestation_digest,prev);
  assert.equal(attestation.key_id,admitted.key_id);
  const msg=Buffer.from(encode({profile:"RC_EVIDENCE_ATTESTATION_ED25519_V1",attestation:statement}),"utf8");
  assert(verify(null,msg,key,Buffer.from(signature_hex,"hex")));
  const altered={...statement,record_digest:"sha256:"+"0".repeat(64)};
  assert(!verify(null,Buffer.from(encode({profile:"RC_EVIDENCE_ATTESTATION_ED25519_V1",attestation:altered})),key,Buffer.from(signature_hex,"hex")));
  prev=attestation_digest;
 }
 const [ok,bad,missing]=v.receipts;
 assert.equal(ok.raw_source.observed_digest,hashBytes(Buffer.from(v.raw_source_hex,"hex")));
 assert.equal(ok.artifact.observed_digest,hashBytes(Buffer.from(v.artifact_hex,"hex")));
 assert.equal(bad.raw_source.observed_digest,hashBytes(Buffer.from(v.wrong_source_hex,"hex")));
 assert.equal(ok.raw_source.state,"matched_reported_commitment");assert.equal(bad.raw_source.state,"mismatch");
 assert.equal(bad.signature_state,"valid");assert.equal(missing.artifact.observed_digest,null);
 for(const r of v.receipts){
  const {receipt_digest,...body}=r;
  assert.equal(receipt_digest,hash({profile:"RC_PROVENANCE_RECEIPT_SHA256_V1",receipt:body}));
  assert.equal(r.context_digest,hash({profile:"RC_PROVENANCE_CONTEXT_SHA256_V1",context:v.context}));
  assert.equal(r.review_state,"not_evaluated");assert.equal(r.freshness_state,"unknown");
 }
 const {result_digest,...result}=v.sequence;
 assert.equal(result_digest,hash({profile:"RC_ATTESTATION_SEQUENCE_RESULT_SHA256_V1",result}));
 assert.equal(result.state,"append_candidate");assert.equal(result.head_attestation_digest,v.pairs[0].attestation.attestation_digest);
 console.log("RC-013B.4 CROSS_RUNTIME",JSON.stringify({status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",
 signed_records:v.pairs.length,signature_negative_cases:v.pairs.length,verification_receipts:v.receipts.length,sequence_results:1,canonical_bytes:"identical",policy_digest}));
})().catch(e=>{console.error(e);process.exitCode=1});
