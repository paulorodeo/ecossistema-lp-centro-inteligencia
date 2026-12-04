import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {Store} from '../src/core/store.ts';
import {createApi} from '../src/core/api.ts';
import {openapi,eventContract} from '../src/core/openapi.ts';
import {validateEvent} from '../src/core/model.ts';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);const Ajv=require('ajv');
const auth={reader:'reader-test-distinct',client:'client-test-distinct',writer:'writer-test-distinct',verifier:'verifier-test-distinct',reviewer:'reviewer-test-distinct'};
const event=(id='evt-one',extra:Record<string,unknown>={})=>({schemaVersion:'1.0.0',id,occurredAt:'2026-11-12T00:00:00Z',source:'codex-local',moduleId:'portal',dimension:'implementation',state:'implementado',summary:'Artefato do portal conferido.',visibility:'public',evidenceIds:[],...extra});
const proof=(id='proof-one',extra:Record<string,unknown>={})=>({id,moduleId:'portal',dimension:'implementation',kind:'artifact',title:'Artefato de implementação',locator:'interno/artefato.ts',sha256:'a'.repeat(64),method:'sha256_local',visibility:'public',...extra});
const request=(path:string,method='GET',body?:unknown,token?:string)=>new Request('http://127.0.0.1'+path,{method,headers:{...(body?{'content-type':'application/json'}:{}),...(token?{authorization:`Bearer ${token}`}:{})},...(body?{body:JSON.stringify(body)}:{})});
function setup(){const db=new SQLiteDatabase(':memory:');const store=new Store(db);return {db,store,api:createApi(store,auth)};}

