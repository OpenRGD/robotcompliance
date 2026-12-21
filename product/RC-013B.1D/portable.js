/* RC-013B.1D — portable local workspace only; no authorization or network. */
(function(root,factory){
  const node=typeof module==='object'&&module.exports;
  const identity=node?require('../RC-013B.1B/identity.js'):root.RCRobotIdentity;
  const configuration=node?require('../RC-013B.1C/configuration.js'):root.RCRobotConfiguration;
  const dossier=node?require('./legacy-v1/portal/RC-009B/dossier.js'):root.RCEvidenceDossier;
  const cryptoApi=node?require('node:crypto').webcrypto:root.crypto;
  if(!identity||!configuration||!dossier)throw Error('WORKSPACE_MODEL_UNAVAILABLE');
  const create=model=>factory(identity,configuration,dossier,model,async value=>{
    if(!cryptoApi?.subtle||typeof TextEncoder!=='function')throw Error('SHA256_UNAVAILABLE');
    const bytes=await cryptoApi.subtle.digest('SHA-256',new TextEncoder().encode(value));
    return 'sha256:'+Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('');
  });
  if(node)module.exports=create(require('./legacy-v1/portal/RC-009A/model.json'));else root.RCPortableWorkspace=Object.freeze({create});
})(typeof globalThis!=='undefined'?globalThis:this,function portableFactory(identity,configuration,dossier,model,sha256) {
 "use strict";
 const VERSION="rc-portable-workspace-v1",MEANING="OFFLINE_DOCUMENTARY_WORKSPACE_ONLY",PROFILE="RC_PORTABLE_WORKSPACE_SHA256_V1";
 const LIMITS=Object.freeze({bytes:4*1024*1024,legacyBytes:512*1024,legacyTotal:1024*1024,legacyImports:8,depth:32,nodes:250000,items:1024,fields:128});
 const need=(v,code)=>{if(!v)throw Error(code)},forbidden=new Set(["__proto__","constructor","prototype"]);
 function unicode(v){for(const c of v){const cp=c.codePointAt(0);need(cp<0xd800||cp>0xdfff,"INVALID_UNICODE")}return v}
 function bytes(v){let size=0;for(const c of unicode(v)){const p=c.codePointAt(0);size+=p<=0x7f?1:p<=0x7ff?2:p<=0xffff?3:4}return size}
 function rawSize(v,max){need(typeof v==="string","INVALID_TEXT");need(v.length<=max&&bytes(v)<=max,"RAW_SIZE_LIMIT")}
 function safeKey(k){need(!forbidden.has(k),"FORBIDDEN_KEY");return unicode(k)}
 function digest(v){need(typeof v==="string"&&v.length===71&&/^sha256:[0-9a-f]{64}$/.test(v),"INVALID_DIGEST");return v}
 function parse(raw,max=LIMITS.bytes){
  rawSize(raw,max);let i=0,nodes=0;
  const ws=()=>{while(i<raw.length&&(" \n\r\t").includes(raw[i]))i++};
  function string(){
   need(raw[i]==='"',"INVALID_JSON");const start=i++;
   while(i<raw.length){
    const c=raw[i++];
    if(c==='"'){let v;try{v=JSON.parse(raw.slice(start,i))}catch{throw Error("INVALID_JSON")}return unicode(v)}
    if(c==="\\"){need(i<raw.length,"INVALID_JSON");i++}
    else need(c.charCodeAt(0)>=32,"INVALID_JSON");
   }
   throw Error("INVALID_JSON");
  }
  function value(depth){
   need(depth<=LIMITS.depth&&++nodes<=LIMITS.nodes,"JSON_COMPLEXITY_LIMIT");ws();const c=raw[i];
   if(c==='"')return string();
   if(c==="{"){
    i++;ws();const o=Object.create(null),seen=new Set();if(raw[i]==="}"){i++;return o}
    for(;;){
     ws();const k=safeKey(string());need(!seen.has(k),"DUPLICATE_KEY");seen.add(k);need(seen.size<=LIMITS.fields,"JSON_COMPLEXITY_LIMIT");
     ws();need(raw[i++]===":","INVALID_JSON");o[k]=value(depth+1);ws();
     if(raw[i]==="}"){i++;return o}need(raw[i++]===",","INVALID_JSON");
    }
   }
   if(c==="["){
    i++;ws();const a=[];if(raw[i]==="]"){i++;return a}
    for(;;){need(a.length<LIMITS.items,"JSON_COMPLEXITY_LIMIT");a.push(value(depth+1));ws();if(raw[i]==="]"){i++;return a}need(raw[i++]===",","INVALID_JSON")}
   }
   for(const [token,v] of [["null",null],["true",true],["false",false]])if(raw.startsWith(token,i)){i+=token.length;return v}
   const start=i;if(raw[i]==="-")i++;
   need(i<raw.length&&/[0-9]/.test(raw[i]),"INVALID_JSON");
   while(i<raw.length&&/[0-9]/.test(raw[i]))i++;
   const token=raw.slice(start,i);
   need(/^-?(0|[1-9][0-9]*)$/.test(token)&&token!=="-0"&&Number.isSafeInteger(Number(token))&&![".","e","E"].includes(raw[i]),"UNSUPPORTED_NUMBER");
   return Number(token);
  }
  const result=value(0);ws();need(i===raw.length,"INVALID_JSON");return result;
 }
 function encode(value,max=LIMITS.bytes){
  const parts=[];let total=0,nodes=0;
  const emit=s=>{total+=bytes(s);need(total<=max,"ENCODE_SIZE_LIMIT");parts.push(s)};
  function walk(v,depth){
   need(depth<=LIMITS.depth&&++nodes<=LIMITS.nodes,"JSON_COMPLEXITY_LIMIT");
   if(v===null||typeof v==="boolean"){emit(JSON.stringify(v));return}
   if(typeof v==="string"){need(v.length<=max,"ENCODE_SIZE_LIMIT");emit(JSON.stringify(unicode(v)));return}
   if(typeof v==="number"){need(Number.isSafeInteger(v)&&!Object.is(v,-0),"UNSUPPORTED_NUMBER");emit(String(v));return}
   need(v!==null&&typeof v==="object","INVALID_OBJECT");
   const keys=Reflect.ownKeys(v);
   if(Array.isArray(v)){
    need(v.length<=LIMITS.items&&keys.length===v.length+1,"INVALID_ARRAY");emit("[");
    for(let i=0;i<v.length;i++){const d=Object.getOwnPropertyDescriptor(v,String(i));need(d?.enumerable&&Object.prototype.hasOwnProperty.call(d,"value"),"INVALID_ARRAY");if(i)emit(",");walk(d.value,depth+1)}
    emit("]");return;
   }
   need((Object.getPrototypeOf(v)===Object.prototype||Object.getPrototypeOf(v)===null)&&keys.length<=LIMITS.fields&&keys.every(k=>typeof k==="string"),"INVALID_OBJECT");
   emit("{");keys.sort().forEach((k,i)=>{const d=Object.getOwnPropertyDescriptor(v,k);need(d?.enumerable&&Object.prototype.hasOwnProperty.call(d,"value"),"INVALID_FIELDS");if(i)emit(",");emit(JSON.stringify(safeKey(k)));emit(":");walk(d.value,depth+1)});emit("}");
  }
  walk(value,0);return parts.join("");
 }
 const copy=v=>parse(encode(v)),eq=(a,b)=>encode(a)===encode(b);
 function exact(o,fields){need(o!==null&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===fields.length&&fields.every(k=>Object.prototype.hasOwnProperty.call(o,k)),"INVALID_FIELDS")}
 const hash=async s=>digest(await sha256(s));
 const trustedModel=copy(model),modelText=encode(trustedModel);
 need(trustedModel.version==="rc-public-preparation-v1","LEGACY_MODEL_UNSUPPORTED");
 async function legacyEntry(raw,parsed){
  rawSize(raw,LIMITS.legacyBytes);const doc=parsed??parse(raw,LIMITS.legacyBytes);
  need(doc!==null&&typeof doc==="object"&&!Array.isArray(doc),"INVALID_LEGACY");
  const kind=doc.version===trustedModel.version?"navigator":doc.version===dossier.VERSION?"dossier":null;
  need(kind!==null,"UNSUPPORTED_IMPORT_FORMAT");
  const restored=dossier.restore(trustedModel,doc).dossier;
  return {entry:{kind,source_digest:await hash(raw),content_digest:await hash(encode(restored,LIMITS.legacyBytes)),source_text:raw},records:restored.records.length};
 }
 async function assemble(scope,rawIdentity,rawConfig,rawLegacy){
  const expected=copy(scope),data=copy({identity:rawIdentity,configuration:rawConfig,legacy_imports:rawLegacy});
  const ids=identity.validate(data.identity,expected);
  need(Array.isArray(data.legacy_imports)&&data.legacy_imports.length<=LIMITS.legacyImports,"LEGACY_IMPORT_LIMIT");
  let total=0;const receipts=[],seen=new Set();
  for(const entry of data.legacy_imports){
   exact(entry,["kind","source_digest","content_digest","source_text"]);
   rawSize(entry.source_text,LIMITS.legacyBytes);total+=bytes(entry.source_text);need(total<=LIMITS.legacyTotal,"LEGACY_TOTAL_LIMIT");
   digest(entry.source_digest);digest(entry.content_digest);
  }
  const cfg=await configuration.validate(data.configuration,ids,expected);
  for(const entry of data.legacy_imports){
   const rebuilt=(await legacyEntry(entry.source_text)).entry;
   need(eq(entry,rebuilt),"LEGACY_RECEIPT_MISMATCH");
   need(!seen.has(rebuilt.content_digest),"DUPLICATE_LEGACY");seen.add(rebuilt.content_digest);receipts.push(rebuilt);
  }
  const body={version:VERSION,meaning:MEANING,scope:ids.scope,legacy_model_digest:await hash(modelText),identity:ids,configuration:cfg,legacy_imports:receipts};
  const result={...body,snapshot_digest:await hash(encode({profile:PROFILE,workspace:body}))};
  encode(result);return result;
 }
 async function validate(raw,scope){
  const state=copy(raw),expected=copy(scope);
  exact(state,["version","meaning","scope","legacy_model_digest","identity","configuration","legacy_imports","snapshot_digest"]);
  need(state.version===VERSION&&state.meaning===MEANING,"UNSUPPORTED_WORKSPACE");need(eq(state.scope,expected),"SCOPE_MISMATCH");
  digest(state.snapshot_digest);digest(state.legacy_model_digest);
  const result=await assemble(expected,state.identity,state.configuration,state.legacy_imports);
  need(state.legacy_model_digest===result.legacy_model_digest,"LEGACY_MODEL_DRIFT");
  need(state.snapshot_digest===result.snapshot_digest&&eq(state,result),"WORKSPACE_DIGEST_MISMATCH");return result;
 }
 function empty(scope){const expected=copy(scope),ids=identity.empty(expected);return assemble(expected,ids,configuration.empty(ids,expected),[])}
 function counts(state){return {models:state.identity.models.length,instances:state.identity.instances.length,links:state.identity.links.length,revisions:state.configuration.revisions.length,selections:state.configuration.selections.length,legacy_imports:state.legacy_imports.length}}
 const prefix=(old,incoming)=>old.length<=incoming.length&&old.every((x,i)=>eq(x,incoming[i]));
 function extension(current,incoming){
  return ["models","instances","links"].every(k=>prefix(current.identity[k],incoming.identity[k]))&&["revisions","selections"].every(k=>prefix(current.configuration[k],incoming.configuration[k]))&&prefix(current.legacy_imports,incoming.legacy_imports);
 }
 async function plan(rawCurrent,scope,raw){
  rawSize(raw,LIMITS.bytes);const doc=parse(raw),expected=copy(scope),current=await validate(rawCurrent,expected);
  const input_digest=await hash(raw);let result=current,status,format,reason,legacy_records=null;
  if(doc!==null&&typeof doc==="object"&&doc.version===VERSION){
   format="native";const incoming=await validate(doc,expected);
   if(eq(incoming,current)){status="duplicate";reason="ALREADY_PRESENT"}
   else if(extension(current,incoming)){result=incoming;status="ready";reason="APPEND_ONLY_EXTENSION"}
   else{status="conflict";reason="DIVERGENT_OR_REMOVED_HISTORY"}
  }else{
   const {entry,records}=await legacyEntry(raw,doc);format=entry.kind;legacy_records=records;
   if(current.legacy_imports.some(x=>x.content_digest===entry.content_digest)){status="duplicate";reason="ALREADY_PRESENT"}
   else{result=await assemble(expected,current.identity,current.configuration,[...current.legacy_imports,entry]);status="ready";reason="LEGACY_ARCHIVE_APPEND"}
  }
  return {preview:{version:"rc-import-preview-v1",status,format,reason,base_digest:current.snapshot_digest,input_digest,result_digest:status==="conflict"?null:result.snapshot_digest,before:counts(current),after:counts(result),legacy_records},result};
 }
 async function previewImport(current,scope,raw){return (await plan(current,scope,raw)).preview}
 async function confirmImport(current,scope,raw,preview,decision){
  if(decision==="cancel")return {status:"cancelled",workspace:await validate(current,scope)};
  need(decision==="confirm","CONFIRMATION_REQUIRED");const expected=copy(preview),p=await plan(current,scope,raw);
  need(eq(expected,p.preview),"STALE_OR_CHANGED_PREVIEW");need(p.preview.status!=="conflict","IMPORT_CONFLICT");
  return {status:p.preview.status==="duplicate"?"duplicate":"imported",workspace:p.result};
 }
 async function exportWorkspace(state,scope){return encode(await validate(state,scope))}
 // Additive shared bounded codec; v1 wire format and operations unchanged.
 const codec=Object.freeze({parse:raw=>parse(raw),encode:value=>encode(value),hashText:async raw=>{rawSize(raw,LIMITS.bytes);return hash(raw)}});
 return Object.freeze({VERSION,MEANING,PROFILE,LIMITS,empty,assemble,validate,exportWorkspace,previewImport,confirmImport,codec});
});
