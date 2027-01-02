// Public, data-only acquisition. Never execute remote source files.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, renameSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'

export const source = Object.freeze({ repository:'OpenRGD/openrgd.org', branch:'main', path:'data/ecosystem/directory.v1.json' })
const endpoint = 'https://api.github.com/repos/'+source.repository+'/contents/'+source.path+'?ref='+source.branch
const maxBytes = 65536
const groups = ['foundation','wam','specialist','resources']
const kinds = ['site','overview','archive','source']
const exactKeys = (value,keys) => value && typeof value==='object' && !Array.isArray(value) &&
  Object.keys(value).length===keys.length && keys.every(k=>Object.hasOwn(value,k))
const plain = (value,limit) => typeof value==='string' && value.trim()===value && value.length>0 && value.length<=limit && !/[\x00-\x1f\x7f]/.test(value)
const fail = message => { throw new Error(message) }

export function gitBlob(bytes) {
  return createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')
}
export function validateDirectory(bytes) {
  if (!Buffer.isBuffer(bytes) || bytes.length===0 || bytes.length>maxBytes) fail('invalid directory size')
  const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))
  if (!exactKeys(data,['version','scope','entries']) || data.version!==1 || !plain(data.scope,500) ||
      !Array.isArray(data.entries) || data.entries.length<6 || data.entries.length>60) fail('invalid directory schema')
  const keys=new Set(), urls=new Set()
  for (const e of data.entries) {
    if (!exactKeys(e,['key','group','name','url','kind','en','it']) ||
        !plain(e.key,80) || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(e.key) || keys.has(e.key) ||
        !groups.includes(e.group) || !kinds.includes(e.kind) || !plain(e.name,120) ||
        !plain(e.en,1200) || !plain(e.it,1200) || !plain(e.url,2048) || /[\\\s]/.test(e.url)) fail('invalid resource entry')
    const u=new URL(e.url)
    // The reviewed source owns the admitted host inventory. Consumers do
    // not maintain a second editable allowlist, but reject unsafe URL forms.
    const host=u.hostname
    if (u.protocol!=='https:' || u.username || u.password || u.port || u.search || u.hash ||
        u.href!==e.url || !/^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*$/.test(host) ||
        /(?:^|\.)(?:localhost|local|internal|test|invalid|example|onion|vercel\.app|pages\.dev|netlify\.app)$/.test(host) ||
        /%(?:0[0-9a-f]|1[0-9a-f]|7f|5c)/i.test(u.pathname) || urls.has(e.url)) fail('unsafe or duplicate resource URL')
    if (host==='github.com' && !/^\/OpenRGD\/[A-Za-z0-9._-]+\/?$/.test(u.pathname)) fail('unadmitted GitHub resource')
    keys.add(e.key); urls.add(e.url)
  }
  if (!groups.every(g=>data.entries.some(e=>e.group===g))) fail('missing navigation group')
  return data
}
export function receiptFor(bytes) {
  validateDirectory(bytes)
  return {version:1,...source,blob:gitBlob(bytes)}
}
export function verifySnapshot(bytes,receipt) {
  const expected=receiptFor(bytes)
  if (!exactKeys(receipt,Object.keys(expected)) || Object.keys(expected).some(k=>receipt[k]!==expected[k])) fail('local source receipt mismatch')
  return expected
}
export function decodeSource(response) {
  if (!response || response.type!=='file' || response.path!==source.path || response.encoding!=='base64' ||
      !/^[0-9a-f]{40}$/.test(response.sha??'') || !Number.isSafeInteger(response.size) || response.size<1 ||
      response.size>maxBytes || typeof response.content!=='string' || response.content.length>maxBytes*2) fail('invalid source response')
  const encoded=response.content.replace(/[\r\n]/g,'')
  if (!/^[A-Za-z0-9+/]+={0,2}$/.test(encoded)) fail('invalid source encoding')
  const bytes=Buffer.from(encoded,'base64')
  if (bytes.length!==response.size || bytes.toString('base64')!==encoded || gitBlob(bytes)!==response.sha) fail('source blob mismatch')
  const receipt=receiptFor(bytes)
  return {bytes,receipt}
}
export function planSync(current,receipt,response) {
  verifySnapshot(current,receipt)
  const next=decodeSource(response)
  return {changed:next.receipt.blob!==receipt.blob,...next}
}
const directoryPath=fileURLToPath(new URL('../data/ecosystem/directory.v1.json',import.meta.url))
const receiptPath=fileURLToPath(new URL('../data/ecosystem/directory.v1.receipt.json',import.meta.url))
async function main(mode) {
  if (!['--check','--apply','--verify'].includes(mode)) fail('choose --check, --apply or --verify')
  const current=readFileSync(directoryPath), receipt=JSON.parse(readFileSync(receiptPath,'utf8'))
  verifySnapshot(current,receipt)
  if (mode==='--verify') { console.log('ECOSYSTEM_SNAPSHOT_OK '+receipt.blob); return }
  const response=await fetch(endpoint,{headers:{Accept:'application/vnd.github+json','User-Agent':'OpenRGD-ecosystem-sync'},redirect:'error',signal:AbortSignal.timeout(15000)})
  if (!response.ok) fail('canonical source unavailable: HTTP '+response.status)
  const plan=planSync(current,receipt,await response.json())
  if (!plan.changed) { console.log('ECOSYSTEM_SYNC_CURRENT '+receipt.blob); return }
  if (mode==='--check') { console.log('ECOSYSTEM_UPDATE_AVAILABLE '+plan.receipt.blob); return }
  // Worktree only. The workflow validates both files before a single Git
  // commit. A failed acquisition or build cannot affect the live site.
  const a=directoryPath+'.sync-tmp', b=receiptPath+'.sync-tmp'
  try {
    writeFileSync(a,plan.bytes,{flag:'wx'})
    writeFileSync(b,JSON.stringify(plan.receipt,null,2)+'\n',{flag:'wx'})
    renameSync(a,directoryPath)
    try { renameSync(b,receiptPath) } catch(error) { writeFileSync(directoryPath,current); throw error }
  } finally { rmSync(a,{force:true}); rmSync(b,{force:true}) }
  verifySnapshot(readFileSync(directoryPath),JSON.parse(readFileSync(receiptPath,'utf8')))
  console.log('ECOSYSTEM_SYNC_PREPARED '+plan.receipt.blob)
}
if (process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  main(process.argv[2]).catch(error=>{console.error('ECOSYSTEM_SYNC_FAILED: '+error.message);process.exitCode=1})
}
