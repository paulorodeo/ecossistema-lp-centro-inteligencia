"""Constrói V1.1, reserva uma amostra e verifica relações sem usar a reserva."""

from collections import Counter, defaultdict, deque
from copy import deepcopy
import hashlib
import json
import re

from coletar_lote_002 import write_new
from consolidar_correlacoes import normalized, read


CONFIG = read("Diretrizes de classificação - Lote 005.json")
BASE = read("Taxonomia Semântica V1 - Lote 004.json")
OLD = read("Vocabulário controlado - Lote 004.json")["termos"]
PILOT = read("Amostra de conteúdos classificados - Lote 004.json")["itens"]
AUTH = "aprovacao_metodologica_lote_004_prova_de_conceito"
WP = {r["id"]:r for n in (1,2) for r in read(f"WordPress - Lote {n:03}.json")["itens"]}
LINK = {r["post_id"]:r for r in read("WordPress - Relações post-taxonomia - Lote 003.json")["posts"]}
TAGS = {r["id_original"]:r for r in read("WordPress - Tags originais - Lote 003.json")["termos"]}
CURATED_ROLES = {
    "wp-cb-95525":["ent-candidata-1b582052bb2ff378bd237912"],
    "wp-cb-95460":["ent-candidata-08ca682ede6c37cec5679501"],
}
MANUAL_ANCHORS = {"wp-cb-18312", "wp-cb-22354", "wp-cb-71964", "wp-cb-81486", "wp-cb-17862", "wp-cb-22544"}


def hash_key(key, seed="005"):
    return hashlib.sha256((seed+"|"+key).encode()).hexdigest()


def roots_and_checks(taxonomy, terms):
    rows = taxonomy["areas"]+taxonomy["macrocategorias"]+terms
    nodes = {r["id"]:r for r in rows}
    errors = []
    parents = {k:set(r.get("superiores",[])) for k,r in nodes.items()}
    children = {k:set(r.get("subordinados",[])) for k,r in nodes.items()}
    if len(nodes)!=len(rows):
        errors.append("IDs duplicados")
    if any(p not in nodes or k not in children.get(p,set()) for k,ps in parents.items() for p in ps):
        errors.append("superiores inexistentes ou sem reciprocidade")
    if any(c not in nodes or k not in parents.get(c,set()) for k,cs in children.items() for c in cs):
        errors.append("subordinados inexistentes ou sem reciprocidade")

    def ancestors(key, trail=()):
        if key in trail:
            errors.append(f"ciclo: {key}")
            return set()
        return set().union(*(ancestors(p,(*trail,key))|{p} for p in parents.get(key,[])))

    ancestors_by_id = {k:ancestors(k) for k in nodes}
    collisions = []
    declared = {frozenset((a["origem"],a["destino"])) for a in taxonomy["associacoes"]}
    for a in taxonomy["associacoes"]:
        src,dst=a["origem"],a["destino"]
        if src not in nodes or dst not in nodes or src==dst:
            errors.append(f"associação inválida: {src}/{dst}")
            continue
        if src in ancestors_by_id[dst] or dst in ancestors_by_id[src]:
            collisions.append([src,dst])
        if dst not in nodes[src].get("associados",[]) or src not in nodes[dst].get("associados",[]):
            errors.append(f"associação sem reciprocidade: {src}/{dst}")
    for k,node in nodes.items():
        for peer in node.get("associados",[]):
            if frozenset((k,peer)) not in declared:
                errors.append(f"associação espelhada sem registro: {k}/{peer}")
    orphan = [k for k in parents if not parents[k] and k not in {r["id"] for r in taxonomy["areas"]}]
    return {"areas":len(taxonomy["areas"]),"macros":len(taxonomy["macrocategorias"]),"termos":len(terms),
            "erros":sorted(set(errors)),"conflitos_broader_related":collisions,"sem_superior":orphan}


def corpus():
    feeds = read("RSS programas - Lote 002.json")["feeds"]
    old_feed = read("RSS LíderCast - Lote 001.json")["itens"]
    items = {}
    for wp in WP.values():
        link = LINK[wp["id"]]
        items[wp["id"]] = dict(wp, formato="wordpress", tags=link["tags"], assuntos=link["assuntos"])
    for feed in feeds:
        code=feed["programa_id"]
        for episode in feed["itens"]+(old_feed if code=="lc" else []):
            items[episode["id"]] = dict(episode, formato="podcast", feed=code, fonte_feed=feed["fonte"])
    for book in read("Inventário bibliográfico - Lote 003.json")["obras"]:
        items[book["id"]] = dict(book, formato="livro", titulo_original=book["titulo"], url=book["fonte"])
    for talk in read("Livros e Palestras - Lote 002.json")["palestras"]:
        items[talk["id"]] = dict(talk, formato="palestra")
    return items


