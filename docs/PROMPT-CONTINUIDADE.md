# Prompt de continuidade — próxima instância Codex

Copie o bloco abaixo para a instância com terminal/rede/navegador disponíveis. Os arquivos estão no filesystem Linux; esta execução não copiou o MVP para OneDrive.

```text
Continue o Centro de Inteligência do Ecossistema Luciano Pires.

Projeto: /home/paulo/workspace/ecossistema
Módulo: /home/paulo/workspace/ecossistema/centro-inteligencia
Destino futuro exato: https://ecosistema-lp.topleo.app
Conta de destino: TopLeo, paulo@fazenda.rodeo. Não usar Café Brasil como fallback.

Leia integralmente:
1. AGENTS.md da raiz e diretrizes/INDICE-DOCUMENTAL.md.
2. ADR-001 e ADR-002 em diretrizes/stack/, Definição V2 corrigida e ANEXO-OPERACIONAL-V1.md.
3. centro-inteligencia/README.md.
4. docs/AUDITORIA-E-PLANO.md, docs/OPERACAO.md, docs/RELATORIO-ENTREGA.md e relatórios JSON de validação disponíveis.
5. Código, migrations/0001.sql, schemas e testes do módulo.

Objetivo: concluir homologação do MVP e preparar/criar o Worker para ecosistema-lp.topleo.app conforme autorizações vigentes e gates. O usuário pediu continuidade em outra instância para viabilizar esse destino. Preserve a distinção entre essa intenção, autorização efetiva da operação/ambiente e aprovação técnica; não repetir pedidos já claramente cobertos, mas não presumir permissão para custos novos, alteração de produção existente, operação destrutiva ou ampliação de escopo. O prompt inicial exige aprovação antes de deploy em produção. Se esse aceite não estiver explícito no contexto disponível, apresente resultado concreto homologado e solicite apenas a aprovação final necessária.

Já implementado localmente:
- TanStack Start + React + TypeScript; painel responsivo esmeralda/creme/dourado, oito seções, busca/filtro e detalhes.
- API fetch com GET para agentes, /informacoes-para-agente.json e /openapi.json.
- SQLite persistente local e adaptador D1; entrada src/server.ts exige DB em build de produção e injeta API por contexto de requisição, sem localhost nesse caminho.
- Eventos imutáveis/idempotentes, correções por supersedes, evidências por hash, revisão separada e auditoria.
- Cinco credenciais de papel separadas; visões públicas/cliente/desenvolvimento controladas no servidor. JWT Access ainda não está configurado/homologado; não confiar em headers forjáveis.
- Importador de quatro documentos autorizados; não importa segredos ou conteúdo confidencial. Existência documental não comprova implantação.
- Check local e cliente de registro para futuras integrações Codex/CI; hook global/automação entre todas as sessões ainda não instalado.

Resultados anteriores precisam ser lidos nos relatórios, não presumidos. Não afirmar teste visual, publicação, runtime workerd ou D1 remoto sem executá-los. O sandbox anterior bloqueou portas locais/Chromium e prejudicou subprocessos: o check composto falhou fechado e não promoveu sucesso. Comandos executados diretamente pelo executor permitiram checar tipos, 13 testes e quatro verificações SSR em processo. Essas verificações não substituem homologação real.

Primeiro valide o estado atual e mantenha históricos intactos. Não modifique recursos do projeto banca-redacao/lawsp. Neste ambiente node_modules do centro é um symlink para dependências existentes de lawsp, usado somente para leitura; confirme com lstat/readlink, remova somente esse link do centro e faça instalação própria. Nunca rode npm install/npm ci através do link. Gere/revise lockfile limpo, fixe transitivas e execute instalação congelada independente. Não reutilize contas, tokens, IDs ou config do projeto lawsp.

Comandos Fish, após dependências próprias e homologadas:
cd /home/paulo/workspace/ecossistema/centro-inteligencia
npm run import:docs
npm run check
npm run dev

Abra http://127.0.0.1:4310, faça QA desktop/mobile, navegação, busca/filtro, detalhes, teclado, hidratação e login das visões restritas com tokens temporários seguros. Não gravar tokens em arquivos/argumentos/relatórios. Verifique rotas públicas, cliente/desenvolvimento, erro de origem e restauração SQLite. Registre evidências reais com hash.

Confirme por leitura as duas conexões Cloudflare. O catálogo anterior mostrou TopLeo e Café Brasil, mas as consultas TopLeo não concluíram o handshake; não reutilize esse resultado como prova de acesso. Selecione explicitamente conexão TopLeo, descubra account_id e zona topleo.app. Consulte Worker/rota/D1/R2/Access existentes antes de criar qualquer recurso. Não criar duplicatas nem custos novos sem autorização. Repositório GitHub ainda não escolhido; login conectado anteriormente paulorodeo, sujeito a revalidação. Não fazer commit/push por inferência.

Para Workers, siga documentação atual de Cloudflare e skills aplicáveis. Use cf para projeto novo sem config Wrangler; não invente config/API. Build atual gera dist/client e dist/server/server.js, mas integração cf/Workers Static Assets precisa de homologação. Configure binding DB, assets, compatibilidade, secrets por ambiente, observabilidade e controles de origem/hostnames alternativos. Teste o código no workerd e migração SQL/D1, incluindo batch/transações/triggers e concorrência. Não promover o build de Node como homologação Cloudflare.

R2 privado é opcional para documentos/snapshots autorizados, não requisito dos registros textuais do MVP. Nenhum provedor de identidade de assinantes foi escolhido; Access administrativo deste centro é assunto separado de login/Premium do portal. Homologue autenticação/identidade por integração, revisão humana, rate limits e aprovação do resumo público antes de expor acesso real.

Finalize testes, scan de artefatos públicos, esquema/OpenAPI, histórico/backup/restore e rollback. Antes de produção, confirme gates aplicáveis e autorização específica. Somente depois configure o hostname e publique a versão comprovada, sem alterar outros serviços. Registre recibo/versão/URL/data e teste endpoint real para distinguir publicado de validado. Nenhum percentual de conclusão estimado.

Ao encerrar, informe implementado/testado/homologado/publicado/validado separadamente; arquivos alterados, comandos e evidências; custos/recursos criados; limites e pendências. Não transforme descrições de agentes em prova de sucesso.
```
