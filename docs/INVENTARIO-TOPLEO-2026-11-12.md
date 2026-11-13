# Inventário somente leitura — TopLeo — 12/11/2026

Escopo: conta Cloudflare **topleo** da conexão `paulo@fazenda.rodeo` e repositórios visíveis na conexão GitHub `paulorodeo`. Consultas por MCP; nenhuma criação, alteração ou publicação.

## Cloudflare

| Recurso | Resultado observado |
| --- | --- |
| Conta | `topleo`, ID `961bc81c8707a86d6de871a1770ad75a` |
| Zona | `topleo.app`, ativa, ID `d5147eebf4541001ac1223439cb4753d`, plano de zona **Free Website** |
| Host futuro `ecosistema-lp.topleo.app` | Nenhum registro DNS com esse nome; nenhuma rota Worker listada na zona; nenhum Worker Domain com esse hostname |
| Workers existentes | `roleta`, `roleta-promocional`, `www` — pertencem a outros serviços; preservar |
| Worker Domains existentes | `www.topleo.app` e `topleo.app`, ambos ligados ao Worker `www` |
| D1 existente | `roleta-promocional-leads` e `topleo-roleta-radio-leads` — não reutilizar para o Centro |
| Access | Consulta de aplicativos retornou `access.api.error.not_enabled`; Access ainda não habilitado na conta |
| R2 | Consulta de buckets retornou código `10042`: R2 ainda não habilitado; R2 não é requisito do MVP textual |

As listas acima são um retrato da consulta, não uma reserva do hostname. O plano da zona não comprova limites, custos ou elegibilidade de outros produtos. Os erros de Access/R2 indicam estado não habilitado, não ausência de permissões gerais de edição.

## GitHub

A conexão respondeu como `paulorodeo`. A busca por `centro-inteligencia` e `ecossistema` não encontrou repositório com esses nomes entre as instalações visíveis. Existe `paulorodeo/topleo`, mas não foi escolhido como destino do Centro e não foi alterado. O diretório local do Centro não apresenta repositório Git utilizável nesta sessão. Não houve commit nem push.

## Relação com a continuidade anterior

Este inventário resolve a pendência de identidade TopLeo, zona e conflito nominal imediato do hostname descrita em `CONTINUIDADE-2026-11-12.md`. Permanecem pendentes, antes de homologação remota: ambiente protegido, identidade administrativa (Access ou equivalente), repositório/release, D1 isolado, limites de requisição, recuperação remota e conteúdo público aprovado. Antes de produção também são necessários custos verificados, rollback e aceite específico para a ação e o ambiente, conforme `AGENTS.md` e ADR-002 G0–G5.

O ambiente desta sessão permite escrever somente em `docs/` e `/tmp`; não permite alterar o código/configuração do módulo, gravar no SQLite em `.local/` ou manter o servidor local. Node disponível nesta sessão: 24.18.0; o projeto exige ^24.22.0 ou ^26.12.0.
