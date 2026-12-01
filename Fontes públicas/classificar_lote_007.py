"""Classificação incremental por unidade intelectual, com evidência por termo."""

from collections import Counter, defaultdict
from datetime import datetime
from email.utils import parsedate_to_datetime
import hashlib
import html
import json
import re

from coletar_lote_002 import ROOT, write_new
from consolidar_correlacoes import normalized, read
from coletar_sinais_lote_007 import VOCAB, SEMANTIC, AMBIGUOUS


OUT=ROOT/"Classificação em escala - Lote 007"
MODEL="007.1"
TAX=read("Taxonomia Semântica V1.1 - Lote 005.json")
CFG=read("Diretrizes de classificação - Lote 007.json")
TERMS={r["id"]:r for r in VOCAB}
HIERARCHY={r["id"]:r.get("superiores",[]) for r in TAX["areas"]+TAX["macrocategorias"]+VOCAB}
AREAS={r["id"] for r in TAX["areas"]}
MACROS={r["id"] for r in TAX["macrocategorias"]}
PILOT={r["id"]:r for r in read("Matriz de classificação final - Lote 006.json")["itens"]}
TAGS=defaultdict(set)
LABELS=defaultdict(set)
for id,term in TERMS.items():
    if term["tipo"] not in SEMANTIC:
        continue
    for tag in term["ids_tags_originais"]:
        TAGS[tag].add(id)
    for label in [term["preferencial"],*term.get("aliases",[])]:
        label=normalized(html.unescape(label))
        if len(label)>=5 and label not in AMBIGUOUS:
            LABELS[label].add(id)
SCAN=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(x) for x in sorted(LABELS,key=lambda x:(-len(x),x)))+r")(?!\w)")
INTERPRETATIONS={r["id"]:r for r in CFG["interpretacoes"]}
COOCC={(a,b):(n,w) for a,b,n,w in read("Matriz de coocorrência - Lote 004.json")["pares"] if n>=3 and w>=.25}
CATEGORY={10:"programa-rss-cb",31:"programa-rss-lc",36:"programa-rss-cz",4948:"programa-rss-cl"}


def ancestry(term):
    return {term}.union(*(ancestry(p) for p in HIERARCHY.get(term,[])))


