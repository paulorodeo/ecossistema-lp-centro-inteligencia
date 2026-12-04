import assert from 'node:assert/strict';
import {writeFileSync,mkdirSync,readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {exportJWK,generateKeyPair,SignJWT} from 'jose';
import {Store} from '../src/core/store.ts';
const entry=await import(pathToFileURL(resolve('dist/server/server.js')).href);
const db=new SQLiteDatabase(':memory:');
const binding={prepare(sql:string){return{bind(...params:unknown[]){return{async all(){return{results:await db.all(sql,params)}},sql,params}}}},async batch(statements:{sql:string;params:unknown[]}[]){await db.batch(statements)}};
const store=new Store(db);
await store.addEvidence({id:'ssr-proof',moduleId:'governanca',dimension:'documentation',kind:'document',title:'Documento de referência',locator:'private/secret-location',sha256:'b'.repeat(64),method:'sha256_local',visibility:'public'},'local-verifier');
await store.append({schemaVersion:'1.0.0',id:'ssr-doc',occurredAt:'2026-11-12T00:00:00Z',source:'local-test',moduleId:'governanca',dimension:'documentation',state:'implementado',summary:'Documento conferido; implantação não comprovada.',visibility:'public',evidenceIds:['ssr-proof']},'local-test');await store.approve('ssr-doc','local-reviewer');
const env={DB:binding,INTEL_READER_TOKEN:'ssr-reader-isolated',INTEL_CLIENT_TOKEN:'ssr-client-isolated'};
try{
 assert.equal((await entry.default.fetch(new Request('https://example.test/'),{})).status,503,'Sem binding precisa falhar fechado');
 const res=await entry.default.fetch(new Request('https://example.test/'),env);const html=await res.text();assert.equal(res.status,200);assert.ok(html.includes('Portal em homologação.'));assert.ok(html.includes('Governança documental'));assert.ok(html.includes('Não verificado'));assert.ok(!html.includes('secret-location'));assert.ok(!html.includes(env.INTEL_READER_TOKEN));assert.equal(res.headers.get('cache-control'),'no-store');
 const restricted=await entry.default.fetch(new Request('https://example.test/?view=development'),env);const gated=await restricted.text();assert.ok(gated.includes('Uma visão reservada.'));assert.ok(!gated.includes('secret-location'));
 const reviewerEnv={...env,INTEL_ACCESS_ISSUER:'https://qa.cloudflareaccess.com',INTEL_ACCESS_AUD:'qa-review',INTEL_ACCESS_EMAILS:'reviewer@example.test',INTEL_RATE_LIMIT:{limit:async()=>({success:true})}};
 for(const path of ['/revisao','/revisao/','/internal/reviews']){
  assert.equal((await entry.default.fetch(new Request('https://example.test'+path),reviewerEnv)).status,401);
 }
 const {publicKey,privateKey}=await generateKeyPair('RS256');
 const jwk={...await exportJWK(publicKey),kid:'review-key',alg:'RS256',use:'sig'};
 const originalFetch=globalThis.fetch;
 globalThis.fetch=async input=>{
  assert.equal(new URL(String(input)).href,'https://qa.cloudflareaccess.com/cdn-cgi/access/certs');
  return Response.json({keys:[jwk]});
 };
 try{
  const access=async (path:string,email:string)=>{
   const signed=await new SignJWT({email}).setIssuer(reviewerEnv.INTEL_ACCESS_ISSUER).setAudience(reviewerEnv.INTEL_ACCESS_AUD)
    .setProtectedHeader({alg:'RS256',kid:jwk.kid}).setSubject('reviewer-sub').setIssuedAt().setExpirationTime('5m').sign(privateKey);
   return await entry.default.fetch(new Request('https://example.test'+path,{headers:{'cf-access-jwt-assertion':signed}}),reviewerEnv);
  };
  assert.equal((await access('/revisao','outsider@example.test')).status,401);
  const page=await access('/revisao','reviewer@example.test');
  assert.equal(page.status,200);
  assert.ok((await page.text()).includes('Revisão de demandas e tarefas'));
  const queue=await access('/internal/reviews','reviewer@example.test');
  assert.equal(queue.status,200);
  assert.deepEqual(await queue.json(),{items:[]});
 }finally{globalThis.fetch=originalFetch;}
 const mcpEnv={...env,INTEL_DEPLOYMENT:'homologation',INTEL_HOSTNAME:'centro-inteligencia-hml.topleo.workers.dev'};
 async function mcp(id:number,method:string,params:unknown={}){
  const request=new Request('https://'+mcpEnv.INTEL_HOSTNAME+'/mcp',{
   method:'POST',headers:{'content-type':'application/json',accept:'application/json, text/event-stream'},
   body:JSON.stringify({jsonrpc:'2.0',id,method,params}),
  });
  const response:Response=await entry.default.fetch(request,mcpEnv);
  assert.equal(response.status,200);
  const raw=await response.text();
  return JSON.parse(response.headers.get('content-type')?.includes('text/event-stream')
   ?raw.split('\n').find(line=>line.startsWith('data: '))!.slice(6):raw);
 }
 const id='2025-11-25';
 const tools=['get_completed_deliveries','get_pending_decisions','get_project_status'];
 const init=await mcp(1,'initialize',{protocolVersion:id,capabilities:{},clientInfo:{name:'ssr-fixture',version:'1.0.0'}});
 assert.equal(init.result.protocolVersion,id);
 const list=await mcp(2,'tools/list');
 assert.deepEqual(list.result.tools.map((tool:{name:string})=>tool.name).sort(),tools);
 for(const [i,name] of tools.entries()){
  const rpc=await mcp(3+i,'tools/call',{name,arguments:{}});
  assert.ok(rpc.result.structuredContent);
  assert.doesNotMatch(JSON.stringify(rpc.result.structuredContent),/14h46|horas humanas|raio-x-negocio|catalogo-frases|secret-location|locator|actor/i);
 }
 for(const host of ['ecosistema-lp.topleo.app','ecossistema-lp.topleo.app']){
  assert.equal((await entry.default.fetch(new Request('https://'+host+'/mcp'),mcpEnv)).status,404);
 }
 const publicSummary=await entry.default.fetch(new Request('https://example.test/informacoes-para-agente.json'),env);assert.equal(publicSummary.status,200);assert.ok(!(await publicSummary.text()).includes('secret-location'));
 mkdirSync('.local',{recursive:true});const css=readFileSync(resolve('dist/client',html.match(/href="([^\"]+\.css)"/)?.[1]?.replace(/^\//,'')??'missing.css'),'utf8');
 writeFileSync('.local/preview.html',html.replace('</head>',`<style>${css}</style></head>`));
 console.log(JSON.stringify({passed:true,ssr:true,accessGate:true,reviewerJwtFixture:true,mcpThroughWorkerEntrypoint:true,bindingRequired:true,publicProjection:true,browser:'nao_executado',preview:'.local/preview.html'}));
}finally{db.close();}
