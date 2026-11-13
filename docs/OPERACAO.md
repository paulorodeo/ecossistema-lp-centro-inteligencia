# Operação e arquitetura do Centro — V1

## Fronteiras

Este é um domínio novo de acompanhamento. D1 é candidato explícito para suas entidades/histórico, sem substituir MariaDB/MySQL de WordPress/Mautic. SQLite local usa a mesma migração `migrations/0001.sql`; `src/core/database.ts` adapta operações para D1. `src/server.ts` é a entrada fetch do servidor: com DB, atende API e passa contexto por requisição ao SSR; sem DB, o build de produção falha fechado com 503. O fallback loopback é só de desenvolvimento. Não existe configuração de conta/domínio ou recurso remoto criada nesta execução.

SQL v1 mantém versões de schema, evidências, eventos, vínculos, aprovações e auditoria. IDs e hashes fazem a deduplicação; cada lote grava evento/vínculos/auditoria em transação. A projeção seleciona por data do fato e sequência, ignorando alegações não verificadas e não aprovadas. Correções apontam para evento da mesma dimensão/módulo. Não somar fases ou gerar percentual sem critérios.

## Segurança

Endpoints públicos são allowlist e não retornam locator, ator interno, segredo, email ou conteúdo de documento. Texto público é revisado e bloqueia padrões comuns de dados restritos; heurística não substitui revisão editorial. Cliente vê registros public/client aprovados; desenvolvimento vê alegações e metadados internos com credencial. JWT Access não está configurado nem é confiado por simples presença de header. Para produção, homologar Access ou mecanismo equivalente, identidade de cada integração, rotação/revogação, rate limiting e trilha por principal. As credenciais do MVP distinguem papéis, não são um provedor de identidade pessoal ou SSO.

Resumo público é proposta sanitizada disponível localmente; publicar exige aceite dos conteúdos. Informações comerciais/contratuais originais não foram importadas. Publicação da API nunca autoriza publicar arquivos referenciados. R2, se necessário, será privado e acessado por rota autorizada, com metadados de direitos e retenção. Não usar bucket público para os snapshots do projeto.

## Atualizações persistentes

Após uma operação relevante, integração Codex/CI envia evento versionado com identificador único, origem, data, módulo/dimensão e referências de prova. O servidor registra horário e principal autenticado, sem aceitar ator do cliente. Escrita não aprova. Verificador independente confere artefato, teste, aceite ou recibo; revisor libera a visibilidade. Não autenticar todos os papéis com a mesma credencial. Autorização da ferramenta/serviço não substitui escopo aprovado da operação original.

`scripts/check.ts` é um fluxo local já implementado: executa tipos, 13 testes de domínio/API, build e quatro verificações SSR; captura resultados reais; grava relatório e hashes; registra apenas implementação/testes locais após sucesso completo. Falha não registra sucesso. `scripts/record.ts` é o cliente de registro autenticado para integrações futuras. Hook automático em todas as sessões do Codex/CI permanece pendente; não foi modificado AGENTS ou configurações globais para simulá-lo.

## Homologação e implantação futuras

1. Usar instalação própria do módulo, sem link para dependências externas; revisar lockfile e segurança de pacotes.
2. Validar navegador desktop/mobile, teclado, diálogos, busca/filtro, hidratação e isolamento entre visões; não declarar que screenshot foi visto nesta sessão.
3. Confirmar conexão TopLeo e conta/zona por leitura, com ferramenta nativa e conta explicitamente selecionada. Não usar Café Brasil como fallback de deploy. Verificar conflitos no hostname `ecosistema-lp.topleo.app` e recursos existentes antes de propor mudanças.
4. Consultar docs/CLI atuais para configurar build Workers e assets `dist/client`, entrada SSR `dist/server/server.js`, D1 binding `DB`, compatibility date e flags necessárias. Habilitar logs/traces sem dados pessoais. O build Vite em Node não comprova compatibilidade workerd: testar com runtime e D1 locais primeiro. Não instalar segundo framework.
5. Aplicar SQL em banco de homologação autorizado; verificar prepared statements, transações/batch, triggers e concorrência no D1 real. Manter ambientes/credenciais separados. Não apontar preview para dados de produção.
6. Homologar acesso, políticas, reviewer/verifier, conteúdo público e limites/custos. R2 só se preciso e aprovado. Não habilitar escrita geral para o agente de leitura.
7. Preparar release identificável, backup/restore, gates de publicação e evidência do ambiente. Só declarar publicado com recibo e verificação do endpoint real. Não inferir publicação porque o domínio está mencionado em README.

## Retorno e recuperação

Local: fechar os processos da aplicação, executar cópia consistente via SQLite backup ou `VACUUM INTO` para destino privado e conferir hash; restaurar em arquivo distinto e executar `PRAGMA integrity_check`, contagens/vínculos e consulta da API antes de substituir o banco ativo. Não copiar banco em escrita sem política consistente.

D1: documentar exportação e restauração/Time Travel disponíveis para o plano escolhido, retenção, responsável e ensaio; armazenamento offsite e permissões devem ser aprovados. Rollback de versão Worker não reverte dados. Migrações futuras exigem compatibilidade e plano próprio; não executar down destrutivo dos eventos. Para recurso novo, rollback do hostname não deve afetar outros serviços da zona. RPO/RTO continuam pendentes de criticidade e custo.

## GitHub

Conexão de leitura identificada como `paulorodeo`. Repositório/owner não foram escolhidos; diretório atual não é reconhecido como repositório Git utilizável pelo sandbox. Não houve commit/push ou criação de repo. Proposta: PR roda instalação congelada, check, schemas, scanner de dados públicos e runtime; responsável aprova promoção; CI publica com token mínimo por ambiente e registra recibo de deploy. Autenticar atualização do centro com principal de integração próprio. Não armazenar tokens no workflow.
