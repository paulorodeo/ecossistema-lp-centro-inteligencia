# Homologacao em andamento - 13/11/2026

Escopo: homologacao protegida autorizada pelo usuario. Producao e DNS continuam bloqueados ate apresentacao da release e aceite final especifico.

## Recursos
- Conta TopLeo: 961bc81c8707a86d6de871a1770ad75a.
- Repositorio privado: https://github.com/paulorodeo/ecossistema-lp-centro-inteligencia
- D1 exclusivo: centro-inteligencia-hml, 8bcd27ee-8cf2-475d-a9d5-7f3fd16f2213.
- Access organizacao: lively-art-6d4f.cloudflareaccess.com; sem bloqueio global dos outros servicos.
- Access aplicacao: 9ee28919-4f00-4d05-9335-c158d0a6d66d.
- Identity provider: 9da94e47-bc0f-4d3b-8a62-90d24756f027, login Cloudflare restrito a membros da conta.
- Politica: 5e5e79ce-afb3-430a-8a86-e442547f246b, paulo@fazenda.rodeo e lucianocafebr@gmail.com.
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

## Diagnostico do dominio de producao (13/11/2026)
O usuario vinculou ecosistema-lp.topleo.app ao Worker centro-inteligencia-hml (Worker Domain ID ef6fd394abe94f12645e1c5e9a36cbb5431b91d6). DNS AAAA proxy read_only 100:: foi criado pela Cloudflare. HTTP anonimo redireciona para lively-art-6d4f.cloudflareaccess.com; o Worker de homologacao tambem rejeita host alternativo. Por isso a pagina nao e publica.
O plano de correcao e criar um D1 exclusivo de producao, aplicar migration 0001, implantar centro-inteligencia-prod e trocar somente o Worker Domain ecosistema-lp.topleo.app para esse Worker. O release proposto tem assets e SSR publicos, API publica sanitizada, endpoints internos 404 e rejeicao de outros hostnames. A mudanca remota de producao aguarda aceite final especifico conforme autorizacao recebida.

## Gate ADR-002 para esta release
- G0: repositorio privado, arquitetura e rotas documentadas; responsavel operacional nominal da producao ainda pendente.
- G1: tipos, testes, build e workerd local aprovados; homologacao HTTP autenticada ainda pendente.
- G2: homologacao protegida por Access e teste anonimo redireciona; producao fecha rotas internas e exige revisao de conteudo e rate limiting publico antes da troca.
- G3: D1 homologacao migrado e imutabilidade/atomicidade comprovadas; backup/restore remoto e alertas ainda pendentes.
- G4: SSR local aprovado; SEO/canonical e revisao editorial do resumo publico pendentes.
- G5: nao atendido; aceite do responsavel e validacao HTTP real de producao apos troca ainda pendentes.

## Retorno da alteracao do dominio
Registrar o Worker Domain atual e version ID antes da troca. Se houver falha, reassociar ecosistema-lp.topleo.app ao Worker centro-inteligencia-hml e confirmar o redirecionamento Access. Nao remover D1 antigo nem reverter dados por deploy. Restaurar D1 de producao somente por procedimento separado, a partir de exportacao validada e em destino isolado.

## Acesso do cliente (13/11/2026)
Solicitado pelo usuario: lucianocafebr@gmail.com. O endereco ja constava na politica do Access. O provedor exclusivo Centro - Cloudflare foi ajustado para nao exigir associacao administrativa a conta TopLeo (restrict_to_account_members=false). A politica continua restrita aos dois enderecos nominados, com login Cloudflare. GET posterior confirmou o provedor sem restricao de membro e ambos os emails na politica. HTTP anonimo no dominio retorna 302 para o login Access; autenticacao efetiva do cliente ainda depende de ele concluir o login. Esta mudanca nao torna o dominio publico.