def components(items):
    parents = {i:i for i in items}

    def find(x):
        while parents[x]!=x:
            parents[x]=parents[parents[x]]
            x=parents[x]
        return x

    def union(a,b):
        if a in parents and b in parents:
            x,y=sorted((find(a),find(b)))
            parents[y]=x

    for name in ("Correspondências confirmadas.json","Correspondências confirmadas - Lote 002.json"):
        for edge in read(name):
            if edge["tipo"]=="mesma_obra" and edge["status"]=="verificado":
                union(edge["origem_id"],edge["destino_id"])
    by_guid=defaultdict(list)
    by_episode=defaultdict(list)
    conflict_keys={(r["programa"],r["numero"]) for r in read("Matriz de conflitos - Lote 003.json")["programa_e_numero_com_variantes"]}
    pattern=re.compile(r"^(lider cast|lidercast|cafezinho(?: premium)?|cafe brasil(?: expresso)?|cafe com leite) (\d+)\b")
    withheld = set()
    for key, row in items.items():
        if row.get("guid"):
            by_guid[row["guid"]].append(key)
        if row["formato"] in ("wordpress","podcast"):
            hit=pattern.search(normalized(row["titulo_original"]))
            if hit:
                series={"lider cast":"lidercast"}.get(hit[1],hit[1])
                code={"lidercast":"lc","cafezinho":"cz","cafe brasil":"cb","cafe brasil expresso":"cb"}.get(series)
                if (code,int(hit[2])) in conflict_keys:
                    withheld.add(key)
                by_episode[(series,hit[2])].append(key)
    for group in by_guid.values():
        for key in group[1:]:
            union(group[0],key)
    # Para a seleção, use também número do episódio como trava de diversidade.
    # Isso não registra equivalência e não resolve divergências entre fontes.
    for group in by_episode.values():
        for key in group[1:]:
            union(group[0],key)
    return {key:find(key) for key in items},withheld


def select(items):
    component, disputed=components(items)
    used=set()
    result=[]
    frequencies={n:len(t["ids_originais_posts"]) for n,t in TAGS.items()}

    def append(key, label):
        if component[key] in used:
            return False
        result.append((key,label))
        used.add(component[key])
        return True

    for r in PILOT:
        append(r["id"],"piloto_004")
    for key in sorted(MANUAL_ANCHORS):
        if key in items:
            append(key,"evidencia_documental")

    def bucket(row):
        ranks=[frequencies.get(t,0) for t in row["tags"]]
        strata="sem_tags" if not ranks else "rara" if min(ranks)<=7 else "media" if min(ranks)<50 else "alta"
        year=(row["publicado_em_site"] or "0000")[:4]
        period=year[:3] if year.isdigit() else "desconhecido"
        category=tuple(sorted(row["categorias_originais_ids"])) or (0,)
        subject=tuple(sorted(row["assuntos"])) or (0,)
        return (strata,period,category,subject,row["id"] in disputed)

    buckets=defaultdict(list)
    for row in WP.values():
        key=row["id"]
        buckets[bucket(items[key])].append(key)
    queues=[deque(sorted(values,key=hash_key)) for _,values in sorted(buckets.items(),key=lambda x:hash_key(str(x[0])))]
    wp_count=sum(items[k]["formato"]=="wordpress" for k,_ in result)
    while wp_count<CONFIG["amostra"]["wordpress"] and queues:
        remaining=[]
        for q in queues:
            if wp_count>=CONFIG["amostra"]["wordpress"]:
                break
            while q:
                key=q.popleft()
                if append(key,"wordpress_estratificado"):
                    wp_count+=1
                    break
            if q:
                remaining.append(q)
        queues=remaining
    for code in ("lc","cb","cz","cl","cm"):
        target=CONFIG["amostra"]["feeds_por_programa"]
        n=sum(items[k].get("feed")==code for k,_ in result)
        # Rodízio por ano para evitar concentração em episódios recentes.
        annual=defaultdict(list)
        for key,row in items.items():
            if row.get("feed")==code:
                years=re.findall(r"\b(?:19|20)\d{2}\b", row.get("publicado_em_rss") or "")
                annual[years[0] if years else ""].append(key)
        queues=[deque(sorted(k,key=hash_key)) for year,k in sorted(annual.items())]
        while n<target and queues:
            remaining=[]
            for q in queues:
                if n>=target:
                    break
                while q:
                    key=q.popleft()
                    if append(key,"rss_estratificado"):
                        n+=1
                        break
                if q:
                    remaining.append(q)
            queues=remaining
    for form in ("livro","palestra"):
        for key,row in sorted(items.items()):
            if row["formato"]==form:
                append(key,form)

    grouped=defaultdict(list)
    for key,reason in result:
        if reason not in ("piloto_004","evidencia_documental"):
            r=items[key]
            grouped[(r["formato"],r.get("feed"))].append(key)
    held=set()
    for group in grouped.values():
        count=max(1,round(len(group)*CONFIG["amostra"]["holdout_percentual"]/100))
        held.update(sorted(group,key=lambda x:hash_key(x,"reserva-005"))[:count])
    return result,held,component,disputed


