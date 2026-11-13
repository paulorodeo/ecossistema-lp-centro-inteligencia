import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {mkdtempSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const base='http://127.0.0.1:4321',tokens=Object.fromEntries(['READER','CLIENT','WRITER','VERIFIER','REVIEWER'].map(r=>['INTEL_'+r+'_TOKEN',randomBytes(32).toString('hex')]));
const child=spawn(process.execPath,['scripts/api.ts'],{env:{...process.env,...tokens,INTEL_API_PORT:'4321',INTEL_DB:join(mkdtempSync(join(tmpdir(),'centro-http-')),'fixture.sqlite')},stdio:['ignore','pipe','pipe']});
let errors='';child.stderr.on('data',b=>errors+=b.toString());
try{
 await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('Listener indisponível: '+errors)),15000);child.stdout.once('data',()=>{clearTimeout(timer);resolve();});child.once('exit',code=>{clearTimeout(timer);reject(Error('API encerrou '+code));});});
 const checks=[];
 const post=(body,headers={})=>fetch(base+'/internal/session',{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify(body)});
 let r=await post({token:tokens.INTEL_CLIENT_TOKEN},{origin:'https://untrusted.example'});assert.equal(r.status,403);checks.push('origem externa rejeitada');
 r=await post({token:'invalid'});assert.equal(r.status,401);
 r=await post({token:tokens.INTEL_CLIENT_TOKEN});assert.equal(r.status,200);const cookie=r.headers.get('set-cookie');assert.ok(cookie.includes('HttpOnly'));assert.ok(cookie.includes('SameSite=Strict'));
 assert.equal((await fetch(base+'/api/v1/modules?view=client',{headers:{cookie}})).status,200);
 assert.equal((await fetch(base+'/api/v1/modules?view=development',{headers:{cookie}})).status,401);
 assert.equal((await fetch(base+'/internal/events',{method:'POST',headers:{cookie,'content-type':'application/json'},body:'{}'})).status,401);checks.push('cookie cliente sem acesso desenvolvimento ou escrita');
 r=await post({token:tokens.INTEL_READER_TOKEN});assert.equal(r.status,200);assert.equal((await fetch(base+'/api/v1/modules?view=development',{headers:{cookie:r.headers.get('set-cookie')}})).status,200);checks.push('sessão desenvolvimento autenticada');
 r=await fetch(base+'/internal/session',{method:'DELETE'});assert.ok(r.headers.get('set-cookie').includes('Max-Age=0'));checks.push('logout remove cookie');
 const report={at:new Date().toISOString(),passed:true,checks,scope:'HTTP real com fixture SQLite isolada e tokens efêmeros; não homologa identidade pessoal/Access.'};writeFileSync('docs/VALIDACAO-HTTP-AUTH.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
}finally{child.kill('SIGTERM');}
