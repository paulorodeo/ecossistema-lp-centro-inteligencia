import assert from 'node:assert/strict';
import {writeFileSync,mkdirSync,readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {Store} from '../src/core/store.ts';
const entry=await import(pathToFileURL(resolve('dist/server/server.js')).href);
const db=new SQLiteDatabase(':memory:');
const binding={prepare(sql:string){return{bind(...params:unknown[]){return{async all(){return{results:await db.all(sql,params)}},sql,params}}}},async batch(statements:{sql:string;params:unknown[]}[]){await db.batch(statements)}};
const store=new Store(db);
await store.addEvidence({id:'ssr-proof',moduleId:'governanca',dimension:'documentation',kind:'document',title:'Documento de referência',locator:'private/secret-location',sha256:'b'.repeat(64),method:'sha256_local',visibility:'public'},'local-verifier');
await store.append({schemaVersion:'1.0.0',id:'ssr-doc',occurredAt:'2026-11-12T00:00:00Z',source:'local-test',moduleId:'governanca',dimension:'documentation',state:'implementado',summary:'Documento conferido; implantação não comprovada.',visibility:'public',evidenceIds:['ssr-proof']},'local-test');await store.approve('ssr-doc','local-reviewer');
const env={DB:binding,INTEL_READER_TOKEN:'ssr-reader-isolated',INTEL_CLIENT_TOKEN:'ssr-client-isolated'};
try{
 assert.equal((await entry.default.fetch(new Request('https://ecosistema-lp.topleo.app/'),{})).status,503,'Sem binding precisa falhar fechado');
 const res=await entry.default.fetch(new Request('https://ecosistema-lp.topleo.app/'),env);const html=await res.text();assert.equal(res.status,200);assert.ok(html.includes('Luciano Pires — Knowledge Vault V2'));assert.ok(html.includes('Dimensão do patrimônio inventariado'));assert.ok(html.includes('Vault-V2.zip'));assert.ok(html.includes('Governança documental'));assert.ok(html.includes('Não verificado'));assert.ok(!html.includes('secret-location'));assert.ok(!html.includes(env.INTEL_READER_TOKEN));assert.equal(res.headers.get('cache-control'),'no-store');
 const restricted=await entry.default.fetch(new Request('https://ecosistema-lp.topleo.app/?view=development'),env);const gated=await restricted.text();assert.ok(gated.includes('Uma visão reservada.'));assert.ok(!gated.includes('secret-location'));
 const publicSummary=await entry.default.fetch(new Request('https://ecosistema-lp.topleo.app/informacoes-para-agente.json'),env);assert.equal(publicSummary.status,200);assert.ok(!(await publicSummary.text()).includes('secret-location'));
 mkdirSync('.local',{recursive:true});const css=readFileSync(resolve('dist/client',html.match(/href="([^\"]+\.css)"/)?.[1]?.replace(/^\//,'')??'missing.css'),'utf8');
 writeFileSync('.local/preview.html',html.replace('</head>',`<style>${css}</style></head>`));
 console.log(JSON.stringify({checks:4,passed:4,ssr:true,accessGate:true,bindingRequired:true,publicProjection:true,browser:'nao_executado',preview:'.local/preview.html'}));
}finally{db.close();}
