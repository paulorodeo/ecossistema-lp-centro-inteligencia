# Homologacao em andamento - 13/11/2026

Escopo: homologacao protegida autorizada pelo usuario. Producao e DNS continuam bloqueados ate apresentacao da release e aceite final especifico.

## Recursos
- Conta TopLeo: 961bc81c8707a86d6de871a1770ad75a.
- Repositorio privado: https://github.com/paulorodeo/ecossistema-lp-centro-inteligencia
- D1 exclusivo: centro-inteligencia-hml, 8bcd27ee-8cf2-475d-a9d5-7f3fd16f2213.
- Access organizacao: lively-art-6d4f.cloudflareaccess.com; sem bloqueio global dos outros servicos.
- Access aplicacao: 9ee28919-4f00-4d05-9335-c158d0a6d66d.
- Identity provider: 9da94e47-bc0f-4d3b-8a62-90d24756f027, login Cloudflare restrito a membros da conta.
- Politica: 5e5e79ce-afb3-430a-8a86-e442547f246b, somente paulo@fazenda.rodeo.
- Host reservado na politica: centro-inteligencia-hml.topleo.workers.dev. Existencia da politica nao comprova deploy.
- Nenhuma alteracao em roleta, roleta-promocional, www, seus bancos ou DNS.

## Validacoes realizadas
Node 24.22.0 instalado em .local/toolchain, isolado do Node global.
Instalacao congelada com npm ci --ignore-scripts --no-audit --no-fund.
Tipos, 13 testes de dominio/API, 4 verificacoes SSR, scanner publico, 9 testes de Access, HTTP, restore SQLite, workerd/D1 local e build homologation passaram.
Relatorio: VALIDACAO-RELEASE-LOCAL.json. Historicos anteriores preservados em historico/pre-homologacao-2026-11-12.
D1 remoto: migracao 0001, quick_check ok, foreign_key_check vazio, dez triggers append-only, rejeicao de UPDATE e rollback atomico comprovados em VALIDACAO-D1-REMOTO.json.

## Controles preparados
Validacao criptografica JWT RS256 com issuer/audience/expiracao e identidade, hostname estrito, limite 120 requisicoes/minuto por identidade e por localidade Cloudflare, assets passando pelo Worker, previews desativados e rejeicao de origem externa nas escritas.
Os testes de Access locais usam chaves efemeras; nao comprovam login humano remoto.
Producao nao e um modo aceito pela configuracao.

## Custos e limites
Nenhum upgrade, contratacao paga ou R2 solicitado.
Consulta de subscriptions via OAuth retornou 403: endpoint requer Billing Read/Write e nao aceita escopo OAuth.
Plano da zona: Free Website, que nao comprova plano Workers.
D1: dois bancos anteriores somavam menos de 100 KB; novo banco ocupa cerca de 70 KB. Criacao permanece dentro das quantidades incluidas publicadas tanto para Free como Paid.
Precos oficiais consultados:
- https://developers.cloudflare.com/workers/platform/pricing/
- https://developers.cloudflare.com/d1/platform/pricing/
Confirmacao do plano efetivo e consumo de franquia permanecem pendentes; nao declarar custo operacional verificado.

## Retorno e pendencias
Antes da primeira exposicao, Access deve proteger todos os caminhos e o Worker precisa rejeitar identidade ausente/forjada.
Primeiro deploy pode ser retirado desabilitando somente seu workers.dev; preservar D1 e exportacoes. Rollback Worker nao reverte dados.
Pendente: upload Worker, testes HTTP remotos autenticados/negados, revogacao, backup/exportacao e restore remoto isolado, verificacao de custos, CI, QA navegador atual e checklist final G0-G5.
