"""Revisa o grafo anterior e registra participações por episódio, sem fusão de pessoas."""

from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
import re

from coletar_lote_002 import write_new
from consolidar_correlacoes import normalized, read
from montar_lote_005 import roots_and_checks


SOURCE="RSS programas - Lote 002.json"
PREFIX=re.compile(r"^l[ií]der\s*cast\s*(\d+)?\s*[–—: -]*",re.I)
SEPARATORS=re.compile(r"\s+[–—-]\s*|\s*[–—]\s+|(?<=\w)-\s+")
PARTICIPATIONS=re.compile(r"\s+(?:e|&|com)\s+|[/;]|,\s*(?=[A-ZÁÉÍÓÚÀÂÊÔÃÕÇ])")
EVENT=re.compile(r"^especial\b",re.I)
NO_NAME={"podcast","especial","revisitado","retrospectiva","apresentacao","lidercast","melhores","cortes","nos","aos","aula","series","pausa","parte","ep"}
SMALL={"de","da","dos","das","do","e","da","di","van","von","i","ii","iii","pe","dr","dra","jr"}
DIRECT={"wp-cb-95525":"Caio Tulio Costa","wp-cb-95460":"Ricardo Voltan"}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def name_like(raw, one_word=False):
    segments=raw.strip().split()
    if not (1 if one_word else 2)<=len(segments)<=6 or any(c.isdigit() for c in raw):
        return False
    words=[w.strip(".,'’").split("-")[0] for w in segments]
    return bool(words) and normalized(words[0]) not in NO_NAME and all(
        w and (normalized(w) in SMALL or (w[0].isupper() and w.replace("'","").replace("’","").isalpha())) for w in words)


def names(title):
    match=PREFIX.match(title.strip())
    if not match:
        return None,[],[],"prefixo_nao_padronizado"
    number=int(match[1]) if match[1] else None
    tail=title.strip()[match.end():]
    tail=re.sub(r"\s+revisitad[oa]\s*$","",tail,flags=re.I)
    parts=[s.strip(" -.") for s in SEPARATORS.split(tail) if s.strip(" -.")]
    events=[]
    while parts and EVENT.match(parts[0]):
        events.append(parts.pop(0))
    if not parts:
        return number,[],events,"sem_segmento_nominal"
    label=parts[0]
    # Sufixos marcados de reedição e revisão são separados do rótulo de pessoa.
    label=re.sub(r"\s+(?:[2-9]|parte\s+\d+)\s*$","",label,flags=re.I)
    candidates=[s.strip() for s in PARTICIPATIONS.split(label) if s.strip()]
    if len(candidates)>1 and all(name_like(x) for x in candidates):
        return number,candidates,events,"multiplas_participacoes_candidatas_no_segmento"
    if name_like(label,one_word=len(parts)>1):
        return number,[label],events,"segmento_nominal_candidato"
    # Se mais de um segmento inicial parece nome, preservar o adicional para revisão.
    return number,[],events,"segmento_ambiguo"


def part_id(episode,label):
    return "participacao-lc-"+digest(episode+"|"+normalized(label))


