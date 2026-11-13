# Centro de Inteligência — auditoria e primeira entrega

Data: 12/11/2026. Escopo autorizado: auditoria, projeto e MVP local. Nenhum deploy, DNS, recurso pago ou alteração em produção está autorizado.

## Inventário e agentes

Leitura recursiva da origem Windows `C:\Users\casan\OneDrive\Documentos\Luciano\PLUS\readme\codex`: quatro arquivos, sem subpastas: AGENTS.md (3.474 bytes), INDICE-DOCUMENTAL.md (5.770), ANEXO-OPERACIONAL-V1.md (15.221), MANIFESTO-DOCUMENTAL.json (215.719). Todos idênticos por SHA-256 aos correspondentes locais. O manifesto foi lido integralmente como JSON: 65 registros lógicos/versões e 270 caminhos/hashes locais conferidos sem divergência.

A origem é uma cópia plana: referências como `../AGENTS.md`, `stack/` e `./diretrizes/` não se resolvem dentro dela. Não corrigir a origem silenciosamente; consultar os caminhos canônicos do projeto. Não há código, lockfile, README adicional, configuração executável de agente, workflows ou histórico Git nessa cópia. AGENTS.md é instrução de trabalho, não agente implantado. MCP e BULE são planejamento, não agentes operacionais comprovados.

V3/V4/V6 aparecem em reconstruções históricas, especialmente `01-CRONOLOGIA-E-VERSOES.md` e `24-ARTEFATOS-AUSENTES-E-PROXIMAS-EVIDENCIAS.md`; não há originais dessas propostas. V5 é referência histórica mais específica, não contrato validado. Não confundir versões da proposta com stack V1/V2. O relatório Fedora WSL é datado e informado, não dimensionamento da VPS.

## Arquitetura identificada

ADR-001/002: TanStack Start + React + TypeScript + SSR em Workers; serviços persistentes em Docker/Compose e Coolify; WP REST; Mautic por eventos quando necessário; MCP separado e condicional. Preservar legado, domínios e contratos. Login básico depende da jornada; Premium exige autorização separada. Definição V2 corrigida detalha operação. Não há infraestrutura deste centro comprovada.

Inconsistências já registradas: sequenciamento versus paralelismo; MCP P1 versus condicional; BFF não obrigatório; numeração interna de ADRs ambígua; assinatura contratual não comprovada. O índice canônico preserva essas diferenças. Os hashes do manifesto estavam válidos nesta auditoria; isso não comprova atualidade das informações históricas ou implantação.

## Modelo recomendado — versão 1.0

Projeto, módulos, eventos imutáveis, evidências, decisões, riscos e vínculos de correção. Estados independentes por dimensão: documentação, implementação, testes, homologação, produção e validação. Vocabulário: não verificado, planejado, em desenvolvimento, implementado, testado, homologado, publicado, validado. Não inferir uma dimensão a partir de outra. Fonte, responsável, horário da ocorrência, horário do registro, evidência, verificação e visibilidade acompanham cada evento. Correções acrescentam eventos; nunca apagam histórico. A ordem do registro não substitui a data do fato nem a aprovação do revisor.

Escritor registra alegações; verificador independente associa evidências; revisor aprova projeção pública. Nenhum estado de sucesso nasce apenas da descrição do agente. Aprovação para leitura pública não é homologação técnica. Projeções sanitizadas usam lista explícita de campos; não exportam emails, caminhos locais, tokens, configurações ou documentos internos.

## Arquitetura deste módulo — proposta específica

UI TanStack Start, API fetch compartilhada e SQL de eventos. SQLite local para trabalhar sem conta externa; adaptador D1 para futura homologação. D1 atende entidades e histórico próprios do centro, requisito novo explícito; não substitui bancos WP/Mautic nem autoriza segundo banco de negócio. Workers hospeda interface/API; D1 mantém registros; R2 privado só quando houver arquivos autorizados, com download mediado e política de retenção. Não criar R2 para os registros textuais mínimos. Access ou equivalente protege visões restritas; credenciais distintas e validação no servidor protegem escrita, verificação e aprovação. Não confiar em header de identidade sem validar assinatura/audience/issuer ou mecanismo equivalente.

## Diretórios

`src/`: domínio, API, persistência e UI; `migrations/`: SQL versionado; `scripts/`: servidor/importação/registro; `tests/`: contratos, segurança e persistência; `docs/`: auditoria, arquitetura e operação; `.local/`: SQLite e artefatos privados ignorados pelo Git. Nenhum arquivo histórico será alterado. O domínio futuro é `https://ecosistema-lp.topleo.app`, ainda não publicado.

## Cloudflare e GitHub

Conexão GitHub verificada como `paulorodeo`; repositório, organização e branch precisam ser definidos antes de sincronizar. Não executar commit/push nesta etapa. A conexão TopLeo apareceu no catálogo durante a auditoria; confirmar acesso e inventário somente por leitura. Existência do domínio, Worker, D1, R2 e Access não deve ser presumida. Os resultados de acesso devem ficar em evidências internas, fora do resumo público. Pipelines propostos: testes/schema/sanitização/build em PR; produção somente após aceite e autorização específica. Não criar recursos nem configurar domínio nesta execução.

## Riscos e gates

P0 para publicar: vazamento de metadados/documentos; promoção falsa de estados; escrita sem autenticação; perda/corrupção de histórico; acesso alternativo sem controles. P1: pacote Windows incompleto; conflito de eventos, sincronização/backup, dependências sem instalação limpa reproduzida, GitHub/Cloudflare ainda não homologados. P2: R2 e plugin ChatGPT antes de haver necessidade. Nenhum desses riscos impede desenvolver localmente com dados saneados e fixtures.

## Plano incremental

1. Registrar auditoria e contrato versionado.
2. Implementar SQL, API de leitura, eventos idempotentes/correções e verificação separada.
3. Importar apenas fatos documentais verificáveis; módulos de infraestrutura ficam não verificados.
4. Implementar UI responsiva com visões cliente/desenvolvimento separadas por autorização no servidor.
5. Testar persistência entre processos, permissões, sanitização, esquema, SSR e interação.
6. Preparar configuração futura, integração GitHub, backup/restore e gates; homologar ambiente Cloudflare depois de decisão e autorização. Não publicar automaticamente.

## Fontes oficiais consultadas

- https://developers.cloudflare.com/workers/framework-guides/web-apps/tanstack-start/
- https://developers.cloudflare.com/d1/worker-api/d1-database/
- https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/
- https://tanstack.com/start/latest/docs/framework/react/build-from-scratch
- https://tanstack.com/start/latest/docs/framework/react/guide/server-entry-point
