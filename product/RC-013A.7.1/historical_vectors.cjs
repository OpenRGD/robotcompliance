"use strict";
// Golden vectors generated from the accepted A.7 HTML artifact, before A.7.1 changes.
async function historicalVectors(I,C,P,A,R,T,N,D,M){
 const scope={organization_id:"fixture-org-legacy",project_id:"fixture-project-legacy"};
 let ids=I.empty(scope);ids=I.addModel(ids,scope,{id:"model-1",name:"Fixture model",manufacturer:null,model_code:null,architecture:null});
 ids=I.addInstance(ids,scope,{id:"unit-1",name:"Fixture robot",model_id:"model-1",kind:"physical",serial_number:null,architecture:null});
 let cfg=C.empty(ids,scope);cfg=await C.appendRevision(cfg,ids,scope,{id:"rev-1",instance_id:"unit-1",observation_class:"declared_instance",previous_revision_id:null,previous_digest:null,captured_at:null,capture_ref:"Fixture declaration",coverage:Object.fromEntries(C.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}])),commitments:[],source_link_ids:[]});
 const nav=N.record(M,N.defaults(M),["scope"]);let dossier=D.restore(M,nav).dossier;
 for(const register of ["technical","evidence","risk"])dossier=D.upsert(M,dossier,{register,title:"Fixture "+register,reference:"REF-"+register,revision:"A",date:"2026-12-19",status:"collected",task_id:"scope",notes:"Synthetic record"});
 let v1=await P.assemble(scope,ids,cfg,[]);
 for(const doc of [nav,dossier]){const raw=JSON.stringify(doc,null,2);v1=(await P.confirmImport(v1,scope,raw,await P.previewImport(v1,scope,raw),"confirm")).workspace}
 let v2=await A.assemble(scope,ids,cfg,v1.legacy_imports);
 v2=await A.append(v2,scope,"requirements",{id:"req-1",previous_id:null,revision_id:"rev-1",basis:"navigator_topic",topic_id:"scope",title:"",reference:"",edition:null,locator:null,applicability:"unassessed",notes:null});
 const ref=n=>({content_digest:v1.legacy_imports[1].content_digest,record_id:n});
 v2=await A.append(v2,scope,"evidence",{id:"ev-1",previous_id:null,revision_id:"rev-1",title:"Fixture evidence",reference:"REF-evidence",kind:"legacy_record",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:ref(2),notes:null});
 v2=await A.append(v2,scope,"associations",{id:"assoc-1",previous_id:null,requirement_id:"req-1",evidence_id:"ev-1",state:"proposed",reason:"Fixture link"});
 let v3=await R.assemble(scope,ids,cfg,v1.legacy_imports,v2.ledger);
 v3=await R.append(v3,scope,"hazards",{id:"hazard-1",previous_id:null,revision_id:"rev-1",title:"Fixture risk",category:"unknown",scenario:"Fixture task",persons:null,harm:"Unknown potential harm",legacy_ref:ref(3),notes:null});
 v3=await R.append(v3,scope,"mitigations",{id:"measure-1",previous_id:null,hazard_id:"hazard-1",title:"Fixture measure",description:"Documentary candidate",kind:"other",implementation_state:"planned",review_state:"unreviewed",notes:null});
 v3=await R.append(v3,scope,"assessments",{id:"assessment-1",previous_id:null,hazard_id:"hazard-1",phase:"residual_candidate",method:"Fixture method",severity:null,likelihood:null,exposure:null,estimate:null,rationale:"Candidate only",mitigation_ids:["measure-1"],review_state:"needs_review"});
 let v4=await T.assemble(scope,ids,cfg,v1.legacy_imports,v2.ledger,v3.risk);
 v4=await T.append(v4,scope,"documents",{id:"doc-1",previous_id:null,revision_id:"rev-1",title:"Fixture technical document",category:"description_design",reference:"REF-technical",document_revision:"A",document_date:"2026-12-19",collection_state:"reported_collected",review_state:"needs_review",reported_digest:null,legacy_ref:ref(1),targets:[{kind:"requirement",id:"req-1"},{kind:"evidence",id:"ev-1"},{kind:"hazard",id:"hazard-1"},{kind:"assessment",id:"assessment-1"},{kind:"mitigation",id:"measure-1"}],notes:null});
 return {scope,raws:[await P.exportWorkspace(v1,scope),await A.exportWorkspace(v2,scope),await R.exportWorkspace(v3,scope),await T.exportWorkspace(v4,scope)]};
}
module.exports=historicalVectors;
