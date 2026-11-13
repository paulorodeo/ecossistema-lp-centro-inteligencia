# ADR-001 — Arquitetura híbrida do Ecossistema Luciano Pires

**Data:** 12 de novembro de 2026  
**Versão:** 1.0  
**Status:** Decisão arquitetural de planejamento; implantação não iniciada.

## 01 | Decisão executiva

**Status: DIRETRIZ ARQUITETURAL ESCOLHIDA PARA O PLANEJAMENTO — implantação ainda não iniciada; escolhas condicionais expressamente indicadas abaixo.**

O Ecossistema Luciano Pires será concebido como arquitetura híbrida: portal público com React, TypeScript, TanStack Start e SSR em Cloudflare Workers; aplicações persistentes e CMS WordPress headless em VPS Linux com Docker; Coolify como painel principal de implantação e operação das aplicações Docker; integrações Mautic por APIs e um MCP Hub independente. A plataforma Cloudflare permanecerá responsável por proteção, borda programável, mídia/arquivos e automações selecionadas.

Não será adotado, nesta fase, CyberPanel, Portainer e Dokploy como painéis simultâneos de administração da mesma VPS. Payload CMS, AzuraCast e recursos avançados do BULE serão incorporados apenas quando houver requisito, desenho e capacidade aprovados.

Esta ADR formaliza a orientação acordada nesta conversa, mas não altera automaticamente contrato, escopo, orçamento nem libera implantação ou migração de sistemas de terceiros.


## 02 | Contexto e premissas

- O usuário informou que VPS e desenvolvimento na segunda conta estão começando do zero; não há aplicação existente a preservar nesses ambientes.
- Os documentos anteriores apontavam TanStack Start/Workers como candidato inicial, preservação editorial de WordPress, Payload opcional, evolução por etapas e separação entre identidade, cobrança, autorização e conteúdo.
- Meta documental de referência: Bio e portal institucional mínimo até 30/12/2026, dependente de escopo, acessos, materiais e aprovação; não equivale a compromisso de implantação integral do ecossistema.
- A operação comercial de Vindi e a experiência audiovisual Netshow.me, quando presentes, devem ser preservadas até auditoria e decisão própria. Não se pressupõe migração imediata.
- A capacidade real, região, disco, orçamento e topologia da VPS não foram fornecidos para este projeto; portanto a consolidação de todos os serviços num host único não está autorizada pela ADR.

## 03 | Topologia lógica e fronteiras

- Cloudflare: DNS, TLS, WAF, CDN/cache, Turnstile e Access/Tunnel para painéis. Portal em TanStack Start/Workers. Workers auxiliares apenas para BFF seletivo, webhooks, tarefas ou automação que justifiquem borda.
- VPS Linux: Docker/Compose gerenciados por Coolify; WordPress em stacks isoladas; banco MariaDB/MySQL com segregação por instalação; proxy reverso único; rede privada para serviços persistentes.
- PostgreSQL: acrescentar quando houver entidades próprias do ecossistema ou necessidade do BULE; não criar um banco relacional duplicado sem modelo definido.
- Mautic: serviço separado para CRM, formulários, segmentação e campanhas; integrações determinísticas de produção por REST/API/webhook e filas. MCP Hub em serviço independente para ferramentas de agentes autenticados, escopos mínimos e auditoria.
- Armazenamento e mídia: R2/S3 para objetos e backups conforme política aprovada; Cloudflare Images/transformações para imagens quando compatível; serviço de mídia especializado para streaming, sem confundir object storage com transcodificação de vídeo.
- BULE: ingestão, transcrição, embeddings/indexação e recuperação autorizada em serviços persistentes/assíncronos; IA e gateway na Cloudflare ou provedores externos conforme PoC. Nunca indexar conteúdo protegido sem autorização.
- AzuraCast: adiado; considerar apenas caso exista programação de rádio linear/AutoDJ/live. Feeds RSS e storage são suficientes em muitos cenários de podcast sob demanda.

## 04 | Critérios de decisão sobre painéis

