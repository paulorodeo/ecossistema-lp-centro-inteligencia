# Continuidade técnica

<!-- LOTE 009: inicio gerado -->
## Escopo e diretórios

O Lote 009 encerra a Arquitetura Semântica V2. O cofre materializa a baseline aceita nos lotes 001–008. As decisões de governança desta entrega prevalecem sobre o material histórico de consulta. Os modelos e propostas arquivados mantêm seu estado documental de origem.

| Local na pasta extraída | Uso |
| --- | --- |
| `Luciano Pires — Knowledge Vault` | Cofre operacional no Obsidian, com 18 áreas e configuração local. |
| `Cofre histórico Lotes 001 a 008` | Cópia preservada do cofre de trabalho antes da materialização. |
| `Fontes públicas` | Inventários, grafo, esquemas complementares, scripts, checkpoints e manifestos dos lotes. |
| `Documentação Lote 009` | Guia, continuidade técnica e backlog da V3 na forma original dos documentos. |
| `FONTES.json` e arquivos de governança | Registro mestre e modelos originais. |

A fonte de verdade para WordPress é a combinação do Lote 001 com o Lote 002, complementada pelas páginas e pela taxonomia original do Lote 003. O RSS usa os oito itens iniciais de LíderCast e os cinco feeds do Lote 002. O diretório revisado do Lote 006 dá o estado de cada ocorrência e papel. Livros, ISBNs e ofertas seguem o inventário bibliográfico do Lote 003. Palestras seguem o Lote 002. Premium e YouTube usam os inventários e checkpoints anteriores, incluindo as referências audiovisuais consolidadas no Lote 003.

A Taxonomia Semântica V1.1 define áreas e macrocategorias. O vocabulário operacional do Lote 006 define os 131 termos e seus estados. A matriz JSONL do Lote 007 define unidades, manifestações, evidências e classificações candidatas. O Lote 008 define necessidades, facetas e aplicações. O **Knowledge Graph lógico do Lote 008** guarda nós, tipos de relação, evidência, proveniência e estados originais. O Graph View do Obsidian mostra links efetivamente presentes nas notas.

## Registros e identificadores

- O `Modelo de dados.schema.json` documenta o modelo editorial inicial. Os lotes preservam seus próprios contratos. A matriz do Lote 007 tem um objeto JSON por unidade com `id`, `manifestacoes[]`, `termos_candidatos[]`, `niveis_evidencia[]`, `estado` e `curadoria_semantica`. As matrizes do Lote 008 têm um objeto por vínculo. O grafo tem `nos[]`, `relacoes[]` e `politica_inversas`.
- O manifesto JSONL do Lote 009 tem um objeto por ID, com `arquivo_de_origem`, `estado_representacao`, `relacoes_logicas_ids[]`, `ficha_markdown` e, quando aplicável, `secao` ou `ficha_canonica_id`. O caminho da ficha é relativo ao cofre. O caminho de origem é relativo à pasta extraída. A ausência de ficha para um identificador auxiliar tem justificativa explícita.
- As fichas geradas usam propriedades YAML com valores UTF-8 compatíveis com JSON. Entre as propriedades estão ID, títulos, natureza, programa, série, data, autor, URL, manifestações, candidatos, níveis, curadoria, acesso, reutilização, proveniência, coleta e versão. Fichas históricas conservam suas propriedades originais e recebem uma seção gerada. Um campo nulo indica dado ausente. Os metadados completos das fontes permanecem nos inventários.
- IDs WordPress incluem a família da fonte e o ID original. IDs RSS incluem o feed e o GUID original, que pode ser uma URL. Um identificador impróprio para o Windows vira um nome de arquivo curto e estável com sufixo SHA-256. Ele continua integral nos metadados e no manifesto. Os nomes dos arquivos são chaves estáveis para atualização. Títulos visíveis ficam nos cabeçalhos e nos índices.
- O Lote 007 reúne manifestações com equivalência Portal–RSS verificada ou concordância documental de GUID, URL e título. A projeção usa esses agrupamentos. Divergências, inclusive LíderCast 433, conservam os registros originais e a fila de revisão. Rótulos repetidos de convidados continuam separados sem confirmação de identidade.
- Arestas documentais e editoriais preservam método e fonte. Arestas temáticas e de aplicação candidatas permanecem em revisão. `broader`, `narrower` e `related` seguem a política do grafo. A projeção Markdown usa apenas ligações úteis para a navegação.

## Evidências, acesso e direitos

E0 é ID e URL, E1 título, E2 metadados, E3 descrição, E4 passagem localizada, E5 texto integral analisado, E6 transcrição analisada e E7 curadoria humana. O Lote 007 preservou sinais das descrições sem armazenar o texto de milhares de excertos. Quando a redação da descrição não está no acervo, a ficha usa os metadados existentes e aponta à fonte. As notas de evidência do piloto estão rotuladas como tais.

O estado **inventariado** documenta que o registro foi encontrado no recorte. Os estados **candidata**, **evidência insuficiente**, **ambígua** e **pendente** preservam o grau de verificação. A visibilidade pública de uma ficha e a autorização para reutilizar o conteúdo são registradas independentemente. O Premium conserva o estado de acesso integral do inventário. A equipe deverá confirmar os direitos antes de disponibilizar textos, áudio, vídeos ou novos usos.

## Gerar, verificar e retomar

O Lote 009 usa Python 3.10+ e a biblioteca padrão para a materialização e o empacotamento. O verificador usa PyYAML para validar propriedades e documentos YAML. Execute na pasta extraída, com os argumentos entre aspas no PowerShell ou no shell Linux.

```text
python "Fontes públicas/materializar_lote_009.py"
python "Fontes públicas/verificar_lote_009.py" --raiz "."
```

A geração é local e não abre sessão, não coleta fontes e não depende de plugins do Obsidian. O script reutiliza os caminhos das fichas anteriores, atualiza as seções marcadas e preserva o texto que estiver fora delas. Um conteúdo idêntico mantém o arquivo intacto. Ao introduzir dados novos, atualize primeiro os inventários versionados e regenere em uma cópia de trabalho. Faça uma revisão antes de substituir a entrega publicada internamente. O script conserva arquivos de projeções anteriores que deixem de ter ID na entrada. A equipe deve revisar eventuais sobras e curadoria manual usando o manifesto.

`Checkpoints - Lote 009.json` identifica as fontes e os testes da entrega. As versões anteriores guardam seus procedimentos específicos e alguns deles dependem de rede ou credenciais. Para reproduzir a auditoria histórica do Lote 008, use a cópia histórica do cofre em um ambiente temporário com a estrutura original. O verificador do Lote 009 coteja os hashes da baseline preservada diretamente com essa cópia.

Mantenha o ZIP extraído e uma cópia de segurança das notas pessoais ao atualizar. Em uma nova versão, preserve os IDs, as fontes, os blocos manuais, os inventários originais e a proveniência das decisões. Use `Manifesto de representação - Lote 009.jsonl` e `Reconciliação da baseline - Lote 009.json` para verificar a cobertura e preparar a retomada.

[[00 - Meu Acervo]] · [[Contagens da V2]] · [[Backlog da V3]]
<!-- LOTE 009: fim gerado -->

## Anotações pessoais
