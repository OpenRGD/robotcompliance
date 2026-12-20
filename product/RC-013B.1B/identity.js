/* RC-013B.1B — offline documentary identities; no auth/runtime authority. */
(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;else root.RCRobotIdentity=api;
})(typeof globalThis!=='undefined'?globalThis:this,function identityFactory(){
  "use strict";
  const VERSION="rc-robot-identity-v1", MEANING="OFFLINE_DOCUMENTARY_IDENTITY_ONLY";
  const LIMITS=Object.freeze({models:100,instances:200,links:500,nameHistory:32,bytes:512*1024});
  const SOURCE_KINDS=["manual","catalog","console","openrgd","simulator","external"];
  const SOURCE_SUBJECTS=["model","model_artifact","instance","simulated_instance"];
  const SOURCE_RULES=Object.freeze({
    manual:SOURCE_SUBJECTS,catalog:["model"],console:["model_artifact","instance","simulated_instance"],
    openrgd:SOURCE_SUBJECTS,simulator:["model","model_artifact","simulated_instance"],external:SOURCE_SUBJECTS
  });
  const MODEL_INPUT=["id","name","manufacturer","model_code","architecture"];
  const INSTANCE_INPUT=["id","name","model_id","kind","serial_number","architecture"];
  const LINK_INPUT=["id","target_kind","target_id","source"];
  const SOURCE_FIELDS=["kind","namespace","generation","local_id","subject_kind","source_revision","provenance_ref"];
  const fail=code=>{throw new Error(code)};
  function need(v,code){if(!v)fail(code)}
  function exact(o,fields){
    need(o!==null&&typeof o==="object"&&!Array.isArray(o)&&
      (Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null),"INVALID_OBJECT");
    const keys=Reflect.ownKeys(o);
    need(keys.length===fields.length&&fields.every(k=>Object.prototype.hasOwnProperty.call(o,k))&&
      keys.every(k=>{const d=Object.getOwnPropertyDescriptor(o,k);return typeof k==="string"&&d.enumerable&&Object.prototype.hasOwnProperty.call(d,"value")}),"INVALID_FIELDS");
  }
  function text(v,max){
    need(typeof v==="string"&&v.length>0&&v===v.trim()&&!/[\u0000-\u001f\u007f-\u009f]/.test(v),"INVALID_TEXT");
    let count=0;
    for(const ch of v){const cp=ch.codePointAt(0);need(cp<0xd800||cp>0xdfff,"INVALID_UNICODE");count++}
    need(count<=max,"TEXT_LIMIT");
    return v;
  }
  function nullable(v,max){return v===null?null:text(v,max)}
  function id(v){need(typeof v==="string"&&v===v.trim()&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v),"INVALID_ID");return v}
  function choice(v,values){need(values.includes(v),"INVALID_ENUM");return v}
  function rows(v,max,read){
    need(Array.isArray(v)&&v.length<=max,"INVALID_ARRAY_OR_LIMIT");
    need(Object.keys(v).length===v.length&&Object.keys(v).every((k,i)=>k===String(i)),"INVALID_ARRAY");
    return Array.from(v,read);
  }
  function utf8Size(v){let size=0;for(const c of v){const p=c.codePointAt(0);size+=p<=0x7f?1:p<=0x7ff?2:p<=0xffff?3:4}return size}
  function readScope(raw){exact(raw,["organization_id","project_id"]);return {organization_id:id(raw.organization_id),project_id:id(raw.project_id)}}
  function history(raw,name){
    const h=rows(raw,LIMITS.nameHistory,v=>text(v,100));
    need(h.every((n,i)=>i===0||n!==h[i-1])&&(h.length===0||h[h.length-1]!==name),"INVALID_NAME_HISTORY");
    return h;
  }
  function readModel(raw){
    exact(raw,[...MODEL_INPUT,"name_history"]);
    const name=text(raw.name,100);
    return {id:id(raw.id),name,manufacturer:nullable(raw.manufacturer,120),model_code:nullable(raw.model_code,120),
      architecture:nullable(raw.architecture,120),name_history:history(raw.name_history,name)};
  }
  function readInstance(raw){
    exact(raw,[...INSTANCE_INPUT,"name_history"]);
    const name=text(raw.name,100);
    return {id:id(raw.id),name,model_id:raw.model_id===null?null:id(raw.model_id),
      kind:choice(raw.kind,["physical","simulated","unknown"]),serial_number:nullable(raw.serial_number,120),
      architecture:nullable(raw.architecture,120),name_history:history(raw.name_history,name)};
  }
  function readSource(raw){
    exact(raw,SOURCE_FIELDS);
    const kind=choice(raw.kind,SOURCE_KINDS),subject_kind=choice(raw.subject_kind,SOURCE_SUBJECTS);
    need(SOURCE_RULES[kind].includes(subject_kind),"SOURCE_SUBJECT_MISMATCH");
    const generation=nullable(raw.generation,120);
    need(!["console","simulator"].includes(kind)||generation!==null,"SOURCE_GENERATION_REQUIRED");
    return {kind,namespace:text(raw.namespace,160),generation,local_id:text(raw.local_id,160),subject_kind,
      source_revision:nullable(raw.source_revision,160),provenance_ref:text(raw.provenance_ref,240)};
  }
  function readLink(raw){
    exact(raw,[...LINK_INPUT,"state"]);
    need(raw.state==="declared_unverified","UNSUPPORTED_TRUST_STATE");
    return {id:id(raw.id),target_kind:choice(raw.target_kind,["model","instance"]),target_id:id(raw.target_id),
      source:readSource(raw.source),state:"declared_unverified"};
  }
  function validate(raw,expectedScope){
    exact(raw,["version","meaning","scope","models","instances","links"]);
    need(raw.version===VERSION&&raw.meaning===MEANING,"UNSUPPORTED_IDENTITY_FORMAT");
    const scope=readScope(raw.scope),expected=readScope(expectedScope);
    need(scope.organization_id===expected.organization_id&&scope.project_id===expected.project_id,"SCOPE_MISMATCH");
    const models=rows(raw.models,LIMITS.models,readModel),instances=rows(raw.instances,LIMITS.instances,readInstance),
      links=rows(raw.links,LIMITS.links,readLink);
    const subjects=new Map(),linkIds=new Set(),sourceTargets=new Map();
    for(const m of models){need(!subjects.has(m.id),"DUPLICATE_SUBJECT_ID");subjects.set(m.id,{kind:"model",value:m})}
    for(const i of instances){
      need(!subjects.has(i.id),"DUPLICATE_SUBJECT_ID");
      if(i.model_id!==null)need(subjects.get(i.model_id)?.kind==="model","MODEL_REFERENCE_INVALID");
      subjects.set(i.id,{kind:"instance",value:i});
    }
    for(const l of links){
      need(!linkIds.has(l.id)&&!subjects.has(l.id),"DUPLICATE_LINK_ID");linkIds.add(l.id);
      const target=subjects.get(l.target_id);
      need(target&&target.kind===l.target_kind,"TARGET_REFERENCE_INVALID");
      const sk=l.source.subject_kind;
      need(l.target_kind==="model"?["model","model_artifact"].includes(sk):
        (target.value.kind==="simulated"?sk==="simulated_instance":sk==="instance"),"TARGET_SUBJECT_MISMATCH");
      const key=JSON.stringify([l.source.kind,l.source.namespace,l.source.generation,sk,l.source.local_id]);
      if(sourceTargets.has(key)){
        need(sourceTargets.get(key)===l.target_id,"SOURCE_CONFLICT");
        fail("SOURCE_ALREADY_LINKED");
      }
      sourceTargets.set(key,l.target_id);
    }
    const clean={version:VERSION,meaning:MEANING,scope,models,instances,links};
    need(utf8Size(JSON.stringify(clean))<=LIMITS.bytes,"IDENTITY_SIZE_LIMIT");
    return clean;
  }
  function empty(scope){return validate({version:VERSION,meaning:MEANING,scope,models:[],instances:[],links:[]},scope)}
  function addModel(state,scope,record){const clean=validate(state,scope);exact(record,MODEL_INPUT);return validate({...clean,models:[...clean.models,{...record,name_history:[]}]},scope)}
  function addInstance(state,scope,record){const clean=validate(state,scope);exact(record,INSTANCE_INPUT);return validate({...clean,instances:[...clean.instances,{...record,name_history:[]}]},scope)}
  function linkSource(state,scope,record){const clean=validate(state,scope);exact(record,LINK_INPUT);return validate({...clean,links:[...clean.links,{...record,state:"declared_unverified"}]},scope)}
  function renameSubject(state,scope,kind,subjectId,name){
    const clean=validate(state,scope),key=choice(kind,["model","instance"])==="model"?"models":"instances";
    id(subjectId);text(name,100);
    const subject=clean[key].find(s=>s.id===subjectId);
    need(subject,"TARGET_REFERENCE_INVALID");
    if(subject.name===name)return clean;
    return validate({...clean,[key]:clean[key].map(s=>s.id===subjectId?{...s,name,name_history:[...s.name_history,s.name]}:s)},scope);
  }
  return Object.freeze({VERSION,MEANING,LIMITS,empty,validate,addModel,addInstance,linkSource,renameSubject});
});
