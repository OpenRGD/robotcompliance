"use strict";
const fs=require("node:fs"),T=require("../RC-013A.6/documentation.js"),A=require("../RC-013A.4/manager.js"),R=require("../RC-013A.5/risk.js");
const I=require("../RC-013B.1B/fixture.json"),C=require("../RC-013B.1C/fixture.json"),{encode}=require("../RC-013B.1D/portable.js").codec;
(async()=>{
 const scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
 let s=await T.assemble(scope,I,C,[],A.emptyLedger(),R.emptyRisk());
 s=await T.append(s,scope,"requirements",{id:"local-req-001",previous_id:null,revision_id:"rev-003",basis:"user_reference",topic_id:null,title:"Synthetic requirement for passport",reference:"Synthetic source",edition:null,locator:null,applicability:"unassessed",notes:"PRIVATE_PASSPORT_FIXTURE_NOTE"});
 s=await T.append(s,scope,"evidence",{id:"local-ev-001",previous_id:null,revision_id:"rev-003",title:"Synthetic local evidence",reference:"LOCAL_PRIVATE_REFERENCE",kind:"manual_note",collection_state:"reported_collected",review_state:"needs_review",reported_digest:"sha256:"+"a".repeat(64),legacy_ref:null,notes:null});
 s=await T.append(s,scope,"associations",{id:"local-link-001",previous_id:null,requirement_id:"local-req-001",evidence_id:"local-ev-001",state:"proposed",reason:"PRIVATE_ASSOCIATION_REASON"});
 s=await T.append(s,scope,"documents",{id:"local-doc-001",previous_id:null,revision_id:"rev-003",title:"Synthetic index document",category:"test_validation",reference:"LOCAL_PRIVATE_DOCUMENT",document_revision:null,document_date:null,collection_state:"to_collect",review_state:"needs_review",reported_digest:null,legacy_ref:null,targets:[{kind:"evidence",id:"local-ev-001"}],notes:null});
 if(!process.argv[2])throw Error("FRESH_OUTPUT_REQUIRED");fs.writeFileSync(process.argv[2],encode(s),{flag:"wx"});
})().catch(e=>{console.error(e);process.exitCode=1});