- Coolify — ESCOLHIDO: foco em aplicações originadas de Git, builds, ambientes, variáveis, containers e deploys. Fonte de verdade das definições de aplicações no repositório/Compose, com tags/digests controlados.
- Portainer — NÃO ADOTADO COMO PAINEL PRINCIPAL: alternativa para operação detalhada de containers; não administrar simultaneamente as mesmas stacks pelo Coolify e Portainer.
- Dokploy — NÃO ADOTADO AGORA: alternativa de PaaS Docker válida, mas redundante com Coolify para a mesma máquina. Reavaliável mediante lacuna concreta ou prova de conceito.
- CyberPanel — NÃO ADOTADO AGORA: adequado para hospedagem tradicional e OpenLiteSpeed/LSCache, mas introduz gestão paralela de servidor web, certificados e portas. Para WordPress headless, preferir containers isolados; considerar CyberPanel somente em host dedicado ou com justificativa operacional comprovada.
- Não criar vários proxies competindo por portas 80/443. Definir um único controlador de ingress na VPS e publicar serviços internos apenas por rotas seguras e controles de acesso.

## 05 | Matriz de componentes e prioridade

| Componente | Local e abordagem | Prioridade / estado |
| --- | --- | --- |
| Frontend SSR | TanStack Start + React + TypeScript em Workers | P0 — decisão de arquitetura |
| WordPress headless | Instâncias Docker isoladas + REST APIs | P0 — instalar após inventário |
| Administração Docker | Coolify + Docker Compose + Git | P0 — escolhido |
| Proteção de borda | Cloudflare WAF/CDN/Access/Tunnel/Turnstile | P0 — configurar |
| MariaDB | Rede privada e volumes persistentes | P0 — conforme número de WP |
| Backup/observabilidade | Offsite, alertas e restore comprovado | P0 — obrigatório |
| Mautic | Contêineres isolados com jobs e canais de envio | P1 — integrar |
| MCP Hub | Serviço separado, OAuth/escopos e auditoria | P1 — integrar |
| E-mail | Roteamento/envio conforme contratos e domínio; Worker opcional | P1 — validar configuração |
| R2 e Images | Object storage e transformação de imagens | P0/P1 — validar custo |
| Queues/Webhooks | Workers/filas conforme requisito de evento | P1 — seletivo |
| PostgreSQL | Entidades novas, eventualmente pgvector | P1/P2 — condicional |
| Payload CMS | CMS estruturado adicional, Node/Next separado se necessário | P2 — adiado |
| BULE RAG | Containers/jobs persistentes + serviços de IA | Fase posterior |
| AzuraCast | Stack isolada para rádio ao vivo, se houver demanda | Opcional |


## 06 | Integrações e fluxos

- Fluxo editorial: editor publica no WordPress → REST API/feed/webhook autorizado → BFF/cache invalida dados → portal SSR apresenta páginas públicas indexáveis com URL canônica e metadados.
- Fluxo de formulário: Turnstile + validação de aplicação → endpoint autenticado e protegido → evento idempotente → Mautic REST/API para criação/atualização de contato → campanha conforme consentimento e política editorial.
- Fluxo comercial futuro: webhook verificado da Vindi → persistência de evento único → reconciliação na fonte financeira → cálculo de direito de acesso no backend → conteúdo autorizado; MCP não substitui integração transacional.
- Fluxo BULE futuro: mídia/artefato autorizado → pipeline com IDs, timestamps e direitos → indexação → filtro de autorização ANTES da recuperação → resposta referenciada.
- Gateway MCP: funções de leitura/escrita explicitamente autorizadas, escopos por ferramenta, registros de operação e autenticação independente; não publicar endpoint administrativo sem proteção.

## 07 | Segurança, continuidade e governança

