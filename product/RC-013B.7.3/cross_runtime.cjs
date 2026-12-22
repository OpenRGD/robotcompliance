"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),{createHash,createPublicKey,verify}=require("node:crypto");
const P=require("../RC-013B.1D/portable.js"),{encode,parse}=P.codec;
const sha=b=>"sha256:"+createHash("sha256").update(b).digest("hex");
try{
 const file=process.argv[2];if(!file)throw Error("VECTOR_FILE_REQUIRED");
 const v=JSON.parse(fs.readFileSync(file,"utf8"));
 assert.equal(v.version,"rc-consumer-conformance-v1");assert.equal(v.profiles.length,28);
 for(const p of v.profiles){
  assert.equal(encode(parse(p.preimage_utf8)),p.preimage_utf8);
  const digest=sha(Buffer.from(p.preimage_utf8,"utf8"));assert.equal(digest,p.sha256);
  assert.equal(p.result,p.transform==="sha256"?digest:p.transform+digest.slice(7,63));
 }
 for(const p of v.raw_byte_vectors)assert.equal(sha(Buffer.from(p.bytes_hex,"hex")),p.digest);
 const s=v.signature;assert.equal(encode(parse(s.message_utf8)),s.message_utf8);
 const k=createPublicKey({key:Buffer.from(s.public_key_spki_hex,"hex"),format:"der",type:"spki"}),sig=Buffer.from(s.signature_hex,"hex");
 assert(verify(null,Buffer.from(s.message_utf8,"utf8"),k,sig));
 assert(!verify(null,Buffer.from(s.message_utf8+"!","utf8"),k,sig));
 for(const c of v.canonical_cases)assert.equal(encode(parse(c.input)),c.canonical);
 for(const c of v.negative_cases)assert.throws(()=>parse(c.input));
 console.log("RC-013B.7.3 CROSS_RUNTIME",JSON.stringify({status:"PASS",profiles:v.profiles.length,signature_vectors:1,raw_byte_vectors:v.raw_byte_vectors.length,
  canonical_cases:v.canonical_cases.length,negative_cases:v.negative_cases.length,meaning:"FIRST_PARTY_CONFORMANCE_ONLY"}));
}catch(e){console.error(e);process.exitCode=1}
