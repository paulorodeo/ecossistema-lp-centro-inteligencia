import {Miniflare} from 'miniflare';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {resolve,relative} from 'node:path';
import {randomBytes,createHash} from 'node:crypto';
const root=resolve('.cloudflare/output/v0/workers/default/bundle'),modules={};
function walk(dir){for(const f of readdirSync(dir,{withFileTypes:true})){const p=resolve(dir,f.name);if(f.isDirectory())walk(p);else if(p.endsWith('.js'))modules[relative(root,p)]={type:'esm',contents:readFileSync(p,'utf8')};}}walk(root);
const config=JSON.parse(readFileSync('.cloudflare/output/v0/workers/default/worker.config.json','utf8'));
delete config.assets;delete config.env.ASSETS;for(const key of ['INTEL_ACCESS_ISSUER','INTEL_ACCESS_AUD','INTEL_ACCESS_EMAILS','INTEL_RATE_LIMIT'])delete config.env[key];
config.manifest={mainModule:'index.js',modulesRoot:root,modules};
const tokens=Object.fromEntries(['READER','CLIENT','WRITER','VERIFIER','REVIEWER'].map(r=>[r,randomBytes(32).toString('hex')]));
for(const [role,value]of Object.entries(tokens))config.env['INTEL_'+role+'_TOKEN']={type:'text',value};
const mf=new Miniflare({workers:[{config}],telemetry:{enabled:false}}),checks=[];
try{
 const db=await mf.getD1Database('DB');
 const sql=readFileSync('migrations/0001.sql','utf8');
 const statements=sql.split(/;\s*(?=(?:CREATE|INSERT|PRAGMA)\b)/i).map(s=>s.trim().replace(/;$/,'')).filter(Boolean);
 await db.batch(statements.map(s=>db.prepare(s)));checks.push('migração D1 e triggers em workerd');
 const req=(path,role,body)=>mf.dispatchFetch('http://localhost'+path,{...(body?{method:'POST',body:JSON.stringify(body)}:{}),headers:{...(role?{authorization:'Bearer '+tokens[role]}:{}),'content-type':'application/json'}});
 let r=await req('/');assert.equal(r.status,200);const html=await r.text();assert.ok(html.includes('Portal em homologação.'));checks.push('SSR em workerd');
 const proof={id:'runtime-proof',moduleId:'inteligencia',dimension:'tests',kind:'test_report',title:'Teste isolado do runtime',locator:'private/runtime',sha256:'a'.repeat(64),method:'test_report',visibility:'public'};
 assert.equal((await req('/internal/evidence','WRITER',proof)).status,401);
 assert.equal((await req('/internal/evidence','VERIFIER',proof)).status,201);
 const event={schemaVersion:'1.0.0',id:'runtime-event',occurredAt:new Date().toISOString(),source:'runtime-test',moduleId:'inteligencia',dimension:'tests',state:'testado',summary:'Teste isolado de persistência.',visibility:'public',evidenceIds:[proof.id]};
 assert.equal((await req('/internal/events','READER',event)).status,401);
 const responses=await Promise.all([req('/internal/events','WRITER',event),req('/internal/events','WRITER',event)]);assert.ok(responses.every(r=>r.status===201));
 assert.equal((await db.prepare('SELECT COUNT(*) AS n FROM events WHERE id=?').bind(event.id).first()).n,1);checks.push('papéis separados e idempotência concorrente D1');
 assert.equal((await req('/internal/events/'+event.id+'/approve','REVIEWER',{})).status,200);
 r=await req('/informacoes-para-agente.json');const data=await r.json();assert.equal(data.modules.find(m=>m.id==='inteligencia').states.tests.state,'testado');assert.ok(!JSON.stringify(data).includes('private/runtime'));checks.push('aprovação e projeção pública sanitizada');
 await assert.rejects(()=>db.prepare('UPDATE events SET summary=? WHERE id=?').bind('alterado',event.id).run(),/append_only/);checks.push('imutabilidade por trigger D1');
 const before=await db.prepare('SELECT COUNT(*) AS n FROM audit').first();await assert.rejects(()=>db.batch([db.prepare("INSERT INTO audit VALUES('rollback-test','now','test','test','test','{}')"),db.prepare('UPDATE events SET summary=? WHERE id=?').bind('alterado',event.id)]));const after=await db.prepare('SELECT COUNT(*) AS n FROM audit').first();assert.equal(after.n,before.n);checks.push('batch D1 atômico com rollback');
 assert.equal((await req('/api/v1/modules?view=development')).status,401);assert.equal((await req('/api/v1/modules?view=client','CLIENT')).status,200);assert.equal((await req('/api/v1/modules?view=development','CLIENT')).status,401);checks.push('isolamento público cliente desenvolvimento');
 for(const path of ['/revisao','/revisao/','/internal/reviews'])assert.equal((await req(path)).status,401);
 checks.push('revisão e fila fechadas sem JWT autorizado');
 const mcpUrl='https://centro-inteligencia-hml.topleo.workers.dev/mcp';
 const mcpReq=(id,method,params={})=>mf.dispatchFetch(mcpUrl,{method:'POST',headers:{'content-type':'application/json',accept:'application/json, text/event-stream'},body:JSON.stringify({jsonrpc:'2.0',id,method,params})});
 const mcpJson=async response=>{const raw=await response.text();if(response.headers.get('content-type')?.includes('text/event-stream'))return JSON.parse(raw.split('\n').find(line=>line.startsWith('data: ')).slice(6));return JSON.parse(raw)};
 let mr=await mcpReq(50,'initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'workerd-test',version:'1.0.0'}});assert.equal(mr.status,200);assert.equal((await mcpJson(mr)).result.protocolVersion,'2025-11-25');
 mr=await mcpReq(51,'tools/list');let listed=await mcpJson(mr);assert.deepEqual(listed.result.tools.map(t=>t.name).sort(),['get_completed_deliveries','get_pending_decisions','get_project_status']);
 for(const [id,name] of [[52,'get_project_status'],[53,'get_completed_deliveries'],[54,'get_pending_decisions']]){mr=await mcpReq(id,'tools/call',{name,arguments:{}});assert.equal(mr.status,200);const result=await mcpJson(mr);assert.ok(result.result.structuredContent);assert.doesNotMatch(JSON.stringify(result.result.structuredContent),/generatedAt|lastVerifiedAt|occurredAt|recordedAt|verifiedAt|verifiedBy|evidenceIds|locator|actor|\/home\//i);}
 mr=await mcpReq(55,'tools/call',{name:'get_project_status',arguments:{unexpected:true}});let invalid=await mcpJson(mr);assert.ok(invalid.error||invalid.result?.isError);
 mr=await mcpReq(56,'tools/call',{name:'approve_demand',arguments:{}});invalid=await mcpJson(mr);assert.ok(invalid.error||invalid.result?.isError);
 for(const host of ['ecosistema-lp.topleo.app','ecossistema-lp.topleo.app']){
  assert.equal((await mf.dispatchFetch('https://'+host+'/mcp',{method:'POST',headers:{'content-type':'application/json'},body:'{}'})).status,404);
 }
 checks.push('MCP local compatível com protocolo 2025: initialize, três ferramentas read-only, projeção sem datas pessoais, parâmetros inválidos e host restrito');
 const report={at:new Date().toISOString(),passed:true,checks,bundleSha256:createHash('sha256').update(JSON.stringify(modules)).digest('hex'),scope:'workerd/Miniflare com D1 local descartável; sem D1 remoto, publicação ou homologação de Access.'};console.log(JSON.stringify(report));
}finally{await mf.dispose();}
