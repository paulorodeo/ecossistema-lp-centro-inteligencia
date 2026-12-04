import {modules} from './model.ts';

const moduleUpdates: Record<string, {description: string; nextStep: string}> = {
  "governanca": {
    "description": "Decisões, diretrizes e rastreabilidade.",
    "nextStep": "Conciliar apontamentos humanos por bloco e registrar aceites com data e versão."
  },
  "portal": {
    "description": "MVP Contemporânea em mvp-homologacao.lucianopires.workers.dev. Home, jornadas, palestras, podcasts, conteúdos, livros, assinaturas, sobre e anuncie.",
    "nextStep": "Revisar as 11 rotas de conteúdo, a compatibilidade de /home-1 e os dois mídia kits com a equipe."
  },
  "wordpress": {
    "description": "Adaptador REST com busca por slug e catálogo de contingência disponível no MVP revisado.",
    "nextStep": "Validar publicação e atualização de um artigo na origem autorizada."
  },
  "identidade": {
    "description": "Autenticação e autorização são dimensões distintas.",
    "nextStep": "Manter os canais atuais de assinatura e detalhar o SSO no roadmap."
  },
  "relacionamento": {
    "description": "Briefing B2B e newsletter com consentimento. A versão revisada distingue entrega confirmada, indisponibilidade e envio manual.",
    "nextStep": "Validar os webhooks reais e o recebimento pela equipe comercial e editorial."
  },
  "inteligencia": {
    "description": "Centro de Inteligência em Worker e D1. API pública e MCP de leitura com três ferramentas validados por HTTP na homologação em 13/11.",
    "nextStep": "Confirmar a versão e o isolamento das visões em homologação. A validação no ChatGPT permanece pendente."
  }
};
export const editorialModules = modules.map(module => ({...module, ...moduleUpdates[module.id]}));

export const project = {id:'ecossistema-lp',name:'Ecossistema Luciano Pires',schemaVersion:'1.0.0',summary:'O portal Contemporânea está em homologação, com 11 rotas de conteúdo, um redirecionamento e dois mídia kits. O Centro oferece API pública e MCP de leitura validados por HTTP em 13/11; a conexão na conta ChatGPT de Luciano ainda não foi comprovada. A arquitetura de planejamento mantém o portal desacoplado, com TanStack Start/Workers na borda e VPS Linux/Docker/Coolify + WordPress headless na persistência.',plannedUrl:'https://ecosistema-lp.topleo.app',publication:'nao_verificado'};
export const decisions = [
 {id:'dec-stack-v2',title:'Stack V2 corrigida como referência técnico-operacional',state:'aprovada_para_planejamento',source:'Definição da Stack V2 corrigida; manifesto documental',verifiedAt:'2026-12-01',scope:'DOCX e PDF disponíveis localmente; o PDF canônico tem 12 páginas. A equivalência integral DOCX/PDF permanece não verificada.'},
 {id:'dec-frontend',title:'TanStack Start + React + TypeScript em Workers',state:'aprovada_para_planejamento',source:'ADR-001 §01; ADR-002 §01',verifiedAt:'2026-11-12',scope:'Arquitetura; não autoriza implantação.'},
 {id:'dec-adr09',title:'Portabilidade do frontend — ADR-09',state:'aprovada_para_planejamento',source:'ADR-09 — Portabilidade e evolução do frontend',verifiedAt:'2026-12-01',scope:'O consenso registrado preserva a arquitetura híbrida. Next.js + vinext fica como alternativa condicionada a testes e necessidade demonstrada.'},
 {id:'dec-persistencia',title:'Docker Compose e Coolify para serviços persistentes',state:'aprovada_para_planejamento',source:'ADR-001 §03; ADR-002 §04',verifiedAt:'2026-11-12',scope:'Arquitetura; capacidade pendente.'},
 {id:'dec-modelo',title:'Contemporânea escolhida para a raiz do MVP',state:'aprovada_para_planejamento',source:'Manifesto do MVP Fase 01, 25/11',verifiedAt:'2026-11-25',scope:'A comparação visual permanece no ambiente de modelos. A antiga /home-1 redireciona para a home do MVP.'},
 {id:'dec-editorial',title:'Aceite editorial das jornadas e dos destinos comerciais',state:'pendente',source:'Manifesto e kit operacional do MVP',verifiedAt:null,scope:'Conferir textos, créditos das imagens, links de compra e mídia kits no portal de homologação.'},
 {id:'dec-leads',title:'Destino das propostas de palestras e da newsletter',state:'pendente',source:'Revisão do MVP, 25/11',verifiedAt:null,scope:'Definir responsáveis pelo recebimento e conferir uma entrega consentida de ponta a ponta.'},
 {id:'dec-login',title:'SSO, migração Vindi, Netshow.me e BULE integral no roadmap',state:'aprovada_para_planejamento',source:'Manifesto do MVP Fase 01 e ADR-002',verifiedAt:'2026-11-25',scope:'A fase atual apresenta as assinaturas e encaminha aos canais existentes. As integrações avançadas têm escopo próprio.'},
 {id:'dec-chatgpt-mcp',title:'Conectar e validar o Centro no ChatGPT de Luciano',state:'pendente',source:'Homologação MCP de 13/11; registro operacional de 01/12',verifiedAt:null,scope:'Instalar o plugin na conta autorizada, descobrir as três ferramentas e executar uma pergunta real sobre o projeto.'},
 {id:'dec-recuperacao',title:'Metas de recuperação e destino de backup',state:'pendente',source:'ADR-002 §07',verifiedAt:null,scope:'Definir responsáveis, retenção e objetivos de recuperação antes da produção.'},
 {id:'dec-centro-cloud',title:'Centro em Worker com D1 e revisão protegida',state:'aprovada_para_planejamento',source:'Registro de homologação de 13/11 e consulta Cloudflare de 25/11',verifiedAt:'2026-11-25',scope:'O domínio do Centro aponta ao mesmo Worker da homologação. O MVP do portal usa um Worker próprio.'},
];
export const risks = [
 {id:'risk-leads',priority:'P0',title:'Destino comercial e editorial sem entrega real comprovada',blocks:'Abertura da captação de leads ao público',nextStep:'Configurar os destinos, proteção contra abuso e verificar recebimento da newsletter e do briefing no sistema responsável.'},
 {id:'risk-wp',priority:'P1',title:'Catálogo local pode mascarar falha da origem editorial',blocks:'Aceite da atualização automática de artigos',nextStep:'Validar uma edição no WordPress autorizado e conferir texto, data e URL canônica no portal.'},
 {id:'risk-seo',priority:'P0',title:'URLs do legado e feeds precisam de validação antes da troca',blocks:'Promoção ao domínio definitivo',nextStep:'Conferir inventário de URLs, redirecionamentos, indexação e continuidade dos feeds.'},
 {id:'risk-recovery',priority:'P0',title:'Recuperação remota ainda sem ensaio documentado',blocks:'Uso de produção com dados críticos',nextStep:'Ensaiar restauração isolada, definir responsável e registrar o resultado.'},
 {id:'risk-access',priority:'P0',title:'Controle da área de revisão',blocks:'Exposição de evidências reservadas',nextStep:'Manter a revisão protegida e verificar o isolamento das visões a cada publicação.'},
 {id:'risk-evidence',priority:'P1',title:'Aceite final do portal em aberto',blocks:'Declaração de entrega em produção',nextStep:'Registrar a versão, o aceite editorial e funcional e o plano de retorno.'},
];
