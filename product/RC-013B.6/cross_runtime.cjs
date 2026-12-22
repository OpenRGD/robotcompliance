"use strict";
// Cross-runtime reproduction of actual SDK vectors using Node crypto and existing B.1/B.5 source view.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),{createHash,createPublicKey,verify}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),{encode}=P.codec,{read}=require("../RC-013B.2/context.cjs");
const {projectView}=require("../RC-013B.5/source_view.cjs");
const hashBytes=b=>"sha256:"+createHash("sha256").update(b).digest("hex");
const hash=v=>hashBytes(Buffer.from(encode(v),"utf8")),eq=(a,b)=>assert.equal(encode(a),encode(b));
const SCOPE={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
function committed(profile,field,digestField,value){
 const {[digestField]:digest,...body}=value;
 assert.equal(digest,hash({profile,[field]:body}));return digest;
}
(async()=>{
 const [b5,out]=process.argv.slice(2);if(!b5||!out)throw Error("VECTOR_DIRS_REQUIRED");
 const workspace=read(path.join(b5,"adapter-workspace.json")),request=read(path.join(b5,"signed-request.json"));
 const view=await projectView(workspace,SCOPE,request),sources=[];
 for(const name of ["vendor","native"]){
  const filename=path.join(out,name+"-vector.json"),v=read(filename),{descriptor,batch,exchange_receipt:receipt,passport}=v;
  assert.equal(encode(v),fs.readFileSync(filename,"utf8"));
  assert.equal(v.descriptor_pin,committed("RC_ADAPTER_DESCRIPTOR_SHA256_V1","descriptor","descriptor_digest",descriptor));
  assert.equal(batch.descriptor_digest,v.descriptor_pin);
  assert.equal(receipt.batch_digest,committed("RC_ADAPTER_EXCHANGE_BATCH_SHA256_V1","batch","batch_digest",batch));
  committed("RC_ADAPTER_EXCHANGE_RECEIPT_SHA256_V1","receipt","receipt_digest",receipt);
  committed("RC_ROBOT_DIGITAL_PASSPORT_SHA256_V1","passport","passport_digest",passport);
  assert.equal(batch.items.length,2);eq(batch.scope,SCOPE);eq(batch.subject,view.subject);eq(passport.inventory,view.inventory);
  eq(passport.identity,view.identity);eq(passport.configuration,view.configuration);
  assert.equal(receipt.context_digest,hash({profile:"RC_PROVENANCE_CONTEXT_SHA256_V1",context:view.context}));
  assert.equal(receipt.intake_state,"not_admitted");assert.equal(receipt.sequence_state,"not_evaluated");
  assert.equal(passport.review_state,"not_evaluated");
  const external=passport.evidence.filter(e=>e.origin==="unassociated_exchange_candidate");assert.equal(external.length,2);
  let key=null,previousRecord=null,previousAttestation=null;
  if(name==="native"){
   assert.equal(v.policy_pin,committed("RC_PROVENANCE_POLICY_SHA256_V1","policy","policy_digest",v.policy));
   const admitted=v.policy.keys[0],der=Buffer.from(admitted.public_key_spki_hex,"hex");
   assert.equal(admitted.key_id,hashBytes(der));
   key=createPublicKey({key:der,format:"der",type:"spki"});assert.equal(key.asymmetricKeyType,"ed25519");
  }else{assert.equal(v.policy,null);assert.equal(v.policy_pin,null)}
  for(const [i,item] of batch.items.entries()){
   const r=item.record,src=r.source,payload=v.payloads[r.record_digest];
   committed("RC_EVIDENCE_RECORD_SHA256_V1","record","record_digest",r);
   const id="ad-"+hash({profile:"RC_ADAPTER_EVIDENCE_ID_SHA256_V1",identity:{scope:SCOPE,subject:view.subject,
     source:{kind:src.kind,namespace:src.namespace,generation:src.generation,producer_id:src.producer_id},record_id:src.record_id}}).slice(7,63);
   assert.equal(id,r.evidence_id);assert.equal(r.revision,i+1);assert.equal(r.previous_revision_digest,previousRecord);
   previousRecord=r.record_digest;
   const verification=receipt.records[i].verification;
   assert.equal(receipt.records[i].record_digest,r.record_digest);
   committed("RC_PROVENANCE_RECEIPT_SHA256_V1","receipt","receipt_digest",verification);
   const raw=Buffer.from(payload.raw_source_bytes,"hex");assert.equal(src.raw_commitment.digest,hashBytes(raw));
   assert.equal(src.raw_commitment.byte_length,raw.length);assert.equal(verification.raw_source.state,"matched_reported_commitment");
   assert.equal(verification.raw_source.observed_digest,hashBytes(raw));assert.equal(verification.review_state,"not_evaluated");
   if(name==="vendor"){
    assert.equal(item.attestation,null);assert.equal(verification.provenance_state,"not_established");
    assert.equal(verification.artifact.state,"not_supplied");
    assert(raw.equals(fs.readFileSync(path.join(__dirname,"examples","vendor-report-r"+(i+1)+".json"))));
   }else{
    const a=item.attestation;committed("RC_EVIDENCE_ATTESTATION_SHA256_V1","attestation","attestation_digest",a);
    const {attestation_digest,signature_hex,...statement}=a;
    assert.equal(statement.previous_attestation_digest,previousAttestation);assert.equal(statement.sequence,i+1);
    assert.equal(statement.record_digest,r.record_digest);assert.equal(statement.key_id,v.policy.keys[0].key_id);
    assert(verify(null,Buffer.from(encode({profile:"RC_EVIDENCE_ATTESTATION_ED25519_V1",attestation:statement})),key,Buffer.from(signature_hex,"hex")));
    previousAttestation=attestation_digest;
    const artifact=Buffer.from(payload.artifact_bytes,"hex");
    assert.equal(r.artifact.reported_commitment.digest,hashBytes(artifact));
    assert.equal(verification.artifact.state,"matched_reported_commitment");assert.equal(verification.provenance_state,"local_policy_match");
   }
   const e=external.find(x=>x.record_digest===r.record_digest);assert(e);assert.equal(e.source_record_id,null);eq(e.verification,verification);
  }
  sources.push({name,records:batch.items.length,batch_digest:batch.batch_digest,receipt_digest:receipt.receipt_digest,passport_digest:passport.passport_digest});
 }
 const result={status:"PASS",meaning:"SYNTHETIC_OFFLINE_DOCUMENTARY_ACCEPTANCE_ONLY",canonical_bytes:"identical",sources,signed_records:2};
 fs.writeFileSync(path.join(out,"node-receipt.json"),encode(result),{flag:"wx"});
 console.log("RC-013B.6 CROSS_RUNTIME",JSON.stringify(result));
})().catch(e=>{console.error(e);process.exitCode=1});
