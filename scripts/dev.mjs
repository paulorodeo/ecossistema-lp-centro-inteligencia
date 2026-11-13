import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
const env={...process.env};
for(const role of ['READER','CLIENT','WRITER','VERIFIER','REVIEWER'])env[`INTEL_${role}_TOKEN`]??=randomBytes(32).toString('hex');
console.log('Modo local. Chaves efêmeras em memória; nenhuma credencial é gravada ou impressa.');
console.log('Para habilitar acesso restrito e registro externo, forneça INTEL_*_TOKEN no ambiente antes de iniciar.');
const children=[spawn(process.execPath,['scripts/api.ts'],{env,stdio:'inherit'}),spawn(process.execPath,['node_modules/vite/bin/vite.js','--configLoader','runner','--host','127.0.0.1','--port','4310'],{env,stdio:'inherit'})];
let stopping=false;function stop(code=0){if(stopping)return;stopping=true;for(const p of children)p.kill('SIGTERM');process.exitCode=code;}
for(const child of children)child.on('exit',code=>{if(!stopping)stop(code??1);});
for(const s of ['SIGTERM','SIGINT'])process.on(s,()=>stop());
