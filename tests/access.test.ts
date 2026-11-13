import assert from 'node:assert/strict';
import {generateKeyPair,exportJWK,SignJWT} from 'jose';
import {protectRequest} from '../src/server/access.ts';
const {publicKey,privateKey}=await generateKeyPair('RS256');
const jwk={...await exportJWK(publicKey),kid:'qa-key',alg:'RS256',use:'sig'};
const originalFetch=globalThis.fetch;
globalThis.fetch=async()=>Response.json({keys:[jwk]});
const env={INTEL_DEPLOYMENT:'homologation',INTEL_HOSTNAME:'qa.example',INTEL_ACCESS_ISSUER:'https://qa.cloudflareaccess.com',INTEL_ACCESS_AUD:'qa-audience',INTEL_RATE_LIMIT:{limit:async()=>({success:true})}};
const token=async(aud='qa-audience',exp='5m')=>new SignJWT({}).setProtectedHeader({alg:'RS256',kid:'qa-key'}).setIssuer(env.INTEL_ACCESS_ISSUER).setSubject('qa-person').setAudience(aud).setIssuedAt().setExpirationTime(exp).sign(privateKey);
const request=(jwt='',host='qa.example')=>new Request('https://'+host+'/assets/test.js',{headers:jwt?{'cf-access-jwt-assertion':jwt}:{}});
try{
 assert.equal(await protectRequest(request(),{}),null);
 assert.equal((await protectRequest(request(),env))?.status,401);
 assert.equal((await protectRequest(request(await token(),'alternate.example'),env))?.status,403);
 assert.equal((await protectRequest(request('forged'),env))?.status,401);
 assert.equal((await protectRequest(request(await token('wrong-audience')),env))?.status,401);
 assert.equal((await protectRequest(request(await token('qa-audience','-1m')),env))?.status,401);
 assert.equal(await protectRequest(request(await token()),env),null);
 assert.equal((await protectRequest(request(await token()),{...env,INTEL_RATE_LIMIT:{limit:async()=>({success:false})}}))?.status,429);
 assert.equal((await protectRequest(request(await token()),{...env,INTEL_ACCESS_AUD:undefined}))?.status,503);
 console.log(JSON.stringify({passed:true,checks:9,scope:'Local Access JWT validation, alternate hostname, missing config and rate limiting'}));
}finally{globalThis.fetch=originalFetch;}
