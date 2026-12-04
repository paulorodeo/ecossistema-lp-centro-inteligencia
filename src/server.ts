import {accessReviewerEmail,type AccessEnv} from './server/access';
import start from '@tanstack/react-start/server-entry';
import {createApi,type AuthConfig} from './core/api';
import {Store} from './core/store';
import {handlePublicMcp} from './server/mcp';
import {D1DatabaseAdapter,type D1Port} from './core/database';
export type WorkerEnv=AccessEnv & {DB?:D1Port;INTEL_READER_TOKEN?:string;INTEL_CLIENT_TOKEN?:string;INTEL_WRITER_TOKEN?:string;INTEL_VERIFIER_TOKEN?:string;INTEL_REVIEWER_TOKEN?:string};
export default {
 async fetch(request:Request,env:WorkerEnv={}){
  const url=new URL(request.url),path=url.pathname;
  const reviewPage=/^\/+revisao\/*$/.test(path);
  if(path==='/mcp'&&(env.INTEL_DEPLOYMENT!=='homologation'||url.hostname!==env.INTEL_HOSTNAME||url.protocol!=='https:'))return new Response('Not found',{status:404,headers:{'cache-control':'no-store'}});
  if(import.meta.env.MODE==='production'){
   if(url.hostname!=='ecosistema-lp.topleo.app')return new Response('Host not allowed',{status:403});
   if(reviewPage||path.startsWith('/internal/')||path.startsWith('/api/v1/audit'))return new Response('Not found',{status:404});
  }

  if(reviewPage&&!await accessReviewerEmail(request,env))return new Response('Acesso não autorizado',{status:401,headers:{'cache-control':'no-store','x-robots-tag':'noindex, nofollow'}});
  if((env.INTEL_DEPLOYMENT||import.meta.env.MODE==='production')&&path.startsWith('/assets/')&&env.ASSETS)return env.ASSETS.fetch(request);
  if(!env.DB){
   if(import.meta.env.DEV)return start.fetch(request,{context:{}});
   return new Response('Persistência não configurada. Publicação indisponível.',{status:503,headers:{'cache-control':'no-store','x-content-type-options':'nosniff'}});
  }
  const auth:AuthConfig={reader:env.INTEL_READER_TOKEN,client:env.INTEL_CLIENT_TOKEN,writer:env.INTEL_WRITER_TOKEN,verifier:env.INTEL_VERIFIER_TOKEN,reviewer:env.INTEL_REVIEWER_TOKEN,...(env.INTEL_ACCESS_ISSUER?{reviewerIdentity:(request:Request)=>accessReviewerEmail(request,env)}:{})};
  const api=createApi(new Store(new D1DatabaseAdapter(env.DB)),auth);
  if(path==='/mcp')return handlePublicMcp(api,request);
  if(path.startsWith('/api/')||path.startsWith('/internal/')||['/openapi.json','/informacoes-para-agente.json','/health','/robots.txt'].includes(path))return api(request);
  const response=await start.fetch(request,{context:{intelApi:api}});
  const headers=new Headers(response.headers);headers.set('cache-control','no-store');headers.set('x-content-type-options','nosniff');headers.set('referrer-policy','no-referrer');headers.set('x-frame-options','DENY');
  return new Response(response.body,{status:response.status,headers});
 }
};
