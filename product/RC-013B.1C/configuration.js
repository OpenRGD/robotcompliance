/* RC-013B.1C — documentary configuration only; platform SHA-256. */
(function(root,factory){
  const node=typeof module==='object'&&module.exports;
  const identity=node?require('../RC-013B.1B/identity.js'):root.RCRobotIdentity;
  const cryptoApi=node?require('node:crypto').webcrypto:root.crypto;
  if(!identity)throw Error('IDENTITY_MODEL_UNAVAILABLE');
  const api=factory(identity,async value=>{
    if(!cryptoApi?.subtle||typeof TextEncoder!=='function')throw Error('SHA256_UNAVAILABLE');
    const bytes=await cryptoApi.subtle.digest('SHA-256',new TextEncoder().encode(value));
    return 'sha256:'+Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('');
  });
  if(node)module.exports=api;else root.RCRobotConfiguration=api;
})(typeof globalThis!=='undefined'?globalThis:this,function configurationFactory(identity,sha256) {
  "use strict";
  const VERSION="rc-configuration-revisions-v1",MEANING="OFFLINE_DOCUMENTARY_CONFIGURATION_ONLY",PROFILE="RC_CONFIG_SNAPSHOT_SHA256_V1";
  const CLASSES=["declared_instance","reported_observation","simulation"];
  const CATEGORIES=["hardware","software","firmware","parameters","bindings_calibration","context_sources"];
  const STATES=["known","partial","unknown","not_collected"];
  const DIGEST_KINDS=["archive_sha256","openrgd_source_tree_sha256_v1","artifact_sha256","source_receipt_sha256"];
  const LIMITS=Object.freeze({revisions:200,entries:32,sources:16,commitments:32,selections:200,bytes:1024*1024});
  const INPUT_FIELDS=["id","instance_id","observation_class","previous_revision_id","previous_digest","captured_at","capture_ref","coverage","commitments","source_link_ids"];
  const RECORD_FIELDS=INPUT_FIELDS.filter(x=>x!=="source_link_ids").concat(["model_id","instance_kind","source_refs","snapshot_digest"]);
  const need=(v,code)=>{if(!v)throw Error(code)};
  function exact(o,fields){
    need(o!==null&&typeof o==="object"&&!Array.isArray(o)&&(Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null),"INVALID_OBJECT");
    const keys=Reflect.ownKeys(o);
    need(keys.length===fields.length&&fields.every(k=>Object.prototype.hasOwnProperty.call(o,k))&&keys.every(k=>{
      const d=Object.getOwnPropertyDescriptor(o,k);return typeof k==="string"&&d.enumerable&&Object.prototype.hasOwnProperty.call(d,"value");
    }),"INVALID_FIELDS");
  }
  function rows(v,max,read){
    need(Array.isArray(v)&&v.length<=max,"ARRAY_LIMIT");
    need(Reflect.ownKeys(v).length===v.length+1,"INVALID_ARRAY");
    const result=[];
    for(let i=0;i<v.length;i++){
      const d=Object.getOwnPropertyDescriptor(v,String(i));
      need(d&&d.enumerable&&Object.prototype.hasOwnProperty.call(d,"value"),"INVALID_ARRAY");
      result.push(read(d.value));
    }
    return result;
  }
  function text(v,max){
    need(typeof v==="string"&&v.length>0&&v===v.trim()&&!/[\u0000-\u001f\u007f-\u009f]/.test(v),"INVALID_TEXT");
    let count=0;for(const c of v){const cp=c.codePointAt(0);need(cp<0xd800||cp>0xdfff,"INVALID_UNICODE");count++}
    need(count<=max,"TEXT_LIMIT");return v;
  }
  const nullable=(v,max)=>v===null?null:text(v,max);
  function id(v){need(typeof v==="string"&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(v)&&v===v.trim(),"INVALID_ID");return v}
  const nullId=v=>v===null?null:id(v);
  function choice(v,values){need(values.includes(v),"INVALID_ENUM");return v}
  function digest(v){need(typeof v==="string"&&/^sha256:[0-9a-f]{64}$/.test(v)&&v.length===71,"INVALID_DIGEST");return v}
  const nullDigest=v=>v===null?null:digest(v);
  function time(v){
    if(v===null)return null;
    need(typeof v==="string"&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z$/.test(v)&&v.length===24,"INVALID_CAPTURE_TIME");
    const d=new Date(v);need(Number.isFinite(d.getTime())&&d.toISOString()===v,"INVALID_CAPTURE_TIME");return v;
  }
  // Internal canonical encoding of validated closed records only; no floats, arbitrary object keys or Unicode normalization.
  function canonical(v){
    if(v===null||typeof v==="string")return JSON.stringify(v);
    if(Array.isArray(v))return "["+v.map(canonical).join(",")+"]";
    return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
  }
  function utf8Size(v){let size=0;for(const c of v){const p=c.codePointAt(0);size+=p<=0x7f?1:p<=0x7ff?2:p<=0xffff?3:4}return size}
  function context(raw,scope){
    const base=identity.validate(raw,scope);
    return {scope:base.scope,instances:new Map(base.instances.map(i=>[i.id,i])),links:new Map(base.links.map(l=>[l.id,l]))};
  }
  function linked(ctx,unit,linkId){
    const l=ctx.links.get(id(linkId));
    need(l&&((l.target_kind==="instance"&&l.target_id===unit.id)||(l.target_kind==="model"&&unit.model_id!==null&&l.target_id===unit.model_id)),"SOURCE_SCOPE_MISMATCH");
    return l;
  }
  function copyLink(link){return {...link,source:{...link.source}}}
  function sameLink(raw,expected){
    exact(raw,["id","target_kind","target_id","source","state"]);
    exact(raw.source,["kind","namespace","generation","local_id","subject_kind","source_revision","provenance_ref"]);
    need(["id","target_kind","target_id","state"].every(k=>raw[k]===expected[k])&&Object.keys(expected.source).every(k=>raw.source[k]===expected.source[k]),"SOURCE_REFERENCE_CHANGED");
    return copyLink(expected);
  }
  function unique(v,key,code){const seen=new Set();for(const x of v){const k=key(x);need(!seen.has(k),code);seen.add(k)}return v}
  function readBody(raw,ctx,stored){
    exact(raw,stored?RECORD_FIELDS:INPUT_FIELDS);
    const instance_id=id(raw.instance_id),unit=ctx.instances.get(instance_id);
    need(unit,"INSTANCE_REFERENCE_INVALID");
    if(stored)need(raw.model_id===unit.model_id&&raw.instance_kind===unit.kind,"IDENTITY_BINDING_CHANGED");
    const observation_class=choice(raw.observation_class,CLASSES);
    need(observation_class==="declared_instance"||(observation_class==="simulation"&&unit.kind==="simulated")||(observation_class==="reported_observation"&&unit.kind==="physical"),"OBSERVATION_CLASS_MISMATCH");
    const refs=unique(stored?rows(raw.source_refs,LIMITS.sources,l=>{
      exact(l,["id","target_kind","target_id","source","state"]);return sameLink(l,linked(ctx,unit,l.id));
    }):rows(raw.source_link_ids,LIMITS.sources,l=>copyLink(linked(ctx,unit,l))),l=>l.id,"DUPLICATE_SOURCE");
    const refIds=new Set(refs.map(l=>l.id));
    const sourceLink=v=>{if(v===null)return null;need(refIds.has(id(v)),"SOURCE_NOT_CAPTURED");return v};
    // A reported observation requires an explicit instance-level reference but remains an unverified report.
    if(observation_class==="reported_observation"||observation_class==="simulation")
      need(refs.some(l=>l.target_kind==="instance"&&l.target_id===unit.id),"INSTANCE_SOURCE_REQUIRED");
    exact(raw.coverage,CATEGORIES);
    const coverage={};
    for(const category of CATEGORIES){
      const c=raw.coverage[category];exact(c,["state","entries"]);
      const state=choice(c.state,STATES),entries=unique(rows(c.entries,LIMITS.entries,e=>{
        exact(e,["key","value","source_link_id"]);return {key:text(e.key,100),value:nullable(e.value,240),source_link_id:sourceLink(e.source_link_id)};
      }),e=>e.key,"DUPLICATE_ENTRY");
      need(state==="known"?entries.length>0&&entries.every(e=>e.value!==null):state==="partial"?entries.length>0:entries.length===0,"COVERAGE_STATE_MISMATCH");
      coverage[category]={state,entries};
    }
    const commitments=unique(rows(raw.commitments,LIMITS.commitments,c=>{
      exact(c,["kind","reference","digest","source_link_id"]);
      return {kind:choice(c.kind,DIGEST_KINDS),reference:text(c.reference,240),digest:nullDigest(c.digest),source_link_id:sourceLink(c.source_link_id)};
    }),c=>JSON.stringify([c.kind,c.reference,c.source_link_id]),"DUPLICATE_COMMITMENT");
    const previous_revision_id=nullId(raw.previous_revision_id),previous_digest=nullDigest(raw.previous_digest);
    need((previous_revision_id===null)===(previous_digest===null),"PREDECESSOR_PAIR_REQUIRED");
    return {id:id(raw.id),instance_id,model_id:unit.model_id,instance_kind:unit.kind,observation_class,
      previous_revision_id,previous_digest,captured_at:time(raw.captured_at),capture_ref:text(raw.capture_ref,240),coverage,commitments,source_refs:refs};
  }
  const streamKey=r=>JSON.stringify([r.instance_id,r.observation_class]);
  function preimage(scope,body){return canonical({profile:PROFILE,version:VERSION,meaning:MEANING,scope,revision:body})}
  async function hash(scope,body){return digest(await sha256(preimage(scope,body)))}
  function parse(raw,ctx){
    exact(raw,["version","meaning","scope","revisions","selections"]);
    need(raw.version===VERSION&&raw.meaning===MEANING,"UNSUPPORTED_CONFIGURATION_FORMAT");
    exact(raw.scope,["organization_id","project_id"]);
    need(raw.scope.organization_id===ctx.scope.organization_id&&raw.scope.project_id===ctx.scope.project_id,"SCOPE_MISMATCH");
    const revisions=rows(raw.revisions,LIMITS.revisions,r=>({...readBody(r,ctx,true),snapshot_digest:digest(r.snapshot_digest)}));
    const byId=new Map(),heads=new Map();
    for(const r of revisions){
      need(!byId.has(r.id),"DUPLICATE_REVISION");
      const prev=heads.get(streamKey(r));
      need(r.previous_revision_id===(prev?.id??null)&&r.previous_digest===(prev?.snapshot_digest??null),"PREDECESSOR_MISMATCH");
      byId.set(r.id,r);heads.set(streamKey(r),r);
    }
    const selections=unique(rows(raw.selections,LIMITS.selections,s=>{
      exact(s,["instance_id","revision_id"]);const instance_id=id(s.instance_id),revision_id=id(s.revision_id);
      need(byId.get(revision_id)?.instance_id===instance_id,"SELECTION_SCOPE_MISMATCH");return {instance_id,revision_id};
    }),s=>s.instance_id,"DUPLICATE_SELECTION");
    const state={version:VERSION,meaning:MEANING,scope:ctx.scope,revisions,selections};
    need(utf8Size(canonical(state))<=LIMITS.bytes,"CONFIGURATION_SIZE_LIMIT");
    return {state,byId,heads};
  }
  async function verify(parsed){
    for(const r of parsed.state.revisions){
      const {snapshot_digest,...body}=r;
      need(await hash(parsed.state.scope,body)===snapshot_digest,"SNAPSHOT_DIGEST_MISMATCH");
    }
    return parsed.state;
  }
  function empty(rawIdentity,scope){
    const ctx=context(rawIdentity,scope);
    return {version:VERSION,meaning:MEANING,scope:ctx.scope,revisions:[],selections:[]};
  }
  async function validate(raw,rawIdentity,scope){return verify(parse(raw,context(rawIdentity,scope)))}
  async function appendRevision(raw,rawIdentity,scope,input){
    // All untrusted arguments normalized synchronously before first await.
    const ctx=context(rawIdentity,scope),p=parse(raw,ctx),body=readBody(input,ctx,false);
    need(!p.byId.has(body.id),"DUPLICATE_REVISION");
    need(p.state.revisions.length<LIMITS.revisions,"ARRAY_LIMIT");
    const prev=p.heads.get(streamKey(body));
    need(body.previous_revision_id===(prev?.id??null)&&body.previous_digest===(prev?.snapshot_digest??null),"PREDECESSOR_MISMATCH");
    // Check candidate aggregate size with an equal-length placeholder before hashing.
    const candidate=parse({...p.state,revisions:[...p.state.revisions,{...body,snapshot_digest:"sha256:"+"0".repeat(64)}]},ctx).state;
    await verify(p);
    const snapshot_digest=await hash(ctx.scope,body);
    candidate.revisions[candidate.revisions.length-1].snapshot_digest=snapshot_digest;
    return candidate;
  }
  async function selectRevision(raw,rawIdentity,scope,instanceId,revisionId){
    const ctx=context(rawIdentity,scope),p=parse(raw,ctx),instance_id=id(instanceId),revision_id=id(revisionId);
    need(p.byId.get(revision_id)?.instance_id===instance_id,"SELECTION_SCOPE_MISMATCH");
    await verify(p);
    return parse({...p.state,selections:[...p.state.selections.filter(s=>s.instance_id!==instance_id),{instance_id,revision_id}]},ctx).state;
  }
  async function compareRevisions(raw,rawIdentity,scope,leftId,rightId){
    const p=parse(raw,context(rawIdentity,scope)),left=p.byId.get(id(leftId)),right=p.byId.get(id(rightId));
    need(left&&right&&left.instance_id===right.instance_id,"COMPARISON_SCOPE_MISMATCH");
    await verify(p);
    const differences=[],coverage_changes=[];
    for(const category of CATEGORIES){
      const a=left.coverage[category],b=right.coverage[category];
      if(a.state!==b.state)coverage_changes.push({category,left:a.state,right:b.state});
      const am=new Map(a.entries.map(e=>[e.key,e])),bm=new Map(b.entries.map(e=>[e.key,e]));
      for(const key of [...new Set([...am.keys(),...bm.keys()])].sort()){
        const x=am.get(key),y=bm.get(key);
        if(!x||!y||x.value!==y.value||x.source_link_id!==y.source_link_id){
          differences.push({category,key,left:x??null,right:y??null,kind:!x||!y||x.value===null||y.value===null?"missing_or_unknown":x.value!==y.value?"reported_value_difference":"source_reference_difference"});
        }
      }
    }
    const source_context_changed=canonical(left.source_refs)!==canonical(right.source_refs)||canonical(left.commitments)!==canonical(right.commitments)||left.capture_ref!==right.capture_ref;
    return {meaning:"DOCUMENTARY_COMPARISON_ONLY",instance_id:left.instance_id,left_revision_id:left.id,right_revision_id:right.id,
      left_class:left.observation_class,right_class:right.observation_class,coverage_changes,differences,source_context_changed,
      review_candidate:coverage_changes.length>0||differences.length>0||source_context_changed||left.observation_class!==right.observation_class};
  }
  return Object.freeze({VERSION,MEANING,PROFILE,LIMITS,CATEGORIES:Object.freeze(CATEGORIES),empty,validate,appendRevision,selectRevision,compareRevisions});
});