- Cloudflare Access para painéis, MFA, mínimo privilégio, Tunnel quando apropriado e bloqueio de acesso direto à origem. Painel Coolify, APIs Docker e banco nunca devem ser expostos indiscriminadamente.
- Segredos em mecanismo seguro e fora do Git/JavaScript público. Restrição de Docker socket e de grupos capazes de controlar o host; as ferramentas de painel são privilegiadas.
- Cloudflare não substitui autorização do backend para Premium, nem Docker fornece isolamento de recursos semelhante a servidores físicos independentes.
- Backups consistentes de bancos, volumes, configurações e mídias; cópias offsite criptografadas, política de retenção e testes periódicos de restore. Monitoramento independente da VPS para detectar falhas.
- GitHub como base de código; branch de homologação, CI com testes, imagem versionada/digest, deploy controlado e rollback testado. Migrações de banco precisam de plano específico.
- Separar dados pessoais e consentimento para Mautic, logs e serviços de IA, com política LGPD, retenção e direitos do titular.

## 08 | Plano de implantação

| Etapa | Entregável e gate |
| --- | --- |
| 1 — Fundação P0 | Provisionar VPS, Docker, Coolify, proxy único, redes, volumes, acesso restrito, observabilidade e backup restaurável. |
| 2 — Conteúdo P0 | Subir WordPress headless mínimo, validar REST e publicação editorial; criar frontend TanStack/Workers, SEO, testes e cache. |
| 3 — Relacionamento P1 | Implantar Mautic e MCP Hub segregados; integrar formulários, envio/recepção de e-mails, webhooks e escopos. |
| 4 — Dados/IA P2 | Modelar entidades em PostgreSQL, avaliar Payload, executar PoC do BULE com conteúdo licenciado e custos medidos. |
| 5 — Mídia opcional | Introduzir AzuraCast somente para rádio linear; avaliar plataforma Premium/migração em decisão separada. |

Gate por etapa: não avançar sem evidência de funcionalidade, segurança, persistência, observabilidade, procedimento de restauração e aprovações de custo/escopo correspondentes.


## 09 | Riscos e decisões adiadas

- Ponto único de falha: concentração de WP, bancos e automações em VPS única. Mitigar com limites, monitoramento, backups e eventual separação de cargas; HA não está aprovada nesta ADR.
- Sobrecarga do servidor: Mautic, PHP, bancos e processamento BULE concorrem por CPU/RAM/I/O. Dimensionar após medir tráfego, conteúdo, volume de contatos e uso de mídia.
- Dependência tecnológica: Workers/Cloudflare e Coolify devem ter configuração documentada e planos de reversão. Não adicionar D1, KV, Durable Objects ou Hyperdrive sem caso de uso comprovado.
- Payload CMS: segundo CMS só com entidade, permissões e fluxo de edição que WordPress não atendam adequadamente. Next.js não é obrigatório no frontend público por causa dele.
- Portainer, Dokploy, CyberPanel: manter como alternativas documentadas, não como instalações paralelas.
- Validação de custos: esta ADR não contém orçamento nem dimensionamento de VPS, Cloudflare, e-mail, armazenamento ou IA.

## 10 | Registros de decisão e referências

- ADR-01: frontend público TanStack Start/SSR em Cloudflare Workers.
- ADR-02: backend editorial WordPress headless em Docker na VPS, sem fusão obrigatória de bancos/instalações.
- ADR-03: Coolify como painel principal de aplicações; outros painéis não implantados na mesma operação por padrão.
- ADR-04: Cloudflare continua camada estratégica de segurança, CDN, mídia/arquivos e funções de borda.
- ADR-05: Mautic REST/API para integrações de produção; MCP Hub separado e governado.
- ADR-06: PostgreSQL, Payload, BULE, AzuraCast e migração comercial sob decisões futuras específicas.
Documentos de referência: FAQ Técnico do Ecossistema Luciano Pires (23/10/2026, 82 perguntas); Levantamento de Escopo, Acervo e Infraestrutura; Pesquisa Aprofundada de Stack do Ecossistema (12/11/2026); síntese de arquitetura acordada na presente conversa em 12/11/2026.

Observação de rastreabilidade: o material histórico distingue candidatos, propostas e aprovações. Esta ADR documenta a decisão de planejamento solicitada pelo responsável técnico; não comprova implantações em produção.

