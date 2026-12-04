import type { Audience } from './model.ts';
import raioX from '../data/manifesto-raio-x.json' with { type: 'json' };

type Stage = 'decision' | 'document' | 'code' | 'tests' | 'deployment' | 'acceptance';

export type NovemberDelivery = {
  id: string;
  moduleId: string;
  title: string;
  stages: Partial<Record<Stage, string>>;
  links?: { label: string; url: string }[];
  documents?: { id: string; title: string; relativePath: string; sha256: string }[];
};

const deliveries: (NovemberDelivery & { visibility: Audience })[] = [
  {
    id: 'centro-executivo', moduleId: 'inteligencia', title: 'Visão executiva e catálogo',
    visibility: 'public',
    stages: {
      document: 'Relatório executivo com corte em 26/11/2026.',
      code: 'Atualização de 26/11 registrada no commit 9c04991 do Centro.',
      deployment: 'O pacote ativo auditado de 13/11 antecede a atualização. Esta versão candidata é local.',
    },
  },
  {
    id: 'stack-v2', moduleId: 'governanca', title: 'Stack V2 corrigida e ADRs de novembro',
    visibility: 'public',
    stages: {
      decision: 'Arquitetura híbrida adotada para planejamento nos ADRs 001 e 002 de 12/11.',
      document: 'DOCX e PDF canônicos registrados. O PDF tem 12 páginas. Equivalência integral entre formatos não verificada.',
    },
  },
  {
    id: 'centro-revisao', moduleId: 'inteligencia', title: 'Centro de Inteligência e revisão protegida',
    visibility: 'client',
    stages: {
      code: 'Worker com D1 e fila de revisão por identidade autorizada.',
      tests: 'Relatórios de 13/11 registram testes locais e validação de integridade do D1 em homologação.',
      deployment: 'Worker centro-inteligencia-hml ativo desde 13/11 na versão 8f688c3a-0fbf-4f11-b63f-7ba58e0b267a.',
      acceptance: 'Login efetivo do cliente e aceite final não verificados.',
    },
  },
  {
    id: 'mvp-contemporanea', moduleId: 'portal', title: 'MVP Contemporânea',
    visibility: 'public',
    stages: {
      decision: 'Contemporânea escolhida como modelo base do MVP.',
      document: 'Manifesto e plano operacional do MVP citados no inventário de 26/11.',
      code: 'Base f407589 confirmada no repositório do portal. A origem exata do build publicado não foi verificada.',
      tests: 'Em 25/11 foram registradas onze respostas HTTP 200 e o redirecionamento 307 de /home-1 para /.',
      deployment: 'Homologação no Worker próprio mvp-homologacao, versão 2f9d6a3a-483a-4a4d-8f8f-fb83b950e765, de 25/11.',
      acceptance: 'Editorial e funcional pendentes.',
    },
    links: [{ label: 'Portal em homologação', url: 'https://mvp-homologacao.lucianopires.workers.dev/' }],
  },
  {
    id: 'portal-integracoes', moduleId: 'relacionamento', title: 'Revisão das integrações do MVP',
    visibility: 'development',
    stages: {
      code: 'Revisões locais do WordPress, dos feeds, do player e dos webhooks, com checkout separado do Centro.',
      tests: 'A revisão do MVP registrou 17 testes locais aprovados.',
      acceptance: 'Destinos reais dos formulários e atualização da origem WordPress pendentes de prova.',
    },
  },
  {
    id: 'modelos-visuais', moduleId: 'portal', title: 'Modelos visuais',
    visibility: 'client',
    stages: {
      document: 'Relatório de 16/11 registra Creative Hub, Contemporânea, Ouro, Terracota e Piano. O refinamento Piano Bar consta no histórico de 17/11.',
      code: 'Repositório próprio de Modelos, com base original aa72ecd.',
      tests: 'Teste histórico das cinco homes na versão 636477c1-c285-43b5-ae41-0690acd7b798.',
      deployment: 'Worker modelos, versão ativa auditada a625ee0b-626d-4bb3-9746-bba6cff459ba. Renderização atual não verificada.',
      acceptance: 'Contemporânea escolhida para o MVP. Aceite das demais variantes não verificado.',
    },
    links: [{ label: 'Ambiente de Modelos', url: 'https://modelos.lucianopires.workers.dev/' }],
  },
  {
    id: 'mockups-livros', moduleId: 'portal', title: 'Sete mockups de livros',
    visibility: 'client',
    stages: {
      document: 'Sete WebPs a partir do pacote de mockups 3D. Variantes ficam vinculadas ao mesmo conjunto.',
      code: 'Commit ed15558 de Modelos e arquivos correspondentes no repositório do MVP.',
      deployment: 'Os dois pacotes ativos consultados contêm as sete referências. Exibição atual não verificada.',
    },
  },
  {
    id: 'vitrine-cursos', moduleId: 'portal', title: 'Vitrine de cursos da Academia Café Brasil',
    visibility: 'client',
    stages: {
      code: 'Commit 2c8a18b do repositório de Modelos, com CAMP e quatro cursos destacados.',
      deployment: 'Publicação não verificada. A seção não foi identificada nos pacotes consultados de Modelos e MVP.',
    },
  },
  {
    id: 'videos-homologacao', moduleId: 'portal', title: 'Vídeos de apresentação',
    visibility: 'client',
    stages: { document: 'Seis gravações de 24/11 e duas versões derivadas para WhatsApp. Envio não verificado.' },
  },
  {
    id: 'midia-kits', moduleId: 'portal', title: 'Mídia kits Café Brasil e Café com Leite',
    visibility: 'client',
    stages: {
      document: 'Dois PDFs conferidos no checkout externo do MVP.',
      code: 'PDFs em public/midia-kits no commit f407589 do portal.',
      tests: 'Abertura dos dois PDFs registrada no teste de 25/11. Disponibilidade atual não verificada.',
    },
  },
  {
    id: 'catalogo-frases', moduleId: 'governanca', title: 'Catálogo editorial de frases',
    visibility: 'development',
    stages: { document: 'Apresentação-fonte e catálogo local de 25/11. Revisão de autoria e de duplicatas pendente.' },
  },
  {
    id: 'descoberta-publica', moduleId: 'wordpress', title: 'Descoberta de fontes públicas',
    visibility: 'development',
    stages: { document: 'Inventário de descoberta WordPress REST datado de 30/11. Evidência documental de pesquisa.' },
  },
  {
    id: 'taxonomia-semantica', moduleId: 'governanca', title: 'Taxonomia semântica V1',
    visibility: 'development',
    stages: { document: 'Proposta piloto em registro externo. A reconciliação audiovisual de 02/12 fica fora do recorte de novembro.' },
  },
  {
    id: 'raio-x', moduleId: 'governanca', title: 'Raio X e estudo de mercado',
    visibility: 'development',
    stages: { document: 'Seis referências de materiais recebidos para análise, registradas em 01/12. IDs e hashes coincidem entre os inventários. Os PDFs originais não foram revalidados.' },
    documents: raioX.documents,
  },
  {
    id: 'mcp-leitura', moduleId: 'inteligencia', title: 'MCP de leitura do Centro',
    visibility: 'public',
    stages: {
      code: 'Três ferramentas de leitura baseadas na projeção pública do Centro.',
      tests: 'Validação HTTP de inicialização, descoberta e três chamadas registrada em 13/11.',
      deployment: 'Ativo na homologação do Centro, exclusivamente no host workers.dev contratado para o MCP.',
      acceptance: 'Conexão e consulta real na conta ChatGPT de Luciano não verificadas.',
    },
    links: [{ label: 'Endpoint do MCP em homologação', url: 'https://centro-inteligencia-hml.topleo.workers.dev/mcp' }],
  },
];

export function novemberDeliveries(audience: Audience): NovemberDelivery[] {
  return deliveries
    .filter(({ visibility }) => audience === 'development' || visibility === 'public' || visibility === audience)
    .map(({ visibility, ...delivery }) => delivery);
}
