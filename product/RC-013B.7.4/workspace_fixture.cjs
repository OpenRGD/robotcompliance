"use strict";
// Synthetic non-legacy v4 workspace with actual historical links and a selected subject.
const fs=require("node:fs"),T=require("../RC-013A.6/documentation.js");
const {read}=require("../RC-013B.2/context.cjs"),{encode}=require("../RC-013B.1D/portable.js").codec;
(async()=>{
 const [file,out]=process.argv.slice(2);if(!file||!out)throw Error("FRESH_OUTPUT_REQUIRED");
 const scope={organization_id:"fixture-org-a",project_id:"fixture-project-a"};
 let s=await T.validate(read(file),scope);
 const append=async(kind,row)=>{s=await T.append(s,scope,kind,row)};
 await append("associations",{id:"retest-link-withdrawn",previous_id:"local-link-001",requirement_id:"local-req-001",evidence_id:"local-ev-001",state:"withdrawn",reason:"Synthetic withdrawal before correction"});
 await append("requirements",{...s.ledger.requirements[0],id:"retest-requirement-2",previous_id:"local-req-001",applicability:"needs_scope_review",notes:"Synthetic corrected requirement"});
 await append("evidence",{...s.ledger.evidence[0],id:"retest-evidence-2",previous_id:"local-ev-001",title:"Synthetic corrected reference",notes:"Retest local evidence"});
 await append("associations",{id:"retest-link-proposed",previous_id:null,requirement_id:"retest-requirement-2",evidence_id:"retest-evidence-2",state:"proposed",reason:"Synthetic candidate association"});
 await append("requirements",{id:"retest-unlinked",previous_id:null,revision_id:"rev-003",basis:"user_reference",topic_id:null,title:"Synthetic unlinked requirement",reference:"Fixture reference",edition:null,locator:null,applicability:"unassessed",notes:null});
 await append("hazards",{id:"retest-hazard",previous_id:null,revision_id:"rev-003",title:"Synthetic hazard",category:"mechanical",scenario:"Synthetic scenario",persons:null,harm:"Fixture harm",legacy_ref:null,notes:null});
 await append("mitigations",{id:"retest-measure-1",previous_id:null,hazard_id:"retest-hazard",title:"Synthetic measure",description:"Fixture measure",kind:"protective_measure",implementation_state:"planned",review_state:"needs_review",notes:null});
 await append("assessments",{id:"retest-assessment",previous_id:null,hazard_id:"retest-hazard",phase:"residual_candidate",method:"Fixture method",severity:null,likelihood:null,exposure:null,estimate:null,rationale:"Synthetic residual candidate",mitigation_ids:["retest-measure-1"],review_state:"needs_review"});
 await append("mitigation_links",{id:"retest-measure-link-1",previous_id:null,mitigation_id:"retest-measure-1",evidence_id:"retest-evidence-2",state:"proposed",reason:"Synthetic proposed link"});
 await append("mitigations",{...s.risk.mitigations[0],id:"retest-measure-2",previous_id:"retest-measure-1",implementation_state:"reported_implemented"});
 await append("mitigation_links",{id:"retest-measure-link-2",previous_id:null,mitigation_id:"retest-measure-2",evidence_id:"retest-evidence-2",state:"proposed",reason:"Synthetic replacement candidate"});
 await append("documents",{id:"retest-document-2",previous_id:null,revision_id:"rev-003",title:"Synthetic current index document",category:"risk_assessment",reference:"Synthetic fixture",document_revision:"2",document_date:"2026-12-22",collection_state:"to_collect",review_state:"needs_review",reported_digest:null,legacy_ref:null,targets:[{kind:"assessment",id:"retest-assessment"},{kind:"mitigation",id:"retest-measure-2"}],notes:null});
 await append("requirements",{id:"retest-other-configuration",previous_id:null,revision_id:"rev-002",basis:"user_reference",topic_id:null,title:"Unselected configuration fixture",reference:"Synthetic fixture",edition:null,locator:null,applicability:"unassessed",notes:null});
 if(s.legacy_imports.length!==0)throw Error("NON_LEGACY_REQUIRED");
 fs.writeFileSync(out,encode(s),{flag:"wx"});
})().catch(e=>{console.error(e.message);process.exitCode=1});