def corpus():
    original={x["post_id"]:x for x in read("WordPress - Relações post-taxonomia - Lote 003.json")["posts"]}
    items={}
    def add(id,title,url,kind,**kw):
        assert id not in items
        items[id]={"id":id,"titulo":title,"url":url,"natureza_editorial":kind,**kw}
    for number in (1,2):
        for r in read(f"WordPress - Lote {number:03}.json")["itens"]:
            link=original[r["id"]]
            add(r["id"],r["titulo_original"],r["url"],"publicacao_wordpress",data=r.get("publicado_em_site"),
                taxonomia_original={k:link.get(k,[]) for k in ("categories","assuntos","tags")})
    prior=read("RSS LíderCast - Lote 001.json")["itens"]
    for feed in read("RSS programas - Lote 002.json")["feeds"]:
        code=feed["programa_id"]
        for r in feed["itens"]+(prior if code=="lc" else []):
            add(r["id"],r["titulo_original"],r["url"],"episodio_podcast",data=r["publicado_em_rss"],feed=code,guid=r["guid"],
                taxonomia_original={"programa_original":feed["programa"]})
    books=read("Inventário bibliográfico - Lote 003.json")
    for r in books["obras"]:
        add(r["id"],r["titulo"],r["fonte"],"obra_bibliografica",ofertas_ids=r["ofertas_de_formatos_ids"]+r["ofertas_compostas_relacionadas_ids"])
    for r in read("Livros e Palestras - Lote 002.json")["palestras"]:
        add(r["id"],r["titulo_original"],r["url"],"palestra",taxonomia_original={"categorias_da_ficha":r["categorias_originais"]})
    for r in read("../Lote 001 - Café Brasil Premium.json")["itens"]:
        add(r["id"],r["titulo_original"],r["url_observada"],"ficha_premium",taxonomia_original={"categoria_vitrine":r["categoria_original"]},
            acesso=r["acesso_integral"])
    for r in read("../Amostra.json")["unidades"]:
        if r["id"] not in items and r["id"].startswith("cbp-"):
            add(r["id"],r["titulo_original"],r.get("url_observada"),"ficha_premium",taxonomia_original={"origem":"print menu Cursos"},
                acesso="nao_verificado")
    identified={r["id"]:r for r in read("YouTube - Lote 001.json")["itens"] if r["titulo_original"]}
    av=read("Inventário audiovisual consolidado - Lote 003.json")
    for r in av["videos"]:
        y=identified.get(r["id"],{})
        add(r["id"],y.get("titulo_original"),r["url_original"],"referencia_audiovisual",
            afiliacao_canal="desconhecida",referencias_ids=r["referencias_ids"])
    for key,r in identified.items():
        if key not in items:
            add(key,r["titulo_original"],r["url_original"],"referencia_audiovisual",afiliacao_canal="desconhecida",referencias_ids=[])
    for r in read("Registro de conceitos e formulações - Lote 006.json")["registros"]:
        ev=r["evidencias"]
        add(r["id"],r["nome"],next((e["url"] for e in ev if e.get("url")),None),
            "formulacao_intelectual",atribuicao=r["estado_atribuicao"],formulacao_tipo=r["tipo"],
            referencias_documentais=ev,obras_referenciadas=r.get("obras_relacionadas",[]))
    people=read("Registro inicial de entidades - Lote 003.json")
    for r in people["confirmadas"]:
        if r["id"] not in items:
            add(r["id"],r["nome"],r["fonte"],"entidade",tipo_original=r["tipo"],identidade=r["estado"])
    for r in people["candidatas"]:
        occ=r["ocorrencias"]
        if r["id"] not in items:
            source = occ[0]["fonte"]
            public_url = source if source and source.startswith(("https://", "http://")) else None
            add(r["id"],occ[0]["rotulo_original"],public_url,"entidade",tipo_original=r["tipo_candidato"],
                identidade=r["estado"],referencias_documentais=occ,fonte_documental=source if not public_url else None)
    # As participações por ocorrência ficam vinculadas, sem criar uma obra por convidado.
    edges=read("Knowledge Graph lógico - Lote 006.json")["relacoes"]
    connected=defaultdict(list)
    kinds={"entrevista","menciona","convidado_documentado","convidado_candidato","documenta_uso_ou_atribuicao"}
    for r in edges:
        if r["tipo"] in kinds and r["origem_id"] in items:
            connected[r["origem_id"]].append({"id":r["destino_id"],"tipo":r["tipo"],"estado":r["estado_validacao_semantica"],
                                              "aresta_fonte_id":r["id"]})
    for r in read("Correspondências confirmadas.json"):
        if r["tipo"]=="divulga" and r["origem_id"] in items:
            items[r["origem_id"]]["obras_referenciadas"]=[r["destino_id"]]
    return items,connected


def groups(items):
    parent={k:k for k in items}
    provenance=[]
    def find(k):
        while k!=parent[k]:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    def join(a,b,method,source):
        if a not in parent or b not in parent: return
        x,y=sorted((find(a),find(b)))
        if x!=y:
            parent[y]=x
            provenance.append({"a":a,"b":b,"metodo":method,"proveniencia":source})
    for filename in ("Correspondências confirmadas.json","Correspondências confirmadas - Lote 002.json"):
        for e in read(filename):
            if e["tipo"]=="mesma_obra" and e["status"]=="verificado":
                join(e["origem_id"],e["destino_id"],"equivalencia_editorial_verificada",filename)
    seen={}
    for id,r in items.items():
        if r.get("guid") and r.get("url") and r.get("titulo"):
            match=(r["guid"],r["url"],normalized(r["titulo"]))
            if match in seen:
                join(seen[match],id,"guid_url_titulo_concordantes_no_mesmo_publicador","RSS programas - Lote 002.json")
            else:
                seen[match]=id
    group=defaultdict(list)
    for id in sorted(parent):
        group[find(id)].append(id)
    return dict(sorted(group.items())),provenance


