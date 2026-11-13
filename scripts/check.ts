import {spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {Store} from '../src/core/store.ts';
const commands=[['types',[process.execPath,'node_modules/typescript/bin/tsc','--noEmit']],['domain-api',[process.execPath,'tests/core.test.ts']],['build',[process.execPath,'node_modules/vite/bin/vite.js','build','--configLoader','runner']],['ssr',[process.execPath,'scripts/test-ssr.ts']],['public-scan',[process.execPath,'scripts/scan-public.ts']]] as const;
const results=[];let passed=true;
for(const [id,args]of commands){const r=spawnSync(args[0],args.slice(1),{encoding:'utf8',env:process.env,maxBuffer:8*1024*1024,timeout:120000});const output=(r.stdout??'')+(r.stderr??'');process.stdout.write(output);const count=id==='domain-api'?Number(output.match(/ℹ tests (\d+)/)?.[1]??0):id==='ssr'?Number(output.match(/"passed":(\d+)/)?.[1]??0):null;const ok=r.status===0&&!r.error&&(id!=='domain-api'||count===13)&&(id!=='ssr'||count===4);if(!ok)passed=false;results.push({id,passed:ok,exitCode:r.status,executionError:r.error?.message??null,tests:count});}
const timestamp=new Date().toISOString();mkdirSync('.local',{recursive:true});
const files:string[]=[];function walk(path:string){for(const f of readdirSync(path,{withFileTypes:true})){const p=`${path}/${f.name}`;if(f.isDirectory())walk(p);else if(!p.endsWith('routeTree.gen.ts'))files.push(p);}}
for(const p of ['src','scripts','migrations','tests'])walk(p);
const hash=createHash('sha256');for(const p of files.sort()){hash.update(p);hash.update(readFileSync(p));}for(const p of ['package.json','package-lock.json','vite.config.ts','vite.workers.config.ts','cloudflare.config.ts','tsconfig.json']){hash.update(p);hash.update(readFileSync(p));}const sourceHash=hash.digest('hex');
const report={schemaVersion:'1.0.0',recordedAt:timestamp,source:'local-check-runner',sourceHash,scope:'MVP local: tipos, domínio/API, build e SSR em processo. Não inclui navegador, transporte HTTP real, workerd, D1 remoto, homologação ou produção.',passed,results,limitations:['Este runner não executa navegador, HTTP real, workerd ou D1 remoto; consultar relatórios específicos.','O resultado não comprova homologação remota nem publicação.']};
const reportText=JSON.stringify(report,null,2)+'\n';writeFileSync('.local/validation-report.json',reportText);writeFileSync('docs/VALIDACAO-CONTINUIDADE.json',reportText);
if(!passed){process.exitCode=1;console.error('Verificação falhou; nenhum estado de sucesso foi registrado.');}
else{
 const db=new SQLiteDatabase(process.env.INTEL_DB??'.local/inteligencia.sqlite');const store=new Store(db);const reportHash=createHash('sha256').update(reportText).digest('hex');
 try{
  const artifactId=`mvp-source-${sourceHash.slice(0,20)}`,reportId=`mvp-tests-${reportHash.slice(0,20)}`;
  await store.addEvidence({id:artifactId,moduleId:'inteligencia',dimension:'implementation',kind:'artifact',title:'MVP local — código e build; publicação não comprovada',locator:'snapshot:'+sourceHash,sha256:sourceHash,method:'sha256_local',visibility:'public'},'local-check-runner');
  await store.addEvidence({id:reportId,moduleId:'inteligencia',dimension:'tests',kind:'test_report',title:'Testes locais de domínio, API e SSR; navegador pendente',locator:'docs/VALIDACAO-CONTINUIDADE.json',sha256:reportHash,method:'test_report',visibility:'public'},'local-check-runner');
  for(const [id,dimension,state,summary,evidenceId]of [[`implemented-${sourceHash.slice(0,20)}`,'implementation','implementado','MVP implementado e compilado localmente; não homologado nem publicado.',artifactId],[`tested-${reportHash.slice(0,20)}`,'tests','testado','Tipos, domínio/API e SSR verificados localmente; navegador e Cloudflare pendentes.',reportId]]){
   const [existing]=await db.all('SELECT occurred_at FROM events WHERE id=?',[id]);
   await store.append({schemaVersion:'1.0.0',id,occurredAt:existing?String(existing.occurred_at):timestamp,source:'local-check-runner',moduleId:'inteligencia',dimension,state,summary,visibility:'public',evidenceIds:[evidenceId]},'local-check-runner');await store.approve(id,'local-check-policy');
  }
  console.log('Evidências de implementação/testes locais registradas. Homologação e produção permanecem não verificadas.');
 }finally{db.close();}
}
