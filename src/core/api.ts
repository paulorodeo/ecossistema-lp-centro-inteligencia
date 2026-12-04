import { Store,DomainError } from './store.ts';
import { idSchema } from './model.ts';
import { openapi } from './openapi.ts';
export type AuthConfig={reader?:string;client?:string;writer?:string;verifier?:string;reviewer?:string;reviewerIdentity?:(request:Request)=>Promise<string|null>};
const headers={'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer','x-frame-options':'DENY'};
function json(data:unknown,status=200){return new Response(JSON.stringify(data),{status,headers});}
async function equal(a:string,b:string){if(!a||!b)return false;const encode=(s:string)=>crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));const [x,y]=await Promise.all([encode(a),encode(b)]);const left=new Uint8Array(x),right=new Uint8Array(y);let n=0;for(let i=0;i<left.length;i++)n|=left[i]^right[i];return n===0;}
export function createApi(store:Store,auth:AuthConfig={}){
 const defined=Object.values(auth).filter(Boolean);if(new Set(defined).size!==defined.length)throw new Error('Credenciais de papéis devem ser distintas');
 return async (request:Request):Promise<Response>=>{
  const url=new URL(request.url),path=url.pathname;
  try{
   if(path.startsWith('/internal/')&&!['GET','HEAD','OPTIONS'].includes(request.method)){
    const origin=request.headers.get('origin');
    if(origin&&origin!==url.origin)return json({error:'Origin rejected'},403);
    if(request.headers.get('sec-fetch-site')==='cross-site')return json({error:'Origin rejected'},403);
   }
   const cookie=request.headers.get('cookie')?.split(';').map(x=>x.trim()).find(x=>x.startsWith('intel_session='))?.slice(14)??'';
   const bearer=request.headers.get('authorization')?.match(/^Bearer (.+)$/)?.[1]??'';
   const credential=bearer||cookie;
   const role=(await equal(credential,auth.reader??''))?'development':(await equal(credential,auth.client??''))?'client':null;
   if(path==='/internal/session'){
    if(request.method==='DELETE'){const res=json({ok:true});res.headers.set('set-cookie','intel_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0');return res;}
    if(request.method!=='POST')return json({error:'Método não permitido'},405);
    const body=await bodyJson(request) as {token?:unknown};if(typeof body.token!=='string')return json({error:'Credencial inválida'},401);
    if(!await equal(body.token,auth.reader??'')&&!await equal(body.token,auth.client??''))return json({error:'Credencial inválida'},401);
    const res=json({ok:true});res.headers.set('set-cookie',`intel_session=${body.token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600${url.protocol==='https:'?'; Secure':''}`);return res;
   }
   if(path.startsWith('/internal/')){
    const isQueue=path==='/internal/reviews';
    const isApproval=/^\/internal\/events\/[^/]+\/approve$/.test(path);
    if(isQueue||isApproval){
     const reviewer=auth.reviewerIdentity
      ?await auth.reviewerIdentity(request)
      :await equal(bearer,auth.reviewer??'')?'reviewer':null;
     if(!reviewer)return json({error:'Não autorizado'},401);
     if(request.method!==(isQueue?'GET':'POST'))return json({error:'Método não permitido'},405);
     return isQueue?json({items:await store.pendingApprovals()}):json(await store.approve(idSchema.parse(path.split('/')[3]),reviewer));
    }
    const isVerify=path==='/internal/evidence';
    if(!await equal(bearer,(isVerify?auth.verifier:auth.writer)??''))return json({error:'Não autorizado'},401);
    if(request.method!=='POST')return json({error:'Método não permitido'},405);
    if(path==='/internal/events')return json(await store.append(await bodyJson(request),'writer'),201);
    if(isVerify)return json(await store.addEvidence(await bodyJson(request),'verifier'),201);
    return json({error:'Não encontrado'},404);
   }
   if(!['GET','HEAD'].includes(request.method))return json({error:'API de agentes é somente leitura'},405);
   if(path==='/openapi.json')return json(openapi);
   if(path==='/health')return json({status:'ok',schemaVersion:'1.0.0',environment:'local-ou-homologacao-nao-comprova-producao'});
   if(path==='/robots.txt')return new Response('User-agent: *\nDisallow: /\n',{headers:{'content-type':'text/plain'}});
   const publicSummary=path==='/informacoes-para-agente.json';
   const requested=url.searchParams.get('view')??'public';if(!['public','client','development'].includes(requested))return json({error:'Visão inválida'},400);
   if(!publicSummary&&requested!=='public'&&!(role==='development'||role===requested))return json({error:'Não autorizado'},401);
   const audience=publicSummary?'public':requested as 'public'|'client'|'development';
   if(!path.startsWith('/api/v1/')&&!publicSummary)return json({error:'Não encontrado'},404);
   const view=await store.view(audience);
   if(publicSummary||path==='/api/v1/status')return json(view);
   const meta={schemaVersion:view.schemaVersion,generatedAt:view.generatedAt,lastVerifiedAt:view.lastVerifiedAt,audience:view.audience};
   if(path==='/api/v1/modules')return json({...meta,items:view.modules});
   if(path.startsWith('/api/v1/modules/')){const id=path.split('/').at(-1);const item=view.modules.find(m=>m.id===id);return item?json({...meta,item}):json({error:'Módulo não encontrado'},404);}
   if(path==='/api/v1/deliveries')return json({...meta,items:view.modules.filter(m=>m.states.implementation.state==='implementado')});
   if(path==='/api/v1/decisions')return json({...meta,items:view.decisions.filter(d=>url.searchParams.get('state')!=='pending'||d.state==='pendente'||d.state==='proposta')});
   if(path==='/api/v1/activities')return json({...meta,items:view.events.slice(0,Math.min(100,Math.max(1,Number(url.searchParams.get('limit'))||20)))});
   if(path==='/api/v1/evidence')return json({...meta,items:view.evidence});
   if(path==='/api/v1/audit'){if(role!=='development'||audience!=='development')return json({error:'Não autorizado'},401);return json({...meta,items:await store.history()});}
   return json({error:'Não encontrado'},404);
  }catch(err){if(err instanceof DomainError)return json({error:err.message},err.status);if(err instanceof SyntaxError||err instanceof Error&&['ZodError','Error'].includes(err.name)&&!/SQLITE|database|disk|no such table/i.test(err.message))return json({error:'Dados inválidos ou regra de domínio não atendida'},422);console.error(JSON.stringify({level:'error',code:'request_failed'}));return json({error:'Serviço indisponível'},503);}
 };
}
async function bodyJson(request:Request){if(!request.headers.get('content-type')?.includes('application/json'))throw new DomainError(415,'Content-Type deve ser application/json');const reader=request.body?.getReader();if(!reader)throw new DomainError(400,'Corpo obrigatório');const chunks:Uint8Array[]=[];let size=0;while(true){const part=await reader.read();if(part.done)break;size+=part.value.length;if(size>32768){await reader.cancel();throw new DomainError(413,'Corpo muito grande');}chunks.push(part.value);}const data=new Uint8Array(size);let offset=0;for(const c of chunks){data.set(c,offset);offset+=c.length;}return JSON.parse(new TextDecoder().decode(data));}
