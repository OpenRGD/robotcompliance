"use strict";
// Reuse the qualified B.1 local validators. Not a tenant/identity authority.
const fs=require("node:fs");
const I=require("../RC-013B.1B/identity.js"),C=require("../RC-013B.1C/configuration.js");
const P=require("../RC-013B.1D/portable.js"),{parse}=P.codec;
function read(path,limit=P.LIMITS.bytes){
 if(!path)throw Error("FILE_REQUIRED");
 const fd=fs.openSync(path,"r");
 try{
  const data=Buffer.alloc(limit+1);let n=0;
  while(n<data.length){const got=fs.readSync(fd,data,n,data.length-n,null);if(!got)break;n+=got}
  if(n>limit)throw Error("RAW_SIZE_LIMIT");
  if(n>=3&&data[0]===239&&data[1]===187&&data[2]===191)throw Error("BOM_UNSUPPORTED");
  return parse(new TextDecoder("utf-8",{fatal:true}).decode(data.subarray(0,n)));
 }finally{fs.closeSync(fd)}
}
async function fromB1(identity,configuration,expectedScope){
 const ids=I.validate(identity,expectedScope);
 const cfg=await C.validate(configuration,ids,expectedScope);
 return {version:"rc-evidence-context-v1",meaning:"LOCAL_DOCUMENTARY_CONTEXT_ONLY",
  scope:ids.scope,revisions:cfg.revisions.map(({id,instance_id,instance_kind,observation_class,snapshot_digest})=>({id,instance_id,instance_kind,observation_class,snapshot_digest}))};
}
if(require.main===module){
 (async()=>{
  if(process.argv.length!==6)throw Error("USAGE: context.cjs identity.json configuration.json expected-organization expected-project");
  const [identity,configuration,organization_id,project_id]=process.argv.slice(2);
  const context=await fromB1(read(identity),read(configuration),{organization_id,project_id});
  process.stdout.write(JSON.stringify(context)+"\n");
 })().catch(e=>{console.error(e.message);process.exitCode=1});
}
module.exports={fromB1,read};
