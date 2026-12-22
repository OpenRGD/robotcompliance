"use strict";
const fs=require("node:fs"),T=require("../RC-013A.6/documentation.js");
const {read}=require("../RC-013B.2/context.cjs");
(async()=>{
 const [file,out]=process.argv.slice(2);
 if(!file||!out)throw Error("FIXTURE_AND_OUTPUT_REQUIRED");
 const s=read(file),scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
 fs.writeFileSync(out,await T.exportIndex(s,scope,"rev-003"),{flag:"wx"});
})().catch(e=>{console.error(e.message);process.exitCode=1});
