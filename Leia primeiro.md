# Arquitetura semântica do acervo

[Checkpoint do Lote 006](Fontes%20públicas/Checkpoints%20-%20Lote%20006.json)

[Checkpoint do Lote 007](Fontes%20públicas/Checkpoints%20-%20Lote%20007.json)

[Checkpoint do Lote 008](Fontes%20públicas/Checkpoints%20-%20Lote%20008.json)

[Registro mestre de fontes](FONTES.json) · [Checkpoint do Lote 003](Fontes%20públicas/Checkpoints%20-%20Lote%20003.json) · [Checkpoint do Lote 004](Fontes%20públicas/Checkpoints%20-%20Lote%20004.json) · [Checkpoint do Lote 005](Fontes%20públicas/Checkpoints%20-%20Lote%20005.json)

**Versão 0.2.0 · Piloto para validação · 30 de novembro de 2026**

## Entregas e cobertura

| Entrega | Arquivo ou seção |
| --- | --- |
| Fontes e categorias originais | [Inventário de fontes](Inventário%20de%20fontes.json), com 20 rótulos, nove atalhos de curso e o estado de cada fonte |
| Proposta taxonômica e governança | Este documento |
| Vocabulário controlado e tesauro | [Dicionário](Dicionário.json) |
| Entidades, relações e grafo | [Ontologia](Ontologia.json) e relações e sugestões em [Amostra](Amostra.json) |
| Modelo portátil | [JSON Schema](Modelo%20de%20dados.schema.json) |
| Navegação e templates Obsidian | [Luciano Pires — Knowledge Vault](Luciano%20Pires%20%E2%80%94%20Knowledge%20Vault/00%20-%20Meu%20Acervo.md) |
| Amostra e matriz | [Amostra](Amostra.json) e [Matriz de evidências](Matriz%20de%20evidências.md) |
| Granularidade | [Demonstração de passagens](Demonstração%20de%20passagens.md) |
| Lotes e retomada | [Processamento incremental](Processamento%20incremental.md) |

A amostra disponível testa quatro tipos editoriais do Premium, com seis registros. A página inicial confirmou quatro itens. Dois registros adicionais vieram do print do menu. A ficha do PodSumário 63 confirmou que o conteúdo integral é exclusivo para assinantes. Neste navegador a sessão tinha acesso à listagem pública. Para testar a representatividade em livros, artigos, palestras e episódios de outros programas, ampliar a amostra à medida que as respectivas fontes estiverem acessíveis.

## Governança e atribuição

O campo `dominio` registra a classificação documental predominante. Para o conteúdo editorial, distingue `autoral_luciano`, `convidados_terceiros` e `editorial_cafe_brasil`. Para a documentação de projeto, distingue `estrategica_comercial`, `engenharia_topleo`, `historica_consulta` e `oficial_vigente`. Preservar a procedência e o universo documental da versão anterior. A classificação histórica e os indicadores de oficialidade e vigência aplicam-se ao documento específico e à versão. Um documento oficial exige referência verificável à validação expressa do responsável.

O perfil histórico está no dicionário e conserva finalidade de consulta, vedação de publicação e RAG público, e RAG interno sujeito a autorização. Dossiês técnicos e propostas antigas podem sugerir perguntas de pesquisa. Ao validar escopo, consultar decisões vigentes identificadas pelo responsável. Para validar fatos, confrontar o documento com a fonte primária pertinente. O domínio editorial Café Brasil identifica a origem da amostra. Registrar separadamente o papel de cada participante e o falante de cada passagem. Conceito original, conceito de terceiro, metodologia adotada e interpretação editorial ou por IA exigem atribuições e evidências próprias.

## Taxonomia emergente e relações

