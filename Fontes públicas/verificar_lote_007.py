"""Confere matriz, evidências, grafo, retomada e navegação local do Lote 007."""

from collections import Counter
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit

import yaml

from classificar_lote_007 import AREAS, MACROS, OUT, PILOT, ROOT, TERMS, ancestry, corpus
from consolidar_correlacoes import read


def main():
    state = read("Processamento e equivalências - Lote 007.json")
    blocks = state["processamento"]["blocos"]
    matrix = ROOT / "Matriz semântica em escala - Lote 007.jsonl"
    raw = matrix.read_bytes()
    cursor = 0
    for block in blocks:
        prefix = OUT / f"bloco-{block['bloco']:03}"
        data = prefix.with_suffix(".jsonl").read_bytes()
        assert sha256(data).hexdigest() == block["sha256_jsonl"]
        assert raw[cursor:cursor + len(data)] == data
        assert json.loads(prefix.with_suffix(".checkpoint.json").read_text()) == block
        ids = [json.loads(line)["id"] for line in data.splitlines()]
        assert (len(ids), ids[0], ids[-1]) == (block["processados"], block["primeiro"], block["ultimo"])
        cursor += len(data)
    assert cursor == len(raw)
    assert [b["proximo"] for b in blocks] == [b["primeiro"] for b in blocks[1:]] + [None]

    rows = [json.loads(line) for line in raw.splitlines()]
    by_id = {row["id"]: row for row in rows}
    originals, _ = corpus()
    manifestation_owner = {}
    historical = {}
    video_links = set()
    levels = {f"E{n}" for n in range(8)}
    counter = Counter()
    for row in rows:
        local_ids = {item["id"] for item in row["manifestacoes"]}
        assert row["id"] in local_ids and len(local_ids) == row["quantidade_manifestacoes"]
        assert local_ids.isdisjoint(manifestation_owner)
        manifestation_owner.update(dict.fromkeys(local_ids, row["id"]))
        assert row["curadoria_semantica"] == "pendente" and row["classificacao_original_preservada"]
        for manifest in row["manifestacoes"]:
            source = originals[manifest["id"]]
            assert manifest["titulo_original"] == source["titulo"] and manifest["url"] == source["url"]
            assert manifest["taxonomia_original"] == source.get("taxonomia_original", {})
            if manifest.get("fonte_documental"):
                assert manifest["fonte_documental"] == source["fonte_documental"]
                assert (ROOT.parent / manifest["fonte_documental"]).is_file()
                counter["referencias_documentais_locais"] += 1
            if manifest["url"]:
                url = urlsplit(manifest["url"])
                assert url.scheme in {"http", "https"} and url.hostname, manifest["id"]
        selected = {term["termo_id"] for term in row["termos_candidatos"]}
        assert selected <= TERMS.keys() and len(selected) == len(row["termos_candidatos"])
        assert row["tema_principal_candidato"] in selected | {None}
        parents = set().union(*(ancestry(term_id) for term_id in selected))
        assert set(row["areas_candidatas"]) == parents & AREAS
        assert set(row["macrocategorias_candidatas"]) == parents & MACROS
        assert set(row["niveis_evidencia"]) <= levels
        for term in row["termos_candidatos"]:
            assert term["estado"] == "candidata" and term["evidencias"]
            for evidence in term["evidencias"]:
                assert evidence["registro_id"] in local_ids
                assert evidence["nivel"] in levels | {"histórico"}
        if row["natureza_editorial"] == "referencia_audiovisual":
            assert row["afiliacao_canal"] == "desconhecida"
            assert video_links.isdisjoint(row["referencias_audiovisuais_ids"])
            video_links.update(row["referencias_audiovisuais_ids"])
        historical.update(row["historico_piloto"])
        counter[row["estado"]] += 1
        counter["principais"] += bool(row["tema_principal_candidato"])
        counter["ambiguidades"] += bool(row["ambiguidades"])
    assert len(by_id) == len(rows) and set(manifestation_owner) == set(originals)
    assert historical.keys() == PILOT.keys()
    for key, prior in historical.items():
        assert (prior["particao"], prior["estado"]) == (PILOT[key]["particao"], PILOT[key]["validacao_semantica"])
    assert sum(prior["particao"] == "reserva" for prior in historical.values()) == 47
    assert len(TERMS) == 131 and len(AREAS) == 5 and len(MACROS) == 10
    av = read("Inventário audiovisual consolidado - Lote 003.json")
    original_links = {link["id"] for link in av["referencias"]}
    assert len(original_links) == 5406
    assert video_links == {link["id"] for link in av["referencias"] if link.get("youtube_video_id")}
    assert video_links == {link for video in av["videos"] for link in video["referencias_ids"]}
    dashboard = read("Indicadores de cobertura - Lote 007.json")
    assert dashboard["processamento"]["temas_candidatos"] == counter["candidata"]
    assert dashboard["processamento"]["tema_principal_candidato"] == counter["principais"]
    assert dashboard["processamento"]["sem_evidencia_suficiente"] == counter["sem_evidencia_suficiente"]

    conflict_ids = ["wp-cb-95380", "rss-lc-0af27692-cb22-42b9-814e-b4e30124067a"]
    owners = {manifestation_owner[key] for key in conflict_ids}
    assert len(owners) == 2
    assert all("divergencia_editorial_preservada" in by_id[key]["ambiguidades"] for key in owners)
    for link in state["unioes"]:
        assert manifestation_owner[link["a"]] == manifestation_owner[link["b"]]

    previous = read("Knowledge Graph lógico - Lote 006.json")
    graph = read("Knowledge Graph lógico - Lote 007.json")
    edges = graph["relacoes"]
    nodes = {node["id"]: node for node in graph["nos"]}
    assert len(nodes) == len(graph["nos"])
    assert len(edges) == len({edge["id"] for edge in edges})
    assert all(nodes[node["id"]] == node for node in previous["nos"])
    assert previous["relacoes"] == edges[:len(previous["relacoes"])]
    assert graph["politica_inversas"] == previous["politica_inversas"]
    assert all(edge["origem_id"] in nodes and edge["destino_id"] in nodes for edge in edges)
    for edge in edges[len(previous["relacoes"]):]:
        assert edge["evidencia"] and edge["validacao_estrutural"] == "ok"
        assert edge["nivel_evidencia"] in levels | {None}
        if edge["tipo"] == "aborda_candidato":
            assert edge["familia"] == "inferida" and edge["estado_validacao_semantica"] == "candidata"
            row = by_id[edge["origem_id"]]
            term = next(term for term in row["termos_candidatos"] if term["termo_id"] == edge["destino_id"])
            assert term["evidencias"] == edge["evidencia"]

    index = read("Índices semânticos - Lote 007.json")
    for dimension, field in (("areas", "areas_candidatas"), ("macrocategorias", "macrocategorias_candidatas"),
                             ("programas", "programas_observados")):
        assert {(axis, key) for axis, ids in index[dimension].items() for key in ids} == {
            (axis, row["id"]) for row in rows for axis in row[field]}
    assert {(term, key) for term, ids in index["temas_e_termos"].items() for key in ids} == {
        (term["termo_id"], row["id"]) for row in rows for term in row["termos_candidatos"]}
    assert {(term, key) for term, ids in index["principais"].items() for key in ids} == {
        (row["tema_principal_candidato"], row["id"]) for row in rows if row["tema_principal_candidato"]}

    vault = ROOT.parent / "Luciano Pires — Knowledge Vault"
    files = list(vault.rglob("*.md"))
    links = {path.stem for path in files} | {path.relative_to(vault).with_suffix("").as_posix() for path in files}
    checked = 0
    for path in files:
        content = path.read_text()
        if "Lote 007" not in content:
            continue
        if content.startswith("---\n"):
            assert isinstance(yaml.safe_load(content.split("---\n", 2)[1]), dict), path
        for target in re.findall(r"\[\[([^\]\|#]+)(?:[^\]]*)\]\]", content):
            assert target in links, (path, target)
            checked += 1
    assert checked
    result = {
        "resultado": "aprovado_em_testes_estruturais",
        "blocos_verificados": len(blocks), "unidades": len(rows), "manifestacoes": len(manifestation_owner),
        "piloto_preservado": len(historical), "reserva_preservada": 47,
        "lidercast_433": "versoes_separadas_e_marcadas",
        "referencias_audiovisuais_no_inventario_original": len(original_links),
        "referencias_a_ids_de_video_na_matriz": len(video_links),
        "referencias_a_outras_superficies_no_inventario_original": len(original_links - video_links),
        "referencias_documentais_locais": counter["referencias_documentais_locais"],
        "nos": len(nodes), "arestas": len(edges), "wikilinks_conferidos": checked,
        "classificacao_semantica_humana": "pendente"
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
