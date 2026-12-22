"use strict";
// Standalone synthetic vendor producer. No OpenRGD, RobotCompliance or SDK imports.
// Fixed local fixture input only; this is not a general untrusted vendor JSON parser.
const fs=require("node:fs"),path=require("node:path"),{createHash}=require("node:crypto");
const need=(ok,code)=>{if(!ok)throw Error(code)};
const hashBytes=b=>"sha256:"+createHash("sha256").update(b).digest("hex");
function canonical(v){
 if(v===null||typeof v==="boolean"||typeof v==="string")return JSON.stringify(v);
 if(typeof v==="number"){need(Number.isSafeInteger(v)&&!Object.is(v,-0),"NUMBER");return String(v)}
 if(Array.isArray(v))return "["+v.map(canonical).join(",")+"]";
 need(v&&typeof v==="object"&&Object.getPrototypeOf(v)===Object.prototype,"OBJECT");
 return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
}
const hash=v=>hashBytes(Buffer.from(canonical(v),"utf8"));
function seal(profile,field,body,digestField){return {...body,[digestField]:hash({profile,[field]:body})}}
const commit=b=>({profile:"RC_RAW_BYTES_SHA256_V1",digest:hashBytes(b),byte_length:b.length});
const exact=(v,keys)=>v&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
function main(){
 const [out,org,project,instance,revision,configDigest]=process.argv.slice(2);
 need(out&&[org,project,instance,revision].every(x=>typeof x==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(x))&&/^sha256:[0-9a-f]{64}$/.test(configDigest),"EXPLICIT_BINDING_REQUIRED");
 // Operator-supplied documentary binding, never inferred from a vendor identifier.
 const scope={organization_id:org,project_id:project},subject={instance_id:instance,configuration_revision_id:revision,configuration_digest:configDigest};
 const source={kind:"external_adapter",namespace:"fixture-vendor-lab",generation:"export-generation-1",producer_id:"vendor-report-exporter",producer_version:"1.0.0",normalization:{id:"vendor-test-report",version:"1"}};
 const descriptor=seal("RC_ADAPTER_DESCRIPTOR_SHA256_V1","descriptor",{version:"rc-adapter-descriptor-v1",meaning:"DECLARED_EXPORT_CAPABILITIES_ONLY",
  mode:"read_only_evidence_export",source,capabilities:{envelope_version:"rc-evidence-envelope-v1",evidence_kinds:["reported_test"],
  observation_classes:["reported_observation"],signing:"unsigned_only",raw_source_bytes:true,artifact_bytes:false,
  max_records:4,max_payload_bytes:65536,max_aggregate_payload_bytes:262144}},"descriptor_digest");
 const items=[],payloads={};let previous=null;
 for(const [i,name] of ["vendor-report-r1.json","vendor-report-r2.json"].entries()){
  const raw=fs.readFileSync(path.join(__dirname,name));need(raw.length<=65536,"FIXTURE_TOO_LARGE");
  const input=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
  need(exact(input,["device","test_ref","report_revision","reported_at","measurement","unit","comment"])&&
   input.device==="fixture-vendor-device"&&input.test_ref==="test-report-001"&&input.report_revision===String(i+1)&&
   Number.isSafeInteger(input.measurement)&&input.unit==="milliunits"&&typeof input.comment==="string","UNSUPPORTED_FIXTURE");
  const identity={scope,subject,source:{kind:source.kind,namespace:source.namespace,generation:source.generation,producer_id:source.producer_id},record_id:input.test_ref};
  const evidence_id="ad-"+hash({profile:"RC_ADAPTER_EVIDENCE_ID_SHA256_V1",identity}).slice(7,63);
  const body={schema_version:"rc-evidence-envelope-v1",meaning:"UNVERIFIED_DOCUMENTARY_EVIDENCE_ONLY",
   scope,evidence_id,revision:i+1,previous_revision_digest:previous?.record_digest??null,subject,kind:"reported_test",
   title:"Synthetic vendor test report",notes:"Reported measurement: "+input.measurement+" "+input.unit+". "+input.comment,
   source:{...source,record_id:input.test_ref,record_revision:input.report_revision,raw_commitment:commit(raw)},
   observation:{class:"reported_observation",method:"Vendor-defined synthetic test report export",time:{basis:"source_reported_utc",value:input.reported_at,uncertainty_ms:null}},
   artifact:null,collection_state:"reported_collected"};
  const record=seal("RC_EVIDENCE_RECORD_SHA256_V1","record",body,"record_digest");
  previous=record;items.push({record,attestation:null});
  payloads[record.record_digest]={raw_source_hex:raw.toString("hex"),artifact_hex:null};
 }
 const batch=seal("RC_ADAPTER_EXCHANGE_BATCH_SHA256_V1","batch",{version:"rc-adapter-exchange-batch-v1",meaning:"UNADMITTED_DOCUMENTARY_EXCHANGE_ONLY",
  scope,subject,descriptor_digest:descriptor.descriptor_digest,items},"batch_digest");
 fs.mkdirSync(out,{recursive:false});
 for(const [name,value] of Object.entries({"descriptor.json":descriptor,"batch.json":batch,"synthetic-payloads.json":payloads}))
  fs.writeFileSync(path.join(out,name),canonical(value),{flag:"wx"});
 console.log("RC-013B.6 STANDALONE_VENDOR",JSON.stringify({status:"PASS",records:items.length,dependencies:"node_standard_library_only",descriptor_digest:descriptor.descriptor_digest,batch_digest:batch.batch_digest}));
}
try{main()}catch(e){console.error(e.message);process.exitCode=1}
