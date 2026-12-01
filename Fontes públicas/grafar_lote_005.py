"""Exporta o grafo lógico e os indicadores de cobertura, sem serviços externos."""

from collections import Counter, defaultdict, deque
import json
import re

from coletar_lote_002 import write_new
from consolidar_correlacoes import normalized, read
from montar_lote_005 import WP, LINK, TAGS


def main():
    tax=read("Taxonomia Semântica V1.1 - Lote 005.json")
    terms=read("Vocabulário ampliado - Lote 005.json")["termos"]
    pilot=read("Matriz de classificação revisada - Lote 005.json")
    concepts=read("Registro de conceitos e metodologias - Lote 005.json")["registros"]
    needs=read("Necessidades humanas - Lote 005.json")
    earlier=read("Mapa de necessidades - Lote 004.json")
    entity=read("Registro inicial de entidades - Lote 003.json")
    delta=read("Registro ampliado de entidades - Lote 004.json")["adendos"]
    books=read("Inventário bibliográfico - Lote 003.json")
    previous_conflict=read("Matriz de conflitos - Lote 003.json")
    nodes={}
    edges=[]

    def node(ident,kind,label,source=None):
        if ident not in nodes:
            nodes[ident]={"id":ident,"tipo":kind,"rotulo":label,"fonte":source}
        elif source and not nodes[ident]["fonte"]:
            nodes[ident]["fonte"]=source

    def edge(a,b,kind,st,evidence):
        assert a in nodes and b in nodes,(a,b,kind)
        edges.append({"origem_id":a,"destino_id":b,"tipo":kind,"estado":st,"evidencia":evidence})

    for family,group in (("area",tax["areas"]),("macrocategoria",tax["macrocategorias"]),("termo",terms)):
        for r in group:
            node(r["id"],r.get("tipo",family),r.get("nome") or r.get("preferencial"),r.get("fontes"))
    for row in pilot["itens"]:
        node(row["id"],row["formato"],row["titulo_original"],row["url"])
    for r in entity["confirmadas"]:
        node(r["id"],r["tipo"],r["nome"],r["fonte"])
    for r in entity["candidatas"]:
        node(r["id"],"candidato_"+r["tipo_candidato"],r["ocorrencias"][0]["rotulo_original"])
    for r in delta:
        node(r["id"],r.get("tipo","entidade"),r["nome"],r["fonte"])
    for r in concepts:
        node(r["id"],r["tipo"],r["nome"],[e["url"] for e in r["evidencias"]])
    for r in books["obras"]:
        node(r["id"],"obra",r["titulo"],r["fonte"])
    for r in books["edicoes_por_isbn"]:
        node(r["id"],"edicao",r["isbn13"],r["fonte"])
    for r in books["ofertas"]:
        node(r["id"],"oferta",r["titulo_original"],r["url"])
    for k in needs["preserva_12_ids"]:
        node(k,"necessidade",k,"Mapa de necessidades - Lote 004.json")
    for r in earlier["vinculos"]:
        if r["rotulo"]:
            nodes[r["necessidade_id"]]["rotulo"]=r["rotulo"]
    for r in needs["novas_propostas"]:
        node(r["id"],"necessidade_candidata",r["rotulo"],r["fonte"])
    for r in tax["macrocategorias"]+terms:
        for p in r.get("superiores",[]):
            edge(r["id"],p,"broader","candidato","hierarquia V1.1")
            edge(p,r["id"],"narrower","candidato","hierarquia V1.1")
    for r in tax["associacoes"]:
        a,b=r["origem"],r["destino"]
        edge(a,b,"related","candidato",r["evidencia"])
        edge(b,a,"related","candidato",r["evidencia"])
    for row in pilot["itens"]:
        for t in row["termos"]:
            edge(row["id"],t["id"],"aborda_candidato","provisorio",{"url":row["url"],"base":t["base"],"tags":t["tags"]})
        for ident in row["necessidades_candidatas"]:
            edge(row["id"],ident,"aplicacao_candidata","pendente",row["url"])
    for r in delta:
        if r["registro_id"] in nodes:
            role=r["papel"]
            edge(r["registro_id"],r["id"],"entrevista" if role=="convidado" else "menciona",
                 "documentado_no_registro",r["fonte"])
    for r in concepts:
        for e in r["evidencias"]:
            if e["registro_id"] in nodes:
                edge(e["registro_id"],r["id"],"documenta_uso_ou_atribuicao","documentado_no_registro",e)
    for r in books["edicoes_por_isbn"]:
        edge(r["obra_id"],r["id"],"possui_edicao","isbn_e_obra_documentados",r["fonte"])
    for r in books["ofertas"]:
        if r["obra_referenciada_id"]:
            edge(r["obra_referenciada_id"],r["id"],"possui_oferta","obra_referenciada_na_oferta",r["url"])
    assert len(edges)==len({(r["origem_id"],r["destino_id"],r["tipo"]) for r in edges})
    write_new("Grafo lógico - Lote 005.json",{"versao":"0.1","nos":list(nodes.values()),"relacoes":edges,
              "regra":"Inventário lógico. Evidência por relação. Apenas arestas com tipo e estado explícitos."})
    write_new("Matriz de relações semânticas - Lote 005.json",{"tipos":dict(Counter(x["tipo"] for x in edges)),"relacoes":edges})
    lexical_analysis=[]
    periods={10:"Café Brasil",31:"LíderCast",36:"Cafezinho",4948:"Café com Leite"}
    held={x["id"] for x in pilot["itens"] if x["particao"]=="reserva"}
    probes=[("Liderança Nutritiva",6011,"Atribuição declarada e título de palestra"),("Gente Nutritiva",104,"Expressão reiterada e título de palestra"),
            ("Planejamento Antifrágil",5050,"Abordagem apresentada em palestra; elementos do método em revisão"),
            ("Antifragilidade",5056,"Ideia de terceiro comentada em episódio"),("Acabativa",402,"O termo é usado e atribuído a Kanitz"),
            ("Fitness Intelectual",2842,"Expressão candidata; centralidade não avaliada")]
    for label,tag,assessment in probes:
        pattern=re.compile(r"(?<!\w)"+re.escape(normalized(label))+r"(?!\w)")
        matches=[x for x in WP.values() if x["id"] not in held and pattern.search(normalized(x["titulo_original"]))]
        counts=Counter()
        for x in matches:
            programs=[periods[c] for c in x["categorias_originais_ids"] if c in periods] or ["programa_nao_identificado"]
            year=(x["publicado_em_site"] or "")[:4]
            for program in programs:
                counts[(program,year or "desconhecido")]+=1
        lexical_analysis.append({"rotulo":label,"tag_id":tag,"frequencia_tag_original":len(TAGS[tag]["ids_originais_posts"]),
                   "frequencia_lexical_titulos_fora_reserva":len(matches),"frequencia_lexical_texto_integral":None,
                   "frequencia_semantica_no_acervo":None,"centralidade_qualitativa":assessment,
                   "amostras_lexicais":[x["id"] for x in matches[:8]],
                   "distribuicao_lexical":[{"programa":k[0],"ano":k[1],"ocorrencias":n} for k,n in sorted(counts.items())]})
    supers={r["id"]:r.get("superiores",[]) for r in tax["macrocategorias"]+terms}
    domain=[
        ("Liderança, Gestão e Carreira",["macro-001"]),("Comportamento e Desenvolvimento Humano",["macro-comportamento"]),
        ("Filosofia, Ética e Pensamento Crítico",["macro-003"]),("Política, Cidadania e Sociedade",["macro-politica","termo-wp-869"]),
        ("Educação e Aprendizagem",["macro-005"]),("Cultura, Arte e Identidade",["macro-cultura"]),
        ("Empreendedorismo e Economia",["macro-006","macro-economia"]),("Comunicação, Imprensa e Mídia",["macro-midias"]),
        ("Tecnologia e Transformação",["macro-007"]),
    ]
    def lineage(ident):
        return {ident}.union(*(lineage(up) for up in supers.get(ident,[])))
    represented=[]
    dev=[r for r in pilot["itens"] if r["particao"]=="desenvolvimento"]
    for name,ids in domain:
        labels={t["id"] for t in terms if set(ids)&lineage(t["id"])}
        count=sum(bool(labels & {t["id"] for t in item["termos"]}) for item in dev)
        represented.append({"universo":name,"ids_de_cobertura":ids,"termos_posicionados":len(labels),
                            "registros_piloto_com_sinal":count,"validacao":"candidato" if count else "lacuna_piloto"})
    quality={"estratos_de_conteudo":pilot["cobertura"],"universos_testados":represented,
             "frequencia_e_centralidade":lexical_analysis,
             "limites":["Frequência por tag, incidência lexical em títulos e importância intelectual são métricas diferentes.",
             "Ocorrências não estimam frequência semântica. A amostra é intencional, não estatisticamente representativa.",
             "Termos herdados e a reserva continuam sem avaliação humana neste lote. Não há estimativa de precisão ou de estabilidade longitudinal.",
             "A representação de identidade cultural é parcial; conferir fontes adicionais antes de ampliar a hierarquia."]}
    write_new("Avaliação de cobertura temática - Lote 005.json",quality)
    write_new("Registro de conflitos e ambiguidades - Lote 005.json",{
       "herdados":"Matriz de conflitos - Lote 003.json","divergencias_programa_numero_preservadas":len(previous_conflict["programa_e_numero_com_variantes"]),
       "pendencias":[{"caso":"LíderCast 433","acao":"Confirmar crédito na gravação ou com a edição. Preservar ambas as grafias."},
                    {"caso":"Brasileiros Pocotó e Leadership Diaries","acao":"Conferir ISBN, edição e tradução; ofertas e obras continuam separadas."},
                    {"caso":"Posições de Antifragilidade, Atenção e Gente Nutritiva","acao":"Aprovar ou revisar as posições propostas sem mudar os IDs."},
                    {"caso":"Datas técnicas 1970","registros":[r["id"] for r in pilot["itens"] if r.get("data_validacao")],"acao":"Verificar data editorial sem substituir o original."},
                    {"caso":"Contagens WordPress","quantidade":5193,"acao":"Usar vínculos verificados no recorte e preservar os totais originais."}],
       "lacunas_de_classificacao":[{"id":r["id"],"estado":r["validacao_semantica"]} for r in dev if not r["tema_principal_candidato"]]})
    print(json.dumps({"nos":len(nodes),"arestas":len(edges),"universos":represented,"frequencias":lexical_analysis},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
