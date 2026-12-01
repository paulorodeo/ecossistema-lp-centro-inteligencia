"""Gera as notas derivadas dos índices e da matriz de aplicação."""
from collections import Counter
import json

from montar_lote_008 import NEEDS, ROOT, TERMS, VAULT
from consolidar_correlacoes import read

MAP = "Mapa de aplicações do conhecimento — Lote 008"
INDEX = "Índice de conteúdos por necessidade — Lote 008"


def write_note(path, lines):
    text = "\n".join(lines) + "\n"
    if path.exists():
        if path.read_text() != text:
            raise ValueError(f"A nota tem conteúdo diferente. Preserve a curadoria: {path}")
        return
    with path.open("x") as stream:
        stream.write(text)


def main():
    needs = read("Catálogo de necessidades humanas - Lote 008.json")["necessidades"]
    dashboard = read("Indicadores de cobertura - Lote 008.json")
    with (ROOT / "Matriz necessidade-conteúdo - Lote 008.jsonl").open() as stream:
        links = {row["id"]: row for row in map(json.loads, stream)}
    index = read("Índices de conteúdos por necessidade - Lote 008.json")
    public = index["condicao_acesso"]["publico_no_recorte_inventariado"]
    assert set(public) == links.keys()
    overview = [
        "---", "lote: '008'", "estado: curadoria_pendente", "---", f"# {MAP}", "",
        "[[13 - Necessidades e Objetivos]] · [[08 - Conceitos Autorais]] · [[09 - Temas e Subtemas]] · [[17 - Pendências]]", "",
        "Os vínculos abaixo ajudam a localizar fontes candidatas para uma intenção. A revisão pedagógica e os direitos de reutilização seguem pendentes.", "",
        f"[[{INDEX}|Abrir o índice com justificativas e fontes]]", "",
        "| Intenção | Tipo | Conteúdos candidatos |", "| --- | --- | ---: |"
    ]
    details = [
        "---", "lote: '008'", "estado: curadoria_pendente", "---", f"# {INDEX}", "",
        f"[[{MAP}|Voltar ao mapa de aplicações]] · [[17 - Pendências]]", "",
        "As fontes listadas estavam públicas no recorte inventariado. A evidência de cada vínculo indica se ele se apoia no título, em metadados, descrição ou passagem localizada.", ""
    ]
    labels = {"publicacao_wordpress": "Portal", "episodio_podcast": "Podcast", "palestra": "Palestra"}
    contributions = {"introducao": "Introdução", "contextualizacao": "Contextualização", "ampliacao_de_repertorio": "Ampliação de repertório",
                     "compreensao_conceitual": "Compreensão conceitual", "reflexao": "Reflexão"}
    text_types = {"necessidade_humana": "Necessidade humana", "competencia": "Competência", "problema": "Problema",
                  "objetivo": "Objetivo", "interesse": "Interesse"}
    context_rows = read("Registro de competências e contextos - Lote 008.json")
    goal_rows = read("Registro de objetivos e problemas - Lote 008.json")
    facets = {r["id"]: r["rotulo"] for batch in (context_rows, goal_rows) for rows in batch.values() for r in rows}
    for need in needs:
        key = need["id"]
        group = [links[r] for r in index["necessidade"][key]]
        title = need["nome_preferencial"]
        overview.append(f"| [[{INDEX}#{title}\\|{need['formulacao_natural']}]] | {text_types[need['tipo_intencao']]} | {len(group)} |")
        details.extend([f"## {title}", "",
                        f"**{need['formulacao_natural']}** · `{key}`",
                        "", f"Contexto de aplicação · {facets[need['facetas_ids']['contexto']]}",
                        "", f"Objetivo · {facets[need['facetas_ids']['objetivo']]}",
                        ""])
        group.sort(key=lambda rec: (-int(rec["nivel_evidencia"][1:]), rec["titulo_evidencia"].casefold()))
        for link in group:
            title = link["titulo_evidencia"].replace("[", "\\[").replace("]", "\\]")
            term = TERMS[link["termo_mediador_id"]]["preferencial"]
            details.append(f"- {labels[link['formato']]} · {contributions[link['contribuicao_candidata']]} · {term} · {link['nivel_evidencia']}. {link['justificativa']} [{title}](<{link['fonte']}>)")
        details.append("")
    overview.extend(["", f"{dashboard['fila']} pares aguardam revisão. Os {dashboard['por_motivo_de_revisao']['restrito_e_limitado_a_vitrine']} registros restritos identificados na triagem ficam na fila de pendências.",
                     "", "Os índices estruturados permitem filtrar por objetivo, problema, competência, contexto, tema, conceito, programa, formato, nível de evidência e acesso."])
    counts = Counter(link["formato"] for link in links.values())
    details.extend(["## Cobertura", "", " · ".join(f"{labels[key]} {total}" for key, total in counts.items())])
    write_note(NEEDS / f"{INDEX}.md", details)
    write_note(VAULT / "15 - Mapas de Conhecimento" / f"{MAP}.md", overview)


if __name__ == "__main__":
    main()
