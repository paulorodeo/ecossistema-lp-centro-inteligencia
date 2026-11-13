# Entrega local e continuidade — Centro de Inteligência

Data: 12/11/2026. Versão do MVP: 0.1.0. Contrato de informações/API: 1.0.0.

## Estado efetivo

| Dimensão | Resultado |
|---|---|
| Auditoria | Concluída na origem Windows solicitada; quatro arquivos lidos/confrontados, sem agentes executáveis adicionais. |
| Arquitetura | Preservadas ADR-001/002 e stack V2. D1/R2/Access avaliados para este módulo; nenhum recurso criado. |
| Implementação | Código local de painel, API, SQLite persistente, adaptador D1 e entrada SSR/fetch. |
| Testes | Tipos, 13 testes domínio/API, build cliente/servidor e quatro verificações SSR passaram por execução direta no executor. Scanner conhecido de dados públicos sem ocorrências. |
| Check automático | Implementado, mas o runner composto encontrou erro EPERM de subprocesso neste sandbox, mesmo com status de saída nominal 0. Falhou fechado e não registrou sucesso. Relatório dessa tentativa preservado. Reexecutar em ambiente sem essa limitação. |
| Navegador/HTTP | Não homologados: listener 127.0.0.1 bloqueado por EPERM; Chromium impedido por restrição de socket/sandbox. Sem screenshot ou navegação interativa comprovados. |
| Cloudflare | Duas conexões apareceram: TopLeo e Café Brasil. TopLeo retornou solicitação de autenticação, sem concluir consulta de conta/recursos nesta execução. Catálogo não prova acesso operacional. |
| GitHub | Conexão identificada como paulorodeo. Repositório não escolhido; diretório não reconhecido como repositório Git utilizável. Nenhum commit/push. |
| Homologação/produção | Não verificadas. Domínio ecosistema-lp.topleo.app não configurado; nenhum deploy realizado. |

## Funcionalidades locais

- Oito seções responsivas: executivo, módulos, linha do tempo, documentos, decisões, riscos, atividades e agentes.
- Busca/filtro de módulos, detalhes de seis dimensões de estado e evidências por hash, visões público/cliente/desenvolvimento.
- REST de leitura e OpenAPI; resumo sanitizado com datas/fontes/verificação. Interface cliente não recebe automaticamente dados de desenvolvimento.
- Registro SQL append-only, idempotência, correções por supersedes, auditoria e aprovação separada.
- Escrita, verificação e revisão usam credenciais diferentes, ausentes do código/relatórios. Credencial de leitura não concede escrita. Identidade pessoal/Access ainda precisam de homologação.
- Importação restrita de quatro documentos após confronto de hash com o manifesto; sem cópia do conteúdo privado para o endpoint público.
- Scripts de check/registro persistem resultados quando realmente executados com sucesso. Não existe hook global do Codex instalado. Catálogos iniciais de projeto/módulos/decisões/riscos são seeds versionados no código; gestão dinâmica desses catálogos exige evolução própria, sem alegar que a UI já permite editá-los.

## Evidência e limites

Os testes demonstram rejeição de alegação sem prova, não equivalência entre dimensões, colisão/idempotência, correções preservadas, controles entre papéis e visões, limite de corpo/campos, projeção pública sanitizada, persistência após reabertura SQLite, schemas/OpenAPI e cookie de sessão. SSR testa HTML sem JavaScript, gate restrito, ausência de metadado privado, projeção pública e falha fechada sem binding. Não é teste de D1/workerd real, recuperação offsite ou navegação em navegador.

`docs/VALIDACAO-LOCAL.json` é o resultado falho do runner composto, anterior à finalização; não usá-lo como sucesso. `docs/VALIDACAO-DIRETA.json` contém recibos de execução direta capturados do executor, com códigos/saídas e hashes do código. `.local/preview.html` é artefato de teste SSR com fixture, não screenshot de homologação e não fonte dos dados do projeto. O banco local operacional contém somente importações documentais verificadas; não promover estados por este relatório textual.

Dependências diretas estão fixadas, mas node_modules é link local de leitura para pacotes existentes de lawsp. Nenhuma dependência daquele projeto foi modificada. Não há lockfile portável entregue; uma tentativa gerou referências externas e esse arquivo gerado nesta rodada foi descartado. Instalação própria/lockfile/CI/workerd são gates antes de publicação.

## Arquivos preservados e infraestrutura

Todo o trabalho está isolado em centro-inteligencia/. AGENTS.md, diretrizes, ADRs e a cópia Windows foram preservados; a verificação do manifesto original é registrada na validação direta. Não houve alterações de WSL, containers, VPS, DNS, Workers, bancos remotos ou recursos pagos. Nenhum segredo foi incluído nos documentos ou nos artefatos públicos inspecionados.

## Próximos passos na outra instância

1. Ler [prompt completo](PROMPT-CONTINUIDADE.md), auditoria e operação; validar estado atual.
2. Instalar dependências próprias sem atravessar o symlink, gerar lockfile e executar check completo.
3. Homologar navegador/HTTP, acessibilidade/hidratação, isolamento, backup/restore e configuração Workers/D1 no runtime real.
4. Confirmar conta TopLeo, zona e hostname por leitura; inventariar recursos/conflitos/custos e preparar plano específico de implantação/retorno.
5. Confirmar gates e autorização aplicável à publicação; não ampliar autorização de documentação/desenvolvimento para infraestrutura por inferência.
6. Somente após isso configurar/publicar o Worker no hostname exato e registrar recibo e validação real. A palavra “publicado” continua não verificada até essa evidência existir.