def directory():
    old=read("RSS LíderCast - Lote 001.json")["itens"]
    feed=next(r for r in read(SOURCE)["feeds"] if r["programa_id"]=="lc")
    all_rows=old+feed["itens"]
    assert len(all_rows)==len({r["guid"] for r in all_rows})==465
    previous=read("Registro ampliado de entidades - Lote 004.json")
    conflicts=read("Matriz de conflitos - Lote 003.json")
    wc=next(r for r in conflicts["programa_e_numero_com_variantes"] if r["programa"]=="lc" and r["numero"]==433)
    wp_conflict=conflicts["revisao_pontual"][0]
    confirmed={normalized(r["nome"]):r for r in previous["adendos"] if r["papel"]=="convidado"}
    known_links={}
    for name in ("Correspondências confirmadas.json","Correspondências confirmadas - Lote 002.json"):
        for r in read(name):
            if r["tipo"]=="mesma_obra" and r["estado" if "estado" in r else "status"]=="verificado":
                known_links[r["destino_id"]]=r["origem_id"]
    episodes=[]
    groups=defaultdict(list)
    for row in all_rows:
        number, labels, events, status=names(row["titulo_original"])
        registered=[]
        for label in labels:
            norm=normalized(label)
            known=confirmed.get(norm)
            exact_confirmation=known and known_links.get(row["id"])==known["registro_id"]
            part={"id":part_id(row["id"],label),"nome_no_titulo":label,"chave_lexical":norm,
                  "papel":"convidado","estado":"confirmado_em_descricao_editorial" if exact_confirmation else "candidato_do_titulo",
                  "metodo":"titulo_rss_e_descricao_editorial_equivalente" if exact_confirmation else "segmento_nominal_no_titulo_rss",
                  "evidencia":[{"url":row["url"],"nivel":"E1","localizador":"Título RSS"}],
                  "entidade_id_confirmada":known["id"] if exact_confirmation else None}
            if exact_confirmation:
                part["evidencia"].append({"url":known["fonte"],"nivel":"E3","localizador":"Descrição identifica o convidado"})
            registered.append(part)
            groups[norm].append({"episodio_id":row["id"],"participacao_id":part["id"],"rotulo_original":label})
        if number==433:
            # Preserve the titles and the two names already observed, even if a rule cannot parse one of them.
            status="conflito_aberto"
            registered=[]
            for label in ("Lilian Lima","Vivian Lima"):
                registered.append({"id":part_id(row["id"],label),"nome_no_titulo":label,"chave_lexical":normalized(label),
                                    "papel":"convidado","estado":"conflito_sem_resolucao","metodo":"comparacao_portal_e_rss",
                                    "evidencia":[{"url":row["url"],"nivel":"E1","localizador":"Título RSS"},
                                                 {"url":wp_conflict["fonte"],"nivel":"E4","localizador":"Título Portal e corpo com ambas as grafias"}],
                                    "entidade_id_confirmada":None})
        episodes.append({"episodio_id":row["id"],"guid":row["guid"],"numero":number,"titulo_original":row["titulo_original"],
                         "fonte":row["url"],"estado":status,"participacoes":registered,"series_ou_eventos_candidatos":events})
    directory={"fonte":feed["fonte"],"total_prefixo_feed":465,"episodios":episodes,
               "nomes_recorrentes":[{"chave":k,"estado":"repeticao_textual_sem_fusao_identitaria","ocorrencias":v}
                                    for k,v in sorted(groups.items()) if len(v)>1],
               "conflito_433":{"versoes":wc,"revisao_pontual":wp_conflict},
               "regra":"Um participante candidato por ocorrência; pessoas com rótulo idêntico não são fundidas. Séries e títulos ambíguos permanecem visíveis."}
    write_new("Diretório LíderCast - Lote 006.json",directory)
    return directory,previous,confirmed


def attribution():
    base=read("Registro de conceitos e metodologias - Lote 005.json")
    cases={
        "conceito-001":"criacao_declarada_em_fonte_precedencia_nao_comprovada",
        "conceito-002":"uso_documentado_autoria_exclusiva_pendente",
        "metodo-001":"metodologia_aplicada_adaptacao_candidata",
        "tema-003":"referencia_de_terceiro_documentada",
        "termo-wp-402":"atribuicao_a_terceiro_documentada",
        "termo-wp-3391":"expressao_recorrente_origem_pendente",
        "referencia-eticometro":"proposta_creditada_a_terceiro",
        "tese-preparo-oportunidade":"interpretacao_contextual_sem_autoria_exclusiva",
        "tema-004":"valor_discutido_sem_atribuicao_exclusiva",
    }
    for r in base["registros"]:
        r["estado_atribuicao"]=cases[r["id"]]
        r["originalidade_historica_comprovada"]=False
        r["nivel_evidencia_atribuicao"]="E3" if r["id"]=="termo-wp-3391" else "E4"
    base["registros"].extend([
       {"id":"termo-wp-2842","nome":"Fitness Intelectual","tipo":"expressao_editorial_candidata",
        "estado_atribuicao":"uso_editorial_indicado_autoria_pendente","originalidade_historica_comprovada":False,
        "definicao_operacional":"Expressão para exercício da capacidade de pensar, como descritor do acervo.",
        "evidencias":[{"tag_id":2842,"origem":"WordPress - Tags originais - Lote 003.json","nivel":"E2"}]},
       {"id":"termo-wp-4879","nome":"Isca Intelectual","tipo":"rotulo_editorial",
        "estado_atribuicao":"serie_ou_rotulo_editorial_autoria_pendente","originalidade_historica_comprovada":False,
        "definicao_operacional":"Rótulo de publicação ou série; o tema depende de cada peça.",
        "evidencias":[{"tag_id":4879,"origem":"WordPress - Tags originais - Lote 003.json","nivel":"E2"}]},
       {"id":"formulacao-preparo-contextual-006","nome":"Preparação e oportunidade no caso Tracy Chapman","tipo":"opiniao_contextualizada",
        "estado_atribuicao":"interpretacao_editorial_em_contexto","originalidade_historica_comprovada":False,
        "definicao_operacional":"Leitura do episódio narrado que liga oportunidade à preparação.",
        "evidencias":[{"registro_id":"wp-cb-94871","url":"https://portal.lucianopires.com.br/isca-intelectual-sobre-preparo-e-oportunidade/",
                       "nivel":"E4","localizador":"Passagem sobre preparação e oportunidade"}]}
    ])
    write_new("Registro de conceitos e formulações - Lote 006.json",base)
    return base


