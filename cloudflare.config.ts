import {bindings,defineConfig} from 'cf/config';
export default defineConfig(({mode})=>{
 const hml=mode==='homologation',prod=mode==='production';
 if(mode!=='workers-local'&&!hml&&!prod)throw new Error('Select workers-local or homologation. Production requires a separate approved release.');
 return {accountId:hml||prod?'961bc81c8707a86d6de871a1770ad75a':undefined,
 worker:{name:hml?'centro-inteligencia-hml':prod?'centro-inteligencia-prod':'centro-inteligencia-local',entrypoint:'./src/server.ts',compatibilityDate:'2026-11-12',compatibilityFlags:['nodejs_compat'],workersDev:hml,previewUrls:false,
 ...(prod?{domains:['ecosistema-lp.topleo.app']}:{}),
 ...(hml||prod?{assets:{runWorkerFirst:true}}:{}),
 env:{DB:bindings.d1(hml?{name:'centro-inteligencia-hml',id:'8bcd27ee-8cf2-475d-a9d5-7f3fd16f2213',dev:{remote:false}}:prod?{name:'centro-inteligencia-prod',dev:{remote:false}}:{name:'centro-inteligencia-local',dev:{remote:false}}),
 ...(prod?{ASSETS:bindings.assets()}:{}),
 ...(hml?{ASSETS:bindings.assets(),INTEL_DEPLOYMENT:bindings.text('homologation'),INTEL_HOSTNAME:bindings.text('centro-inteligencia-hml.topleo.workers.dev'),INTEL_ACCESS_ISSUER:bindings.text('https://lively-art-6d4f.cloudflareaccess.com'),INTEL_ACCESS_AUD:bindings.text('28a8a9482bca7d2198b3866e3ad40ca7d62d0d3482a0b4e4772981f650025a03'),INTEL_ACCESS_EMAILS:bindings.text('paulo@fazenda.rodeo,lucianocafebr@gmail.com'),INTEL_RATE_LIMIT:bindings.rateLimit({namespace:'381124701',simple:{limit:120,period:60}})}:{})},
 observability:{enabled:true,redactQueryString:true,logs:{enabled:true},traces:{enabled:true,headSamplingRate:0.1}}}};
});