def date_fields(raw):
    if not raw:
        return {"original":None,"periodo_publicacao":None,"contexto_historico":None}
    try:
        d=datetime.fromisoformat(raw) if re.match(r"^\d{4}-",raw) else parsedate_to_datetime(raw)
        year=d.year
    except (ValueError,TypeError):
        year=0
    return {"original":raw,"periodo_publicacao":str(year) if 1970<year<=2026 else None,
            "status_data":"metadado_editorial" if 1970<year<=2026 else "data_tecnica_ou_invalida_a_revisar",
            "contexto_historico":None}


def classify(anchor,keys,items,connected,snippets,disputed):
    row=items[anchor]
    hints=defaultdict(list)
    contexts=set()
    levels=set()
    source_links=[]
    main_context=set()
    ambiguity=[]
    people={}
    referenced=set()
    existing_signals={}
    memberships=set()
    for k in keys:
        r=items[k]
        title=r["titulo"] or ""
        if r["url"]: levels.add("E0")
        if title: levels.add("E1")
        original=r.get("taxonomia_original",{})
        if original: levels.add("E2")
        for t in original.get("assuntos",[]):
            area=CFG["assuntos_para_area"].get(str(t))
            if area: contexts.add(area)
        for c in original.get("categories",[]):
            if c in CATEGORY: memberships.add(CATEGORY[c])
        if r.get("feed"): memberships.add("programa-rss-"+r["feed"])
        for c in original.get("categorias_da_ficha",[]):
            contexts.update(CFG["palestra_contexto"].get(c,[]))
        for link in connected.get(k,[]):
            people[link["aresta_fonte_id"]]=link
        referenced.update(r.get("obras_referenciadas",[]))
        original_tags=original.get("tags",[])
        prior=PILOT.get(k)
        if prior:
            levels.update(prior["evidencia_operacional"]["niveis"])
            existing_signals[k]={"estado":prior["validacao_semantica"],"particao":prior["particao"],
                                 "fonte":"Matriz de classificação final - Lote 006.json"}
            previous=prior.get("avaliacao_reserva_006") or prior.get("reavaliacao_006")
            # Avaliação reservada pertence ao histórico, não é propagada como classificação.
            cached=prior["termos"] if prior["particao"]!="reserva" else []
            for t in cached:
                hints[t["id"]].append({"nivel":"histórico","metodo":"reuso_piloto_006","registro_id":k,"url":r["url"],
                                        "origem":t["base"],"tag_ids_originais":t.get("tags",[])})
        elif r["natureza_editorial"] not in {"entidade","formulacao_intelectual"}:
            lexical={t for hit in SCAN.finditer(normalized(html.unescape(title))) for t in LABELS[hit.group()]}
            for t in lexical:
                hints[t].append({"nivel":"E1","metodo":"expressao_em_contexto_no_titulo","registro_id":k,"url":r["url"]})
            for tag in original_tags:
                for t in TAGS[tag]:
                    hints[t].append({"nivel":"E2","metodo":"vinculo_tag_original","tag_ids_originais":[tag],"registro_id":k,"url":r["url"]})
            s=snippets.get(k,{})
            if s.get("disponivel"):
                levels.add("E3")
            for t,n in s.get("termos",{}).items():
                hints[t].append({"nivel":"E3","metodo":"sinal_lexical_na_descricao","ocorrencias_limitadas":n,
                                 "registro_id":k,"url":r["url"],"campo":"excerpt.rendered" if k.startswith("wp-") else "RSS description"})
        if k in disputed:
            ambiguity.append("divergencia_editorial_preservada")
        if k in INTERPRETATIONS:
            spec=INTERPRETATIONS[k]
            levels.add(spec["nivel"])
            for t in [spec["termo"],*spec["associados"]]:
                hints[t].append({"nivel":spec["nivel"],"metodo":spec["metodo"],"registro_id":k,
                                  "url":spec.get("fonte") or r["url"],"justificativa":spec["justificativa"]})
            if spec["principal"]: main_context.add(spec["termo"])
        if r["natureza_editorial"]=="formulacao_intelectual":
            # Classifica a natureza da formulação; não promove sua origem ou autoria.
            if r.get("referencias_documentais"): levels.add("E2")
        manifest = {"id":k,"titulo_original":r["titulo"],"url":r["url"],"natureza_editorial":r["natureza_editorial"],
                    "taxonomia_original":original,"data_original":r.get("data"),"feed":r.get("feed")}
        if r.get("fonte_documental"):
            manifest["fonte_documental"] = r["fonte_documental"]
        source_links.append(manifest)

    candidates=[]
    for t,ev in hints.items():
        assert t in TERMS
        bases={e["nivel"] for e in ev}
        lexical=bool({"E1","E3"}&bases)
        rule=sum({"E1":3,"E2":3,"E3":2,"histórico":2}.get(x,0) for x in bases)
        if any(e["metodo"]=="interpretacao_contextual_do_agente" for e in ev): rule+=2
        anc=ancestry(t)
        context_match=sorted(anc&contexts)
        if context_match: rule+=1
        other_tags=set().union(*(set(TERMS[other]["ids_tags_originais"]) for other in hints if other!=t))
        coexist=sorted((a,b) for a,b in COOCC if
                       (a in TERMS[t]["ids_tags_originais"] and b in other_tags) or
                       (b in TERMS[t]["ids_tags_originais"] and a in other_tags)) if len(hints)>1 else []
        if coexist and lexical and "E2" in bases: rule+=1
        candidates.append({"termo_id":t,"estado":"candidata","evidencias":ev,"pontuacao_de_ranqueamento":rule,
                           "contexto_editorial_convergente":context_match,"coocorrencia_de_apoio":coexist[:3],
                           "confianca":"media_candidata" if len(bases&{"E1","E2","E3"})>=2 else "baixa"})
    candidates.sort(key=lambda r:(-r["pontuacao_de_ranqueamento"],r["termo_id"]))
    main=None
    if not ambiguity and len(main_context)==1:
        main=next(iter(main_context))
    elif not ambiguity and candidates:
        best=candidates[0]
        levels_best={x["nivel"] for x in best["evidencias"]}
        other_score=candidates[1]["pontuacao_de_ranqueamento"] if len(candidates)>1 else 0
        if "E1" in levels_best and bool(levels_best&{"E2","E3"}) and best["pontuacao_de_ranqueamento"]-other_score>=2:
            main=best["termo_id"]
    if len(candidates)>1 and main is None: ambiguity.append("centralidade_sem_distincao")
    if row["natureza_editorial"]=="referencia_audiovisual" and not row["titulo"]: ambiguity.append("id_sem_evidencia_temática")
    if row["natureza_editorial"]=="ficha_premium": ambiguity.append("limitado_a_vitrine")
    selected=[t["termo_id"] for t in candidates]
    anc=set().union(*(ancestry(t) for t in selected))
    doc=row["natureza_editorial"] in {"formulacao_intelectual","entidade"}
    state="candidata" if selected else "catalogado_em_sua_natureza" if doc else "sem_evidencia_suficiente"
    return {
        "id":anchor,"titulo_original":row["titulo"],"natureza_editorial":row["natureza_editorial"],
        "manifestacoes":source_links,"quantidade_manifestacoes":len(keys),"programas_observados":sorted(memberships),
        "classificacao_original_preservada":True,"estado":state,"curadoria_semantica":"pendente","modelo":MODEL,
        "areas_candidatas":sorted(anc&AREAS),"macrocategorias_candidatas":sorted(anc&MACROS),"contextos_editoriais":sorted(contexts),
        "tema_principal_candidato":main,"temas_secundarios_candidatos":[t for t in selected if t!=main and TERMS[t]["tipo"] in {"tema","subtema"}],
        "subtemas_candidatos":[t for t in selected if TERMS[t]["tipo"]=="subtema"],
        "conceitos_candidatos":[t for t in selected if "conceito" in TERMS[t]["tipo"]],
        "metodologias_candidatas":[t for t in selected if "metodologia" in TERMS[t]["tipo"]],
        "termos_candidatos":candidates,"entidades_e_relacoes_preservadas":list(people.values()),"obras_referenciadas_ids":sorted(referenced),
        "contexto":date_fields(row.get("data")),"niveis_evidencia":sorted(levels),"historico_piloto":existing_signals,
        "informacao_de_atribuicao":row.get("atribuicao") or row.get("identidade"),
        "tipo_catalogado":row.get("formulacao_tipo") or row.get("tipo_original"),
        "proveniencia_documental":row.get("referencias_documentais",[]),
        "afiliacao_canal":row.get("afiliacao_canal"),"referencias_audiovisuais_ids":row.get("referencias_ids",[]),
        "ambiguidades":sorted(set(ambiguity)),
    }