def build_taxonomy(held):
    tax=deepcopy(BASE)
    tax["versao"]="1.1-proposta"
    tax["data"]="2026-12-01"
    tax["estado"]="piloto_ampliado"
    terms=deepcopy(OLD)
    nodes={t["id"]:t for t in terms}
    for node in terms:
        node["superiores"]=CONFIG["ajustes_pais"].get(node["id"],node["superiores"])
        if node["id"] == "tema-016":
            node["superiores"] = ["macro-001","macro-comportamento"]
            node["nota_hierarquia"] = "Processo cognitivo com aplicação explícita a gestão; proposta de navegação em dois domínios."
        if node["id"] in CONFIG["definicoes"]:
            node["definicao_candidata"]=CONFIG["definicoes"][node["id"]]
    for ident,nome,parent in CONFIG["novas_macrocategorias"]:
        tax["macrocategorias"].append({"id":ident,"nome":nome,"superiores":[parent],"subordinados":[]})
    for macro, entries in CONFIG["novos_termos_por_superior"].items():
        for ident,kind in entries:
            if kind == "area_do_conhecimento":
                kind = "disciplina"
            t=TAGS[ident]
            support=[n for n in t["ids_originais_posts"] if f"wp-cb-{n}" not in held]
            if not support:
                continue
            key=f"termo-wp-{ident}"
            if key in nodes:
                continue
            label=t["nome"]
            distinct={"pessoa","programa","formato","publico","grupo_de_pessoas","referencia_temporal","termo_ambiguo"}
            node={"id":key,"preferencial":label,"tipo":kind,
                  "definicao_candidata":f"Rótulo editorial histórico «{label}». Usar quando a fonte sustentar a classificação como {kind.replace(chr(95),chr(32))}.",
                  "aliases":[],"ids_tags_originais":[ident],"superiores":[macro] if macro and kind not in distinct else [],
                  "subordinados":[],"associados":[],"frequencia_observada":len(t["ids_originais_posts"]),
                  "frequencia_wp_fora_reserva":len(support),"fontes":[t["url_original"]],
                  "evidencias":[{"tag_id":ident,"post_ids_fora_reserva":[f"wp-cb-{n}" for n in support[:3]]}],
                  "estado_validacao":"proposta_piloto","confianca":"media"}
            terms.append(node)
            nodes[key]=node
    all_nodes={t["id"]:t for t in tax["areas"]+tax["macrocategorias"]+terms}
    for node in all_nodes.values():
        node["subordinados"]=[]
        node["associados"]=[]
    for key,node in all_nodes.items():
        for up in node.get("superiores",[]):
            all_nodes[up]["subordinados"].append(key)
    omitted=[]
    associations = []
    for edge in tax["associacoes"]:
        if {edge["origem"],edge["destino"]}=={"tema-001","conceito-001"}:
            omitted.append(dict(edge, motivo="related sobrepõe broader na V1. A evidência de coocorrência é preservada."))
        else:
            associations.append(edge)
    for src,dst,evidence in CONFIG["relacoes_novas"]:
        associations.append({"origem":src,"destino":dst,"tipo":"related","estado":"candidato","evidencia":evidence})
    tax["associacoes"]=associations
    for edge in associations:
        src,dst=edge["origem"],edge["destino"]
        all_nodes[src]["associados"].append(dst)
        all_nodes[dst]["associados"].append(src)
    for term in terms:
        if not term["superiores"]:
            term["justificativa_sem_superior"]="Entidade, formato ou expressão transversal mantida em seu tipo; fixar tema pai exige evidência adicional."
    return tax,terms,omitted


SEMANTIC_TYPES = {"tema","subtema","conceito","conceito_autoral_candidato","metodologia_candidata",
                  "conceito_de_terceiro","metodologia_de_terceiro","valor_discutido","disciplina"}
