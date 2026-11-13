# ADR-002 — Contratos de integração, operação e continuidade do Ecossistema Luciano Pires

**Data:** 12 de novembro de 2026  
**Versão:** 1.0  
**Status:** Diretriz operacional consolidada para planejamento; implantação não iniciada.  
**Complementa:** ADR-001 (sem substituir a stack).

## 01 | Decisão e relação com ADR-001

**DECISÃO CONSOLIDADA — especificar a execução da arquitetura híbrida aprovada para planejamento na ADR-001, sem mudar sua stack principal e sem autorizar implantação, migração ou alteração contratual.**

Portal público: React + TypeScript + TanStack Start + SSR em Cloudflare Workers. Sistemas persistentes: VPS Linux, Docker Compose e Coolify como gerenciador principal. Conteúdo: WordPress headless e REST API; Mautic e MCP integrados por serviços independentes quando priorizados. PostgreSQL, Payload, BULE integral e AzuraCast permanecem condicionais.

A ADR-002 complementa a ADR-001: a primeira fixa o desenho e a preferência de tecnologias; esta segunda define contratos mínimos, fontes de verdade, operação, segurança, continuidade, critérios de entrada em produção e disciplina de evolução.

A informação fornecida pelo responsável é que os ambientes novos da VPS e da segunda conta começam do zero. Isso não significa inexistência do legado WordPress, Vindi, Netshow.me ou outras fontes que o projeto pretende integrar. Os componentes existentes só mudam mediante inventário e aprovação próprios.


## 02 | Contrato mínimo de integração editorial

| Item | Regra mínima V1 | Validação |
| --- | --- | --- |
| Origem | Cada WordPress tem source_system, source_id e canonical_url; não inferir IDs globais só a partir da URL. | Dois artigos com IDs iguais de origens distintas não colidem. |
| Campos | ID estável, tipo, título, slug, resumo, corpo autorizado, datas, status, mídia/capa, taxonomias e URL canônica. | Payload exemplificativo, campos ausentes tratados explicitamente. |
| Transporte | API REST pública de leitura, RSS ou adaptador; publicação não depende de redeploy manual. | Página nova e atualização refletidas no portal. |
| Atualização | Webhook autenticado se disponível ou polling incremental; invalidação por entidade/rota. | Edição, despublicação e exclusão saem do cache. |
| SEO | Manter canonical, permalink, RSS/GUID e redirects mapeados; não publicar conteúdo duplicado. | Sitemap, JSON-LD, status HTTP, 301/308 testados. |
| Falhas | Timeout curto, cache público com validade controlada e fallback editorial aprovado. | WP indisponível sem expor dados privados. |

Não criar um BFF genérico para tudo. O portal pode consumir APIs diretamente pelo código de servidor; um Worker auxiliar só entra se houver reutilização entre aplicações, regra de segurança ou benefício mensurável. O contrato acima é a camada de desacoplamento lógico, independentemente do local de execução do adaptador.


## 03 | Identidade, cobrança, direitos e conteúdo

| Domínio | Fonte da verdade / responsável | Regra |
| --- | --- | --- |
| Identidade | Provedor de identidade a selecionar; IDs internos e externos vinculados. | Não construir sistema próprio de senhas por padrão. |
| Cobrança | Vindi ou serviço financeiro efetivo, após validação do contrato/API. | Não duplicar a autoridade financeira em WordPress ou no BULE. |
| Entitlements | Backend de autorização do ecossistema, derivado de estados financeiros e regras comerciais. | Autorização sempre no servidor, com trilha de auditoria. |
| Conteúdo | WordPress, CMS/serviço de mídia conforme titularidade e direitos. | Filtro por permissão antes de devolver trecho, mídia ou resposta de IA. |

Fluxo futuro de eventos: recepção autenticada → persistência de idempotência → consulta/reconciliação com Vindi → recalcular entitlement → invalidar apenas cache afetado → auditar. Eventos duplicados ou fora de ordem não podem gerar acesso duplicado, cancelamento indevido ou pagamento fictício.

Na V1 pública, autenticação unificada e integração Vindi não são pré-requisitos se nenhuma rota restrita for lançada. Seus contratos conceituais ficam registrados desde já; nenhuma assinatura será migrada ou recriada automaticamente.


## 04 | Infraestrutura VPS e governança Docker

| Área | Padrão operacional | Critério de aceite |
| --- | --- | --- |
| Painel | Coolify como único controlador de deploy das novas stacks; Docker Compose versionado em Git. | Uma aplicação não tem dois painéis competindo pelo mesmo ciclo de vida. |
| Tráfego | Um único ingress/proxy HTTP no host; domínios e rotas declarados; TLS Cloudflare/origem. | Sem disputa de portas 80/443; caminhos de saúde respondem. |
| Isolamento | Redes internas por domínio, bancos não publicados, contas e credenciais segregadas. | WP-A não acessa banco WP-B sem autorização. |
| Persistência | Volumes e bancos com backup consistente; objetos grandes fora do contêiner quando adequado. | Redeploy sem perda dos uploads e dos dados. |
| Deploy | CI com testes, versões imutáveis de imagem, healthchecks, staging e aprovação para produção. | Rollback de aplicação demonstrado; migração de esquema tratada à parte. |
| Recursos | Limites de CPU/RAM, storage e I/O dimensionados por medição; evitar co-localizar jobs pesados sem capacidade. | Métricas e alertas documentados. |

