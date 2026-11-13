# Continuidade executada — 12/11/2026

## Implementado e comprovado nesta rodada

- Substituído somente o symlink node_modules do Centro por instalação própria. Nenhum arquivo/dependência de lawsp foi alterado.
- package-lock.json independente, dependências diretas fixadas e instalação congelada por npm ci executada.
- Ferramentas locais fixadas: cf 1.0.0-beta.30, @cloudflare/vite-plugin 2.0.0-beta.v.15, Miniflare 5.20261110.1-beta. O runtime gerado usa workerd 1.20261110.1.
- Node 24.22.0 instalado isoladamente em /tmp/centro-toolchain para atender ao cf atual. Node global 24.18.0 preservado. O projeto agora declara Node ^24.22.0 ou ^26.12.0. /tmp é temporário: disponibilizar versão compatível antes de futuras execuções.
- Tipos (incluindo configurações Cloudflare), 13 testes funcionais, build Node, quatro verificações SSR e scanner público passaram.
- HTTP real e navegador Chromium: hidratação, busca, detalhes/Escape, oito seções, desktop/mobile, bloqueio de acesso anônimo, endpoints públicos e API privada 401. Sem erros JavaScript ou overflow horizontal observado. Screenshots privados em .local/qa-desktop.png e .local/qa-mobile.png.
- Sessões via HTTP em processo/SQLite isolados: origem externa 403, cookie HttpOnly/SameSite, acesso cliente separado de desenvolvimento/escrita, leitura de desenvolvimento autenticada e logout.
- Backup online SQLite e restore isolado: integrity_check, foreign_key_check, contagens e resposta da API restaurada aprovados. Não comprova destino offsite, retenção ou RPO/RTO.
- Build separado Workers com plugin oficial; workerd executou SSR, migração SQL/D1 local, triggers append-only, batch com rollback, escrita concorrente idempotente, aprovação/projeção pública e papéis segregados.

## Configuração e execução

cloudflare.config.ts aceita somente o modo workers-local; não contém account_id, database_id, domínio de produção ou secrets. workers.dev e preview URLs desabilitados. D1 é local, remote:false. Logs/traces habilitados com query strings redigidas. Não há comando de deploy adicionado.

Com Node compatível no PATH, executar em Bash ou Fish, cada comando separadamente:

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run check
npm run test:restore
node scripts/test-http-auth.mjs
npm run build:workers
npm run test:workerd
```

O build Workers usa vite.workers.config.ts e escreve .cloudflare/output/v0; o build Node continua em dist/. Não executar cf build sem adaptar a seleção da configuração Vite: a integração foi homologada pelo script build:workers. O cf instalado globalmente é antigo; usar o binário local se necessário. A configuração bloqueia os modos remotos até preparar/aprovar a release.

scripts/test-workerd.mjs usa tokens efêmeros em memória e D1 descartável. scripts/test-http-auth.mjs usa a porta 4321 e banco temporário, sem tocar no banco operacional. scripts/test-restore.ts cria cópia consistente e restaura em diretório temporário, sem substituir o banco ativo.

## Evidências

- docs/VALIDACAO-CONTINUIDADE.json: check composto desta continuidade, hashes de fonte.
- docs/VALIDACAO-NAVEGADOR.json: QA real de navegador e HTTP público.
- docs/VALIDACAO-HTTP-AUTH.json: sessões, permissões e origem HTTP.
- docs/VALIDACAO-RESTORE.json: ensaio de recuperação SQLite.
- docs/VALIDACAO-WORKERD.json: bundle executado no runtime Workers, com hash.

RELATORIO-ENTREGA.md e VALIDACAO-DIRETA.json continuam como histórico da rodada anterior. VALIDACAO-LOCAL.json foi regravado pelo primeiro check desta rodada antes de separar os relatórios; suas limitações textuais antigas ficaram desatualizadas. Usar os relatórios de continuidade acima para o estado atual. O runner agora grava VALIDACAO-CONTINUIDADE.json e não repete falhas antigas de DNS/navegador como se fossem fatos atuais.

## Limites e gates restantes

Não publicado, não homologado remotamente, não validado em produção. O hostname futuro permanece https://ecosistema-lp.topleo.app.

A consulta somente leitura whoami da conexão TopLeo retornou UNAUTHORIZED/requer reautenticação. Não houve nova autenticação concluída, uso da conta Café Brasil ou fallback de credenciais locais. Account ID, zona topleo.app, conflitos de DNS/Worker, recursos D1/Access existentes, plano e custos permanecem não verificados.

Antes de qualquer criação remota: restabelecer TopLeo; inventariar recursos/conflitos e custos; definir ambiente de homologação e autorização específica para recursos. D1 local não prova D1 remoto. Homologar identidade administrativa/Access ou equivalente, revogação/rotação, limites de requisição, hostname/origem alternativos, revisão do resumo público e ensaio de recuperação remoto/offsite. Não expor as credenciais de papel do MVP como se fossem identidade pessoal.

Antes de produção: escolher repositório/release imutável, definir conta/binding/domínio exatos após inventário, validar staging/rollback, recuperar dados, aprovar conteúdo e custos e obter aceite final explícito para a ação/ambiente conforme AGENTS.md e ADR-002. Não houve commit, push, DNS, Worker remoto, D1 remoto, R2 ou recurso pago criado.

## Referências técnicas consultadas

- https://developers.cloudflare.com/cf/projects/
- https://developers.cloudflare.com/cf/projects/cloudflare-config/
- https://developers.cloudflare.com/workers/framework-guides/web-apps/tanstack-start/
- Tipos e README das versões instaladas do plugin/Miniflare/cf.

## Reprodução do navegador

O runner scripts/test-browser.mjs aceita INTEL_PLAYWRIGHT_MODULE (caminho do módulo Playwright instalado isoladamente) e INTEL_CHROMIUM_EXECUTABLE (executável Chromium compatível disponível no ambiente). Nesta rodada foi usado Playwright em /tmp/centro-qa e Chromium headless já existente no cache local. Os artefatos são escritos em /tmp/centro-browser-qa.json e /tmp/centro-{desktop,mobile}.png; cópias desta rodada estão nas evidências acima. Não depende de instalações de lawsp. Para repetir, iniciar npm run dev e fornecer esses dois caminhos pelo ambiente; tokens não são necessários para o QA público. Sessões autenticadas são verificadas pelo runner HTTP separado.

Aviso de build observado: vite:css-post emite SOURCEMAP_BROKEN para CSS. O build e a execução workerd passaram; a precisão desse sourcemap permanece uma limitação de depuração. Não é erro funcional observado.