UNRELIABLE_LABELS = {"ia","estado","desenvolvimento","acao","direita","esquerda","brasil","agro","midia","tempo"}


def classification(row, terms, pilot):
    label = normalized(row["titulo_original"])
    tag_index = set(row.get("tags",[]))
    matches=[]
    for t in terms:
        term_id=t["id"]
        if t["tipo"] not in SEMANTIC_TYPES:
            continue
        ident = set(t["ids_tags_originais"])
        name=normalized(t["preferencial"])
        full_match = len(name)>4 and name not in UNRELIABLE_LABELS and re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",label)
        if not full_match and not (ident & tag_index):
            continue
        matches.append({"id":term_id,"base":(["titulo"] if full_match else [])+
                        (["metadados_editoriais"] if ident & tag_index else []),"tags":sorted(ident & tag_index)})
    if pilot:
        # Curadoria anterior é evidência de revisão, sem promover o seu estado semântico.
        for term_id in pilot["termos_candidatos"]:
            if not any(m["id"]==term_id for m in matches):
                matches.append({"id":term_id,"base":["revisao_previa_lote_004"],"tags":[]})
    # Fontes específicas documentam o tema da unidade; candidaturas não equivalem a verificação.
    specific={
        "wp-cb-18312":"conceito-001","wp-cb-22354":"conceito-002",
        "wp-cb-71964":"tema-003","wp-cb-81486":"metodo-001","wp-cb-17862":"termo-wp-402",
        "wp-cb-22544":"tema-004","wp-cb-89864":"tema-007","wp-cb-88468":"metodo-001",
        "palestra-lideranca-nutritiva":"conceito-001","palestra-planejamento-antifragil-2":"metodo-001",
    }.get(row["id"])
    documented = {"wp-cb-22354","wp-cb-18312","wp-cb-71964","wp-cb-17862","wp-cb-22544"}
    if specific and not any(m["id"]==specific for m in matches):
        matches.append({"id":specific,"base":["texto_integral" if row["id"] in documented else "titulo"],"tags":[]})
    ranked=sorted(matches,key=lambda e:(-len(e["base"]),e["id"]))
    lexical=[e["id"] for e in ranked if "titulo" in e["base"]]
    main=specific or (lexical[0] if len(lexical)==1 else None)
    concepts=[e["id"] for e in ranked if next(t for t in terms if t["id"]==e["id"])["tipo"] in
              {"conceito","conceito_autoral_candidato","metodologia_candidata","conceito_de_terceiro"}]
    evidence={"fonte":row["url"],"niveis":sorted({"titulo",*(["metadados_editoriais"] if tag_index else []),
                *(["texto_integral"] if row["id"] in documented else [])}),
              "trechos_reproduzidos":False,"nota":pilot["evidencia"] if pilot else None}
    return {"termos":ranked,"tema_principal_candidato":main,"temas_secundarios_candidatos":[e["id"] for e in ranked if e["id"]!=main],
            "conceitos_candidatos":concepts,"entidades_documentadas_no_registro":CURATED_ROLES.get(row["id"],[]),
            "necessidades_candidatas": {"wp-cb-89864":["nec-003"],"wp-cb-88468":["nec-011"],"wp-cb-59390":["nec-012"],
                    "wp-cb-22544":["nec-013"],"wp-cb-95460":["nec-008"],"palestra-lideranca-nutritiva":["nec-001"]}.get(row["id"],[]),
            "evidencia":evidence,"confianca":"media" if specific or any(len(e["base"])>1 for e in ranked) else "baixa" if ranked else "nao_avaliada",
            "validacao_semantica":"provisoria" if ranked else "sem_evidencia_suficiente",
            "pendencias":["Confirmar peso temático no conteúdo e validar atribuições." if ranked else "Consultar descrição ou conteúdo autorizado antes de classificar."]}