Portainer e Dokploy são alternativas, não controladores paralelos da produção. CyberPanel não é necessário para WordPress headless em Docker; só deve retornar à discussão se uma necessidade comprovada de hospedagem tradicional justificar outro host ou outra operação.

Coolify não é solução automática de alta disponibilidade, de backup consistente nem de migração segura de banco. A VPS única continua sendo domínio único de falha; a separação física/HA será decisão futura conforme tráfego, criticidade e orçamento.


## 05 | Segurança, acesso e origem

- Cloudflare WAF, DNS/TLS, CDN, Turnstile e regras de limite de requisição protegem o perímetro; não substituem validação de entrada, sessão, ACL e autorização no backend.
- Administração do WordPress, Coolify, Mautic e MCP protegida por acesso privado/Cloudflare Access, MFA e menor privilégio; validar compatibilidade do túnel por serviço.
- Bancos, Docker daemon/socket e portas de gestão nunca expostos à internet pública; política explícita de acesso entre redes e containers.
- Credenciais e tokens em mecanismos seguros fora de Git, bundle JavaScript, logs e arquivos públicos. Rotação/revogação documentada.
- APIs editoriais públicas podem responder a requisições sem login apenas para dados autorizados; endpoints de escrita e dados pessoais exigem autenticação, autorização e auditoria.
- LGPD: mapear finalidade, consentimento quando aplicável, retenção, responsáveis, subprocessadores e operações de exclusão; restringir dados pessoais em analytics, Mautic e serviços de IA.

## 06 | Mídia, imagens, e-mail e Mautic

| Domínio | Decisão / limite de escopo |
| --- | --- |
| Mídia | Definir object storage R2/S3, chaves, classes, permissões, URL pública e política de exclusão. Não confundir storage com transcodificação/DRM. |
| Imagens | Transformações Cloudflare Images quando houver benefício, com originais e variantes rastreáveis; proteger conteúdos Premium. |
| Backup | Storage offsite não significa backup validado; requer consistência, retenção e ensaio de restauração. |
| E-mail transacional | Interface abstrata de envio, domínio autorizado, SPF/DKIM/DMARC, logs mínimos e tratamento de bounce; serviço definitivo a validar. |
| Marketing | Formulários com Turnstile, campos e consentimentos; eventos preparados para Mautic por API. Mautic pode ser instalado após o lançamento. |
| MCP Hub | Separado do Mautic e das APIs determinísticas; OAuth/escopos por ferramenta, auditoria e restrição de escrita em produção. |

O lançamento da Bio não exige instalar Mautic, MCP Hub ou servidor próprio de e-mail. Se houver formulário público no P0, ele precisa de tratamento seguro e destino operacional comprovado; não depender de uma integração futura inexistente.


## 07 | Continuidade, falhas e recuperação

| Serviço / cenário | Comportamento exigido | Teste mínimo |
| --- | --- | --- |
| Página editorial pública | Pode servir HTML/cache previamente validado quando origem falhar; conteúdo não garantido sem configuração específica. | Simular 5xx/timeout WP e medir resposta/TTL. |
| Consulta editorial sem cache | Erro controlado/estado indisponível; nenhuma invenção de conteúdo. | Desligar API de teste e validar UX. |
| Login e Premium | Falha fechada para autorização não verificável; nunca usar cache público de material restrito. | Negar acesso após indisponibilidade de autorização. |
| Checkout/Vindi | Não assumir pagamento por resposta de frontend; preservar recorrência e reconciliação. | Simular duplicação, atraso e fora de ordem quando esta fase existir. |
| Mautic / e-mail | Formulários não descartam dados silenciosamente; fila/retentativas ou erro explícito conforme projeto. | Simular indisponibilidade de fornecedor. |
| VPS indisponível | Cloudflare continua no ar, mas dependências dinâmicas podem falhar; não alegar HA inexistente. | Teste de queda da origem, página pública e alerta externo. |
| Backups | Cópia criptografada offsite e restauração real do WordPress/banco/volumes antes de dados críticos. | Restore em ambiente isolado com integridade verificada. |

A política de RPO e RTO será definida por classe de dados na implantação: não fixar números fictícios antes de conhecer volume, criticidade, custo e capacidade de recuperação. Objetivo mínimo para a V1: teste de restore executado e procedimento escrito.


## 08 | Prioridades, paralelismo e gates

