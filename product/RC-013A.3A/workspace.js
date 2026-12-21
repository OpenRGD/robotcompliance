/* RC-013A.3A — local documentary workspace UI. No external requests. */
(function workspaceApp(){
 "use strict";
 const $=id=>document.getElementById(id),I=globalThis.RCRobotIdentity,C=globalThis.RCRobotConfiguration,N=globalThis.RCPublicPreparation,D=globalThis.RCEvidenceDossier,M=globalThis.RCPublicModel;
 const P=globalThis.RCTechnicalWorkspace.create(M);
 const DEFAULT_SCOPE=Object.freeze({organization_id:"local-org",project_id:"local-project"}),DB_NAME="robotcompliance-offline-a3a-v1",STORE="workspace",SLOT="active",BACKUP_KEY="last-export-request-v1";
 const categoryNames={hardware:"Hardware",software:"Software",firmware:"Firmware",parameters:"Parameters",bindings_calibration:"Bindings & calibration",context_sources:"Context & sources"};
 const classNames={declared_instance:"Declared configuration",reported_observation:"Reported observation",simulation:"Simulation"};
 const kindNames={physical:"Physical (declared)",simulated:"Simulated",unknown:"Unknown"};
 const messages={DUPLICATE_ENTRY:"A configuration category contains the same entry key twice. Use a unique key on each line.",DUPLICATE_COMMITMENT:"This source commitment is already listed. Remove the duplicate row.",INVALID_ARRAY_OR_LIMIT:"The list exceeds its permitted size or contains an unsupported entry.",JSON_COMPLEXITY_LIMIT:"The JSON structure is too complex for this offline workspace.",UNSUPPORTED_NUMBER:"This JSON format accepts only safe integer numbers. Check the original file.",INVALID_DIGEST:"Enter a SHA-256 reference as sha256: followed by 64 lowercase hexadecimal characters.",INVALID_ID:"Use a valid local record identifier.",INVALID_DATE:"Enter a valid calendar date.",INVALID_JSON:"Choose a valid JSON file.",UNSUPPORTED_WORKSPACE:"This file is not a supported workspace version.",LEGACY_MODEL_DRIFT:"The saved file uses a different legacy contract. Keep the original file and use its compatible reader.",INVALID_UNICODE:"The file contains unsupported Unicode text.",DUPLICATE_MITIGATION_REFERENCE:"Select each mitigation version only once.",CONFIGURATION_LIMIT:"The configuration register has reached its limit. Export the workspace before planning a new archive.",EDITING_UNAVAILABLE:"This tab is read-only. Close the editing tab and reload to request editing.",MANAGER_HEAD_LIMIT:"The documentary register has reached its record-chain limit. Existing history is preserved.",RISK_HEAD_LIMIT:"The risk register has reached its record-chain limit. Existing history is preserved.",DOCUMENTATION_HEAD_LIMIT:"The document register has reached its record-chain limit. Existing history is preserved.",DOCUMENT_TARGET_NOT_CURRENT:"Select current records for this exact configuration.",DOCUMENT_TARGET_SCOPE:"A linked record belongs to a different configuration.",DUPLICATE_DOCUMENT_TARGET:"A document target was selected twice.",DOCUMENT_PREDECESSOR_MISMATCH:"Select the latest document version for the same configuration and archived source.",LEGACY_DOCUMENT_INVALID:"Select an existing archived document record.",DUPLICATE_DOCUMENT_ID:"Duplicate documentary record identifier.",INVALID_DOCUMENT_DATE:"Enter a valid document date.",DOCUMENTATION_LIMIT:"The offline documentation register has reached its limit.",HAZARD_REFERENCE_INVALID:"Select an existing hazard.",RISK_PREDECESSOR_MISMATCH:"Select the latest version for the same subject.",RISK_LINK_TRANSITION_INVALID:"The link is already in this state or its previous version changed.",MITIGATION_EVIDENCE_SCOPE:"Mitigation and evidence must refer to the same exact configuration.",ASSESSMENT_PHASE_MISMATCH:"A residual candidate needs at least one current mitigation; an initial estimate has none.",ASSESSMENT_MITIGATION_SCOPE:"Select measures for the same hazard version.",HISTORICAL_HAZARD_TARGET:"Select a current hazard version.",HISTORICAL_MITIGATION_TARGET:"Select current measures of this hazard.",HISTORICAL_MITIGATION_EVIDENCE_TARGET:"Select current mitigation and evidence versions.",LEGACY_RISK_RECORD_INVALID:"Select an existing archived risk record.",DUPLICATE_RISK_ID:"Duplicate documentary risk record identifier.",RISK_LIMIT:"The offline risk register has reached its limit.",CONFIGURATION_REFERENCE_INVALID:"Select an existing configuration revision.",MANAGER_PREDECESSOR_MISMATCH:"Select the latest version with the same configuration and source basis.",EVIDENCE_ASSOCIATION_SCOPE:"Requirement and evidence must refer to the same exact revision.",ASSOCIATION_TRANSITION_INVALID:"The association is already in this state or its previous version changed.",HISTORICAL_ASSOCIATION_TARGET:"Select current record versions.",LEGACY_RECORD_INVALID:"Select an existing archived evidence or technical record.",NAVIGATOR_TOPIC_MISMATCH:"Select a valid Navigator topic.",DUPLICATE_MANAGER_ID:"Duplicate documentary record identifier.",MANAGER_LIMIT:"The offline documentary registry has reached its limit.",SOURCE_CONFLICT:"This source identifier is already linked to another subject.",SOURCE_ALREADY_LINKED:"This source is already linked.",SOURCE_GENERATION_REQUIRED:"Enter the source generation.",SOURCE_SUBJECT_MISMATCH:"The source type cannot describe that subject.",TARGET_SUBJECT_MISMATCH:"The source and selected subject are incompatible.",INSTANCE_SOURCE_REQUIRED:"Select an instance-level source for this observation or simulation.",COVERAGE_STATE_MISMATCH:"Check the category status and its entries.",PREDECESSOR_MISMATCH:"The revision predecessor changed. Review the current history.",STALE_OR_CHANGED_PREVIEW:"The preview is no longer current. Preview the file again.",SCOPE_MISMATCH:"This workspace belongs to a different local organisation or project. Create an empty workspace with its exact scope first.",IMPORT_CONFLICT:"The imported history diverges. No data has been replaced.",WORKSPACE_DIGEST_MISMATCH:"The workspace integrity check failed.",SNAPSHOT_DIGEST_MISMATCH:"A configuration revision failed its integrity check.",LEGACY_RECEIPT_MISMATCH:"An archived source failed its integrity check.",DUPLICATE_KEY:"The file contains duplicate JSON keys.",FORBIDDEN_KEY:"The file contains a forbidden JSON key.",RAW_SIZE_LIMIT:"The file exceeds the offline size limit.",ENCODE_SIZE_LIMIT:"The workspace exceeds the offline size limit.",INVALID_UTF8:"The file is not valid UTF-8.",BOM_UNSUPPORTED:"Save the JSON as UTF-8 without a byte-order mark.",LOCAL_STORAGE_CONFLICT:"The saved workspace changed in another tab. Export your work and reload the saved workspace.",LOCAL_STORAGE_UNAVAILABLE:"Local storage is unavailable. Export JSON to keep your work.",LOCAL_SLOT_INVALID:"The saved slot is invalid. No local data was overwritten.",NO_SAVED_WORKSPACE:"No saved workspace was found.",INVALID_ENTRY_FORMAT:"Enter entries as key = value, one per line.",INVALID_COMMITMENT_FORMAT:"Enter commitments as kind | reference | digest.",INVALID_CAPTURE_TIME:"Enter a valid capture date and time.",INVALID_TEXT:"Check required text fields.",INVALID_FIELDS:"The record contains unsupported fields.",INVALID_ENUM:"Choose a supported value.",TEXT_LIMIT:"A text field exceeds its allowed length."};
 let state=null,db=null,savedSlot=null,baselineDigest=null,storageBlocked=false,busy=false,pending=null,ready=false,replacementPending=false;
 let persistence="unknown",persistenceRequested=false,lastExport=null;
 let editMode="starting",releaseEditor=null,leaving=false,channel=null,externalChange=false,noticePending=false,checkingSlot=false;
 const draftForms=new Set();
 const need=(v,code)=>{if(!v)throw Error(code)};
 function node(tag,textValue,className){const x=document.createElement(tag);if(textValue!==undefined&&textValue!==null)x.textContent=String(textValue);if(className)x.className=className;return x}
 function button(label,fn,secondary=true){const x=node("button",label,secondary?"secondary":"");x.type="button";x.addEventListener("click",fn);return x}
 function show(id,child){$(id).replaceChildren(...(Array.isArray(child)?child:[child]))}
 function notice(text){$("status").textContent=text;$("error").textContent=""}
 function error(e){$("status").textContent="";const code=e?.message||"UNEXPECTED_ERROR";$("error").textContent=messages[code]||("Operation rejected: "+String(code).slice(0,200))}
 function clearMessages(){$("status").textContent="";$("error").textContent=""}
 function isDirty(){return !!state&&state.snapshot_digest!==baselineDigest}
 function tab(name,focus=true){
  if(busy||!ready||!state)return;
  for(const p of document.querySelectorAll("[data-panel]"))p.hidden=p.id!=="panel-"+name;
  for(const b of document.querySelectorAll("[data-tab]")){if(b.dataset.tab===name)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")}
  if(focus){$("heading-"+name).focus({preventScroll:true});$("main").scrollIntoView({block:"start"})}
 }
 function subtab(group,key,focus=true){
  if(focus&&!ready)return;
  const panel=$("panel-"+group),controls=panel?.querySelectorAll("[data-subtab]");
  if(!controls||!Array.from(controls).some(b=>b.dataset.subtab===key))return;
  for(const b of controls)b.setAttribute("aria-pressed",String(b.dataset.subtab===key));
  for(const p of panel.querySelectorAll("[data-subpanel]"))p.hidden=p.dataset.subpanel!==key;
  if(focus){const heading=panel.querySelector('[data-subpanel="'+key+'"] h2');heading?.focus({preventScroll:true});panel.querySelector("[data-subnav]").scrollIntoView({block:"start"})}
 }
 function draftStatus(){
  $("draft-info").hidden=draftForms.size===0;
  $("draft-info").textContent=draftForms.size?"Unsubmitted form entries: "+draftForms.size+" section"+(draftForms.size===1?"":"s")+". Save each record before leaving. Full JSON export contains submitted records only.":"";
 }
 function scopedFilename(kind,suffix=""){
  const stamp=new Date().toISOString().replaceAll(":","").replace(/\.\d{3}Z$/,"Z");
  return "robotcompliance-"+kind+"-"+state.scope.organization_id.slice(0,24)+"-"+state.scope.project_id.slice(0,24)+(suffix?"-"+suffix.slice(0,24):"")+"-"+stamp+"-"+state.snapshot_digest.slice(7,19)+".json";
 }
 function backupMatches(record,subject){
  return !!record&&!!subject&&record.organization_id===subject.scope.organization_id&&record.project_id===subject.scope.project_id&&record.digest===subject.snapshot_digest;
 }
 function backupShape(r){
  if(!r||typeof r!=="object"||Object.keys(r).length!==4||!["organization_id","project_id"].every(k=>typeof r[k]==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(r[k]))||typeof r.digest!=="string"||!/^sha256:[0-9a-f]{64}$/.test(r.digest)||typeof r.requested_at!=="string")return false;
  const d=new Date(r.requested_at);return Number.isFinite(d.getTime())&&d.toISOString()===r.requested_at;
 }
 function renderCustody(){
  const matching=backupMatches(lastExport,state);
  $("backup-info").textContent=state?(matching?"Export requested for this version. Keep and verify the downloaded JSON backup.":"Backup recommended: no matching export request recorded for this version."):"";
  $("backup-info").className=matching?"muted":"warning";
  const sameScope=lastExport&&state&&lastExport.organization_id===state.scope.organization_id&&lastExport.project_id===state.scope.project_id;
  $("backup-detail").textContent=sameScope?"Last full JSON export requested (local clock): "+dateLabel(lastExport.requested_at)+" · "+lastExport.digest+(matching?" · matches this version.":" · different version. The current version needs a backup."):"No full JSON export request recorded for this scope.";
  const labels={persistent:"Persistent storage granted by this browser.",best_effort:"Best-effort storage: browser may evict local data.",unavailable:"Persistent storage API unavailable.",unknown:"Persistent storage status could not be determined."};
  $("persistence-info").textContent=labels[persistence]+" No guarantee against manual clearing or device failure. Export backups. Origin: "+location.origin+" (host and port).";
 }
 function renderCapacity(){
  const cap=P.capacity(state);
  const names={requirements:"Requirements",evidence:"Evidence",associations:"Requirement links",hazards:"Hazards",assessments:"Risk estimates",mitigations:"Mitigations",mitigation_links:"Mitigation links",documents:"Documents"};
  $("capacity-summary").textContent=Math.ceil(cap.encoded_bytes/1024)+" / "+Math.floor(cap.byte_limit/1024)+" KiB canonical export. Shared encoding, node and core-model limits still apply.";
  const close=cap.rows.filter(r=>r.heads/r.head_limit>=0.8||r.versions/r.version_limit>=0.8);
  const alert=close.length||cap.encoded_bytes/cap.byte_limit>=0.8;
  $("capacity-warning").hidden=!alert;
  $("capacity-warning").textContent=alert?"Capacity warning: "+(close.length?close.map(r=>names[r.kind]).join(", ")+". ":"")+"Export a backup and plan the next project archive before reaching a limit.":"";
  show("capacity-table",table(["Register","Chain heads","All versions","Versions remaining"],cap.rows.map(r=>[names[r.kind],r.heads+" / "+r.head_limit,r.versions+" / "+r.version_limit,r.version_limit-r.versions]),"No registers."));
 }
 async function refreshPersistence(request=false){
  try{
   const manager=navigator.storage;
   if(!manager||typeof manager.persisted!=="function"){persistence="unavailable";return}
   persistence=(await manager.persisted())?"persistent":"best_effort";
   if(request&&!persistenceRequested&&persistence!=="persistent"){
    persistenceRequested=true;
    if(typeof manager.persist!=="function"){persistence="unavailable";return}
    await manager.persist();
    persistence=(await manager.persisted())?"persistent":"best_effort";
   }
  }catch{persistence="unknown"}
 }
 // Browser-local coordination only. The persisted slot CAS remains the final write guard.
 const canEdit=()=>!leaving&&(editMode==="writer"||editMode==="fallback");
 function renderCoordination(){
  const labels={starting:"Checking local editing access…",writer:"Editing enabled · single editing tab",reader:"Read-only · another tab may be editing. Close it and reload this tab to request editing.",fallback:"Editing enabled · Web Locks unavailable. Use one editing tab; saves remain protected by the local conflict check.",failed:"Read-only · editing lock could not be obtained. Reload this tab to retry."};
  $("coordination-info").textContent=labels[editMode];
  $("coordination-info").className=editMode==="writer"?"muted":"warning";
  $("retry-editor").hidden=editMode!=="reader"&&editMode!=="failed";
  $("retry-editor").disabled=busy||!ready;
  $("external-change").hidden=!externalChange;
  $("external-change").textContent=externalChange?"The saved workspace changed in another tab. This view has not been replaced. Export unsaved work if needed, then reload the saved workspace.":"";
 }
 function enforceReadOnly(){
  if(canEdit())return;
  for(const el of document.querySelectorAll("form:not(#compare-form) :is(input,select,textarea,button), [data-write]"))el.disabled=true;
 }
 async function acquireEditor(){
  let locks;
  try{locks=navigator.locks}catch{editMode="failed";return}
  if(!locks||typeof locks.request!=="function"){editMode="fallback";return}
  await new Promise(resolve=>{
   let settled=false;
   const finish=mode=>{if(!settled){settled=true;editMode=mode;resolve()}};
   try{
    Promise.resolve(locks.request(DB_NAME+"-editor",{mode:"exclusive",ifAvailable:true},lock=>{
     if(!lock||leaving){finish("reader");return}
     return new Promise(release=>{releaseEditor=release;finish("writer")});
    })).then(()=>{
     if(!settled)finish("failed");
     else if(editMode==="writer"){editMode="reader";releaseEditor=null;if(ready)top()}
    }).catch(()=>{if(!settled)finish("failed");else if(editMode==="writer"){editMode="failed";releaseEditor=null;if(ready)top()}});
   }catch{finish("failed")}
  });
 }
 // Messages contain no workspace data or authority. Re-read the actual slot.
 async function checkExternal(){
  noticePending=true;
  if(!ready||busy||checkingSlot||!db||leaving)return;
  checkingSlot=true;noticePending=false;
  const baseline=savedSlot;
  try{const actual=await readSlot();if(baseline===savedSlot){externalChange=!sameSlot(actual,savedSlot);renderCoordination()}else noticePending=true}
  catch{/* A notification never replaces state or establishes storage availability. */}
  finally{checkingSlot=false;if(noticePending&&!busy&&!leaving)void checkExternal()}
 }
 function setupCoordination(){
  try{if(typeof BroadcastChannel==="function"){channel=new BroadcastChannel(DB_NAME+"-updates");channel.onmessage=e=>{if(e.data==="slot-updated")void checkExternal()}}}catch{channel=null}
  window.addEventListener("focus",()=>{void checkExternal()});
  window.addEventListener("pagehide",()=>{
   leaving=true;
   if(releaseEditor){editMode="reader";const release=releaseEditor;releaseEditor=null;release()}
   if(channel){channel.close();channel=null}
  });
  window.addEventListener("pageshow",e=>{if(e.persisted){leaving=false;editMode="reader";top();void checkExternal()}});
 }
 function notifySaved(){
  externalChange=false;
  try{channel?.postMessage("slot-updated")}catch{/* Focus and CAS remain available. */}
 }
 function top(){
  $("project-name").textContent=state?.scope.project_id||"Unavailable";$("org-name").textContent=state?.scope.organization_id||"";
  $("save-state").textContent=busy?"Working…":isDirty()?"Unsaved changes":savedSlot&&savedSlot.digest===state?.snapshot_digest?"Saved locally":"Not saved locally";
  $("save").disabled=busy||!ready||!state||!db||storageBlocked||!canEdit();$("export").disabled=busy||!ready||!state;$("reload").disabled=busy||!ready||!db;
  renderCustody();renderCoordination();enforceReadOnly();draftStatus();
  $("storage-info").textContent=storageBlocked?"The saved slot could not be validated. Writes are blocked to preserve it.":db?"Local storage is available for this browser origin. Save explicitly; browser data can be cleared or evicted. Export backups.":"Local storage is unavailable. Use Export JSON. For reliable storage, serve the demo on a stable localhost origin.";
 }
 async function run(task,mutates=false){
  if(busy||!ready||!state||leaving)return;
  if(mutates&&!canEdit()){error(Error("EDITING_UNAVAILABLE"));return}
  busy=true;clearMessages();
  const controls=Array.from(document.querySelectorAll("button,input,select,textarea"),x=>[x,x.disabled]);for(const [x] of controls)x.disabled=true;
  $("app").setAttribute("aria-busy","true");top();
  try{await task()}catch(e){error(e)}
  finally{busy=false;for(const [x,disabled] of controls)if(x.isConnected)x.disabled=disabled;$("app").removeAttribute("aria-busy");top();updatePreviewButtons();if(noticePending)void checkExternal()}
 }
 function select(id,options,placeholder="Choose…"){
  const s=$(id),old=s.value;s.replaceChildren();
  if(placeholder!==null)s.add(new Option(placeholder,""));
  for(const [value,label] of options)s.add(new Option(label,value));
  if(Array.from(s.options).some(o=>o.value===old))s.value=old;
  return s;
 }
 function table(headers,rows,empty){
  if(!rows.length)return node("p",empty,"empty");
  const t=node("table"),thead=node("thead"),tr=node("tr");for(const h of headers){const th=node("th",h);th.scope="col";tr.append(th)}thead.append(tr);t.append(thead);
  const tbody=node("tbody");for(const row of rows){const r=node("tr");for(const cell of row){const td=node("td");if(cell instanceof Node)td.append(cell);else td.textContent=cell===null||cell===""?"—":String(cell);r.append(td)}tbody.append(r)}t.append(tbody);return t;
 }
 function labeled(name,id){const x=node("div");x.append(node("strong",name),node("br"),node("small",id));return x}
 const models=()=>state.identity.models,robots=()=>state.identity.instances,links=()=>state.identity.links,revisions=()=>state.configuration.revisions;
 const modelName=id=>models().find(x=>x.id===id)?.name||"Unknown";
 const robotName=id=>robots().find(x=>x.id===id)?.name||"Unknown";
 const opts=items=>items.map(x=>[x.id,x.name+" · "+x.id.slice(0,14)]);
 const revisionLabel=r=>r.capture_ref+" · "+classNames[r.observation_class]+" · "+r.id.slice(0,14);
 function dateLabel(v){if(v===null)return "Unknown";return v.slice(8,10)+"/"+v.slice(5,7)+"/"+v.slice(0,4)+" "+v.slice(11,16)+" UTC"}
 function renderOverview(){
  const cur=P.current(state),riskNow=P.riskCurrent(state),docs=P.documentationCurrent(state);
  const items=[["Models",models().length],["Robot instances",robots().length],["Configuration revisions",revisions().length],["Archived files",state.legacy_imports.length],["Requirement versions",cur.requirements.length],["Evidence versions",cur.evidence.length],["Hazard versions",riskNow.hazards.length],["Document versions",docs.length]];
  $("metrics").replaceChildren(...items.map(([label,count])=>{const x=node("div",null,"metric");x.append(node("small",label),node("strong",count));return x}));
  const recent=revisions().slice(-4).reverse();show("latest",table(["Robot","Revision"],recent.map(r=>[robotName(r.instance_id),r.capture_ref]),"No revisions yet."));
  const tasks=[
   ["models","Register a model",models().length],["robots","Register a robot instance",robots().length],["configurations","Record a configuration revision",revisions().length],["requirements","Record requirement candidates",cur.requirements.length],["evidence","Add evidence references",cur.evidence.length],["risk","Document hazards and estimates",riskNow.hazards.length],["technical","Organise document references",docs.length]
  ];
  const next=tasks.find(t=>!t[2]);
  const nextBox=node("div",null,"actions");
  nextBox.append(node("p",next?next[1]:"Review your documentary records and export a backup."),button(next?"Open next area":"Open project settings",()=>tab(next?next[0]:"project")));
  show("next-action",nextBox);
  const attention=[["Requirement candidates to assess",cur.requirements.length,"requirements"],["Evidence marked needs review",cur.evidence.filter(e=>e.review_state==="needs_review").length,"evidence"],["Risk estimates needing review or historical",riskNow.assessments.filter(r=>r.review_state==="needs_review"||r.historical).length,"risk"],["Documents needing review or historical targets",docs.filter(d=>d.review_state==="needs_review"||d.needs_target_review).length,"technical"]];
  show("review-queue",table(["Documentary attention","Records","Area"],attention.map(([name,count,target])=>[name,count,button(({requirements:"Requirements",evidence:"Evidence",risk:"Risk",technical:"Technical file"})[target],()=>tab(target))]),"No records."));
 }
 function renderModels(){
  $("model-count").textContent=models().length;
  show("model-list",table(["Model","Manufacturer","Code","Architecture","Previous names"],models().map(x=>[labeled(x.name,x.id),x.manufacturer,x.model_code,x.architecture,x.name_history.join(" · ")||"—"]),"No models registered."));
  select("rename-model-target",opts(models()));select("robot-model",opts(models()),"Unknown / not assigned");
 }
 function sourceTargets(){
  const targetKind=$("source-target-kind").value,items=targetKind==="model"?models():robots();
  select("source-target",opts(items));sourceSubjects();
 }
 function sourceSubjects(){
  const targetKind=$("source-target-kind").value,kind=$("source-kind").value,target=robots().find(x=>x.id===$("source-target").value);
  let choices=targetKind==="model"?["model","model_artifact"]:target?[target.kind==="simulated"?"simulated_instance":"instance"]:[];
  if(kind==="catalog")choices=choices.filter(x=>x==="model");
  if(kind==="console")choices=choices.filter(x=>x!=="model");
  if(kind==="simulator")choices=choices.filter(x=>x!=="instance");
  const s=select("source-subject",choices.map(x=>[x,({model:"Design model",model_artifact:"Model artifact",instance:"Declared instance",simulated_instance:"Simulated instance"})[x]]),choices.length?null:"No compatible subject");
  if(!s.value&&choices.length)s.value=choices[0];
  $("source-form").elements.generation.required=["console","simulator"].includes(kind);
 }
 function renderRobots(){
  $("robot-count").textContent=robots().length;
  show("robot-list",table(["Robot","Model","Kind","Serial","Architecture","Previous names"],robots().map(x=>[labeled(x.name,x.id),modelName(x.model_id),kindNames[x.kind],x.serial_number,x.architecture,x.name_history.join(" · ")||"—"]),"No robots registered."));
  select("rename-robot-target",opts(robots()));sourceTargets();
  show("source-list",table(["Target","Source","Namespace / generation","Local identifier","State"],links().map(l=>[l.target_kind==="model"?modelName(l.target_id):robotName(l.target_id),l.source.kind,l.source.namespace+(l.source.generation?" / "+l.source.generation:""),l.source.local_id,node("span","Declared / unverified","chip")]),"No source references."));
 }
 function revisionInputs(){
  const robot=robots().find(r=>r.id===$("revision-robot").value),cl=robot?["declared_instance",...(robot.kind==="physical"?["reported_observation"]:robot.kind==="simulated"?["simulation"]:[])]:[];
  select("revision-class",cl.map(x=>[x,classNames[x]]),cl.length?null:"Choose a robot first");
  const checked=new Set(Array.from($("revision-sources").querySelectorAll("input:checked"),x=>x.value));
  const sources=robot?links().filter(l=>l.target_kind==="instance"?l.target_id===robot.id:robot.model_id!==null&&l.target_id===robot.model_id):[];
  $("revision-sources").replaceChildren(...sources.map(l=>{const label=node("label"),box=node("input");box.type="checkbox";box.value=l.id;box.checked=checked.has(l.id);label.append(box,node("span",l.source.kind+" · "+l.source.local_id+" ("+l.target_kind+")"));return label}));
  if(!sources.length)$("revision-sources").append(node("p","No source references. Declared configurations can still be recorded.","muted"));
  predecessor();
 }
 function predecessor(){
  const prev=revisions().filter(r=>r.instance_id===$("revision-robot").value&&r.observation_class===$("revision-class").value).at(-1);
  $("predecessor").textContent=prev?"Predecessor: "+prev.capture_ref+" · "+prev.id:"First revision in this documentary stream.";
 }
 function detail(id){
  const r=revisions().find(x=>x.id===id);if(!r)return;
  const box=node("div",null,"details-box");box.append(node("h3",r.capture_ref),node("p",classNames[r.observation_class]+" · "+dateLabel(r.captured_at),"muted"));
  box.append(table(["Category","Coverage","Reported entries"],C.CATEGORIES.map(k=>[categoryNames[k],r.coverage[k].state,r.coverage[k].entries.map(x=>x.key+" = "+(x.value??"Unknown")).join("\n")||"—"]),""));
  const info=node("details");info.append(node("summary","Revision ID, source references and digest"),node("pre",JSON.stringify(r,null,2)));box.append(info);show("revision-detail",box);
 }
 function revisionList(){
  const filter=$("revision-filter").value,list=revisions().filter(r=>!filter||r.instance_id===filter);
  show("revision-list",table(["Robot / revision","Class","Capture time","Selected","Actions"],list.slice().reverse().map(r=>{
   const selected=state.configuration.selections.some(s=>s.instance_id===r.instance_id&&s.revision_id===r.id),actions=node("div",null,"actions");
   actions.append(button("View",()=>{if(!busy)detail(r.id)}));
   if(!selected){const choose=button("Select",()=>run(async()=>{const cfg=await C.selectRevision(state.configuration,state.identity,state.scope,r.instance_id,r.id);await adopt(state.identity,cfg);detail(r.id);notice("Documentary revision selected. No robot state changed.")},true));choose.dataset.write="";choose.disabled=!canEdit();actions.append(choose)}
   return [labeled(robotName(r.instance_id)+" / "+r.capture_ref,r.id),classNames[r.observation_class],dateLabel(r.captured_at),selected?"Selected":"—",actions];
  }),"No revisions for this selection."));
 }
 function compareInputs(){
  const list=revisions().filter(r=>r.instance_id===$("compare-robot").value),options=list.map(r=>[r.id,revisionLabel(r)]);
  select("compare-left",options);select("compare-right",options);
 }
 function renderConfigurations(){
  select("revision-filter",opts(robots()),"All robots");select("revision-robot",opts(robots()));
  select("compare-robot",opts(robots()));revisionInputs();revisionList();compareInputs();
 }
 function renderLegacy(){
  $("legacy-count").textContent=state.legacy_imports.length;
  show("legacy-list",table(["Format","Records","Source digest","Actions"],state.legacy_imports.map((entry,i)=>{
   const restored=D.restore(M,JSON.parse(entry.source_text)).dossier;
   const actions=node("div",null,"actions");
   actions.append(button("View",()=>{if(busy)return;const box=node("div",null,"details-box");box.append(node("h3","Archived file "+(i+1)),node("p","Original self-reported documentary content.","muted"),node("pre",D.report(M,restored)));show("legacy-detail",box)}),button("Download original",()=>{if(!busy)download("legacy-"+(i+1)+".json",entry.source_text)}));
   return [entry.kind==="navigator"?"Navigator":"Evidence Toolkit",restored.records.length,entry.source_digest.slice(0,22)+"…",actions];
  }),"No archived files."));
 }
 function resetPreview(){pending=null;$("import-preview").hidden=true;$("import-preview").replaceChildren();$("import-scope-hint").hidden=true;$("import-scope-hint").replaceChildren()}
 // Only for whole-workspace replacement, not ordinary record edits or duplicate imports.
 function resetDrafts(){
  for(const form of document.querySelectorAll("form"))form.reset();
  draftForms.clear();subtab("risk","hazards",false);subtab("technical","index",false);
  for(const id of ["revision-sources","assessment-mitigations","technical-targets"])$(id).replaceChildren();
  for(const id of ["revision-filter","technical-index-revision"])$(id).value="";
  $("technical-correction-note").textContent="New document reference.";
  resetPreview();
 }
 function updatePreviewButtons(){const b=$("confirm-import");if(b)b.disabled=busy||!canEdit()||!pending||pending.preview.status==="conflict";const c=$("cancel-import");if(c)c.disabled=busy}
 function renderAll(){
  renderOverview();renderModels();renderRobots();renderConfigurations();renderLegacy();manager.render();risk.render();technical.render();renderCapacity();
  $("revision-detail").replaceChildren();$("comparison").replaceChildren();$("legacy-detail").replaceChildren();
  $("new-project-form").elements.organization_id.value=state.scope.organization_id;$("new-project-form").elements.project_id.value=state.scope.project_id;
  $("new-project-form").elements.ack.checked=false;top();
 }
 async function adopt(identity,configuration,legacy=state.legacy_imports){
  need(canEdit(),"EDITING_UNAVAILABLE");
  const next=await P.assemble(state.scope,identity,configuration,legacy,state.ledger,state.risk,state.documentation);
  need(canEdit(),"EDITING_UNAVAILABLE");state=next;resetPreview();renderAll();
 }
 function coverageFields(){
  for(const k of C.CATEGORIES){
   const box=node("div",null,"coverage-box"),h=node("h3",categoryNames[k]),stateLabel=node("label","Coverage"),s=node("select");
   s.name=k+"_state";for(const [value,label] of [["unknown","Unknown"],["not_collected","Not collected"],["partial","Partial"],["known","Known"]])s.add(new Option(label,value));
   stateLabel.append(s);const valueLabel=node("label","Entries (key = value)"),ta=node("textarea");ta.name=k+"_entries";ta.rows=2;ta.maxLength=12000;ta.placeholder="Version = 1.0";valueLabel.append(ta);
   box.append(h,stateLabel,valueLabel);$("coverage-fields").append(box);
  }
 }
 const field=(f,k)=>String(f.elements[k].value).trim();
 const optional=(f,k)=>field(f,k)||null;
 const fresh=prefix=>prefix+"-"+crypto.randomUUID();
 function submit(id,fn){$(id).addEventListener("submit",e=>{e.preventDefault();const f=e.currentTarget;run(async()=>{await fn(f);draftForms.delete(id);draftStatus()},id!=="compare-form")})}
 function download(filename,text){
  const url=URL.createObjectURL(new Blob([text],{type:"application/json;charset=utf-8"}));
  const a=node("a");a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 function showPreview(){
  const p=pending.preview,box=node("div",null,"details-box");
  box.append(node("h3",p.status==="ready"?"Ready to import":p.status==="duplicate"?"Already present":"Conflicting workspace"),node("p",p.status==="conflict"?"The file contains divergent or removed history. Import is blocked.":p.status==="duplicate"?"Nothing will be added again.":"Review the counts. No local changes have been applied.",p.status==="conflict"?"warning":"muted"));
  const labels={models:"Models",instances:"Robots",links:"Source references",revisions:"Revisions",selections:"Selected revisions",legacy_imports:"Archived files",requirements:"Requirement versions (current)",evidence:"Evidence versions (current)",associations:"Proposed links",hazards:"Hazards",assessments:"Risk estimates",mitigations:"Mitigations",mitigation_links:"Proposed mitigation links",documents:"Document versions (current)",document_target_review:"Documents with historical targets"};
  box.append(table(["Record type","Before","After"],Object.keys(labels).map(k=>[labels[k],p.before[k],p.after[k]]),""));
  if(p.legacy_records!==null)box.append(node("p","Original documentary records: "+p.legacy_records));
  const actions=node("div",null,"actions"),confirm=button("Confirm import",()=>run(async()=>{
   const snapshot=pending;need(snapshot,"STALE_OR_CHANGED_PREVIEW");
   const result=await P.confirmImport(state,state.scope,snapshot.raw,snapshot.preview,"confirm");
   need(canEdit(),"EDITING_UNAVAILABLE");state=result.workspace;if(result.status==="duplicate"){$("import-form").reset();resetPreview()}else{resetDrafts();renderAll()}notice(result.status==="duplicate"?"Duplicate — workspace unchanged.":"Import completed. Save locally or export to keep it.");
  },true),false);confirm.id="confirm-import";confirm.dataset.write="";
  const cancel=button("Cancel import",()=>run(async()=>{const result=await P.confirmImport(state,state.scope,pending.raw,pending.preview,"cancel");state=result.workspace;$("import-form").reset();resetPreview();notice("Import cancelled — workspace unchanged.")}));cancel.id="cancel-import";
  actions.append(confirm,cancel);box.append(actions);show("import-preview",box);$("import-preview").hidden=false;updatePreviewButtons();
 }
 async function fileText(file){
  need(file&&file.size<=P.LIMITS.bytes,"RAW_SIZE_LIMIT");const b=new Uint8Array(await file.arrayBuffer());need(b.length<=P.LIMITS.bytes,"RAW_SIZE_LIMIT");
  need(!(b[0]===239&&b[1]===187&&b[2]===191),"BOM_UNSUPPORTED");
  try{return new TextDecoder("utf-8",{fatal:true}).decode(b)}catch{throw Error("INVALID_UTF8")}
 }
 function openStorage(){
  return new Promise((resolve,reject)=>{
   let req;try{req=indexedDB.open(DB_NAME,1)}catch{reject(Error("LOCAL_STORAGE_UNAVAILABLE"));return}
   let done=false;const fail=()=>{if(!done){done=true;reject(Error("LOCAL_STORAGE_UNAVAILABLE"))}};
   req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains(STORE))req.result.createObjectStore(STORE)};
   req.onerror=fail;req.onblocked=fail;
   req.onsuccess=()=>{const connection=req.result;if(done){connection.close();return}done=true;connection.onversionchange=()=>{connection.close();db=null;top();error(Error("LOCAL_STORAGE_UNAVAILABLE"))};resolve(connection)};
  });
 }
 function readSlot(key=SLOT){
  return new Promise((resolve,reject)=>{
   if(!db){reject(Error("LOCAL_STORAGE_UNAVAILABLE"));return}
   let tx,req;try{tx=db.transaction(STORE,"readonly");req=tx.objectStore(STORE).get(key)}catch{reject(Error("LOCAL_STORAGE_UNAVAILABLE"));return}
   tx.oncomplete=()=>resolve(req.result===undefined?null:req.result);tx.onabort=()=>reject(Error("LOCAL_STORAGE_UNAVAILABLE"));tx.onerror=()=>{};
  });
 }
 async function loadBackupReceipt(){
  try{const receipt=await readSlot(BACKUP_KEY);lastExport=backupShape(receipt)?receipt:null}catch{/* Advisory receipt must not block opening the workspace. */}
 }
 async function recordExportRequest(){
  const receipt={organization_id:state.scope.organization_id,project_id:state.scope.project_id,digest:state.snapshot_digest,requested_at:new Date().toISOString()};
  lastExport=receipt;
  if(!db||storageBlocked||!canEdit())return;
  // Separate advisory key; never modify the saved workspace slot or its CAS baseline.
  try{await new Promise((resolve,reject)=>{
   let tx;try{tx=db.transaction(STORE,"readwrite");tx.objectStore(STORE).put(receipt,BACKUP_KEY)}catch{reject(Error("BACKUP_RECEIPT_UNAVAILABLE"));return}
   tx.oncomplete=resolve;tx.onabort=()=>reject(Error("BACKUP_RECEIPT_UNAVAILABLE"));tx.onerror=()=>{};
  })}catch{/* Download has been requested; receipt remains session-local. */}
 }
 function slotShape(s){return s&&typeof s==="object"&&!Array.isArray(s)&&Object.keys(s).length===4&&typeof s.raw==="string"&&typeof s.organization_id==="string"&&typeof s.project_id==="string"&&typeof s.digest==="string"}
 function sameSlot(a,b){return a===null&&b===null||slotShape(a)&&slotShape(b)&&["raw","organization_id","project_id","digest"].every(k=>a[k]===b[k])}
 function writeSlot(expected,next){
  need(canEdit(),"EDITING_UNAVAILABLE");
  return new Promise((resolve,reject)=>{
   let tx,req,conflict=false,lockLost=false;try{tx=db.transaction(STORE,"readwrite");req=tx.objectStore(STORE).get(SLOT)}catch{reject(Error("LOCAL_STORAGE_UNAVAILABLE"));return}
   req.onsuccess=()=>{if(!canEdit()){lockLost=true;tx.abort();return}const actual=req.result===undefined?null:req.result;if(!sameSlot(actual,expected)){conflict=true;tx.abort();return}try{tx.objectStore(STORE).put(next,SLOT)}catch{tx.abort()}};
   tx.oncomplete=()=>resolve();tx.onabort=()=>reject(Error(lockLost?"EDITING_UNAVAILABLE":conflict?"LOCAL_STORAGE_CONFLICT":"LOCAL_STORAGE_UNAVAILABLE"));tx.onerror=()=>{};
  });
 }
 async function decodeSlot(slot){
  need(slotShape(slot)&&slot.raw.length<=P.LIMITS.bytes,"LOCAL_SLOT_INVALID");
  const scope={organization_id:slot.organization_id,project_id:slot.project_id};
  try{
   return await P.restoreSaved(slot.raw,scope,slot.digest);
  }catch{throw Error("LOCAL_SLOT_INVALID")}
 }
 function wire(){
  manager.wire();risk.wire();technical.wire();setupCoordination();
  $("retry-editor").addEventListener("click",()=>{if(!busy&&ready&&!canEdit())location.reload()});
  for(const b of document.querySelectorAll("[data-subtab]"))b.addEventListener("click",()=>subtab(b.closest("[data-panel]").id.slice(6),b.dataset.subtab));
  for(const event of ["input","change"])document.addEventListener(event,e=>{const f=e.target?.form;if(f&&f.id!=="compare-form"&&f.id!=="import-form"&&canEdit()){draftForms.add(f.id);draftStatus()}});
  document.querySelectorAll("[data-tab]").forEach(b=>b.addEventListener("click",()=>tab(b.dataset.tab)));
  document.querySelectorAll("[data-jump]").forEach(b=>b.addEventListener("click",()=>tab(b.dataset.jump)));
  $("source-target-kind").addEventListener("change",sourceTargets);$("source-target").addEventListener("change",sourceSubjects);$("source-kind").addEventListener("change",sourceSubjects);
  $("revision-filter").addEventListener("change",()=>{revisionList();$("revision-detail").replaceChildren()});
  $("revision-robot").addEventListener("change",revisionInputs);$("revision-class").addEventListener("change",predecessor);
  $("compare-robot").addEventListener("change",()=>{compareInputs();$("comparison").replaceChildren()});
  $("import-file").addEventListener("change",resetPreview);
  submit("model-form",async f=>{const id=fresh("model"),ids=I.addModel(state.identity,state.scope,{id,name:field(f,"name"),manufacturer:optional(f,"manufacturer"),model_code:optional(f,"model_code"),architecture:optional(f,"architecture")});await adopt(ids,state.configuration);f.reset();$("robot-model").value=id;notice("Model added.")});
  submit("robot-form",async f=>{const id=fresh("robot"),ids=I.addInstance(state.identity,state.scope,{id,name:field(f,"name"),model_id:optional(f,"model_id"),kind:field(f,"kind"),serial_number:optional(f,"serial_number"),architecture:optional(f,"architecture")});await adopt(ids,state.configuration);f.reset();$("source-target-kind").value="instance";sourceTargets();$("source-target").value=id;sourceSubjects();$("revision-robot").value=id;revisionInputs();notice("Robot added.")});
  for(const [form,kind] of [["rename-model-form","model"],["rename-robot-form","instance"]])submit(form,async f=>{const ids=I.renameSubject(state.identity,state.scope,kind,field(f,"target"),field(f,"name"));await adopt(ids,state.configuration);f.elements.name.value="";notice("Name updated; identity preserved.")});
  submit("source-form",async f=>{const ids=I.linkSource(state.identity,state.scope,{id:fresh("link"),target_kind:field(f,"target_kind"),target_id:field(f,"target"),source:{kind:field(f,"kind"),namespace:field(f,"namespace"),generation:optional(f,"generation"),local_id:field(f,"local_id"),subject_kind:field(f,"subject_kind"),source_revision:optional(f,"source_revision"),provenance_ref:field(f,"provenance_ref")}});await adopt(ids,state.configuration);for(const k of ["namespace","generation","local_id","source_revision","provenance_ref"])f.elements[k].value="";notice("Source reference added (declared, unverified).")});
  submit("revision-form",async f=>{
   const instance_id=field(f,"instance_id"),observation_class=field(f,"observation_class"),prev=revisions().filter(r=>r.instance_id===instance_id&&r.observation_class===observation_class).at(-1);
   const coverage={};for(const k of C.CATEGORIES){
    const entries=field(f,k+"_entries").split(/\r?\n/).filter(x=>x.trim()).map(line=>{const i=line.indexOf("=");need(i>0,"INVALID_ENTRY_FORMAT");return {key:line.slice(0,i).trim(),value:line.slice(i+1).trim()||null,source_link_id:null}});
    coverage[k]={state:field(f,k+"_state"),entries};
   }
   const commitments=field(f,"commitments").split(/\r?\n/).filter(x=>x.trim()).map(line=>{const fields=line.split("|").map(x=>x.trim());need(fields.length===3&&fields[0]&&fields[1],"INVALID_COMMITMENT_FORMAT");return {kind:fields[0],reference:fields[1],digest:fields[2]||null,source_link_id:null}});
   const source_link_ids=Array.from($("revision-sources").querySelectorAll("input:checked"),x=>x.value);
   const when=optional(f,"captured_at");let captured_at=null;if(when){const d=new Date(when);need(Number.isFinite(d.getTime()),"INVALID_CAPTURE_TIME");captured_at=d.toISOString()}
   const id=fresh("rev"),cfg=await C.appendRevision(state.configuration,state.identity,state.scope,{id,instance_id,observation_class,previous_revision_id:prev?.id??null,previous_digest:prev?.snapshot_digest??null,captured_at,capture_ref:field(f,"capture_ref"),coverage,commitments,source_link_ids});
   await adopt(state.identity,cfg);f.reset();$("revision-robot").value=instance_id;revisionInputs();$("revision-class").value=observation_class;predecessor();$("revision-filter").value=instance_id;revisionList();detail(id);$("compare-robot").value=instance_id;compareInputs();notice("Revision appended. Previous revisions were preserved.");
  });
  submit("compare-form",async f=>{
   const x=await C.compareRevisions(state.configuration,state.identity,state.scope,field(f,"left"),field(f,"right")),box=node("div",null,"details-box");
   box.append(node("h3",x.review_candidate?"Differences to review":"No reported differences"),node("p","Documentary comparison only. No physical or conformity verdict.","muted"));
   box.append(table(["Category","Entry","First value","Second value","Difference"],x.differences.map(d=>[categoryNames[d.category],d.key,d.left?.value??"Unknown / missing",d.right?.value??"Unknown / missing",d.kind.replaceAll("_"," ")]),"No entry differences."));
   box.append(table(["Coverage category","First","Second"],x.coverage_changes.map(d=>[categoryNames[d.category],d.left,d.right]),"No coverage changes."));
   if(x.source_context_changed)box.append(node("p","Source context or reported commitments differ.","warning"));show("comparison",box);notice("Comparison completed.");
  });
  submit("import-form",async()=>{
   resetPreview();const file=$("import-file").files[0],raw=await fileText(file);
   try{const preview=await P.previewImport(state,state.scope,raw);pending={raw,preview};showPreview();notice("Import preview ready. No data changed.")}
   catch(e){
    if(e.message==="SCOPE_MISMATCH"){
     try{
      const data=globalThis.RCPortableWorkspace.create(M).codec.parse(raw),scope=data.scope;
      if(/^rc-portable-workspace-v[1-4]$/.test(data.version)&&scope&&["organization_id","project_id"].every(k=>typeof scope[k]==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(scope[k]))){
       const box=node("div",null,"details-box");box.append(node("p","The file declares organisation "+scope.organization_id+" and project "+scope.project_id+". These codes are not verified ownership. Export your current work first, create an empty workspace with these codes in Project settings, then select the file again."),button("Open project settings",()=>tab("project")));
       show("import-scope-hint",box);$("import-scope-hint").hidden=false;
      }
     }catch{/* Scope hint is advisory and never changes the workspace. */}
    }
    throw e;
   }
  });
  $("export").addEventListener("click",()=>run(async()=>{download(scopedFilename("workspace"),await P.exportWorkspace(state,state.scope));await recordExportRequest();notice("Workspace exported as unencrypted JSON. Verify the downloaded backup.")}));
  $("save").addEventListener("click",()=>run(async()=>{
   need(db&&!storageBlocked,"LOCAL_STORAGE_UNAVAILABLE");
   if(savedSlot&&savedSlot.digest!==state.snapshot_digest&&(replacementPending||savedSlot.organization_id!==state.scope.organization_id||savedSlot.project_id!==state.scope.project_id)&&!window.confirm("Replace the single saved local workspace, including its previous history? Export the old workspace first.")){notice("Save cancelled.");return}
   const raw=await P.exportWorkspace(state,state.scope),next={raw,organization_id:state.scope.organization_id,project_id:state.scope.project_id,digest:state.snapshot_digest};
   await writeSlot(savedSlot,next);savedSlot=next;baselineDigest=state.snapshot_digest;replacementPending=false;notifySaved();await refreshPersistence(true);notice("Workspace saved locally.");
  },true));
  $("reload").addEventListener("click",()=>run(async()=>{
   const slot=await readSlot();need(slot!==null,"NO_SAVED_WORKSPACE");
   if(!window.confirm("Reload the saved workspace? Unsaved records and unfinished form entries will be discarded.")){notice("Reload cancelled.");return}
   let restored;try{restored=await decodeSlot(slot)}catch(e){storageBlocked=true;throw e}
   state=restored;savedSlot=slot;baselineDigest=slot.digest;storageBlocked=false;replacementPending=false;externalChange=false;await loadBackupReceipt();resetDrafts();renderAll();notice("Saved workspace loaded.");
  }));
  submit("new-project-form",async f=>{
   need(f.elements.ack.checked,"CONFIRMATION_REQUIRED");
   const scope={organization_id:field(f,"organization_id"),project_id:field(f,"project_id")};
   const next=await P.empty(scope);need(canEdit(),"EDITING_UNAVAILABLE");state=next;replacementPending=true;resetDrafts();renderAll();notice("Empty workspace created in memory. Save explicitly when ready.");
  });
  window.addEventListener("beforeunload",e=>{if(isDirty()||draftForms.size){e.preventDefault();e.returnValue=""}});
 }
 async function start(){
  coverageFields();wire();
  try{
   need(isSecureContext&&crypto?.subtle&&typeof crypto.randomUUID==="function","SHA256_UNAVAILABLE");
   await acquireEditor();
   state=await P.empty(DEFAULT_SCOPE);baselineDigest=state.snapshot_digest;
   try{db=await openStorage();const slot=await readSlot();if(slot!==null){try{state=await decodeSlot(slot);savedSlot=slot;baselineDigest=slot.digest}catch(e){storageBlocked=true;error(e)}}}catch(e){db?.close();db=null;error(e)}
   if(db)await loadBackupReceipt();await refreshPersistence();
   ready=true;$("startup").hidden=true;$("panels").hidden=false;renderAll();void checkExternal();
  }catch(e){ready=false;$("panels").hidden=true;$("startup").hidden=false;$("startup").textContent="Workspace unavailable. Open the demo from a secure localhost origin.";error(e);top()}
 }
 const manager=globalThis.RCRequirementsUI({$,P,M,D,node,button,show,table,select,submit,field,optional,fresh,notice,run,getState:()=>state,replaceState:async next=>{need(canEdit(),"EDITING_UNAVAILABLE");state=next;resetPreview();renderAll()},robotName});
 const risk=globalThis.RCRiskUI({$,P,M,D,node,button,show,table,select,submit,field,optional,fresh,notice,getState:()=>state,replaceState:async next=>{need(canEdit(),"EDITING_UNAVAILABLE");state=next;resetPreview();renderAll()},robotName});
 const technical=globalThis.RCTechnicalUI({$,P,M,D,node,button,show,table,select,submit,field,optional,fresh,notice,run,download,scopedFilename,subtab,getState:()=>state,replaceState:async next=>{need(canEdit(),"EDITING_UNAVAILABLE");state=next;resetPreview();renderAll()},robotName});
 start();
})();
