"use strict";
const {createHash}=require("node:crypto"),fs=require("node:fs");
const integrated=require("./integrated.js");
const I=require("../RC-013B.1B/identity.js"),C=require("../RC-013B.1C/configuration.js"),P=require("../RC-013B.1D/portable.js");
const N=require("../RC-013B.1D/legacy-v1/portal/RC-009A/public-logic.js"),D=require("../RC-013B.1D/legacy-v1/portal/RC-009B/dossier.js"),model=require("../RC-013B.1D/legacy-v1/portal/RC-009A/model.json");
(async()=>{
 const receipt=await integrated(I,C,P,N,D,model,async value=>"sha256:"+createHash("sha256").update(value,"utf8").digest("hex"));
 for(const check of receipt.checks)console.log("PASS",check);
 console.log("RC-013B.1E NODE",JSON.stringify(receipt));
 if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(receipt,null,2)+"\n",{flag:"wx"});
})().catch(e=>{console.error(e);process.exitCode=1});
