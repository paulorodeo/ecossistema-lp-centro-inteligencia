# Preparação da homologação — Centro de Inteligência

Data: 12/11/2026. Proposta operacional, ainda sem autorização de criação remota ou publicação. Base: `CONTINUIDADE-2026-11-12.md`, `INVENTARIO-TOPLEO-2026-11-12.md`, AGENTS.md e ADR-002 G0–G5.

## Versão candidata

- Código local do módulo `centro-inteligencia`; `package-lock.json` próprio e dependências fixadas.
- `VALIDACAO-CONTINUIDADE.json`: tipos, 13 testes, build Node, 4 verificações SSR e scanner público aprovados; hash de fonte `2b728e2581804d58981bfddea90d125c383de959404ac46a2472f4028603ee44`.
- `VALIDACAO-WORKERD.json`: D1 local, SSR, isolamento de papéis, transações e concorrência aprovados no workerd; hash do bundle `bd239e9687a1866d319cbbafa59f5f48031dcc928544a0873c6ac7eeb12a4727`.
- Relatórios separados em `docs/` comprovam navegador/HTTP e restore SQLite local. Nenhuma dessas provas substitui D1 remoto ou ambiente publicado.

## Destino proposto para homologação

| Elemento | Proposta | Gate |
| --- | --- | --- |
| Conta | TopLeo `topleo` | Confirmada por MCP |
| Zona | `topleo.app` | Confirmada ativa |
| Worker | Novo Worker exclusivo do Centro | Configuração remota ainda bloqueada no código |
| D1 | Novo banco exclusivo do Centro, sem reaproveitar os dois bancos da roleta | Criar somente com ambiente e autorização definidos |
| Exposição de homologação | Acesso restrito; nenhum endpoint alternativo público | Access não habilitado na conta; definir e testar proteção |
| Repositório | Release própria e identificável do Centro | Nenhum repositório escolhido; não usar `paulorodeo/topleo` por inferência |
| Produção futura | `ecosistema-lp.topleo.app` | Sem DNS/rota conflitante na consulta; conteúdo, segurança, custos, rollback e aceite pendentes |

## Sequência executável quando o módulo estiver gravável

1. Reabrir a tarefa com raiz gravável no módulo e Node ^24.22.0 ou ^26.12.0. Executar `npm ci --ignore-scripts --no-audit --no-fund`, `npm run check`, `npm run test:restore`, `node scripts/test-http-auth.mjs`, `npm run build:workers` e `npm run test:workerd`.
2. Escolher repositório e estratégia de release sem adicionar segredos. Preparar configuração separada de homologação com IDs reais apenas após a criação autorizada de recursos.
3. Habilitar e configurar identidade administrativa ou equivalente antes de expor visões restritas; comprovar acesso permitido/negado, revogação e caminhos alternativos. Credenciais de papel do MVP não identificam pessoas.
4. Homologar D1 remoto, migração, concorrência, backup/exportação e restore isolado; registrar limites, retenção, RPO/RTO e custo aceitos.
5. Revisar o resumo público; testar HTML, API, proteção, logs, limites e rollback na homologação. Só então apresentar release e mudança do hostname para aceite final explícito de produção.

R2 não é necessário para o MVP textual e não deve ser habilitado por antecipação. Workers existentes (`roleta`, `roleta-promocional`, `www`) e respectivos recursos permanecem fora do escopo.
