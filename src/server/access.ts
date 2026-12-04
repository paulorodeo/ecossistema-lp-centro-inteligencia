import {createRemoteJWKSet, jwtVerify} from 'jose';
export type AccessEnv = {
 INTEL_DEPLOYMENT?: string;
 INTEL_HOSTNAME?: string;
 INTEL_ACCESS_ISSUER?: string;
 INTEL_ACCESS_AUD?: string;
 INTEL_ACCESS_EMAILS?: string;
 INTEL_RATE_LIMIT?: {limit(input:{key:string}):Promise<{success:boolean}>};
 ASSETS?: {fetch(request:Request):Promise<Response>};
};
export async function accessReviewerEmail(request:Request,env:AccessEnv):Promise<string|null>{
 if(!env.INTEL_ACCESS_ISSUER||!env.INTEL_ACCESS_AUD||!env.INTEL_ACCESS_EMAILS||!env.INTEL_RATE_LIMIT)return null;
 try{
  const issuer=new URL(env.INTEL_ACCESS_ISSUER);
  if(issuer.protocol!=='https:'||!issuer.hostname.endsWith('.cloudflareaccess.com')||issuer.pathname!=='/')return null;
  const token=request.headers.get('cf-access-jwt-assertion');
  if(!token)return null;
  const keys=createRemoteJWKSet(new URL('/cdn-cgi/access/certs',issuer),{timeoutDuration:5000});
  const {payload}=await jwtVerify(token,keys,{issuer:issuer.origin,audience:env.INTEL_ACCESS_AUD,algorithms:['RS256'],requiredClaims:['exp','iat','sub']});
  const email=typeof payload.email==='string'?payload.email.trim().toLowerCase():'';
  const allowed=env.INTEL_ACCESS_EMAILS.split(',').map(x=>x.trim().toLowerCase()).filter(Boolean);
  if(!email||!allowed.includes(email)||typeof payload.sub!=='string'||!payload.sub)return null;
  return (await env.INTEL_RATE_LIMIT.limit({key:payload.sub})).success?email:null;
 }catch{return null;}
}
