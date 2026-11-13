# Estado da homologacao - 13/11/2026

Consulte [a execucao atual](docs/HOMOLOGACAO-2026-11-13.md). Os relatos abaixo preservam o historico e nao substituem as evidencias atuais. O dominio de producao foi ligado pelo usuario ao Worker de homologacao e continua protegido por Access; a release publica esta preparada e aguarda gates finais.

# Centro de Inteligência — Ecossistema Luciano Pires

**Atualização de 12/11/2026:** instalação independente, lockfile, navegador/HTTP, restore SQLite e runtime workerd/D1 local validados nesta continuidade. Consulte [estado atual e comandos](docs/CONTINUIDADE-2026-11-12.md). As limitações da entrega original abaixo são históricas. Node requerido agora: ^24.22.0 ou ^26.12.0. TopLeo requer reautenticação; sem publicação.

MVP local com TanStack Start, React, TypeScript, API fetch e histórico SQL persistente. Domínio futuro: `https://ecosistema-lp.topleo.app`. Não publicado. Não confundir build local com homologação ou produção.

Leia primeiro o [AGENTS do projeto](../AGENTS.md), [índice canônico](../diretrizes/INDICE-DOCUMENTAL.md), [auditoria e plano](docs/AUDITORIA-E-PLANO.md), [operação](docs/OPERACAO.md) e [continuidade](docs/PROMPT-CONTINUIDADE.md).

## Executar no Fedora WSL (Fish)

```fish
cd /home/paulo/workspace/ecossistema/centro-inteligencia
npm run import:docs
npm run check
npm run dev
```

Interface: `http://127.0.0.1:4310`; API local: `http://127.0.0.1:4311`. O banco `.local/inteligencia.sqlite` sobrevive à troca de processo/sessão. Para ver registro de implementação/testes locais, executar `check`: só registra sucesso após comandos reais aprovados. A importação inicial prova somente existência/integridade dos quatro documentos permitidos e não publica seus conteúdos.

As credenciais de cada papel são variáveis distintas `INTEL_READER_TOKEN` (desenvolvimento), `INTEL_CLIENT_TOKEN`, `INTEL_WRITER_TOKEN`, `INTEL_VERIFIER_TOKEN` e `INTEL_REVIEWER_TOKEN`. Sem configuração externa, `dev` cria valores efêmeros em memória e não os imprime; somente a visão pública fica utilizável pelo operador. Para visões restritas, fornecer credenciais conhecidas em ambiente seguro antes de iniciar e usar a tela de acesso. Não armazenar tokens em argumentos, documentos, Git ou localStorage. A API exige credencial específica de escrita/verificação/revisão e nunca aceita ator fornecido pelo corpo do evento.

## Dependências e limites desta execução

O npm remoto não respondeu por DNS. Para testar sem modificar outro projeto, `node_modules` é um link local, ignorado pelo Git, para pacotes já instalados em `/home/paulo/workspace/lawsp/node_modules`. O cache Vite e todos os artefatos desta aplicação ficam neste módulo. Não executar instalação através desse link. Em outro ambiente, remover somente esse link após confirmar que é symlink, executar instalação independente a partir de `package.json` e gerar/revisar um lockfile limpo antes de CI/publicação. Não reutilizar tokens, configurações ou recursos do outro projeto.

Versões diretas fixadas em package.json. Instalação limpa/transitivas ainda não homologadas. Nenhum lockfile contendo caminhos externos é entregue como portável. Os testes diretos executam 13 casos; nesta sessão `node --test` reportou apenas o arquivo, por isso o script `test` usa execução direta e confirma o total no relatório.

Portas locais e Chromium foram bloqueados pelo ambiente. SSR e API são testados em processo com o handler compilado; inspeção visual, navegação/hidratação, HTTP real e runtime workerd ficam pendentes. [Relatório de validação](docs/VALIDACAO-LOCAL.json) registra escopo e limitações.

## API de leitura

- `/informacoes-para-agente.json`: projeção pública sempre sanitizada; não muda por credencial ou parâmetro de visão.
- `/openapi.json`: OpenAPI 3.1, operações externas GET.
- `/api/v1/status`, `/modules`, `/modules/{moduleId}`, `/deliveries`, `/decisions?state=pending`, `/activities`, `/evidence` sob `/api/v1`.
- `?view=client` ou `?view=development` exige credencial apropriada. Mudar a aba não concede permissão.
- Metadados de evidência não autorizam download de documentos. Nenhum arquivo interno é servido pelo banco.

Escrita interna: `POST /internal/events`; verificação por `POST /internal/evidence`; revisão por `POST /internal/events/{id}/approve`. Não são ferramentas do futuro plugin de leitura. `npm run record` recebe um evento JSON em stdin; token somente no ambiente. Integração futura de Codex/CI deve executar esse registro após operações relevantes, com ID idempotente e evidência; o hook global do Codex não foi instalado nesta execução.

## Estados e confiança

Documentação, implementação, testes, homologação, produção e validação são independentes. Sem prova: `nao_verificado`. Um escritor registra alegações; verificador autorizado registra prova com hash; revisor libera projeção. Artefato não prova teste, relatório de teste não prova aceite e nenhum deles prova deploy. O verificador é parte confiável da operação e deve realmente executar/conferir o procedimento; a API não prova um fato externo apenas por receber URI/hash. O importador documental e o check local têm políticas restritas, automáticas e auditadas, sem conferir homologação ou produção.

Eventos, evidências, vínculos, aprovações e auditoria são append-only. Corrigir com novo evento e `supersedes`; conflito de ID devolve 409. Não há edição destrutiva pela API. Backups e permissão do arquivo SQLite continuam necessários; triggers não protegem contra administrador com acesso direto ao arquivo.

## Próxima etapa

Homologar instalação independente, navegador e runtime Workers; confirmar conta TopLeo, zona, recursos/custos, repositório e proteção de acesso. Preparar build e bindings via documentação atual de `cf`, não inventar IDs. R2 e plugin ChatGPT são opcionais nesta primeira homologação. Publicação exige gates e autorização aplicável; este README não concede autorização de infraestrutura.
