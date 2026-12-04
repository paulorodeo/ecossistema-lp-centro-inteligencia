import assert from 'node:assert/strict';
import { exportJWK, generateKeyPair, SignJWT } from 'jose';
import { accessReviewerEmail } from '../src/server/access.ts';

const { publicKey, privateKey } = await generateKeyPair('RS256');
const key = { ...await exportJWK(publicKey), kid: 'qa-key', alg: 'RS256', use: 'sig' };
const env = {
  INTEL_ACCESS_EMAILS: 'client@example.com',
  INTEL_ACCESS_ISSUER: 'https://qa.cloudflareaccess.com',
  INTEL_ACCESS_AUD: 'qa-audience',
  INTEL_RATE_LIMIT: { limit: async () => ({ success: true }) },
};

async function request(email = 'client@example.com', audience = env.INTEL_ACCESS_AUD, expires = '5m') {
  const token = await new SignJWT({ email })
    .setProtectedHeader({ alg: 'RS256', kid: 'qa-key' }).setIssuer(env.INTEL_ACCESS_ISSUER)
    .setSubject('qa-person').setAudience(audience).setIssuedAt().setExpirationTime(expires).sign(privateKey);
  return new Request('https://qa.example/revisao', { headers: { 'cf-access-jwt-assertion': token } });
}
const originalFetch = globalThis.fetch;
globalThis.fetch = async input => {
  assert.equal(new URL(String(input)).href, 'https://qa.cloudflareaccess.com/cdn-cgi/access/certs');
  return Response.json({ keys: [key] });
};
try {
  assert.equal(await accessReviewerEmail(await request(), env), 'client@example.com');
  assert.equal(await accessReviewerEmail(await request(' CLIENT@EXAMPLE.COM '), env), 'client@example.com');
  assert.equal(await accessReviewerEmail(await request('outsider@example.com'), env), null);
  assert.equal(await accessReviewerEmail(await request(undefined, 'other-audience'), env), null);
  assert.equal(await accessReviewerEmail(await request(undefined, undefined, '-1m'), env), null);
  assert.equal(await accessReviewerEmail(new Request('https://qa.example/revisao'), env), null);
  assert.equal(await accessReviewerEmail(new Request('https://qa.example/revisao', { headers: { 'cf-access-jwt-assertion': 'forged' } }), env), null);
  assert.equal(await accessReviewerEmail(await request(), { ...env, INTEL_ACCESS_ISSUER: 'https://invalid.example.net' }), null);
  assert.equal(await accessReviewerEmail(await request(), { ...env, INTEL_ACCESS_EMAILS: undefined }), null);
  assert.equal(await accessReviewerEmail(await request(), { ...env, INTEL_RATE_LIMIT: { limit: async () => ({ success: false }) } }), null);
  console.log('Access: 10 verificações de identidade JWT, allowlist e limite passaram.');
} finally {
  globalThis.fetch = originalFetch;
}