test('estados independentes e desconhecidos não viram sucesso',async()=>{const {db,store}=setup();const data=await store.view('public');assert.equal(data.modules.length,8);for(const m of data.modules)for(const s of Object.values(m.states))assert.equal(s.state,'nao_verificado');db.close();});
test('alegação textual persiste mas não pode ser aprovada nem promover estado',async()=>{const {db,store}=setup();await store.append(event(),'codex');assert.equal((await store.view('development')).events[0].verification,'nao_verificado');await assert.rejects(store.approve('evt-one','reviewer'),/evidência/);assert.equal((await store.view('public')).events.length,0);db.close();});
test('evidência compatível e revisão promovem somente uma dimensão',async()=>{const {db,store}=setup();await store.addEvidence(proof(),'verifier');await store.append(event('evt-one',{evidenceIds:['proof-one']}),'writer');assert.equal((await store.view('public')).events.length,0);await store.approve('evt-one','reviewer');const m=(await store.view('public')).modules.find(m=>m.id==='portal')!;assert.equal(m.states.implementation.state,'implementado');assert.equal(m.states.production.state,'nao_verificado');assert.equal(m.states.tests.state,'nao_verificado');db.close();});
test('idempotência e colisão de evento são distintas',async()=>{const {db,store}=setup();assert.equal((await store.append(event(),'writer')).replayed,false);assert.equal((await store.append(event(),'writer')).replayed,true);await assert.rejects(store.append(event('evt-one',{summary:'Outra alegação.'}),'writer'),/ID/);assert.equal((await store.history()).length,1);db.close();});
test('correção não apaga histórico e não vaza correção interna',async()=>{const {db,store}=setup();await store.addEvidence(proof(),'verifier');await store.append(event('old',{evidenceIds:['proof-one']}),'writer');await store.approve('old','reviewer');await store.append(event('new',{state:'em_desenvolvimento',occurredAt:'2026-11-12T00:01:00Z',evidenceIds:['proof-one'],supersedes:'old'}),'writer');assert.equal((await store.view('public')).events.length,1);await store.approve('new','reviewer');const view=await store.view('public');assert.equal(view.events.length,2);assert.equal(view.modules.find(m=>m.id==='portal')!.states.implementation.state,'em_desenvolvimento');assert.throws(()=>db.connection.exec("DELETE FROM events WHERE id='old'"),/append_only/);assert.throws(()=>db.connection.exec("UPDATE events SET state='publicado'"),/append_only/);assert.throws(()=>db.connection.exec('DELETE FROM approvals'),/append_only/);db.close();});
test('evidência de documento não prova teste ou produção',async()=>{const {db,store}=setup();await store.addEvidence(proof('doc',{dimension:'tests',kind:'document'}),'verifier');await store.append(event('claim-test',{dimension:'tests',state:'testado',evidenceIds:['doc']}),'writer');await assert.rejects(store.approve('claim-test','reviewer'),/evidência/);await assert.rejects(store.append(event('bad-dimension',{dimension:'production',state:'implementado'}),'writer'),/incompatível/);db.close();});
test('autorizações de escrita, verificação, revisão e leitura são distintas',async()=>{const {db,api}=setup();assert.equal((await api(request('/internal/events','POST',event()))).status,401);assert.equal((await api(request('/internal/events','POST',event(),auth.reader))).status,401);assert.equal((await api(request('/internal/evidence','POST',proof(),auth.writer))).status,401);assert.equal((await api(request('/internal/events','POST',event(),auth.writer))).status,201);assert.equal((await api(request('/internal/events/evt-one/approve','POST',{},auth.writer))).status,401);assert.equal((await api(request('/api/v1/status?view=development'))).status,401);assert.equal((await api(request('/api/v1/status?view=development','GET',undefined,auth.client))).status,401);assert.equal((await api(request('/api/v1/status?view=development','GET',undefined,auth.reader))).status,200);assert.equal((await api(request('/api/v1/status','POST',{}))).status,405);db.close();});
test('fila de revisão é privada e expõe apenas pendências ao revisor',async()=>{const db=new SQLiteDatabase(':memory:'),store=new Store(db);await store.append(event(),'writer');const api=createApi(store,{...auth,reviewerIdentity:async r=>r.headers.get('x-reviewer')});assert.equal((await api(request('/internal/reviews'))).status,401);const res=await api(new Request('http://127.0.0.1/internal/reviews',{headers:{'x-reviewer':'reviewer@example.test'}}));assert.equal(res.status,200);const data=await res.json() as {items:{id:string;canApprove:boolean}[]};assert.equal(data.items.length,1);assert.equal(data.items[0].id,'evt-one');assert.equal(data.items[0].canApprove,false);db.close();});
test('escrita rejeita dados inválidos, campos extras e tamanho excessivo',async()=>{const {db,api}=setup();assert.equal((await api(request('/internal/events','POST',event('bad',{actor:'forjado'}),auth.writer))).status,422);assert.equal((await api(request('/internal/events','POST',event('big',{summary:'x'.repeat(40000)}),auth.writer))).status,413);assert.equal((await api(request('/internal/events','POST',event('future',{occurredAt:'2099-01-01T00:00:00Z'}),auth.writer))).status,422);assert.throws(()=>createApi(new Store(db),{writer:'same',reader:'same'}),/distintas/);db.close();});
test('projeção pública não expõe caminhos, credenciais, emails ou evidência interna',async()=>{const {db,store,api}=setup();await store.addEvidence(proof('private',{visibility:'development',locator:'/home/private/file.env'}),'verifier');await store.append(event('private-event',{visibility:'development',summary:'Email reservado user@example.com e /home/private',evidenceIds:['private']}),'writer');await store.approve('private-event','reviewer');const pub=await (await api(request('/informacoes-para-agente.json?view=development','GET',undefined,auth.reader))).text();assert.ok(!pub.includes('private-event'));assert.ok(!pub.includes('/home/'));assert.ok(!pub.includes('@'));assert.ok(!pub.includes('locator'));assert.ok(!pub.includes(auth.reader));const internal=await store.view('development');assert.ok(JSON.stringify(internal).includes('private-event'));await store.append(event('bad-public',{summary:'senha=segredo /home/private user@example.com',evidenceIds:['private']}),'writer');await assert.rejects(store.approve('bad-public','reviewer'));db.close();});
test('cliente não recebe atividade de desenvolvimento',async()=>{const {db,store}=setup();await store.addEvidence(proof('internal',{visibility:'development'}),'verifier');await store.append(event('internal',{visibility:'development',evidenceIds:['internal']}),'writer');await store.approve('internal','reviewer');assert.equal((await store.view('client')).events.length,0);db.close();});
test('persistência sobrevive ao fechamento e reabertura do processo lógico',async()=>{const dir=mkdtempSync(join(tmpdir(),'intel-test-'));try{let db=new SQLiteDatabase(join(dir,'test.sqlite'));await new Store(db).append(event(),'writer');db.close();db=new SQLiteDatabase(join(dir,'test.sqlite'));assert.equal((await new Store(db).view('development')).events[0].id,'evt-one');db.close();}finally{rmSync(dir,{recursive:true});}});
test('contrato OpenAPI e schemas validam respostas reais',async()=>{const {db,api}=setup();assert.equal(openapi.openapi,'3.1.0');for(const [path,item]of Object.entries(openapi.paths)){assert.deepEqual(Object.keys(item),['get']);if(path.includes('{'))continue;const res=await api(request(path));assert.equal(res.status,200,path);const body=await res.json();if(path==='/openapi.json')continue;const ajv=new Ajv({allErrors:true});const schema=(item.get.responses['200'].content['application/json'].schema) as Record<string,unknown>;const validate=ajv.compile({...schema,components:openapi.components});assert.ok(validate(body),JSON.stringify(validate.errors));}const validate=new Ajv().compile(eventContract);assert.ok(validate(event()));assert.throws(()=>validateEvent(event('bad',{dimension:'production',state:'testado'})));db.close();});
test('cookie de sessão é HttpOnly, SameSite e não concede escrita',async()=>{const {db,api}=setup();const res=await api(request('/internal/session','POST',{token:auth.client}));assert.equal(res.status,200);const cookie=res.headers.get('set-cookie')!;assert.ok(cookie.includes('HttpOnly'));assert.ok(cookie.includes('SameSite=Strict'));const req=new Request('http://127.0.0.1/api/v1/status?view=client',{headers:{cookie}});assert.equal((await api(req)).status,200);assert.equal((await api(new Request('http://127.0.0.1/internal/events',{method:'POST',headers:{cookie,'content-type':'application/json'},body:JSON.stringify(event())}))).status,401);db.close();});

