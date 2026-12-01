"""Validação dos entregáveis do Lote 008 e dos arquivos que lhes dão origem."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
from urllib.parse import urlsplit

import yaml

from consolidar_correlacoes import normalized, read
from montar_lote_008 import ROOT, VAULT, TERMS, FACETS, GRAPH, NEXT, CURATION, MATRIX, historical_needs, inputs, indices, shortlist
from publicar_indicadores_lote_007 import write_new
from navegar_lote_008 import MAP, INDEX


def rows(name):
    with (ROOT / name).open() as stream:
        return list(map(json.loads, stream))


def unique(records):
    by_id = {r["id"]: r for r in records}
    assert len(by_id) == len(records)
    return by_id


def verify():
    config, units, manifests, baseline, history, ethics, biography = inputs()
    historical = historical_needs(baseline, history, ethics)
    catalog = unique(read("Catálogo de necessidades humanas - Lote 008.json")["necessidades"])
    assert len(historical) == 13 and historical.keys() <= catalog.keys()
    assert {k for k in catalog if k not in historical} == config["novas_formulacoes"].keys()
    fragments = {r["id"]: r["registro_historico"] for r in catalog.values() if r["registro_historico"]}
    assert fragments == historical
    for key, baseline_entry in historical.items():
        assert catalog[key]["formulacao_natural"] == baseline_entry["formula"]
        assert catalog[key]["estado_original"] == baseline_entry["estado"]
    phrasings = [normalized(text) for r in catalog.values() for text in [r["formulacao_natural"], *r["aliases"]]]
    assert len(phrasings) == len(set(phrasings))

    facets = {}
    for name in ("Registro de objetivos e problemas - Lote 008.json", "Registro de competências e contextos - Lote 008.json"):
        for records in read(name).values():
            facets.update(unique(records))
    assert len(facets) == len(catalog) * len(FACETS)
    for entry in catalog.values():
        assert set(entry["facetas_ids"]) == set(FACETS)
        for kind, key in entry["facetas_ids"].items():
            assert facets[key]["necessidade_id"] == entry["id"] and facets[key]["tipo"] == kind

    links = unique(rows("Matriz necessidade-conteúdo - Lote 008.jsonl"))
    topics = rows("Matriz necessidade-tema - Lote 008.jsonl")
    claims = read("Evidências e justificativas - Lote 008.json")
    evidence = claims["registros"]
    docs = {r["id"]: r for r in biography["registros"]}
    assert len(links) == len(evidence)
    assert len(links) == len({(r["necessidade_id"], r["conteudo_id"]) for r in links.values()})
    for row in links.values():
        need = catalog[row["necessidade_id"]]
        unit, manifest = manifests[row["manifestacao_id"]]
        assert manifest["url"] == row["fonte"] and urlsplit(row["fonte"]).hostname
        assert unit["id"] == row["conteudo_id"] and unit["estado"] == "candidata"
        assert unit["curadoria_semantica"] == "pendente" and manifest["titulo_original"] == row["titulo_evidencia"]
        assert "divergencia_editorial_preservada" not in unit["ambiguidades"]
        assert unit["natureza_editorial"] != "ficha_premium"
        assert row["estado_validacao"] == "candidata" and row["validacao_humana"] == "pendente"
        assert row["permissao_reutilizacao"] == "nao_confirmada" and row["validacao_pedagogica"] == "nao_avaliada"
        assert row["tipo_relacao"] in claims["tipos"] and row["id"] in need["vinculos_ids"]
        term = row["termo_mediador_id"]
        assert term in TERMS and term in need["termos_relacionados_ids"]
        ev = evidence[row["evidencia_id"]]
        assert ev["vinculo_id"] == row["id"] and ev["justificativa_editorial"] == row["justificativa"]
        assert ev["mediacao_tematica_candidata_lote_007"] == next(t["evidencias"] for t in unit["termos_candidatos"] if t["termo_id"] == term)
        assert row["nivel_evidencia"] == max(e["nivel"] for e in ev["fontes"])
        for fragment in ev["fontes"]:
            assert fragment["registro_id"] == manifest["id"] and fragment["url"] == manifest["url"]
            if fragment["tipo"] == "titulo_original":
                assert fragment["valor"] == manifest["titulo_original"] and fragment["nivel"] == "E1"
            if fragment["tipo"] == "localizador_documental":
                assert any(e["localizador"] == fragment["localizador"] for e in docs[fragment["conceito_id"]]["evidencias"] if e["registro_id"] == manifest["id"])
            if fragment["nivel"] == "E4":
                assert fragment["tipo"] == "localizador_documental" and fragment["localizador"]
    assert len(topics) == len({(r["necessidade_id"], r["termo_id"]) for r in topics})
    for row in topics:
        assert row["termo_id"] in catalog[row["necessidade_id"]]["termos_relacionados_ids"]
        assert row["estado"] == "candidata"
        assert set(row["vinculos_ids"]) == {r["id"] for r in links.values() if
                                          (r["necessidade_id"], r["termo_mediador_id"]) == (row["necessidade_id"], row["termo_id"])}
    expected_index = indices(list(catalog.values()), list(links.values()))
    assert expected_index == read("Índices de conteúdos por necessidade - Lote 008.json")
    assert set(expected_index) == set(FACETS) | {"necessidade", "tema", "conceito", "programa", "formato", "nivel_evidencia", "condicao_acesso"}

    before = read(GRAPH)
    after = read("Knowledge Graph lógico - Lote 008.json")
    nodes = unique(after["nos"])
    edges = unique(after["relacoes"])
    assert before["nos"] == after["nos"][:len(before["nos"])]
    assert before["relacoes"] == after["relacoes"][:len(before["relacoes"])]
    assert before["politica_inversas"] == after["politica_inversas"]
    assert len(edges) == len({(r["origem_id"], r["destino_id"], r["tipo"]) for r in edges.values()})
    for edge in edges.values():
        assert edge["origem_id"] in nodes and edge["destino_id"] in nodes
    for previous, link_id in after["adendos_a_arestas_historicas"].items():
        link = links[link_id]
        assert link["aresta_historica_id"] == previous and edges[previous]["origem_id"] == link["manifestacao_id"]
    new = after["relacoes"][len(before["relacoes"]):]
    for edge in new:
        assert edge["evidencia"] and edge["justificativa"] and edge["procedencia"]
        assert edge["estado_validacao_semantica"] == "candidata"
        if edge["tipo"] == "aplicacao_candidata":
            row = links[edge["vinculo_id"]]
            assert edge["evidencia"] == evidence[row["evidencia_id"]]["fontes"]
    assert len({r["vinculo_id"] for r in new if r["tipo"] == "aplicacao_candidata"}) + len(after["adendos_a_arestas_historicas"]) == len(links)

    candidates = shortlist(units, config["perfis"])
    queue = read("Conflitos e pendências - Lote 008.json")["pares"]
    waiting = {(r["necessidade_id"], r["conteudo_id"]) for r in queue}
    covered = {(r["necessidade_id"], r["conteudo_id"]) for r in links.values()}
    assert not waiting & covered and waiting | covered == candidates.keys()
    assert all((r["motivo_revisao"] == "restrito_e_limitado_a_vitrine") ==
               (units[r["conteudo_id"]]["natureza_editorial"] == "ficha_premium") for r in queue)
    assert Counter(r["estado"] for r in units.values())["sem_evidencia_suficiente"] == 8303
    assert len([p for p in VAULT.iterdir() if p.is_dir() and re.match(r"\d\d - ", p.name)]) == 18

    notes = {p.stem: p for p in VAULT.rglob("*.md")}
    wikilinks = 0
    for note in notes.values():
        content = note.read_text()
        if content.startswith("---\n") and note.stem in {MAP, INDEX}:
            assert yaml.safe_load(content.split("---\n", 2)[1])["lote"] == "008"
        if note.stem not in {MAP, INDEX} and "Lote 008" not in content:
            continue
        for token in re.findall(r"\[\[([^\]]+)\]\]", content):
            target, _, heading = token.replace("\\|", "|").split("|", 1)[0].partition("#")
            target_note = (VAULT / (target + ".md")) if "/" in target else notes.get(target)
            assert target_note and target_note.is_file(), (note, token)
            if heading:
                assert any(line.lstrip("# ").strip() == heading for line in target_note.read_text().splitlines() if line.startswith("#")), token
            wikilinks += 1
    assert "[[Mapa de aplicações do conhecimento — Lote 008]]" in (VAULT / "15 - Mapas de Conhecimento" / "15 - Mapas de Conhecimento.md").read_text()
    return {"estado": "testes_estruturais_aprovados", "necessidades": len(catalog), "historicas": len(historical),
            "facetas": len(facets), "vinculos": len(links), "pares_tema": len(topics), "pendencias": len(queue),
            "nos": len(nodes), "arestas": len(edges), "wikilinks_conferidos": wikilinks,
            "validacao_semantica_humana": "pendente"}


def main():
    result = verify()
    snapshot = Path("/tmp/acervo-preservacao-lote-008.json")
    checkpoint = ROOT / "Checkpoints - Lote 008.json"
    if checkpoint.exists():
        expected = read(checkpoint.name)["sha256_baseline"]
    elif snapshot.exists():
        expected = json.loads(snapshot.read_text())
    else:
        raise FileNotFoundError("O snapshot da baseline é necessário para fechar o checkpoint.")
    for relative, digest in expected.items():
        assert sha256((ROOT.parent / relative).read_bytes()).hexdigest() == digest, relative
    result["arquivos_baseline_verificados_por_sha256"] = len(expected)
    write_new("Testes de integridade - Lote 008.json", result)
    data = {
        "lote": "008", "data": "2026-12-01", "estado": "entregue_com_curadoria_pendente", "baseline": "Checkpoints - Lote 007.json",
        "totais": read("Indicadores de cobertura - Lote 008.json"), "sha256_baseline": expected,
        "arquivos": [
            "Catálogo de necessidades humanas - Lote 008.json", "Registro de objetivos e problemas - Lote 008.json",
            "Registro de competências e contextos - Lote 008.json", "Matriz necessidade-tema - Lote 008.jsonl",
            "Matriz necessidade-conteúdo - Lote 008.jsonl", "Índices de conteúdos por necessidade - Lote 008.json",
            "Knowledge Graph lógico - Lote 008.json", "Evidências e justificativas - Lote 008.json",
            "Conflitos e pendências - Lote 008.json", "Indicadores de cobertura - Lote 008.json",
            "Testes de integridade - Lote 008.json", CURATION],
        "scripts": ["montar_lote_008.py", "navegar_lote_008.py", "verificar_lote_008.py"],
        "notas_obsidian": [f"15 - Mapas de Conhecimento/{MAP}.md", f"13 - Necessidades e Objetivos/{INDEX}.md"],
        "retomada": {"entrada_matriz": MATRIX, "método": "Executar os três scripts em ordem. Saídas idênticas são preservadas.",
                     "fonte_revisao": "Conflitos e pendências - Lote 008.json"},
        "premium": "checkpoint_anterior_preservado_exploracao_na_V3",
        "youtube": "checkpoint_anterior_preservado_inventario_na_V3",
        "lote_010": "adiado_para_depois_da_V3",
        "proxima_operacao": NEXT
    }
    assert all((ROOT / name).is_file() for name in data["arquivos"] + data["scripts"])
    assert all((VAULT / name).is_file() for name in data["notas_obsidian"])
    write_new(checkpoint.name, data)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
