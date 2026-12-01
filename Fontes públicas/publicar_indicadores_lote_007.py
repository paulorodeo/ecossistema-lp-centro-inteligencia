"""Gera matriz unificada, índices e projeção local do grafo. Não publica externamente."""

from collections import Counter, defaultdict
import hashlib
import json
from os import link
import shutil
from tempfile import NamedTemporaryFile

from classificar_lote_007 import CFG, MODEL, OUT, TERMS, AREAS, MACROS
from coletar_lote_002 import ROOT
from consolidar_correlacoes import read

PILOT_EVIDENCE = {
    "titulo": "E1",
    "metadados_editoriais": "E2",
    "categoria_oficial_da_palestra": "E2",
    "descricao": "E3",
}

def publish_file(name, writer):
    destination = ROOT / name
    with NamedTemporaryFile(dir=ROOT) as stream:
        writer(stream)
        stream.flush()
        if destination.exists():
            stream.seek(0)
            if destination.read_bytes() != stream.read():
                raise ValueError(f"Saída já existente com dados diferentes: {name}")
            return
        link(stream.name, destination)


def write_new(name, data):
    payload = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    publish_file(name, lambda stream: stream.write(payload))


def main():
    processing=read("Processamento e equivalências - Lote 007.json")
    state=processing["processamento"]
    names=[OUT/f"bloco-{m['bloco']:03}.jsonl" for m in state["blocos"]]
    combined=ROOT/"Matriz semântica em escala - Lote 007.jsonl"
    def assemble(out):
        for path,block in zip(names,state["blocos"]):
            assert hashlib.sha256(path.read_bytes()).hexdigest()==block["sha256_jsonl"]
            with path.open("rb") as part:
                shutil.copyfileobj(part,out)
    publish_file(combined.name, assemble)
    with combined.open(encoding="utf-8") as stream:
        rows=[json.loads(line) for line in stream]
    assert state["unidades_totais"]==len(rows)==len({r["id"] for r in rows})
    original_ids={m["id"] for r in rows for m in r["manifestacoes"]}
    assert state["manifestacoes_totais"]==len(original_ids)==sum(len(r["manifestacoes"]) for r in rows)
    by={"areas":defaultdict(list),"macrocategorias":defaultdict(list),"temas_e_termos":defaultdict(list),
        "principais":defaultdict(list),"programas":defaultdict(list)}
    source=defaultdict(Counter)
    levels=Counter()
    manifest_levels=Counter()
    queue=[]
    for r in rows:
        key=r["id"]
        for k,keys in (("areas",r["areas_candidatas"]),("macrocategorias",r["macrocategorias_candidatas"]),
                       ("temas_e_termos",[t["termo_id"] for t in r["termos_candidatos"]]),
                       ("principais",[r["tema_principal_candidato"]] if r["tema_principal_candidato"] else []),
                       ("programas",r["programas_observados"])):
            for t in keys:
                by[k][t].append(key)
        c=source[r["natureza_editorial"]]
        c["unidades"]+=1
        c[r["estado"]]+=1
        c["principal_candidato"]+=bool(r["tema_principal_candidato"])
        for x in r["niveis_evidencia"]:
            levels[x]+=1
        if r["estado"]=="sem_evidencia_suficiente" or r["ambiguidades"]:
            queue.append({"id":key,"natureza":r["natureza_editorial"],"estado":r["estado"],"niveis":r["niveis_evidencia"],
                          "motivos":r["ambiguidades"] or ["evidencia_tematica_insuficiente"],
                          "proxima":"Confirmar afiliação e metadados quando houver API" if r["natureza_editorial"]=="referencia_audiovisual"
                          else "Aguardar fonte ou revisão contextual. Não promover a classificação."})
        for m in r["manifestacoes"]:
            manifest_levels[m["natureza_editorial"]]+=1
    assert set(by["areas"])<=AREAS and set(by["macrocategorias"])<=MACROS and set(by["temas_e_termos"])<=TERMS.keys()
    write_new("Índices semânticos - Lote 007.json",{"regra":"IDs apontam para as unidades da matriz. Áreas e temas são candidatos.",**by})
    write_new("Propostas de termos - Lote 007.json",{"estado":"fila_sem_admissao_automatica","itens":CFG["propostas"]})
    assert all(x["registro_id"] in original_ids for x in CFG["propostas"])
    write_new("Ambiguidades e pendências - Lote 007.json",{"fila":queue,"conflitos_herdados":"Matriz de conflitos - Lote 003.json",
              "limites":"YouTube e Premium com checkpoints preservados. Nenhum estado semântico foi promovido a verificado."})

    parent=read("Knowledge Graph lógico - Lote 006.json")
    nodes={r["id"]:r for r in parent["nos"]}
    edges=list(parent["relacoes"])
    triples={(e["origem_id"],e["destino_id"],e["tipo"]) for e in edges}
    earlier=len(edges)
    origin={}
    for row in rows:
        for m in row["manifestacoes"]: origin[m["id"]]=m

    def ensure(key):
        r=origin[key]
        nodes.setdefault(key,{"id":key,"tipo":r["natureza_editorial"],"rotulo":r["titulo_original"] or key,
                              "fonte":r["url"],"origem_projecao":"matriz_semantica_lote_007"})

    def edge(a,b,kind,family,state,confidence,evidence,method,level):
        key=a,b,kind
        if key in triples: return
        assert a in nodes and b in nodes and a!=b and evidence
        triples.add(key)
        edges.append({"id":"aresta-"+hashlib.sha256("|".join(key).encode()).hexdigest()[:24],
            "origem_id":a,"destino_id":b,"tipo":kind,"familia":family,
            "evidencia":evidence,"metodo":method,"confianca":confidence,"versao":MODEL,
            "procedencia":"Matriz semântica em escala - Lote 007.jsonl",
            "nivel_evidencia":level,"validacao_estrutural":"ok","estado_validacao_semantica":state})
    for row in rows:
        key=row["id"]
        if row["termos_candidatos"]:
            ensure(key)
        for term in row["termos_candidatos"]:
            levels_term = {e["nivel"] for e in term["evidencias"] if e["nivel"] != "histórico"}
            levels_term.update(
                PILOT_EVIDENCE[basis]
                for e in term["evidencias"] if e["nivel"] == "histórico"
                for basis in e["origem"] if basis in PILOT_EVIDENCE
            )
            edge(key,term["termo_id"],"aborda_candidato","inferida","candidata",
                 term["confianca"],term["evidencias"],"classificacao_contextual_incremental_007",
                 max(levels_term, default=None))
    for u in processing["unioes"]:
        ensure(u["a"])
        ensure(u["b"])
        edge(u["a"],u["b"],"mesma_unidade_editorial_no_indice","editorial",
             "equivalencia_editorial_verificada" if u["metodo"].startswith("equivalencia") else "concordancia_de_manifestacao_documentada",
             "alta_documental",u,u["metodo"],"E2")
    assert len(edges)==len(triples)==len({e["id"] for e in edges})
    assert edges[:earlier]==parent["relacoes"]
    write_new("Knowledge Graph lógico - Lote 007.json",
              {"versao":MODEL,"nos":list(nodes.values()),"relacoes":edges,"politica_inversas":parent["politica_inversas"],
               "regra":"As classificações novas são candidatas. As equivalências de fonte mantêm sua evidência documental."})
    dashboard={"processamento":state["totais"],"unidades_por_natureza":{k:dict(v) for k,v in sorted(source.items())},
               "manifestacoes_por_fonte":manifest_levels,
               "distribuicao_evidencia_por_nivel_nao_exclusivo":dict(sorted(levels.items())),
               "grafo":{"nos":len(nodes),"arestas":len(edges),"novas_arestas":len(edges)-earlier,
                        "novas_temas":sum(e["tipo"]=="aborda_candidato" for e in edges[earlier:])},
               "pendencias":len(queue),"equivalencias_historicas_preservadas":True,
               "classificacao_humana":"não iniciada neste lote; cobertura não é estimativa de acurácia"}
    write_new("Indicadores de cobertura - Lote 007.json",dashboard)
    print(json.dumps(dashboard,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
