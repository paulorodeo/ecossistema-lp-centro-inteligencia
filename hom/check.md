# Homologação visual do Obsidian V2

Testes realizados em 1º de dezembro de 2026 no Obsidian Desktop **1.15.1**, em uma cópia extraída no Linux remoto. O ZIP e os arquivos originais da entrega foram preservados. A cópia de ensaio recebeu uma nota de teste com link para Meu Acervo.

## Checklist

| # | Etapa | Resultado observado |
| --- | --- | --- |
| 1 | Extrair o ZIP | Aprovado no Linux. SHA-256 e 8.948 arquivos conferidos. |
| 2 | Abrir o Knowledge Vault | Aprovado. A aplicação abriu e indexou a cópia. |
| 3 | Abrir 00 - Meu Acervo | Aprovado. Painel legível em modo de leitura e atalhos navegáveis. |
| 4 | Conferir as 18 áreas | Aprovado. As áreas 00 a 17 apareceram no explorador do Obsidian. |
| 5 | Pesquisar Liderança Nutritiva | Aprovado. A busca mostrou o conceito, a palestra e outras ocorrências. |
| 6 | Pesquisar Planejamento Antifrágil | Aprovado. A busca abriu a ficha da metodologia e mostrou obras relacionadas. |
| 7 | Localizar episódios do Café Brasil | Aprovado. O índice de 2026 abriu e levou à ficha do episódio 1020. |
| 8 | Localizar convidados do LíderCast | Aprovado. O índice alfabético abriu e exibiu as entradas da letra A. |
| 9 | Navegar pelas necessidades humanas | Aprovado. O índice das 17 necessidades abriu a ficha Quero liderar melhor minha equipe. |
| 10 | Abrir uma fonte original | Parcial. O clique no Obsidian abriu o Chromium, que exibiu um alerta de certificado no ambiente remoto. A URL da ficha e a do episódio 1020 responderam HTTP 200 em teste separado com TLS verificado. |
| 11 | Visualizar um gráfico local | Aprovado. O gráfico de Liderança Nutritiva exibiu a ficha central e notas ligadas. |
| 12 | Visualizar o Graph View global | Aprovado com ressalva de usabilidade. O gráfico carregou, mas a alta densidade de nós e linhas dificultou a leitura. |
| 13 | Criar uma anotação pessoal | Aprovado. A nota de teste foi salva no Obsidian e conferida no arquivo Markdown. |
| 14 | Verificar a velocidade | Observação qualitativa. A navegação pelos índices respondeu no Linux remoto. O gráfico global demorou mais a responder e a medição no Windows ou WSL do usuário permanece pendente. |
| 15 | Conferir os arquivos de continuidade | Aprovado. O ZIP contém a documentação, o grafo lógico do Lote 008, os checkpoints e os scripts do Lote 009. Foram encontrados 180 arquivos em Fontes públicas. |

## Ajustes após a homologação

- A frase sobre o piloto de seis registros foi atualizada em **Meu Acervo** no pacote `Vault-V2.zip`. A captura abaixo registra a tela antes dessa correção.
- Apresentar **Meu Acervo** no modo de leitura. O modo de edição mostra os comentários que delimitam o bloco gerado. Em fichas como Planejamento Antifrágil, o ID e as propriedades também ocupam o início da tela.
- Usar o gráfico local para demonstrar conexões a partir de uma ideia. O Graph View do Obsidian reúne os wikilinks das notas. Os 8.114 nós e as 10.336 relações reportados pertencem ao grafo lógico estruturado do Lote 008.

## Capturas do aplicativo

- [Meu Acervo](acervo.png)
- [Ficha de Liderança Nutritiva](ficha.png)
- [Gráfico local](local.png)
- [Gráfico global](global.png)

A aprovação visual se aplica aos fluxos exercitados na cópia de ensaio. A extração, a abertura de fontes externas e o desempenho no computador do usuário requerem verificação local. A curadoria semântica e a autorização de reutilização seguem registradas como pendências.
