"""Consolida as revisões documentais sem alterar o vocabulário congelado."""

from collections import Counter, defaultdict
import hashlib
import json

from coletar_lote_002 import ROOT, write_new
from consolidar_correlacoes import normalized, read
from resolver_grafo_006 import digest


def main():
    freeze=read("Congelamento da reserva - Lote 006.json")
    for name, expected in freeze["sha256"].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
    vocab=read("Vocabulário revisado - Lote 006.json")
    concepts=read("Registro de conceitos e formulações - Lote 006.json")["registros"]
    attribution={c["id"]:c["estado_atribuicao"] for c in concepts}
    for term in vocab["termos"]:
        if term["id"] in attribution:
            term["estado_atribuicao"]=attribution[term["id"]]
            term["fonte_atribuicao"]="Registro de conceitos e formulações - Lote 006.json"
    vocab["campos_de_atribuicao_atualizados_sem_mudar_regras_congeladas"]=True
    assert len({x["id"] for x in vocab["termos"]})==131
    write_new("Vocabulário operacional - Lote 006.json",vocab)
    with (ROOT/"Vocabulário operacional - Lote 006.jsonl").open("x",encoding="utf-8") as f:
        f.writelines(json.dumps(t,ensure_ascii=False)+"\n" for t in vocab["termos"])

    matrix=read("Matriz de classificação atualizada - Lote 006.json")
    reserve=read("Avaliação da reserva - Lote 006.json")
    hold={r["id"]:r for r in reserve["itens"]}
    corrections=[]
    for item in matrix["itens"]:
        if item["tag_ids_originais"] or item["categorias_originais_ids"] or item["assuntos_originais_ids"] or item.get("feed"):
            levels=item["evidencia_operacional"]["niveis"]
            if "E2" not in levels:
                levels.append("E2")
                levels.sort()
                corrections.append(item["id"])
            if item["id"] in hold:
                hold[item["id"]]["evidencia_niveis"]=list(levels)
                item["avaliacao_reserva_006"]["evidencia_niveis"]=list(levels)
            if item.get("reavaliacao_006"):
                item["reavaliacao_006"]["evidencia_niveis"]=list(levels)
    matrix["ajuste_de_inventario_e2"]=corrections
    reserve["ajuste_de_inventario_e2"]="Nível E2 registra os metadados disponíveis por ficha. Rótulos e regras congelados preservados."
    write_new("Matriz de classificação final - Lote 006.json",matrix)
    write_new("Avaliação da reserva final - Lote 006.json",reserve)

    graph=read("Knowledge Graph lógico revisado - Lote 006.json")
    initial=read("Grafo lógico - Lote 005.json")
    nodes={r["id"]:r for r in graph["nos"]}
    triples={(e["origem_id"],e["destino_id"],e["tipo"]) for e in graph["relacoes"]}
    def node(key,kind,label,source):
        nodes.setdefault(key,{"id":key,"tipo":kind,"rotulo":label,"fonte":source})
    def edge(a,b,kind,evidence,method,level,state="papel_documentado_no_registro"):
        token=a,b,kind
        if token in triples:
            return
        triples.add(token)
        assert a in nodes and b in nodes
        graph["relacoes"].append({"id":"aresta-"+digest("|".join(token)),"origem_id":a,"destino_id":b,"tipo":kind,
            "familia":"factual_editorial","evidencia":evidence,"metodo":method,"confianca":"alta_documental","versao":"006.2",
            "procedencia":"Papéis editoriais documentados - Lote 006.json" if level=="E3" else "Registro de conceitos e formulações - Lote 006.json",
            "nivel_evidencia":level,"validacao_estrutural":"ok","estado_validacao_semantica":state})
    directory=read("Diretório LíderCast - Lote 006.json")
    feeds={r["episodio_id"]:r for r in directory["episodios"]}
    editorial=read("Papéis editoriais documentados - Lote 006.json")["itens"]
    wp={r["id"]:r for n in (1,2) for r in read(f"WordPress - Lote {n:03}.json")["itens"]}
    links=defaultdict(list)
    for name in ("Correspondências confirmadas.json","Correspondências confirmadas - Lote 002.json"):
        for r in read(name):
            if r["tipo"]=="mesma_obra" and r["status"]=="verificado" and r["destino_id"] in feeds:
                links[r["origem_id"]].append(r["destino_id"])
    bridged=0
    for r in editorial:
        src=r["origem_id"]
        target="participante-wp-"+digest(src+"|"+normalized(r["nome"]))
        node(src,"wordpress",wp[src]["titulo_original"],r["url"])
        node(target,"participante_documentado_por_registro",r["nome"],r["url"])
        edge(src,target,"convidado_documentado",r,"descricao_do_portal","E3")
        for ep in links[src]:
            eligible=[q for q in feeds[ep]["participacoes"] if q["chave_lexical"]==normalized(r["nome"])
                      and q["estado"]!="conflito_sem_resolucao"]
            if len(eligible)==1:
                q=eligible[0]
                q["estado"]="confirmado_em_descricao_editorial_equivalente"
                q["entidade_id_confirmada"]=target
                q["evidencia"].append({"url":r["url"],"nivel":"E3","localizador":r["localizador"]})
                edge(ep,target,"convidado_documentado",r,"descricao_e_equivalencia_editorial_previamente_verificada","E3")
                bridged+=1
    credits=[
       ("pessoa-ref-taleb-006","Nassim Nicholas Taleb","tema-003","autor_do_livro_referenciado"),
       ("pessoa-ref-kanitz-006","Stephen Kanitz","termo-wp-402","fonte_creditada_pelo_autor"),
       ("pessoa-ref-possendoro-006","Alexandre Possendoro","referencia-eticometro","proposta_creditada"),
    ]
    for person,name,concept,relation in credits:
        record=next(x for x in concepts if x["id"]==concept)
        e=record["evidencias"][0]
        node(person,"pessoa_creditada_no_registro",name,e["url"])
        edge(concept,person,relation,e,"atribuicao_documental_contextual","E4","credito_documentado_sem_prova_de_precedencia")
    graph["versao"]="006.2"
    graph["nos"]=list(nodes.values())
    graph["politica_inversas"]={"broader":"narrower","narrower":"broader","related":"related","outros":"Arestas direcionadas, sem inversa materializada."}
    write_new("Diretório LíderCast revisado - Lote 006.json",directory)
    occurrences=[q for r in directory["episodios"] for q in r["participacoes"]]
    expanded=read("Registro ampliado de entidades - Lote 006.json")
    expanded["evidencias_editoriais_novas"]=editorial
    expanded["confirmacoes_rss_por_equivalencia_novas"]=bridged
    expanded["creditos_intelectuais"]=[{"pessoa_id":p,"rotulo":label,"conceito":c,"relacao":r} for p,label,c,r in credits]
    expanded["diretorio_atual"]="Diretório LíderCast revisado - Lote 006.json"
    write_new("Registro de entidades final - Lote 006.json",expanded)
    write_new("Knowledge Graph lógico - Lote 006.json",graph)
    assert {r["id"] for r in initial["nos"]}<=nodes.keys()
    assert {(e["origem_id"],e["destino_id"],e["tipo"]) for e in initial["relacoes"]}<=triples
    assert len({e["id"] for e in graph["relacoes"]})==len(triples)==len(graph["relacoes"])
    assert all(e["evidencia"] and e["metodo"] and e["procedencia"] and e["nivel_evidencia"] and e["versao"]
               and e["origem_id"] in nodes and e["destino_id"] in nodes for e in graph["relacoes"])
    for a,b,kind in triples:
        inverse=graph["politica_inversas"].get(kind)
        if inverse: assert (b,a,inverse) in triples
    assert len(hold)==47 and set(hold)==set(freeze["regras"]["reserva_original"])
    assert len(occurrences)==443 and len({r["guid"] for r in directory["episodios"]})==465
    assert len({r["id"] for r in occurrences})==len(occurrences)
    assert len([r for r in directory["episodios"] if r["numero"]==433 and r["estado"]=="conflito_aberto"])==1
    orphans=sorted(nodes.keys()-{q for a,b,_ in triples for q in (a,b)})
    counts={"nos":len(nodes),"arestas":len(triples),"orfaos":len(orphans),"papeis_novos_no_portal":len(editorial),
           "papeis_rss_corroborados":sum(r["estado"].startswith("confirmado_") for r in occurrences),
           "episodios_lidercast":465,"participacoes":len(occurrences),"ajustes_inventario_e2":len(corrections)}
    write_new("Verificação estruturada - Lote 006.json",{"resultado":"passou","contagens":counts,
          "premissas":["Estruturas de origem preservadas","IDs únicos e direções matriciais auditados","Reserva congelada",
             "Função e identidade global avaliadas separadamente"],"ids_orfaos_preservados":orphans,
          "limite":"Órfãos legítimos incluem fichas sem relação candidata e entidades sem desambiguação. Não há validação humana geral."})
    print(json.dumps(counts,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
