# Processamento incremental

| Ordem | Operação | Checkpoint |
| --- | --- | --- |
| 1 | Retomar o inventário na listagem autorizada; enumerar categorias e a paginação. Reutilizar IDs existentes. | Fonte, categoria, última página ou cursor, data, contagem e barreiras de acesso. |
| 2 | Obter metadados e normalizá-los com regras determinísticas. Comparar ID original, GUID RSS, URL canônica validada, número e coleção. | Registro por ID com histórico de equivalências e divergências. Guardar arquivos originais autorizados em área própria, com hash, sem sobrescrever versões. |
| 3 | Confirmar permissões, identificar representações e segmentar pelos capítulos e divisões já documentados. Para blocos analíticos, registrar o critério e o localizador. | ID de obra, pai, versão, representação, limite do trecho e evidência de autorização. Unidades sem autorização pertinente ficam pendentes. |
| 4 | Reservar a análise semântica para temas, conceitos, intenção, vínculos e ambiguidades. Conferir autoria, entidade e passagem na fonte. | Classificação por campo, fonte, evidência, vocabulário utilizado e fila de revisão. |
| 5 | Revisar diversidade da amostra, falsos duplicados, contradições, direitos e links. Aprovar a versão para uso em escala. | Amostra aprovada com decisão do responsável e notas Obsidian coerentes com os IDs JSON. |
| 6 | Processar lotes por categoria e por estado de acesso. Gerar novamente somente os registros afetados por mudança de fonte, diretriz ou versão do vocabulário. | Último lote, contagens, erros, registros pendentes e manifestos de versão. |

Operar em leitura nas fontes externas. Ao retomar a coleta, usar o checkpoint do inventário e continuar pela primeira categoria ainda sem cobertura detalhada. A fase de validação permanece aberta até a revisão da amostra ampliada, especialmente da granularidade real e da classificação dos conceitos autorais. A implantação de busca vetorial, o RAG e a publicação pública pertencem a etapas posteriores.