test('inventário de novembro só expõe as entregas autorizadas por visão', async () => {
 const {db, api} = setup();
 try {
  const read = async (path: string, token?: string) => {
   const response = await api(request(path, 'GET', undefined, token));
   assert.equal(response.status, 200);
   return await response.json();
  };
  const publicView = await read('/informacoes-para-agente.json?view=development', auth.reader);
  assert.equal(publicView.audience, 'public');
  const publicIds = publicView.novemberDeliveries.map(({id}: {id: string}) => id);
  assert.deepEqual(publicIds, ['centro-executivo','stack-v2','mvp-contemporanea','mcp-leitura']);
  assert.doesNotMatch(JSON.stringify(publicView), /14h46|horas humanas|catalogo-frases|taxonomia-semantica|raio-x-negocio|briefing bruto/i);
  assert.equal(publicView.modules.find((item: {id: string}) => item.id==='portal').states.implementation.state, 'nao_verificado');
  const client = await read('/api/v1/status?view=client', auth.client);
  const clientIds = client.novemberDeliveries.map(({id}: {id: string}) => id);
  assert.ok(clientIds.includes('midia-kits'));
  assert.ok(!clientIds.includes('raio-x'));
  const development = await read('/api/v1/status?view=development', auth.reader);
  const ids = development.novemberDeliveries.map(({id}: {id: string}) => id);
  assert.equal(new Set(ids).size, ids.length);
  assert.equal(development.novemberDeliveries.find(({id}: {id: string}) => id==='raio-x').documents.length, 6);
  assert.ok(ids.includes('catalogo-frases'));
  assert.equal(development.decisions.find(({id}: {id: string}) => id==='dec-adr09').verifiedAt, '2026-12-01');
  assert.equal((await read('/api/v1/deliveries')).items.length, 0);
 } finally {
  db.close();
 }
});
