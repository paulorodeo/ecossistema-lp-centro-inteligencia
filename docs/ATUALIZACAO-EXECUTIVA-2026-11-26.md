# Atualização executiva — Ecossistema Luciano Pires

Data de corte: 26/11/2026. Fontes: repositórios locais, histórico Git, relatórios de homologação, manifesto do MVP no Obsidian, arquivos de mídia e consulta de leitura às contas Cloudflare TopLeo e Café Brasil.

## Visão executiva

O portal Contemporânea foi publicado para homologação em `https://mvp-homologacao.lucianopires.workers.dev/` no Worker `mvp-homologacao` da conta Café Brasil. A consulta Cloudflare de 25/11 encontrou a versão `2f9d6a3a-483a-4a4d-8f8f-fb83b950e765` com 100% do tráfego. O responsável identifica o repositório publicado como `homologacao-mvp`. A cópia local em `luciano-pires-mvp` traz o commit `f407589` e aponta sua origem Git para `paulorodeo/luciano-pires-mvp`. A relação entre os dois nomes ainda não foi comprovada.

O Centro permanece no Worker `centro-inteligencia-hml` da conta TopLeo. A consulta Cloudflare confirmou que `ecosistema-lp.topleo.app` aponta a esse Worker e que sua última implantação conhecida data de 13/11. A D1 consultada não tinha eventos de evolução do portal. O painel, portanto, estava desatualizado em relação à homologação.

## Entregas identificadas

- Modelos visuais: Worker `modelos`, cinco homes ativas no relatório de 16/11. Creative Hub, Contemporânea, Ouro, Terracota e Piano. Brasilidade e Google Clean aparecem no histórico como candidatas de outra rodada. Piano Bar recebeu refinamentos próprios em 17/11.
- Portal MVP: home Contemporânea, jornadas, palestras, podcasts e episódios, conteúdos e artigos, livros, assinaturas, sobre e anuncie. O teste de rotas cobre onze endereços de conteúdo. `/home-1` redireciona para `/`. Dois mídia kits PDF estão no diretório público.
- Integrações no código: adaptador de WordPress REST com catálogo local, feeds de quatro podcasts, formulário B2B e newsletter. A cópia `luciano-pires-mvp-limpo` contém revisão local dos webhooks, consulta por slug, RSS próprio de Café com Leite e player. Ela tem 17 testes locais aprovados e alterações ainda não consolidadas no commit publicado.
- Mídia: o MVP base contém 34 arquivos de imagem distintos em `public` e `src/assets`. Há dois MP4 comprimidos para WhatsApp, com 23,6 MB e 24,8 MB. A pasta de gravações do Windows contém seis vídeos de apresentação. Diretórios de fotos, heróis e logos no OneDrive incluem variantes e duplicatas, portanto seus totais não representam entregas únicas.
- Governança: manifesto do MVP, arquitetura de páginas, backlog 90h, ADRs, relatórios de homologação e notas de rotas no Obsidian oferecem rastreabilidade adicional.

## Horas

O planejamento histórico indica 90 horas em três blocos de 30 horas. O responsável atribuiu 4h46m11s de horas humanas ao recorte de 73 turnos concluídos do Codex, ligados ao Centro, modelos, imagens, vídeos e MVP. Em 26/11, acrescentou 10h de programação, pesquisa e otimização de textos e imagens, informadas diretamente por ele. O total registrado é **14h46m11s de horas humanas atribuídas**. As 10h adicionais não têm divisão por atividade nem apontamento de início e fim. O total ainda não determina o saldo contratual porque pode haver trabalho fora deste registro.

## Linha do tempo

- 12–13/11: arquitetura, Centro de Inteligência, D1 e homologação protegida.
- 16/11: Worker `modelos` com cinco homes, assets e páginas internas.
- 17/11: refinamentos do Piano Bar e triagem de imagens.
- 24/11: vídeos de homologação e versões comprimidas para WhatsApp.
- 25/11: MVP Contemporânea em Worker próprio, testes de 11 rotas, dois PDFs e revisão local em `luciano-pires-mvp-limpo` com 17 testes.
- 26/11: inventário e atualização do catálogo executivo no código do Centro.

## Decisões e pendências

Contemporânea é o modelo base escolhido para o MVP. A primeira fase reúne o portal e suas rotas comerciais/editoriais. SSO, migração Vindi, substituição Netshow.me e BULE integral constam do roadmap. Permanecem pendentes o aceite editorial, os destinos reais dos formulários, verificação de atualização WordPress, auditoria de URLs/SEO do legado e ensaio de recuperação antes da promoção ao domínio definitivo.

## Estado desta atualização

O catálogo e a visão executiva foram alterados no código local do Centro. A publicação remota exige uma nova implantação do Worker `centro-inteligencia-hml` e uma verificação HTTP autenticada. O total de 14h46m11s reúne 4h46m11s atribuídas ao recorte de sessões e 10h adicionais informadas pelo responsável em 26/11.