def main():
    baseline = roots_and_checks(BASE,OLD)
    assert baseline["areas"]==5 and baseline["macros"]==6 and baseline["termos"]==26
    assert not baseline["erros"]
    items=corpus()
    selected,held,component,disputed=select(items)
    tax,terms,removed=build_taxonomy(held)
    structure=roots_and_checks(tax,terms)
    assert not structure["erros"] and not structure["conflitos_broader_related"],structure
    assert {r["id"] for r in OLD} <= {r["id"] for r in terms}
    assert len({component[k] for k,_ in selected})==len(selected)
    prior={r["id"]:r for r in PILOT}
    audited=[]
    rows=[]
    for item_id,stratum in selected:
        x=items[item_id]
        pilot=prior.get(item_id)
        record={"id":item_id,"chave_de_diversidade":component[item_id],"titulo_original":x["titulo_original"],"url":x["url"],
                "formato":x["formato"],"feed":x.get("feed"),"data":x.get("publicado_em_site") or x.get("publicado_em_rss"),
                "categorias_originais_ids":x.get("categorias_originais_ids",[]),"assuntos_originais_ids":x.get("assuntos",[]),
                "tag_ids_originais":x.get("tags",[]),"estrato":stratum,
                "aprovacao_metodologica":AUTH,"validacao_estrutural":"ok",
                "particao":"reserva" if item_id in held else "desenvolvimento",
                "divergencia_editorial_conhecida":item_id in disputed}
        if item_id in held:
            record.update(validacao_semantica="reservada_nao_avaliada", confianca="nao_avaliada", tema_principal_candidato=None,
                          temas_secundarios_candidatos=[], conceitos_candidatos=[], entidades_documentadas_no_registro=[],
                          necessidades_candidatas=[],termos=[],evidencia={"fonte":x["url"],"niveis":[]},
                          pendencias=["Avaliação posterior da reserva, sem usar a ficha para construir o modelo."])
        else:
            record.update(classification(x,terms,pilot))
        rows.append(record)
        if pilot:
            assert x["titulo_original"]==pilot["titulo_original"] and x["url"]==pilot["url"]
            assert set(pilot["termos_candidatos"]) <= {t["id"] for t in terms}
            audited.append({"id":item_id,"fonte":x["url"],"identidade_titulo_url":"confirmada_no_inventario",
                            "termos_anteriores":pilot["termos_candidatos"],"principal_revisto":record["tema_principal_candidato"],
                            "aprovacao_metodologica":AUTH,"validacao_estrutural":"ok","validacao_semantica":record["validacao_semantica"],
                            "pendencias":record["pendencias"]})
    assert set(prior)=={i["id"] for i in audited}
    test={"lote004":baseline,"lote005":structure,"associacoes_retiradas_apenas_na_v1_1":removed,
          "validacao_18_fichas":audited,"sem_superior_justificados":[{"id":t["id"],"motivo":t["justificativa_sem_superior"]}
                            for t in terms if not t["superiores"]],
          "reservas":{"metodo":"Hash estável estratificado. A reserva não participa da construção nem recebe rótulos neste lote. Os agregados e vocabulário da V1 já existiam; a reserva não é teste cego em relação à V1.",
                      "quantidade":len(held),"sem_manifestacoes_duplicadas":True}}
    coverage={"total":len(rows),"particoes":dict(Counter(r["particao"] for r in rows)),
              "formatos":dict(Counter(r["formato"] for r in rows)), "feeds":dict(Counter(r["feed"] for r in rows if r["feed"])),
              "categorias_wp":sorted({c for r in rows for c in r["categorias_originais_ids"]}),
              "assuntos_wp":sorted({a for r in rows for a in r["assuntos_originais_ids"]}),
              "datas_wp":sorted(r["data"][:10] for r in rows if r["formato"]=="wordpress" and r["data"]),
              "estados_semanticos":dict(Counter(r["validacao_semantica"] for r in rows)),
              "sem_tema_principal_em_desenvolvimento":sum(not r["tema_principal_candidato"] and r["particao"]=="desenvolvimento" for r in rows)}
    coverage["datas_wp"]=[coverage["datas_wp"][0],coverage["datas_wp"][-1]]
    vocab={"versao":"1.1-proposta","estado":"piloto_ampliado","equivalentes_skos":{"preferencial":"prefLabel","aliases":"altLabel",
           "superiores":"broader","subordinados":"narrower","associados":"related"},"termos":terms}
    write_new("Taxonomia Semântica V1.1 - Lote 005.json",tax)
    write_new("Vocabulário ampliado - Lote 005.json",vocab)
    with (p_root()/"Vocabulário ampliado - Lote 005.jsonl").open("x",encoding="utf-8") as stream:
        for term in terms:
            stream.write(json.dumps(term,ensure_ascii=False)+"\n")
    write_new("Matriz de classificação - Lote 005.json",{"metodo":AUTH,"cobertura":coverage,"itens":rows})
    write_new("Testes de integridade - Lote 005.json",test)
    print(json.dumps({"termos":len(terms),"hierarquia":{k:v for k,v in structure.items() if k!="sem_superior"},"cobertura":coverage},ensure_ascii=False),flush=True)


def p_root():
    from coletar_lote_002 import ROOT
    return ROOT


if __name__=="__main__":
    main()