1. Registrar o título, o rótulo da categoria e a origem com evidência da listagem. Manter separados categoria original, programa, série, coleção, oferta, tipo de obra, tipo de conteúdo e formato de mídia.
2. Extrair temas recorrentes, expressões, conceitos, pessoas, organizações e aplicações das descrições substantivas e das unidades de conteúdo autorizadas. Registrar o termo literal e seu ID. Vincular sinônimos e aliases ao mesmo conceito apenas quando houver equivalência. Manter termos próximos como associados e distinguir homônimos por programa, papel e fonte.
3. Agrupar ocorrências com base no significado e revisar as fronteiras das áreas do conhecimento. As oito áreas da versão anterior permanecem candidatas, com possibilidade de fusão, divisão ou remoção. O volume da amostra atual permite localizar candidatos de título, como liderança, planejamento e antifragilidade. A recorrência e a cobertura temática ainda requerem leitura do acervo.
4. Classificar por tema, entidade, intenção, necessidade, contexto, período e aplicação conforme as evidências. Diferenciar assunto abordado, objetivo de aprendizagem e pré-requisito pedagógico. Registrar conflitos de interpretação e diferenças ao longo do tempo preservando seus localizadores.
5. Criar uma aresta direcional com IDs das pontas, relação, natureza, evidência e estado. Usar as relações verificadas nos mapas. Manter inferências e sugestões identificadas para revisão. Filmes, e-books, áudios e outros suportes podem ser manifestações da mesma obra. Uma adaptação ou peça editorial distinta pode receber ID próprio, ligado ao original mediante evidência.

## Unidades recuperáveis

| Nível | Identidade | Evidência e uso |
| --- | --- | --- |
| Obra | ID próprio. `obra_id` igual a `id`. | Metadados gerais, publicações e manifestações, identidade editorial e cobertura temática. |
| Seção | ID próprio e referência à obra e ao pai imediato. | Capítulo, módulo ou bloco. Mapear páginas, âncoras ou intervalos observados. |
| Passagem | ID próprio, referência à seção e à obra, e ID da representação textual. | Argumento, história, explicação ou citação. Registrar localizador na versão, autoria da declaração, classificação e direitos da unidade. |

A unidade de recuperação poderá ser uma passagem com contexto suficiente para devolver uma referência verificável. Registrar início inclusivo e fim exclusivo para intervalos de áudio e vídeo. Para texto, usar páginas, seção ou âncora verificada. Se o texto integral ou a autorização pertinente estiverem pendentes, manter somente os níveis sustentados pela fonte. Uma representação pode ser original, transcrição, descrição editorial, resumo de IA, classificação semântica, inferência ou comentário editorial. Um resumo da IA deve remeter à versão original e conservar a autoria editorial própria.

O fluxo futuro de recuperação verificará visibilidade, reprodução, transcrição, indexação, recuperação, citação e autorização pública. A passagem herda as restrições da fonte e das unidades superiores. A autorização específica pode restringir ainda mais a unidade. Qualquer exceção deve ter evidência e escopo explícito. Visibilidade e modalidades potenciais do BULE são registradas separadamente de permissões efetivas.

## Obsidian e publicação futura

Abra a pasta **Luciano Pires — Knowledge Vault** no Obsidian. As 18 áreas seguem a estrutura proposta pelo usuário. As seis fichas preservam os IDs do inventário e são acessíveis pelas pastas e pelos mapas. Os wikilinks criam backlinks e o JSON preserva a estrutura fora do Obsidian. A pasta **Cofre piloto** guarda a versão anterior.

**Necessidades e objetivos.** O vocabulário inclui dez intenções ilustrativas com IDs próprios. O campo `necessidades` em uma obra, seção ou passagem registra quais intenções aquela unidade ajuda a explorar, a contribuição concreta, o contexto, a natureza do vínculo e as evidências. Um vínculo verificado exige pelo menos uma referência de evidência. As referências devem resolver para evidências da unidade ou da origem documentada, e o ID da necessidade deve constar no vocabulário. Para o Meu BULE, uma jornada futura pode ordenar unidades autorizadas de vários formatos. Registre separadamente o motivo da ordem, o objetivo de cada etapa e eventuais pré-requisitos comprovados.

Para o futuro portal e AEO/GEO, usar metadados rastreáveis para páginas de obras, programas, convidados e hubs. Uma pergunta e sua resposta devem indicar a passagem que as fundamenta. Um agrupamento temático pode sugerir links internos e jornadas para o Meu BULE, com revisão editorial. A marcação Schema.org depende do tipo e da página publicada. Exemplos de candidatos são `PodcastEpisode`, `Course`, `Book`, `VideoObject` e `Article`. A autorização pública e a utilidade editorial da página devem ser verificadas antes da exportação.