def edges_and_nodes(directory, concepts):
    base=read("Grafo lógico - Lote 005.json")
    rows=base["nos"]
    edges=base["relacoes"]
    nodes={r["id"]:dict(r) for r in rows}
    original_ids=set(nodes)
    assert len(nodes)==len(rows)==555 and len(edges)==523
    allowed={
        "broader":("hierarquica","modelo_taxonomico_v1_1","alta_estrutural"),
        "narrower":("hierarquica","inversa_de_broader","alta_estrutural"),
        "related":("associativa","hipotese_ou_coocorrencia","baixa"),
        "aborda_candidato":("inferida","metadados_e_regra_piloto","baixa"),
        "aplicacao_candidata":("proposta_de_aplicacao","interpretacao_editorial","baixa"),
        "entrevista":("factual","descricao_editorial","alta_documental"),
        "menciona":("editorial","descricao_editorial","alta_documental"),
        "documenta_uso_ou_atribuicao":("editorial","registro_documental_com_localizador","alta_documental"),
        "possui_edicao":("factual","registro_bibliografico_por_isbn","alta_documental"),
        "possui_oferta":("editorial","oferta_referencia_obra","alta_documental"),
    }
    conceptual={r["id"] for r in read("Taxonomia Semântica V1.1 - Lote 005.json")["areas"]+
                read("Taxonomia Semântica V1.1 - Lote 005.json")["macrocategorias"]+
                read("Vocabulário ampliado - Lote 005.json")["termos"]}
    content={"wordpress","podcast","palestra","livro","obra"}
    triples={(e["origem_id"],e["destino_id"],e["tipo"]) for e in edges}
    assert len(triples)==len(edges)
    degree=Counter()
    for a,b,typ in triples:
        assert a in nodes and b in nodes and a!=b and typ in allowed
        degree.update((a,b))
        opposite={"broader":"narrower","narrower":"broader","related":"related"}.get(typ)
        if opposite: assert (b,a,opposite) in triples
        if typ in {"broader","narrower","related"}: assert {a,b}<=conceptual
        if typ in {"entrevista","menciona","aborda_candidato","aplicacao_candidata","documenta_uso_ou_atribuicao"}:
            assert nodes[a]["tipo"] in content
        if typ=="aborda_candidato": assert b in conceptual
        if typ=="aplicacao_candidata": assert nodes[b]["tipo"].startswith("necessidade")
        if typ=="entrevista": assert nodes[b]["tipo"]=="candidato_convidado"
        if typ=="possui_edicao": assert nodes[a]["tipo"] in {"obra","livro"} and nodes[b]["tipo"]=="edicao"
        if typ=="possui_oferta": assert nodes[a]["tipo"] in {"obra","livro"} and nodes[b]["tipo"]=="oferta"
    for row in nodes.values():
        if not row.get("tipo"): raise ValueError(row)
    tax=read("Taxonomia Semântica V1.1 - Lote 005.json")
    vocab=read("Vocabulário ampliado - Lote 005.json")["termos"]
    hierarchy=roots_and_checks(tax,vocab)
    assert not hierarchy["erros"] and not hierarchy["conflitos_broader_related"]
    audit={"nos_anteriores":len(nodes),"arestas_anteriores":len(edges),"tipos_verificados":sorted(allowed),
           "hierarquia":hierarchy,"orfaos_anteriores":[dict(nodes[k],motivo="Sem aresta no recorte anterior; preservar para revisão.") for k in sorted(nodes) if not degree[k]]}
    output=[]

    def add(a,b,t,group,method,confidence,state,evidence,origin,level):
        assert a in nodes and b in nodes and evidence and state
        key="|".join((a,b,t))
        output.append({"id":"aresta-"+digest(key),"origem_id":a,"destino_id":b,"tipo":t,"familia":group,
                       "evidencia":evidence,"metodo":method,"confianca":confidence,"versao":"006.1",
                       "procedencia":origin,"nivel_evidencia":level,"validacao_estrutural":"ok","estado_validacao_semantica":state})

    for e in edges:
        g,m,c=allowed[e["tipo"]]
        ev=e["evidencia"]
        level="E4" if e["tipo"]=="documenta_uso_ou_atribuicao" else "E3" if e["tipo"] in {"menciona","entrevista"} else "E2"
        if isinstance(ev,dict) and "base" in ev:
            level="E3" if "descricao" in ev["base"] else "E2" if "metadados_editoriais" in ev["base"] else "E1"
        add(e["origem_id"],e["destino_id"],e["tipo"],g,m,c,e["estado"],ev,"Grafo lógico - Lote 005.json",level)
    for r in concepts["registros"]:
        node=nodes.setdefault(r["id"],{"id":r["id"],"tipo":r["tipo"],"rotulo":r["nome"],"fonte":"Registro de conceitos e formulações - Lote 006.json"})
        node["estado_atribuicao"]=r["estado_atribuicao"]
    for row in directory["episodios"]:
        key=row["episodio_id"]
        nodes.setdefault(key,{"id":key,"tipo":"podcast","rotulo":row["titulo_original"],"fonte":row["fonte"]})
        add(key,"programa-rss-lc","publicado_no_feed","factual","guid_no_xml_rss","alta_documental",
            "publicacao_no_feed_documentada",{"feed":directory["fonte"],"guid":row["guid"]},SOURCE,"E2")
        for part in row["participacoes"]:
            target=part["entidade_id_confirmada"] or part["id"]
            nodes.setdefault(target,{"id":target,"tipo":"participacao_identidade_nao_resolvida","rotulo":part["nome_no_titulo"],
                                     "fonte":row["fonte"]})
            op=part["entidade_id_confirmada"] is not None
            add(key,target,"convidado_documentado" if op else "convidado_candidato",
                "factual" if op else "inferida",part["metodo"],"alta_documental" if op else "baixa",
                part["estado"],part["evidencia"],"Diretório LíderCast - Lote 006.json","E3" if op else "E1")
    all_triples={(r["origem_id"],r["destino_id"],r["tipo"]) for r in output}
    assert len(output)==len(all_triples)==len({r["id"] for r in output})
    assert original_ids<=nodes.keys()
    degree=Counter(k for e in output for k in (e["origem_id"],e["destino_id"]))
    audit["orfaos_apos_revisao"]=[k for k in sorted(nodes) if not degree[k]]
    audit["total_final"]={"nos":len(nodes),"relacoes":len(output)}
    audit["teste_estrutural"]="passou"
    audit["regra"]="A ausência de aresta não invalida a fonte. Tipos e direções verificados não demonstram verdade semântica."
    write_new("Auditoria de integridade do grafo - Lote 006.json",audit)
    write_new("Knowledge Graph lógico revisado - Lote 006.json",{"versao":"006.1","nos":list(nodes.values()),"relacoes":output})
    return audit


