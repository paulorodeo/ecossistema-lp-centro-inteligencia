"""Confere integridade, cobertura e isolamento da reserva do piloto."""

import json
import re
from urllib.parse import urlsplit

import yaml

from coletar_lote_002 import ROOT, write_new
from consolidar_correlacoes import read
from montar_lote_005 import roots_and_checks


def main():
    current=read("Matriz de classificação revisada - Lote 005.json")["itens"]
    baseline={r["id"]:r for r in read("Matriz de classificação - Lote 005.json")["itens"]}
    old_terms=read("Vocabulário controlado - Lote 004.json")["termos"]
    terms=read("Vocabulário ampliado - Lote 005.json")["termos"]
    roundtrip=[json.loads(line) for line in (ROOT/"Vocabulário ampliado - Lote 005.jsonl").read_text().splitlines()]
    assert terms==roundtrip
    term_ids={r["id"] for r in terms}
    assert len(term_ids)==len(terms) and {r["id"] for r in old_terms}<=term_ids
    tax=read("Taxonomia Semântica V1.1 - Lote 005.json")
    assurance=roots_and_checks(tax,terms)
    assert not assurance["erros"] and not assurance["conflitos_broader_related"]
    assert all(t.get("superiores") or t.get("justificativa_sem_superior") for t in terms)
    ids={r["id"] for r in current}
    assert len(ids)==len(current)==len({r["chave_de_diversidade"] for r in current})
    assert ids==baseline.keys()
    reserved={r["id"] for r in current if r["particao"]=="reserva"}
    dev=[r for r in current if r["particao"]=="desenvolvimento"]
    for row in current:
        assert urlsplit(row["url"]).scheme in {"http","https"}
        assert row["validacao_estrutural"]=="ok" and row["aprovacao_metodologica"]
        base=baseline[row["id"]]
        if row["id"] in reserved:
            assert not row["termos"] and row["validacao_semantica"]=="reservada_nao_avaliada"
            assert row["tema_principal_candidato"] is None
        else:
            assert row["tema_principal_candidato"] == base["tema_principal_candidato"]
            assert {t["id"] for t in base["termos"]}<={t["id"] for t in row["termos"]}<=term_ids
            assert row["validacao_semantica"] in {"provisoria","sem_evidencia_suficiente"}
    for term in terms:
        for evidence in term["evidencias"]:
            assert not reserved.intersection(evidence.get("post_ids_fora_reserva",[]))
    audit=read("Testes de integridade - Lote 005.json")
    assert len({r["id"] for r in audit["validacao_18_fichas"]})==18
    assert audit["lote004"]["conflitos_broader_related"]==[["tema-001","conceito-001"]]
    graph=read("Grafo lógico - Lote 005.json")
    node_ids={r["id"] for r in graph["nos"]}
    assert len(graph["nos"])==len(node_ids)
    triples={(e["origem_id"],e["destino_id"],e["tipo"]) for e in graph["relacoes"]}
    assert len(triples)==len(graph["relacoes"])
    for a,b,kind in triples:
        assert {a,b}<=node_ids
        opposite={"broader":"narrower","narrower":"broader","related":"related"}.get(kind)
        if opposite:
            assert (b,a,opposite) in triples
        if a in reserved:
            assert kind not in {"aborda_candidato","aplicacao_candidata"}
    for f in ROOT.glob("*Lote 005.json"):
        json.loads(f.read_text())
    vault=ROOT.parent/"Luciano Pires — Knowledge Vault"
    assert sum(d.is_dir() for d in vault.iterdir())==18
    notes=list(vault.rglob("*.md"))
    targets={n.stem for n in notes}|{str(n.relative_to(vault).with_suffix("")) for n in notes}
    for note in notes:
        text=note.read_text()
        if text.startswith("---\n"):
            assert isinstance(yaml.safe_load(text.split("---\n",2)[1]),dict)
        for link in re.findall(r"\[\[([^\]]+)\]\]",text):
            assert link.split("|",1)[0].rstrip(chr(92)) in targets,(note,link)
    results={"resultado":"aprovado_estruturalmente","fichas_anteriores_revisadas":18,"fichas_desenv":len(dev),
             "reserva_sem_rotulos":len(reserved),"obrigacoes":{"ids_preservados":True,"sem_ciclos":True,"reciprocidade":True,
             "sobreposicao_broader_related_removida":True,"json_jsonl_iguais":True,"vinculos_grafo_validados":True,
             "sem_superior_justificados":True,"yaml_e_wikilinks_validos":True,"areas_obsidian":18,"notas_verificadas":len(notes)},
             "estabilidade_estrutural":{"temas_principais_conservados_apos_descricao":True,
             "rotulos_candidatos_anteriores_conservados":True,"interpretacao":"Esta checagem mede conservação do processo, não acurácia semântica."}}
    write_new("Verificação final - Lote 005.json",results)
    print(json.dumps(results,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
