import {readdirSync,readFileSync} from 'node:fs';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {Store} from '../src/core/store.ts';
import {createApi} from '../src/core/api.ts';
const forbidden=[/14h46m?in?11s|horas humanas atribuídas/i,/raio-x-negocio|catalogo-frases|catalogo-de-frases-nao-autorais|863b40b406164ac9/i,/paulo@fazenda\.rodeo/i,/lucianocafebr@gmail\.com/i,/\/home\/paulo\//,/\/mnt\/c\/Users\//,/C:\\Users\\/i,/-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/];
const hits:string[]=[];let checked=0;function walk(path:string){for(const f of readdirSync(path,{withFileTypes:true})){const p=`${path}/${f.name}`;if(f.isDirectory())walk(p);else{checked++;if(forbidden.some(re=>re.test(readFileSync(p,'utf8'))))hits.push(p);}}}
walk('dist/client');const db=new SQLiteDatabase(process.env.INTEL_DB??'.local/inteligencia.sqlite');
try{const api=createApi(new Store(db));for(const path of ['/informacoes-para-agente.json','/openapi.json','/api/v1/evidence']){const res=await api(new Request('http://127.0.0.1'+path));if(res.status!==200)throw new Error('Projeção indisponível');const text=await res.text();checked++;if(forbidden.some(re=>re.test(text)))hits.push(path);}console.log(JSON.stringify({checked,forbiddenMatches:hits.length,scope:'Padrões conhecidos em assets públicos e projeções; não substitui revisão de conteúdo/autorização.'}));if(hits.length)process.exitCode=1;}finally{db.close();}
