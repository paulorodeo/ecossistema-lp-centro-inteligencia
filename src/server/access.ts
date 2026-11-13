import {createRemoteJWKSet, jwtVerify} from 'jose';
export type AccessEnv = {
 INTEL_DEPLOYMENT?: string;
 INTEL_HOSTNAME?: string;
 INTEL_ACCESS_ISSUER?: string;
 INTEL_ACCESS_AUD?: string;
 INTEL_RATE_LIMIT?: {limit(input:{key:string}):Promise<{success:boolean}>};
 ASSETS?: {fetch(request:Request):Promise<Response>};
};
const denied=(status:number)=>new Response(status===429?'Too many requests':'Access denied',{status,headers:{'cache-control':'no-store','x-content-type-options':'nosniff','x-robots-tag':'noindex, nofollow',...(status===429?{'retry-after':'60'}:{})}});
export async function protectRequest(request:Request,env:AccessEnv):Promise<Response|null>{
 if(!env.INTEL_DEPLOYMENT)return null;
 const url=new URL(request.url);
 if(env.INTEL_DEPLOYMENT!=='homologation'||url.hostname!==env.INTEL_HOSTNAME||url.protocol!=='https:')return denied(403);
 if(!env.INTEL_ACCESS_ISSUER||!env.INTEL_ACCESS_AUD||!env.INTEL_RATE_LIMIT)return denied(503);
 const token=request.headers.get('cf-access-jwt-assertion');
 if(!token)return denied(401);
 try{
  const issuer=new URL(env.INTEL_ACCESS_ISSUER);
  if(issuer.protocol!=='https:'||!issuer.hostname.endsWith('.cloudflareaccess.com')||issuer.pathname!=='/')return denied(503);
  const keys=createRemoteJWKSet(new URL('/cdn-cgi/access/certs',issuer),{timeoutDuration:5000});
  const {payload}=await jwtVerify(token,keys,{issuer:issuer.origin,audience:env.INTEL_ACCESS_AUD,algorithms:['RS256'],requiredClaims:['exp','iat','sub']});
  if(typeof payload.sub!=='string'||!payload.sub)return denied(401);
  if(!(await env.INTEL_RATE_LIMIT.limit({key:payload.sub})).success)return denied(429);
 }catch{return denied(401);}
 return null;
}