| Prioridade | Obrigatório agora | Fica preparado ou adiado |
| --- | --- | --- |
| P0 — Primeira publicação | Portal TanStack Start/Workers, SSR/SEO, Bio, contrato WP mínimo, conteúdo autorizado, origem protegida, CI, monitoramento, rollback e backup restaurável se houver dados próprios persistidos. | Não exige Payload, PostgreSQL, MCP, BULE completo, rádio nem migração integral do WP. |
| P0/P1 — Interfaces preparadas | Eventos/formulários, consentimento, esquema de identidade/entitlements e contrato de integração comercial. | Mautic/e-mail completo só quando fluxo público exigir; não implantar por antecipação. |
| P1 — Relacionamento | Mautic REST/API e serviço de e-mail, conforme jornada aprovada; MCP Hub separado se houver agente autorizado. | Sem acoplar tarefas determinísticas a um LLM. |
| P2 — Ecossistema avançado | BULE, PostgreSQL/pgvector, Payload, Premium, novas mídias conforme discovery. | AzuraCast apenas para rádio linear; não exigido para podcast sob demanda. |

As frentes P0 de frontend e fundação VPS podem avançar em paralelo. A fundação não deve bloquear a montagem do frontend com fixtures e contrato de API; tampouco o frontend pode ir a produção antes de validar segurança, conteúdo real, SEO, backup do que tiver persistência e rollback.

O marco documental de 30/12/2026 refere-se à Bio/portal mínimo, condicionado ao contrato, materiais e aceite; não constitui promessa de lançamento do Ecossistema integral.


## 09 | Portabilidade e evolução de framework

**ADR-002.EVO — Next.js + vinext é alternativa estratégica; não é instalação, exigência da V1 nem migração obrigatória.**

- Manter modelos de conteúdo, esquemas de API, regras de identidade e fluxos comerciais desacoplados de hooks/rotas específicos do TanStack Start sempre que o benefício superar a abstração introduzida.
- Avaliar Next.js/vinext se surgir limitação concreta do runtime atual, necessidade de integração com stack Next/Payload, ganho medido de operação/desempenho ou maturidade de compatibilidade comprovada.
- Troca requer prova técnica com SSR, SEO, autenticação, cache, deploy Workers, observabilidade, rollback, custo e testes com dados reais de leitura. Versão 1.0 do adaptador não substitui homologação da compatibilidade.
- Portabilidade de serviços e modelos não significa migração sem reescrita de loaders, roteamento, cache e pontos específicos do framework.
Esta cláusula se chama ADR-002.EVO para evitar conflito com a numeração ADR-07 já usada no documento Definição da Stack V1. Se necessário, abrir uma ADR de substituição de frontend no futuro com numeração própria do repositório de decisões.


## 10 | Critérios objetivos de aceite e governança

| Gate | Evidência mínima exigida |
| --- | --- |
| G0 — Arquitetura | Repositório, mapa de rotas, lista de serviços, fontes de verdade, riscos e responsáveis documentados. |
| G1 — Desenvolvimento | Build/testes, ambiente de homologação, variáveis segregadas, URLs canônicas e conteúdo de teste. |
| G2 — Segurança | WAF/rate limiting aplicáveis, origem e painéis protegidos, secrets isolados, teste de não exposição de Premium. |
| G3 — Operação | Healthchecks, logs e alertas, backup de dados próprios e restore documentado, plano de rollback e de mudança de schema. |
| G4 — Conteúdo e SEO | Páginas com HTML SSR, canonical, sitemap, RSS/URLs preservadas quando pertinentes, dados estruturados e avaliação mobile. |
| G5 — Publicação | Aceite do responsável, custos recorrentes verificados, checklist de publicação e retorno, evidências do ambiente de produção. |

Disciplina para futuras sugestões dos dois agentes: toda proposta precisa indicar qual problema demonstrado corrige, qual risco mensurável reduz ou qual requisito aprovado atende. Deve apontar evidência, custo/complexidade adicional, alternativa simples, fase e critério de sucesso. Sem isso, classificar como possibilidade, não como mudança de arquitetura.

Mudanças de escopo, contrato, cronograma ou custos de terceiros precisam de aprovação específica; a ADR não as autoriza. Se surgir necessidade comprovada de mudar a stack, criar ADR de substituição com alternativas, testes e plano de rollback.


## 11 | Registro final e rastreabilidade

- Status final: DIRETRIZ OPERACIONAL CONSOLIDADA PARA PLANEJAMENTO; NÃO IMPLANTADA; sujeita a aceite contratual e aos gates técnicos por fase.
- Substitui? Não. Complementa ADR-001 e Definição da Stack V1. Não revisa retroativamente a documentação comercial.
- Premissas fornecidas: ambiente novo começa do zero; porta de entrada em Cloudflare; VPS para persistência; Docker/Coolify; WordPress headless; Mautic por API; MCP separado; Payload e AzuraCast opcionais.
- Fontes documentais: ADR-001 (12/11/2026); Definição da Stack Tecnológica V1 (12/11/2026), pp. 2–8; Pesquisa Aprofundada de Stack (12/11/2026), pp. 4–11; FAQ Técnico (23/10/2026); análise comparativa dos dois agentes fornecida pelo usuário.
Pendências materiais antes de implantar: acesso à conta e domínios; capacidade e topologia reais da VPS; sistema de origem de cada conteúdo; contrato/aceite e prioridades; serviço de envio de e-mail; política de credenciais; RPO/RTO por dados; custos dos provedores; volume previsto de visitas e utilização do acervo.

