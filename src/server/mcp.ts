import { createMcpHandler, McpServer } from '@modelcontextprotocol/server';
import * as z from 'zod4';

type Api = (request: Request) => Promise<Response>;
const emptyInput = z.object({}).strict();
const projectStatusOutput = z.object({
  project: z.object({ id: z.string(), name: z.string(), summary: z.string(), publicationState: z.string() }).strict(),
  overview: z.object({ moduleCount: z.number().int().nonnegative(), implementedModuleCount: z.number().int().nonnegative(), pendingDecisionCount: z.number().int().nonnegative(), openRiskCount: z.number().int().nonnegative() }).strict(),
  modules: z.array(z.object({ id: z.string(), title: z.string(), description: z.string(), implementationState: z.string() }).strict()),
  risks: z.array(z.object({ id: z.string(), priority: z.string(), title: z.string(), blocks: z.string() }).strict()),
}).strict();
const deliveriesOutput = z.object({ items: z.array(z.object({ id: z.string(), title: z.string(), description: z.string(), state: z.string() }).strict()) }).strict();
const decisionsOutput = z.object({ items: z.array(z.object({ id: z.string(), title: z.string(), state: z.string(), scope: z.string() }).strict()) }).strict();

async function readApi<T>(api: Api, path: string): Promise<T> {
  const response = await api(new Request(`https://centro-inteligencia.internal${path}`));
  if (!response.ok) throw new Error('A projeção pública do projeto está indisponível.');
  return await response.json() as T;
}
function result<T extends Record<string, unknown>>(data: T) {
  return { content: [{ type: 'text' as const, text: JSON.stringify(data) }], structuredContent: data };
}

export function createPublicMcpHandler(api: Api) {
  return createMcpHandler(() => {
    const server = new McpServer({ name: 'ecossistema-lp-centro-inteligencia', version: '1.0.0' });
    server.registerTool('get_project_status', {
      description: 'Retorna a situação executiva pública do projeto, os estados atuais dos módulos e os riscos publicados. Não inclui histórico de atividade nem datas de rotina.',
      inputSchema: emptyInput, outputSchema: projectStatusOutput,
    }, async () => {
      const view = await readApi<{
        project: { id: string; name: string; summary: string; publication: string };
        modules: Array<{ id: string; title: string; description: string; states: { implementation: { state: string } } }>;
        decisions: Array<{ state: string }>;
        risks: Array<{ id: string; priority: string; title: string; blocks: string }>;
      }>(api, '/informacoes-para-agente.json');
      const items = view.modules.map(module => ({ id: module.id, title: module.title, description: module.description, implementationState: module.states.implementation.state }));
      const data = {
        project: { id: view.project.id, name: view.project.name, summary: view.project.summary, publicationState: view.project.publication },
        overview: {
          moduleCount: items.length,
          implementedModuleCount: items.filter(item => item.implementationState === 'implementado').length,
          pendingDecisionCount: view.decisions.filter(item => item.state === 'pendente' || item.state === 'proposta').length,
          openRiskCount: view.risks.length,
        },
        modules: items,
        risks: view.risks.map(({ id, priority, title, blocks }) => ({ id, priority, title, blocks })),
      };
      return result(projectStatusOutput.parse(data));
    });
    server.registerTool('get_completed_deliveries', {
      description: 'Lista apenas módulos com implementação pública aprovada e evidência verificada, conforme a projeção pública existente.',
      inputSchema: emptyInput, outputSchema: deliveriesOutput,
    }, async () => {
      const view = await readApi<{ items: Array<{ id: string; title: string; description: string; states: { implementation: { state: string } } }> }>(api, '/api/v1/deliveries');
      const data = { items: view.items.map(item => ({ id: item.id, title: item.title, description: item.description, state: item.states.implementation.state })) };
      return result(deliveriesOutput.parse(data));
    });
    server.registerTool('get_pending_decisions', {
      description: 'Lista decisões públicas aguardando definição ou aceite, sem dados de atividade ou metadados internos.',
      inputSchema: emptyInput, outputSchema: decisionsOutput,
    }, async () => {
      const view = await readApi<{ items: Array<{ id: string; title: string; state: string; scope: string }> }>(api, '/api/v1/decisions?state=pending');
      return result(decisionsOutput.parse({ items: view.items.map(({ id, title, state, scope }) => ({ id, title, state, scope })) }));
    });
    return server;
  });
}
export async function handlePublicMcp(api: Api, request: Request) {
  const response = await createPublicMcpHandler(api).fetch(request);
  const headers = new Headers(response.headers);
  headers.set('cache-control', 'no-store');
  headers.set('x-content-type-options', 'nosniff');
  headers.set('referrer-policy', 'no-referrer');
  headers.set('x-frame-options', 'DENY');
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}