def main():
    people,previous,confirmed=directory()
    concepts=attribution()
    graph=edges_and_nodes(people,concepts)
    queue=[{"id":r["episodio_id"],"motivo":r["estado"]} for r in people["episodios"]
            if r["estado"] in {"conflito_aberto","segmento_ambiguo","sem_segmento_nominal","prefixo_nao_padronizado"}]
    entities={"bases":["Registro inicial de entidades - Lote 003.json","Registro ampliado de entidades - Lote 004.json"],
              "papel_documentado":list(confirmed.values()),
              "fonte_participacoes":"Diretório LíderCast - Lote 006.json","registro_de_conceitos":"Registro de conceitos e formulações - Lote 006.json",
              "adendos_anteriores":previous["adendos"],"fila_de_identidade":queue,
              "regras":"Preservar organizações, autores, papéis, obras e referências culturais/musicais anteriores. Ausência de metadados impede promover papel ou fundir pessoas."}
    write_new("Registro ampliado de entidades - Lote 006.json",entities)
    print(json.dumps({"episodios":len(people["episodios"]),"episodios_com_participante":sum(bool(r["participacoes"]) for r in people["episodios"]),
                      "participacoes":sum(len(r["participacoes"]) for r in people["episodios"]),
                      "estados_diretorio":dict(Counter(r["estado"] for r in people["episodios"])),"fila":len(queue),
                      "recorrencias_textuais":len(people["nomes_recorrentes"]),"auditoria":graph["total_final"],
                      "orfaos_antes":len(graph["orfaos_anteriores"]),"orfaos_depois":len(graph["orfaos_apos_revisao"]),"conceitos":len(concepts["registros"])},
                     ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
