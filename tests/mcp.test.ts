import assert from 'node:assert/strict';
import { createPublicMcpHandler } from '../src/server/mcp.ts';

const publicView = {
  schemaVersion: '1.0.0',
  generatedAt: '2026-11-13T15:00:00.000Z',
  lastVerifiedAt: '2026-11-13T14:30:00.000Z',
  audience: 'public',
  project: { id: 'ecossistema-lp', name: 'Ecossistema Luciano Pires', summary: 'Situação pública.', plannedUrl: 'https://ecosistema-lp.topleo.app', publication: 'nao_verificado' },
  modules: [{
    id: 'portal', title: 'Portal público', description: 'Portal do projeto.',
    owner: 'TopLeo', nextStep: 'Não deve sair no MCP.',
    states: { implementation: { state: 'implementado', eventId: 'evt-1', verifiedAt: '2026-11-13T14:00:00.000Z', evidenceIds: ['proof-1'] } },
  }],
  decisions: [{ id: 'decision-1', title: 'Decisão pendente', state: 'pendente', source: 'private/path.md', verifiedAt: null, scope: 'Definir a próxima etapa.' }],
  risks: [{ id: 'risk-1', priority: 'P1', title: 'Risco público', blocks: 'Aceite', nextStep: 'Não deve sair no MCP.' }],
  events: [{ id: 'evt-1', occurredAt: '2026-11-13T14:00:00.000Z', recordedAt: '2026-11-13T14:05:00.000Z', actor: 'private-user', summary: 'Registro público' }],
  evidence: [{ id: 'proof-1', title: 'Relatório', verifiedAt: '2026-11-13T14:00:00.000Z', locator: '/home/private/report', verifiedBy: 'private-user' }],
};
const api = async (request: Request) => {
  const url = new URL(request.url);
  if (url.pathname === '/informacoes-para-agente.json') return Response.json(publicView);
  if (url.pathname === '/api/v1/deliveries') return Response.json({ generatedAt: 'private-time', lastVerifiedAt: 'private-time', items: publicView.modules });
  if (url.pathname === '/api/v1/decisions') return Response.json({ items: publicView.decisions });
  return Response.json({ error: 'not found' }, { status: 404 });
};
const handler = createPublicMcpHandler(api);
const protocolVersion = '2025-11-25';

async function rpc(id: number, method: string, params: unknown = {}) {
  const response = await handler.fetch(new Request('https://mcp.test/mcp', {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream' },
    body: JSON.stringify({ jsonrpc: '2.0', id, method, params }),
  }));
  const raw = await response.text();
  if (response.headers.get('content-type')?.includes('text/event-stream')) {
    const line = raw.split('\n').find(value => value.startsWith('data: '));
    return { response, payload: line ? JSON.parse(line.slice(6)) : null };
  }
  return { response, payload: raw ? JSON.parse(raw) : null };
}

const init = await rpc(1, 'initialize', {
  protocolVersion, capabilities: {}, clientInfo: { name: 'mcp-compat-test', version: '1.0.0' },
});
assert.equal(init.response.status, 200, 'initialize should succeed over Streamable HTTP');
assert.equal(init.payload.result.protocolVersion, protocolVersion);
await handler.fetch(new Request('https://mcp.test/mcp', {
  method: 'POST',
  headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream' },
  body: JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }),
}));

const discovered = await rpc(2, 'tools/list');
const tools = discovered.payload.result.tools.map((tool: { name: string }) => tool.name).sort();
assert.deepEqual(tools, ['get_completed_deliveries', 'get_pending_decisions', 'get_project_status']);
for (const tool of discovered.payload.result.tools) assert.equal(tool.inputSchema.additionalProperties, false);

const expectedPrivacy = /generatedAt|lastVerifiedAt|occurredAt|recordedAt|verifiedAt|verifiedBy|evidenceIds|eventId|locator|private-user|private\/path|\/home\/private|nextStep|owner|actor/i;
for (const [id, name] of [[3, 'get_project_status'], [4, 'get_completed_deliveries'], [5, 'get_pending_decisions']] as const) {
  const call = await rpc(id, 'tools/call', { name, arguments: {} });
  assert.equal(call.response.status, 200, name + ' should execute');
  assert.ok(call.payload.result.structuredContent, name + ' should return structuredContent');
  assert.equal(expectedPrivacy.test(JSON.stringify(call.payload.result.structuredContent)), false, name + ' leaked excluded data');
}
const status = await rpc(6, 'tools/call', { name: 'get_project_status', arguments: {} });
assert.equal(status.payload.result.structuredContent.project.name, publicView.project.name);
const deliveries = await rpc(7, 'tools/call', { name: 'get_completed_deliveries', arguments: {} });
assert.equal(deliveries.payload.result.structuredContent.items[0].state, 'implementado');
const decisions = await rpc(8, 'tools/call', { name: 'get_pending_decisions', arguments: {} });
assert.deepEqual(decisions.payload.result.structuredContent.items, [{ id: 'decision-1', title: 'Decisão pendente', state: 'pendente', scope: 'Definir a próxima etapa.' }]);

const invalid = await rpc(9, 'tools/call', { name: 'get_project_status', arguments: { unexpected: true } });
assert.ok(invalid.payload.error || invalid.payload.result?.isError, 'unexpected parameters should be rejected');
const forbiddenMethod = await rpc(10, 'tools/call', { name: 'approve_demand', arguments: {} });
assert.ok(forbiddenMethod.payload.error || forbiddenMethod.payload.result?.isError, 'unregistered write tools must not execute');

console.log('MCP: initialize, tool discovery, 3 structured read tools, invalid arguments, no write tools, and privacy projection passed.');