def main():
    OUT.mkdir(exist_ok=True)
    inputs=read("Sinais de descrições - Lote 007.json")
    items,connected=corpus()
    indexes,relations=groups(items)
    conflicts=read("Matriz de conflitos - Lote 003.json")["programa_e_numero_com_variantes"]
    disputed={q["id"] for c in conflicts for k in ("portal","rss") for q in c[k]}
    chunks=list(indexes)
    checkpoint=[]
    fingerprints=[__file__,"Diretrizes de classificação - Lote 007.json","Sinais de descrições - Lote 007.json",
                  "Vocabulário operacional - Lote 006.json","Taxonomia Semântica V1.1 - Lote 005.json"]
    digest=hashlib.sha256(b"".join((ROOT/f).read_bytes() for f in fingerprints)).hexdigest()
    for index,start in enumerate(range(0,len(chunks),500),1):
        keys=chunks[start:start+500]
        output=OUT/f"bloco-{index:03}.jsonl"
        status=OUT/f"bloco-{index:03}.checkpoint.json"
        if status.exists():
            saved=json.loads(status.read_text())
            assert saved["fingerprint"]==digest and hashlib.sha256(output.read_bytes()).hexdigest()==saved["sha256_jsonl"]
        else:
            records=[classify(k,indexes[k],items,connected,inputs["sinais"],disputed) for k in keys]
            tmp=output.with_suffix(".tmp")
            with tmp.open("w",encoding="utf-8") as out:
                for r in records:
                    out.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
            tmp.replace(output)
            states=Counter(r["estado"] for r in records)
            saved={"bloco":index,"primeiro":keys[0],"ultimo":keys[-1],
                   "proximo":chunks[start+500] if start+500<len(chunks) else None,"processados":len(records),
                   "classificados_semanticamente_verificados":0,"temas_candidatos":states["candidata"],
                   "catalogados_por_natureza":states["catalogado_em_sua_natureza"],
                   "tema_principal_candidato":sum(bool(r["tema_principal_candidato"]) for r in records),
                   "sem_evidencia_suficiente":states["sem_evidencia_suficiente"],
                   "ambiguidades":sum(bool(r["ambiguidades"]) for r in records),"erros":0,
                   "propostas_de_termos":sum(p["registro_id"] in {m["id"] for q in records for m in q["manifestacoes"]} for p in CFG["propostas"]),
                   "fingerprint":digest,"sha256_jsonl":hashlib.sha256(output.read_bytes()).hexdigest()}
            with status.open("x",encoding="utf-8") as f:
                json.dump(saved,f,ensure_ascii=False,indent=2)
        checkpoint.append(saved)
    counter=Counter()
    for item in checkpoint:
        counter.update({k:item[k] for k in ("processados","classificados_semanticamente_verificados","temas_candidatos",
                        "tema_principal_candidato","sem_evidencia_suficiente","catalogados_por_natureza","ambiguidades","erros")})
    state={"lote":"007","modelo":MODEL,"manifestacoes_totais":len(items),"unidades_totais":len(indexes),"unioes_por_metodo":dict(Counter(x["metodo"] for x in relations)),
           "fontes_com_falha_na_descricao":inputs["erros"],"blocos":checkpoint,"totais":dict(counter),
           "propostas_sem_admissao":len(CFG["propostas"]),"ponto_de_retomada":None,
           "proximo_lote":"008 — Necessidades humanas e relações de aplicação"}
    if not (ROOT/"Processamento e equivalências - Lote 007.json").exists():
        write_new("Processamento e equivalências - Lote 007.json",{"processamento":state,"unioes":relations})
    print(json.dumps({k:v for k,v in state.items() if k!="blocos"},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
