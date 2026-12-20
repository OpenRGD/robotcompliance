/* Synthetic offline integration journey; exact same function in Node and Chromium. */
(function(root,factory){
 if(typeof module==='object'&&module.exports)module.exports=factory;else root.RCIntegratedAcceptance=factory;
})(typeof globalThis!=='undefined'?globalThis:this,async function integrated(I,C,P,N,D,model,sha256) {
 "use strict";
 const scope={organization_id:"fixture-org-integrated",project_id:"fixture-project-integrated"};
 const other={organization_id:"fixture-org-other",project_id:"fixture-project-other"};
 const marker="B1E_PRIVATE_FIXTURE_20261220";
 const clone=x=>JSON.parse(JSON.stringify(x));
 const canon=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(canon).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",")+"}";
 const assert=(v,msg)=>{if(!v)throw Error(msg||"assertion failed")};
 const equal=(a,b)=>assert(canon(a)===canon(b),"values differ");
 async function rejects(fn,code){let actual;try{await fn()}catch(e){actual=e.message}assert(actual&&(!code||actual===code),"expected "+(code||"rejection")+", got "+actual)}
 const passed=[];
 async function test(id,fn){assert(!passed.includes(id),"duplicate check");try{await fn();passed.push(id)}catch(e){throw Error(id+": "+e.message)}}
 const m=(id,architecture=null)=>({id,name:marker+" "+id,manufacturer:null,model_code:null,architecture});
 const unit=(id,model_id,kind="physical",architecture=null)=>({id,name:marker+" unit",model_id,kind,serial_number:null,architecture});
 const link=(id,target_id,kind,namespace,generation,local_id,subject_kind,target_kind="instance")=>({id,target_id,target_kind,source:{kind,namespace,generation,local_id,subject_kind,source_revision:null,provenance_ref:marker+" reported reference"}});
 const coverage=()=>Object.fromEntries(C.CATEGORIES.map(k=>[k,{state:"unknown",entries:[]}]));
 const revision=(id,instance_id,observation_class,source_link_ids,firmware=null,prev=null)=>({
   id,instance_id,observation_class,previous_revision_id:prev?.id??null,previous_digest:prev?.snapshot_digest??null,
   captured_at:null,capture_ref:marker+" "+id,coverage:{...coverage(),firmware:firmware===null?{state:"unknown",entries:[]}:{state:"known",entries:[{key:"Version",value:firmware,source_link_id:source_link_ids[0]??null}]}},
   commitments:[],source_link_ids
 });
 const importOne=async (state,raw)=>P.confirmImport(state,scope,raw,await P.previewImport(state,scope,raw),"confirm");
 const rehash=async x=>{const body=clone(x);delete body.snapshot_digest;return {...body,snapshot_digest:await sha256(canon({profile:P.PROFILE,workspace:body}))}};
 let ids=I.empty(scope),cfg=C.empty(ids,scope),base,first,full,raw,withLegacy,finalRaw,legacyRaw,legacyNav,legacyDoc;
 await test("E2E-01 empty to first robot and configuration",async()=>{
   ids=I.addModel(ids,scope,m("model-native","OpenRGD"));
   ids=I.addInstance(ids,scope,unit("native-a","model-native","physical","OpenRGD"));
   ids=I.linkSource(ids,scope,link("link-model","model-native","console","fixture-console-a","gen-1","rgd-0123456789abcdef0123","model_artifact","model"));
   ids=I.linkSource(ids,scope,link("link-native-a","native-a","console","fixture-console-a","gen-1","instance-0001","instance"));
   const r=revision("rev-native-1","native-a","declared_instance",["link-native-a","link-model"],"1.0");
   r.coverage.hardware={state:"partial",entries:[{key:"Mass",value:null,source_link_id:null}]};
   r.commitments=[{kind:"archive_sha256",reference:"archive-a",digest:"sha256:"+"a".repeat(64),source_link_id:"link-model"},{kind:"openrgd_source_tree_sha256_v1",reference:"tree",digest:"sha256:"+"b".repeat(64),source_link_id:"link-model"},{kind:"artifact_sha256",reference:"firmware",digest:null,source_link_id:null}];
   cfg=await C.appendRevision(cfg,ids,scope,r);first=clone(cfg.revisions[0]);
   cfg=await C.selectRevision(cfg,ids,scope,"native-a","rev-native-1");base=await P.assemble(scope,ids,cfg,[]);
   assert(base.identity.instances.length===1&&base.configuration.revisions.length===1);
 });
 await test("ID-01 ID-02 scoped duplicate Console IDs, distinct units",()=>{
   ids=I.addInstance(ids,scope,unit("native-b","model-native","physical","OpenRGD"));
   ids=I.linkSource(ids,scope,link("link-native-b","native-b","console","fixture-console-b","gen-1","instance-0001","instance"));
   equal(ids.links[1].source.local_id,ids.links[2].source.local_id);
   assert(ids.links[1].target_id!==ids.links[2].target_id&&ids.instances[0].model_id===ids.instances[1].model_id);
 });
 await test("ID-03 ID-06 heterogeneous and unknown subjects",()=>{
   ids=I.addModel(ids,scope,m("model-third-party","ROS 2"));
   ids=I.addInstance(ids,scope,unit("third-party","model-third-party","physical","ROS 2"));
   ids=I.linkSource(ids,scope,link("link-third-party","third-party","external","fixture-vendor","gen-1","instance-0001","instance"));
   ids=I.addInstance(ids,scope,unit("sim-a","model-native","simulated","OpenRGD"));
   ids=I.linkSource(ids,scope,link("link-sim","sim-a","simulator","fixture-simulator","run-1","entity-1","simulated_instance"));
   ids=I.addInstance(ids,scope,unit("unknown-a",null,"unknown"));
   equal(ids.instances.find(x=>x.id==="unknown-a").model_id,null);
   equal(ids.instances.find(x=>x.id==="sim-a").name,ids.instances[0].name);
   assert(ids.instances.length===5&&ids.models.length===2);
 });
 await test("ID-04 ID-05 ID-08 no identity guessing or reassignment",async()=>{
   const before=clone(ids);await rejects(()=>I.linkSource(ids,scope,{...link("collision","native-b","console","fixture-console-a","gen-1","instance-0001","instance")}),"SOURCE_CONFLICT");
   await rejects(()=>I.addInstance(ids,scope,unit("bad","native-a")),"MODEL_REFERENCE_INVALID");
   await rejects(()=>I.linkSource(ids,scope,link("bad-sim","third-party","simulator","fixture-simulator","run-2","entity-1","simulated_instance")),"TARGET_SUBJECT_MISMATCH");
   const extra=I.addInstance(ids,scope,{...unit("same-label","model-native"),serial_number:"unverified-serial"});
   assert(extra.instances.length===6&&extra.links.length===ids.links.length);equal(ids,before);
 });
 await test("CFG-01 CFG-02 CFG-03 CFG-05 append and retain independent commitments",async()=>{
   const r=revision("rev-native-2","native-a","declared_instance",["link-native-a","link-model"],"1.1",first);
   r.commitments=clone(first.commitments);r.commitments[0].digest="sha256:"+"c".repeat(64);
   cfg=await C.appendRevision(cfg,ids,scope,r);equal(cfg.revisions[0],first);
   equal(cfg.revisions[1].previous_digest,first.snapshot_digest);
   equal(cfg.revisions[1].commitments[1].digest,first.commitments[1].digest);
   assert(cfg.revisions[1].commitments[0].digest!==first.commitments[0].digest);
   equal(cfg.revisions[1].commitments[2].digest,null);equal(cfg.revisions[1].captured_at,null);
   equal(cfg.selections,base.configuration.selections);
   await rejects(()=>C.appendRevision(cfg,ids,scope,revision("bad-parent","native-a","declared_instance",["link-native-a"],"2.0",first)),"PREDECESSOR_MISMATCH");
 });
 await test("CFG-04 retain disagreeing observation and simulated state",async()=>{
   cfg=await C.appendRevision(cfg,ids,scope,revision("rev-observed-1","native-a","reported_observation",["link-native-a"],"1.0"));
   cfg=await C.appendRevision(cfg,ids,scope,revision("rev-external-1","third-party","declared_instance",["link-third-party"],"vendor-fw"));
   cfg=await C.appendRevision(cfg,ids,scope,revision("rev-sim-1","sim-a","simulation",["link-sim"],null));
   const diff=await C.compareRevisions(cfg,ids,scope,"rev-native-2","rev-observed-1");
   assert(diff.review_candidate&&diff.differences.some(d=>d.key==="Version"&&d.kind==="reported_value_difference"));
   equal(cfg.revisions[2].previous_revision_id,null);
   await rejects(()=>C.compareRevisions(cfg,ids,scope,"rev-native-2","rev-sim-1"),"COMPARISON_SCOPE_MISMATCH");
 });
 await test("SAFE-01 SAFE-02 offline trust and subject boundary",async()=>{
   assert(ids.links.every(l=>l.state==="declared_unverified"));
   await rejects(()=>C.appendRevision(cfg,ids,scope,{...revision("bad-approval","third-party","reported_observation",["link-third-party"]),physical_verified:true}),"INVALID_FIELDS");
   await rejects(()=>C.appendRevision(cfg,ids,scope,revision("bad-scope","third-party","reported_observation",["link-native-a"])),"SOURCE_SCOPE_MISMATCH");
   await rejects(()=>C.appendRevision(cfg,ids,scope,revision("bad-physical","sim-a","reported_observation",["link-sim"])),"OBSERVATION_CLASS_MISMATCH");
   await rejects(()=>C.appendRevision(cfg,ids,scope,revision("bad-obs","native-b","reported_observation",["link-model"])),"INSTANCE_SOURCE_REQUIRED");
 });
 await test("E2E-02 compose extension and validate complete snapshot",async()=>{
   full=await P.assemble(scope,ids,cfg,[]);raw=await P.exportWorkspace(full,scope);
   assert(full.configuration.revisions.length===5);
   const p=await P.previewImport(base,scope,raw);equal(p.status,"ready");equal(p.before.revisions,1);equal(p.after.revisions,5);
   const x=await P.confirmImport(base,scope,raw,p,"confirm");equal(x.status,"imported");equal(x.workspace,full);
   equal(base.configuration.revisions,[first]);equal(await P.validate(full,scope),full);
   const {snapshot_digest,...workspace}=full;equal(await sha256(canon({profile:P.PROFILE,workspace})),snapshot_digest);
 });
 await test("ID-07 rename preserves history but native divergent import conflicts",async()=>{
   const renamed=I.renameSubject(ids,scope,"instance","native-a",marker+" renamed");
   const state=await P.assemble(scope,renamed,cfg,[]);equal(state.configuration,full.configuration);
   equal(renamed.instances[0].name_history,[ids.instances[0].name]);
   const p=await P.previewImport(full,scope,await P.exportWorkspace(state,scope));equal(p.status,"conflict");
 });
 await test("CFG-06 nested tamper rejected even with recomputed outer hash",async()=>{
   const bad=clone(full);bad.configuration.revisions[0].coverage.firmware.entries[0].value="tampered";
   const signed=await rehash(bad);await rejects(()=>P.validate(signed,scope),"SNAPSHOT_DIGEST_MISMATCH");
   const claim=clone(full);claim.identity.links[0].state="verified";
   const signedClaim=await rehash(claim);await rejects(()=>P.validate(signedClaim,scope),"UNSUPPORTED_TRUST_STATE");
 });
 await test("PORT-02 scope isolation with independent local identity",async()=>{
   let x=I.empty(other);x=I.addModel(x,other,m("model-native","OpenRGD"));
   x=I.addInstance(x,other,unit("native-a","model-native"));
   x=I.linkSource(x,other,link("link-native-a","native-a","console","fixture-console-a","gen-1","instance-0001","instance"));
   const w=await P.assemble(other,x,C.empty(x,other),[]);
   const foreign=await P.exportWorkspace(w,other);await rejects(()=>P.previewImport(full,scope,foreign),"SCOPE_MISMATCH");
   equal(x.links.length,1);equal(full.identity.links.length,5);
 });
 await test("E2E-03 preserve Navigator declarations and six legacy registers",async()=>{
   const answers=N.defaults(model);legacyNav=N.record(model,answers,["scope"]);
   legacyDoc=D.restore(model,legacyNav).dossier;
   const statuses=["to_collect","collected","review_needed","not_known","collected","to_collect"];
   Object.keys(D.registers).forEach((register,i)=>{legacyDoc=D.upsert(model,legacyDoc,{register,title:marker+" "+register,reference:"fixture-"+register,revision:"v1",date:"2026-12-19",status:statuses[i],task_id:"scope",notes:"Self-reported\n<example>"});});
   legacyDoc=D.pack(model,N.record(model,{...answers,context:"F03"},[]),legacyDoc.records,legacyDoc.next_id);
   assert(legacyDoc.records.length===6&&!D.sameContext(model,legacyDoc.records[0].context,legacyDoc.workspace.answers));
   const nav=await importOne(full,JSON.stringify(legacyNav,null,2));equal(nav.status,"imported");
   legacyRaw=JSON.stringify(legacyDoc,null,2);
   const imported=await importOne(nav.workspace,legacyRaw);withLegacy=imported.workspace;
   equal(imported.status,"imported");equal(withLegacy.legacy_imports.length,2);
   equal(JSON.parse(withLegacy.legacy_imports[1].source_text),legacyDoc);
   equal(withLegacy.legacy_imports[1].source_text,legacyRaw);
   equal(withLegacy.legacy_imports[1].source_digest,await sha256(legacyRaw));
   equal(withLegacy.identity,full.identity);equal(withLegacy.configuration,full.configuration);
 });
 await test("PORT-01 no replay duplicates across formats or reordered keys",async()=>{
   const x=await importOne(withLegacy,JSON.stringify(Object.fromEntries(Object.entries(legacyDoc).reverse())));
   equal(x.status,"duplicate");equal(x.workspace,withLegacy);
   finalRaw=await P.exportWorkspace(withLegacy,scope);
   const y=await importOne(withLegacy,finalRaw);equal(y.status,"duplicate");equal(y.workspace,withLegacy);
 });
 await test("PORT-03 cancellation stale preview and hostile input",async()=>{
   const initial=clone(full),p=await P.previewImport(full,scope,legacyRaw);
   const canceled=await P.confirmImport(full,scope,legacyRaw,p,"cancel");equal(canceled.workspace,full);
   await rejects(()=>P.confirmImport(withLegacy,scope,legacyRaw,p,"confirm"),"STALE_OR_CHANGED_PREVIEW");
   await rejects(()=>P.confirmImport(full,scope,legacyRaw+" ",p,"confirm"),"STALE_OR_CHANGED_PREVIEW");
   for(const [text,code] of [['{"a":1,"a":2}',"DUPLICATE_KEY"],['{"__proto__":{}}',"FORBIDDEN_KEY"],[" ".repeat(P.LIMITS.bytes+1),"RAW_SIZE_LIMIT"]])
     await rejects(()=>P.previewImport(full,scope,text),code);
   equal(full,initial);
 });
 await test("E2E-04 conflict on removal or changed documentary selection",async()=>{
   const older=await P.exportWorkspace(base,scope),p=await P.previewImport(withLegacy,scope,older);equal(p.status,"conflict");
   await rejects(()=>P.confirmImport(withLegacy,scope,older,p,"confirm"),"IMPORT_CONFLICT");
   const selection=await C.selectRevision(cfg,ids,scope,"native-a","rev-native-2");
   const selected=await P.assemble(scope,ids,selection,withLegacy.legacy_imports);
   const q=await P.previewImport(withLegacy,scope,await P.exportWorkspace(selected,scope));equal(q.status,"conflict");
   equal(selection.revisions,cfg.revisions);
 });
 await test("E2E-05 complete fresh restore and deterministic re-export",async()=>{
   const empty=await P.empty(scope),restored=await importOne(empty,finalRaw);
   equal(restored.status,"imported");equal(restored.workspace,withLegacy);
   equal(await P.exportWorkspace(restored.workspace,scope),finalRaw);
   equal(restored.workspace.configuration.revisions[0],first);
   equal(restored.workspace.legacy_imports[1].source_text,legacyRaw);
 });
 await test("E2E-06 no verified or physical authorization claims in output",()=>{
   const banned=new Set(["authorized","physical_verified","conformity","certified","can_actuate","publication_authorized"]);
   function walk(v){if(v&&typeof v==="object")for(const [k,x] of Object.entries(v)){assert(!banned.has(k),"unexpected authority key "+k);walk(x)}}
   walk(withLegacy);assert(withLegacy.identity.links.every(l=>l.state==="declared_unverified"));
   const status=JSON.parse(withLegacy.legacy_imports[1].source_text).records.map(r=>r.status);
   equal(status,["to_collect","collected","review_needed","not_known","collected","to_collect"]);
 });
 return {version:"rc-013b1e-integrated-receipt-v1",meaning:"SYNTHETIC_OFFLINE_ACCEPTANCE_ONLY",status:"PASS",checks:passed,
   counts:{models:withLegacy.identity.models.length,instances:withLegacy.identity.instances.length,links:withLegacy.identity.links.length,revisions:withLegacy.configuration.revisions.length,legacy_imports:withLegacy.legacy_imports.length,legacy_records:legacyDoc.records.length},
   workspace_digest:withLegacy.snapshot_digest,scope,unqualified:["AUTH-01","AUTH-02","SAFE-01_LIVE","SAFE-02_LIVE","REAL_IAM","DURABLE_PERSISTENCE","PHYSICAL_IDENTITY","LEGAL_REVIEW","PRODUCT_UI"]};
});
