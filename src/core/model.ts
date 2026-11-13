import { z } from 'zod';

export const dimensions = ['documentation','implementation','tests','homologation','production','validation'] as const;
export const states = ['nao_verificado','planejado','em_desenvolvimento','implementado','testado','homologado','publicado','validado'] as const;
export const labels: Record<string,string> = { documentation:'Documentação', implementation:'Implementação', tests:'Testes', homologation:'Homologação', production:'Produção', validation:'Validação', nao_verificado:'Não verificado', planejado:'Planejado', em_desenvolvimento:'Em desenvolvimento', implementado:'Implementado', testado:'Testado', homologado:'Homologado', publicado:'Publicado', validado:'Validado' };
const modulesBase = [
 ['governanca','Governança documental','Decisões, diretrizes e rastreabilidade.','TopLeo','Revisar evidências e manter referências.'],
 ['portal','Portal público','Bio e experiência editorial em TanStack Start.','TopLeo','Fechar conteúdo e contrato editorial.'],
 ['fundacao','Fundação operacional','Serviços persistentes, segurança e recuperação.','A definir','Confirmar capacidade e acessos.'],
 ['wordpress','WordPress headless','Conteúdo por REST e sincronização editorial.','A definir','Definir a primeira origem editorial.'],
 ['identidade','Identidade e Premium','Autenticação e autorização são dimensões distintas.','A definir','Determinar se a V1 precisa de login.'],
 ['relacionamento','Relacionamento','Formulários, Mautic e jornadas quando necessários.','A definir','Aprovar jornada e destino operacional.'],
 ['inteligencia','Centro de Inteligência','Registro persistente, painel e API para agentes.','TopLeo','Validar MVP e preparar homologação.'],
 ['bule','BULE e agentes','Evolução condicionada a escopo, direitos e evidências.','A definir','Manter em discovery e backlog próprio.'],
] as const;
export const modules = modulesBase.map(([id,title,description,owner,nextStep])=>({id,title,description,owner,nextStep}));
export const project = {id:'ecossistema-lp',name:'Ecossistema Luciano Pires',schemaVersion:'1.0.0',summary:'Uma visão verificável do projeto: o que foi decidido, o que tem evidência e o que ainda precisa ser confirmado.',plannedUrl:'https://ecosistema-lp.topleo.app',publication:'nao_verificado'};
export const decisions = [
 {id:'dec-frontend',title:'TanStack Start + React + TypeScript em Workers',state:'aprovada_para_planejamento',source:'ADR-001 §01; ADR-002 §01',verifiedAt:'2026-11-12',scope:'Arquitetura; não autoriza implantação.'},
 {id:'dec-persistencia',title:'Docker Compose e Coolify para serviços persistentes',state:'aprovada_para_planejamento',source:'ADR-001 §03; ADR-002 §04',verifiedAt:'2026-11-12',scope:'Arquitetura; capacidade pendente.'},
 {id:'dec-login',title:'Login básico na primeira publicação',state:'pendente',source:'Anexo Operacional V1 — Identidade',verifiedAt:null,scope:'Depende das jornadas privadas aprovadas.'},
 {id:'dec-recuperacao',title:'Metas de recuperação e destino de backup',state:'pendente',source:'ADR-002 §07; lacuna L6',verifiedAt:null,scope:'Definir responsáveis, retenção e RPO/RTO.'},
 {id:'dec-centro-cloud',title:'D1 e proteção de acesso para este centro',state:'proposta',source:'Auditoria e plano do Centro de Inteligência',verifiedAt:null,scope:'Homologar antes de criar recursos ou publicar.'},
];
export const risks = [
 {id:'risk-evidence',priority:'P0',title:'Promover estado sem evidência',blocks:'Publicação de afirmações de sucesso',nextStep:'Verificação independente e aprovação de projeção.'},
 {id:'risk-access',priority:'P0',title:'Exposição de informações restritas',blocks:'Publicação do painel e API restrita',nextStep:'Homologar autenticação e sanitização.'},
 {id:'risk-recovery',priority:'P0',title:'Recuperação ainda não homologada',blocks:'Uso de produção com dados críticos',nextStep:'Ensaiar backup e restauração.'},
 {id:'risk-integration',priority:'P1',title:'Ambiente externo não homologado',blocks:'Integração e publicação externa',nextStep:'Confirmar conta, recursos e repositório.'},
];
export const idSchema=z.string().regex(/^[a-z0-9][a-z0-9._-]{0,95}$/);
const safeText=z.string().min(1).max(500).refine(s=>!/[\u0000-\u0008]/.test(s),'Caracteres inválidos');
const timestamp=z.string().datetime({offset:true});
export const eventSchema=z.object({schemaVersion:z.literal('1.0.0'),id:idSchema,occurredAt:timestamp,source:idSchema,moduleId:z.enum(modules.map(m=>m.id) as [string,...string[]]),dimension:z.enum(dimensions),state:z.enum(states),summary:safeText,visibility:z.enum(['public','client','development']),evidenceIds:z.array(idSchema).max(20),supersedes:idSchema.optional()}).strict();
export type EventInput=z.infer<typeof eventSchema>;
export const evidenceSchema=z.object({id:idSchema,moduleId:z.enum(modules.map(m=>m.id) as [string,...string[]]),dimension:z.enum(dimensions),kind:z.enum(['document','artifact','test_report','acceptance','deployment_receipt','validation_report']),title:safeText,locator:z.string().min(1).max(1024),sha256:z.string().regex(/^[a-f0-9]{64}$/),method:z.enum(['sha256_local','test_report','manual_acceptance','deployment_receipt','validation_report']),visibility:z.enum(['public','client','development'])}).strict();
export type EvidenceInput=z.infer<typeof evidenceSchema>;
export const successEvidence:Record<string,string[]>={implementado:['artifact'],testado:['test_report'],homologado:['acceptance'],publicado:['deployment_receipt'],validado:['validation_report']};
export const permittedStates:Record<string,string[]>={documentation:['nao_verificado','planejado','em_desenvolvimento','implementado','homologado','validado'],implementation:['nao_verificado','planejado','em_desenvolvimento','implementado'],tests:['nao_verificado','planejado','em_desenvolvimento','testado'],homologation:['nao_verificado','planejado','homologado'],production:['nao_verificado','planejado','publicado'],validation:['nao_verificado','planejado','validado']};
export function validateEvent(input:unknown){const e=eventSchema.parse(input);if(!permittedStates[e.dimension].includes(e.state))throw new Error('Estado incompatível com dimensão');if(Date.parse(e.occurredAt)>Date.now()+60_000)throw new Error('Data futura');return e;}
export function assertPublicText(text:string){if(/(?:[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:\/home\/|\/mnt\/|[A-Z]:\\)|(?:bearer\s+\S+)|(?:password|senha|secret|token|api[_-]?key)\s*[:=]\s*\S+)/i.test(text))throw new Error('Texto público contém informação potencialmente restrita');}
export function requiredKinds(e:EventInput){return e.dimension==='documentation'&&e.state==='implementado'?['document']:successEvidence[e.state]??[];}
export type Audience='public'|'client'|'development';
