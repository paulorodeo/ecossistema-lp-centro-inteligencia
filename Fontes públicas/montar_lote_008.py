"""Projeta curadoria de aplicação a partir dos arquivos locais da V2."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import re

import yaml

from classificar_lote_007 import AREAS, MACROS, ROOT, TERMS, ancestry
from consolidar_correlacoes import normalized, read
from publicar_indicadores_lote_007 import publish_file, write_new


VAULT = ROOT.parent / "Luciano Pires — Knowledge Vault"
NEEDS = VAULT / "13 - Necessidades e Objetivos"
CURATION = "Curadoria de aplicação - Lote 008.yaml"
MATRIX = "Matriz semântica em escala - Lote 007.jsonl"
GRAPH = "Knowledge Graph lógico - Lote 007.json"
VERSION = "008.1"
ACCESS = "fonte_publica_reuso_a_confirmar"
NEXT = "009 — Consolidação e entrega do Obsidian"
FACETS = {"problema": "prob", "objetivo": "obj", "competencia": "comp", "contexto": "ctx"}
TYPES = {
    "aborda_necessidade": "Tema e recorte explicitamente pertinentes à intenção.",
    "contextualiza_problema": "Situa uma dificuldade ou situação relacionada.",
    "introduz_conceito": "Apresenta o conceito de forma introdutória.",
    "explica_conceito": "Contém uma explicação localizada do conceito.",
    "exemplifica_conceito": "Documenta um exemplo do conceito.",
    "apresenta_metodologia": "Anuncia ou documenta a apresentação de uma metodologia.",
    "propoe_reflexao": "Abre uma questão ou uma perspectiva para reflexão.",
    "contribui_para_objetivo": "Contribuição específica ao objetivo sustentada por evidência.",
    "pode_desenvolver_competencia": "Possível desenvolvimento de uma habilidade com evidência específica.",
    "aplicacao_candidata": "Tipo existente do grafo, equivalente a possui_aplicacao_candidata.",
    "referencia_obra": "Referência explícita a outra obra.",
    "complementa_conteudo": "Complementaridade com outro conteúdo, sujeita a evidência."
}


def jsonl(name, rows):
    def render(stream):
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    publish_file(name, render)


def inputs():
    config = yaml.safe_load((ROOT / CURATION).read_text())
    with (ROOT / MATRIX).open() as stream:
        units = {r["id"]: r for r in map(json.loads, stream)}
    manifests = {m["id"]: (r, m) for r in units.values() for m in r["manifestacoes"]}
    baseline = json.loads((NEEDS / "Vocabulário de necessidades.json").read_text())
    history = read("Mapa de necessidades - Lote 004.json")
    ethics = read("Necessidades humanas - Lote 005.json")
    biography = read("Registro de conceitos e formulações - Lote 006.json")
    return config, units, manifests, baseline, history, ethics, biography


def historical_needs(baseline, history, ethics):
    records = {r["id"]: {"arquivo": "13 - Necessidades e Objetivos/Vocabulário de necessidades.json",
                         "registro": r, "formula": r["necessidade"], "estado": r["status"]}
               for r in baseline["necessidades"]}
    for r in history["vinculos"]:
        if r["rotulo"]:
            records[r["necessidade_id"]] = {"arquivo": "Mapa de necessidades - Lote 004.json",
                                             "registro": r, "formula": r["rotulo"], "estado": r["estado"]}
    for r in ethics["novas_propostas"]:
        records[r["id"]] = {"arquivo": "Necessidades humanas - Lote 005.json",
                            "registro": r, "formula": r["rotulo"], "estado": r["estado"]}
    return records


def shortlist(units, profiles):
    """Mediador controlado mais sinal contextual no título, sem geração de arestas."""
    by_term = defaultdict(set)
    for key, profile in profiles.items():
        for term in profile[7]:
            by_term[term].add(key)
    proposals = {}
    for unit in units.values():
        if unit["estado"] != "candidata":
            continue
        terms = {term["termo_id"] for term in unit["termos_candidatos"]}
        need_ids = set().union(*(by_term[term] for term in terms))
        for key in sorted(need_ids):
            expression = profiles[key][9]
            titles = [m for m in unit["manifestacoes"] if re.search(expression, normalized(m["titulo_original"] or ""))]
            if titles:
                proposals[key, unit["id"]] = {
                    "necessidade_id": key, "conteudo_id": unit["id"],
                    "manifestacoes_com_sinal": [m["id"] for m in titles],
                    "mediadores_candidatos": sorted(terms & set(profiles[key][7])),
                    "prioridade": "tema_principal_candidato" if unit["tema_principal_candidato"] else "tema_candidato",
                    "motivo": "mediador_controlado_e_pista_no_titulo", "estado": "triagem_sem_validacao"
                }
    return proposals


def application_links(config, manifests, history, ethics, biography, graph, proposals):
    prior_links = {(r["necessidade_id"], r["conteudo_id"]): r for r in history["vinculos"]}
    for r in ethics["novas_propostas"]:
        prior_links[r["id"], r["conteudo_id"]] = r
    prior_edges = {(e["destino_id"], e["origem_id"]): e for e in graph["relacoes"] if e["tipo"] == "aplicacao_candidata"}
    concepts = {r["id"]: r for r in biography["registros"]}
    links = {}
    evidence_index = {}
    for row in config["selecao"]:
        need_id, source_id, term, relation, contribution, cue, reason, *concept_ids = row
        unit, source = manifests[source_id]
        key = need_id, unit["id"]
        assert key in proposals and key not in links, (key, source_id)
        assert unit["estado"] == "candidata" and "divergencia_editorial_preservada" not in unit["ambiguidades"], key
        assert term in config["perfis"][need_id][7]
        term_record = next(t for t in unit["termos_candidatos"] if t["termo_id"] == term)
        assert normalized(cue) in normalized(source["titulo_original"]), (source_id, cue, source["titulo_original"])
        assert source["url"].startswith("https://") and unit["natureza_editorial"] != "ficha_premium"
        assert relation in TYPES
        historical = prior_links.get((need_id, source_id))
        prior = prior_edges.get((need_id, source_id))
        evidence = [{"nivel": "E1", "tipo": "titulo_original", "registro_id": source_id,
                     "valor": source["titulo_original"], "url": source["url"], "localizador": "Título no inventário"}]
        if historical and historical.get("evidencia"):
            evidence.append({"nivel": prior["nivel_evidencia"], "tipo": "piloto_preservado", "registro_id": source_id,
                             "valor": historical["evidencia"], "url": source["url"], "artefato": "Mapa de necessidades - Lote 004.json"})
        for concept_id in concept_ids:
            concept = concepts[concept_id]
            hit = next(e for e in concept["evidencias"] if e["registro_id"] == source_id)
            documented = concept.get("definicao_autoral_documentada")
            level = concept["nivel_evidencia_atribuicao"]
            # E4 só é transferido quando a aplicação cita a passagem identificada e o que ela documenta.
            if (concept_id, source_id) in {("metodo-001", "wp-cb-88468"), ("referencia-eticometro", "wp-cb-22544")}:
                level = "E3"
            evidence.append({"nivel": level, "tipo": "localizador_documental", **hit, "conceito_id": concept_id,
                             "artefato": "Registro de conceitos e formulações - Lote 006.json",
                             "parafrase_documentada": documented["parafrase"] if documented and documented["fonte"] == hit["url"] else None})
        stable = "vinc-008-" + sha256("|".join(key).encode()).hexdigest()[:20]
        level = max(e["nivel"] for e in evidence)
        record = {
            "id": stable, "necessidade_id": need_id, "conteudo_id": unit["id"], "manifestacao_id": source_id,
            "tipo_relacao": relation, "contribuicao_candidata": contribution, "justificativa": reason,
            "termo_mediador_id": term, "conceitos_documentais_ids": concept_ids,
            "nivel_evidencia": level, "fonte": source["url"],
            "metodo": "triagem_deterministica_e_interpretacao_contextual_editorial",
            "confianca": "moderada" if level >= "E3" else "baixa",
            "estado_validacao": "candidata", "validacao_humana": "pendente", "validacao_pedagogica": "nao_avaliada",
            "condicao_acesso": "publico_no_recorte_inventariado",
            "restricoes_acesso": "A evidência consulta a ficha ou a publicação indicada.",
            "permissao_reutilizacao": "nao_confirmada", "perfil_direitos": ACCESS,
            "programas_ids": unit["programas_observados"], "formato": unit["natureza_editorial"],
            "titulo_evidencia": source["titulo_original"], "versao": VERSION,
            "evidencia_id": stable + "-ev", "aresta_historica_id": prior["id"] if prior else None
        }
        evidence_index[record["evidencia_id"]] = {
            "id": record["evidencia_id"], "vinculo_id": stable, "fontes": evidence,
            "mediacao_tematica_candidata_lote_007": term_record["evidencias"], "justificativa_editorial": reason,
            "proveniencia": [CURATION, MATRIX]
        }
        links[key] = record
    assert set(prior_edges) <= {(r["necessidade_id"], r["manifestacao_id"]) for r in links.values()}
    return list(links.values()), evidence_index


def catalog(config, historical, links, evidence):
    facets = defaultdict(list)
    catalog_records = []
    theme_rows = []
    for key, item in config["perfis"].items():
        name, kind, interest, problem, goal, capability, context, terms, alias, _ = item
        by_need = [r for r in links if r["necessidade_id"] == key]
        assert by_need
        old = historical.get(key)
        origin = old["arquivo"] if old else CURATION
        ids = {}
        for label, value in zip(FACETS, (problem, goal, capability, context)):
            facet_id = FACETS[label] + "-008-" + key[-3:]
            ids[label] = facet_id
            facets[label].append({"id": facet_id, "tipo": label, "rotulo": value,
                                  "necessidade_id": key, "fonte": CURATION, "origem": "curadoria_do_projeto",
                                  "estado": "candidata", "versao": VERSION})
        governed = []
        for term in terms:
            support = [r["id"] for r in by_need if r["termo_mediador_id"] == term]
            kind_term = "mediador_em_vinculo_candidato" if support else "referencia_para_investigacao"
            theme_rows.append({"necessidade_id": key, "termo_id": term, "tipo": kind_term, "vinculos_ids": support,
                               "estado": "candidata", "proveniencia": CURATION,
                               "justificativa": f"{TERMS[term]['preferencial']} foi selecionado como termo de investigação do interesse {interest.lower()}."})
            if support:
                governed.append(term)
        parents = set().union(*(ancestry(term) for term in governed))
        anchored = [evidence[r["evidencia_id"]] for r in by_need]
        assert old or all(e["fontes"][0]["url"] for e in anchored)
        catalog_records.append({
            "id": key, "nome_preferencial": name,
            "formulacao_natural": old["formula"] if old else config["novas_formulacoes"][key], "aliases": [alias],
            "tipo_intencao": kind, "interesse": interest, "descricao_operacional": goal,
            "transformacao_pretendida": goal, "conhecimento_procurado": [TERMS[t]["preferencial"] for t in governed],
            "possivel_aplicacao": "Consultar os candidatos para " + goal[0].lower() + goal[1:] + ".",
            "facetas_ids": ids, "areas_ids": sorted(parents & AREAS), "macrocategorias_ids": sorted(parents & MACROS),
            "termos_relacionados_ids": terms, "vinculos_ids": [r["id"] for r in by_need],
            "conteudos_candidatos_ids": [r["conteudo_id"] for r in by_need],
            "evidencias_ids": [r["evidencia_id"] for r in by_need], "fonte": origin,
            "estado_original": old["estado"] if old else None, "registro_historico": old,
            "estado_validacao": "modelagem_candidata", "confianca": "curadoria_contextual_sem_validacao_humana",
            "limites": ["Formulação e facetas editoriais do projeto.", "Aplicação pedagógica pendente."],
            "versao": VERSION})
    return catalog_records, facets, theme_rows


def indices(catalog_records, links):
    by_need = {r["id"]: r for r in catalog_records}
    indexes = defaultdict(lambda: defaultdict(list))
    for row in links:
        profile = by_need[row["necessidade_id"]]
        dimensions = {
            "necessidade": [row["necessidade_id"]], "tema": [row["termo_mediador_id"]],
            "conceito": row["conceitos_documentais_ids"], "programa": row["programas_ids"],
            "formato": [row["formato"]], "nivel_evidencia": [row["nivel_evidencia"]],
            "condicao_acesso": [row["condicao_acesso"]],
            **{name: [value] for name, value in profile["facetas_ids"].items()},
        }
        for axis, values in dimensions.items():
            for value in values:
                indexes[axis][value].append(row["id"])
    return {k: dict(values) for k, values in indexes.items()}


def extend_graph(parent, catalog_records, facets, topics, links, evidence):
    nodes = {r["id"]: r for r in parent["nos"]}
    edges = list(parent["relacoes"])
    triplets = {(e["origem_id"], e["destino_id"], e["tipo"]) for e in edges}

    def node(key, kind, label, source):
        nodes.setdefault(key, {"id": key, "tipo": kind, "rotulo": label, "fonte": source})

    def edge(start, end, kind, family, reason, provenance, evidence_data, level=None, **extras):
        key = start, end, kind
        assert start in nodes and end in nodes and key not in triplets, key
        triplets.add(key)
        edges.append({"id": "aresta-" + sha256("|".join(key).encode()).hexdigest()[:24],
                      "origem_id": start, "destino_id": end, "tipo": kind, "familia": family,
                      "justificativa": reason, "procedencia": provenance, "evidencia": evidence_data, "nivel_evidencia": level,
                      "metodo": "interpretacao_editorial", "confianca": extras.pop("confianca", "editorial_candidata"),
                      "estado_validacao_semantica": "candidata", "validacao_estrutural": "ok", "versao": VERSION, **extras})

    for entry in catalog_records:
        key = entry["id"]
        node(key, "necessidade_candidata", entry["nome_preferencial"], CURATION)
        application_id = "apl-008-" + key[-3:]
        node(application_id, "aplicacao_candidata", entry["possivel_aplicacao"], CURATION)
        edge(key, application_id, "possui_modelagem_de_aplicacao", "modelagem_editorial",
             entry["possivel_aplicacao"], CURATION, {"vinculos_ids": entry["vinculos_ids"]})
    for kind, items in facets.items():
        for item in items:
            node(item["id"], kind, item["rotulo"], CURATION)
            edge(item["necessidade_id"], item["id"], "tem_" + kind + "_candidato", "modelagem_editorial",
                 item["rotulo"], CURATION, {"faceta_id": item["id"]})
    for row in topics:
        if row["vinculos_ids"]:
            edge(row["necessidade_id"], row["termo_id"], "mediada_por_termo_candidato", "modelagem_editorial",
                 row["justificativa"], CURATION, {"vinculos_ids": row["vinculos_ids"]})
    supplements = {}
    for row in links:
        if row["aresta_historica_id"]:
            supplements[row["aresta_historica_id"]] = row["id"]
            continue
        node(row["conteudo_id"], row["formato"], row["titulo_evidencia"], row["fonte"])
        edge(row["conteudo_id"], row["necessidade_id"], "aplicacao_candidata", "proposta_de_aplicacao",
             row["justificativa"], "Matriz necessidade-conteúdo - Lote 008.jsonl",
             evidence[row["evidencia_id"]]["fontes"], row["nivel_evidencia"],
             modalidade=row["tipo_relacao"], vinculo_id=row["id"], confianca=row["confianca"])
    return {"versao": VERSION, "nos": list(nodes.values()), "relacoes": edges,
            "politica_inversas": parent["politica_inversas"], "adendos_a_arestas_historicas": supplements,
            "projecao_anterior": GRAPH}


def main():
    config, units, manifests, baseline, history, ethics, biography = inputs()
    historical = historical_needs(baseline, history, ethics)
    parent = read(GRAPH)
    proposals = shortlist(units, config["perfis"])
    links, evidence = application_links(config, manifests, history, ethics, biography, parent, proposals)
    records, facets, topics = catalog(config, historical, links, evidence)
    index = indices(records, links)
    licensed = extend_graph(parent, records, facets, topics, links, evidence)
    selected = {(r["necessidade_id"], r["conteudo_id"]) for r in links}
    review = []
    for key, row in proposals.items():
        if key in selected:
            continue
        unit = units[row["conteudo_id"]]
        if unit["natureza_editorial"] == "ficha_premium":
            cause = "restrito_e_limitado_a_vitrine"
            access = "integral_restrito_ou_nao_verificado"
        else:
            cause = "divergencia_editorial" if "divergencia_editorial_preservada" in unit["ambiguidades"] else "aguarda_leitura_contextual"
            access = "fonte_inventariada"
        review.append({**row, "motivo_revisao": cause, "condicao_acesso": access})
    summary = {
        "baseline_unidades": len(units), "baseline_manifestacoes": len(manifests),
        "pool_tematico_consultado": sum(r["estado"] == "candidata" for r in units.values()),
        "pool_tema_principal_consultado": sum(bool(r["tema_principal_candidato"]) for r in units.values()),
        "unidades_sem_evidencia_preservadas": sum(r["estado"] == "sem_evidencia_suficiente" for r in units.values()),
        "necessidades_preservadas": len(historical), "necessidades_novas_candidatas": len(records) - len(historical),
        "pares_tema": len(topics), "pares_triagem": len(proposals), "vinculos_candidatos": len(links),
        "vinculos_validados_humanamente": 0, "vinculos_historicos_com_adendo": len(licensed["adendos_a_arestas_historicas"]),
        "unidades_vinculadas": len({r["conteudo_id"] for r in links}), "fila": len(review),
        "por_motivo_de_revisao": dict(Counter(r["motivo_revisao"] for r in review)),
        "por_formato": dict(Counter(r["formato"] for r in links)),
        "por_nivel": dict(Counter(r["nivel_evidencia"] for r in links)),
        "por_tipo": dict(Counter(r["tipo_relacao"] for r in links)),
        "por_acesso": dict(Counter(r["condicao_acesso"] for r in links)),
        "nos": len(licensed["nos"]), "arestas": len(licensed["relacoes"]),
        "proxima_operacao": NEXT,
    }
    write_new("Catálogo de necessidades humanas - Lote 008.json", {"versao": VERSION, "necessidades": records})
    write_new("Registro de objetivos e problemas - Lote 008.json", {"objetivos": facets["objetivo"], "problemas": facets["problema"]})
    write_new("Registro de competências e contextos - Lote 008.json", {"competencias": facets["competencia"], "contextos": facets["contexto"]})
    jsonl("Matriz necessidade-tema - Lote 008.jsonl", topics)
    jsonl("Matriz necessidade-conteúdo - Lote 008.jsonl", links)
    write_new("Índices de conteúdos por necessidade - Lote 008.json", index)
    write_new("Knowledge Graph lógico - Lote 008.json", licensed)
    write_new("Evidências e justificativas - Lote 008.json", {"tipos": TYPES, "registros": evidence})
    write_new("Conflitos e pendências - Lote 008.json", {"pares": review, "decisoes": [
        {"item": "Quero agir com mais responsabilidade", "estado": "proposta_em_revisao",
         "motivo": "Os títulos tratam responsabilidade em contextos diferentes. Verificar os recortes e a possível sobreposição com critérios éticos.",
         "registros_candidatos": ["wp-cb-60244", "wp-cb-92128"]},
        {"item": "wp-cb-83436", "estado": "pendente", "motivo": "Divergência editorial herdada. A associação no índice aguarda validação."},
        {"item": "nec-015 e nec-011", "estado": "distincao_editorial_candidata",
         "motivo": "Adaptação a uma mudança já em curso e planejamento para cenários futuros são recortes distintos."},
        {"item": "palestra-temponomia-como-entender-e-usar-melhor-o-seu-tempo e wp-cb-88123",
         "estado": "correspondencia_em_revisao", "motivo": "Títulos próximos em formatos distintos. A fonte da palestra representa o assunto neste índice enquanto a equivalência é revisada."},
        {"item": "LíderCast 433", "estado": "divergencia_preservada", "fonte": "Matriz de conflitos - Lote 003.json"}
    ]})
    write_new("Indicadores de cobertura - Lote 008.json", summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
