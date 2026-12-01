"""Audita metadados e aplica regras congeladas; não solicita texto integral nem áudio."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import html
import json
from pathlib import Path
import re
import sqlite3
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen

from coletar_lote_002 import ROOT, WP, write_new
from consolidar_correlacoes import normalized, read
from montar_lote_005 import SEMANTIC_TYPES, UNRELIABLE_LABELS


DATE="2026-12-01"
CUTOFF="2026-11-30T23:59:59"
EV={
    "E0":"ID e URL","E1":"Título","E2":"Metadados editoriais","E3":"Descrição ou sinopse",
    "E4":"Passagem textual localizada","E5":"Texto integral efetivamente analisado",
    "E6":"Transcrição efetivamente analisada","E7":"Curadoria humana",
}
EXCLUDE=UNRELIABLE_LABELS|{"bem","trabalho","mudanca","futuro","escolha","vida","familia","valores","verdade",
                          "coragem","educacao","comunicacao","lideranca","dinheiro","politica","escola","sociedade"}
PRIOR=read("Matriz de classificação revisada - Lote 005.json")
SAMPLE={r["id"]:r for r in PRIOR["itens"]}
OLD_WP={r["id"]:r for n in (1,2) for r in read(f"WordPress - Lote {n:03}.json")["itens"]}
WANTED={k for k,r in SAMPLE.items() if r["particao"]=="reserva" or r["validacao_semantica"]=="sem_evidencia_suficiente"}


def freeze():
    base=read("Vocabulário ampliado - Lote 005.json")
    changes=read("Definições operacionais prioritárias - Lote 006.json")["revisoes"]
    by_id={r["id"]:r for r in base["termos"]}
    for update in changes:
        t=by_id[update["id"]]
        t["definicao_anterior"]=t["definicao_candidata"]
        t.update(definicao_candidata=update["definicao"], criterios_inclusao=update["inclusao"],
                 criterios_exclusao=update["exclusao"], termos_proximos_nao_sinonimos=update["proximos_nao_sinonimos"],
                 origem_definicao="operacional_para_o_acervo",estado_definicao="revisada_para_piloto")
        example=next((x["post_ids_fora_reserva"][0] for x in t["evidencias"] if x.get("post_ids_fora_reserva")),None)
        t["exemplos_candidatos"]=[{"registro_id":example,"estado":"exemplo_de_tag_editorial"}] if example else []
    states={"conceito-001":"criacao_declarada_em_fonte_precedencia_nao_comprovada","conceito-002":"uso_documentado_autoria_exclusiva_pendente",
            "metodo-001":"metodologia_aplicada_adaptacao_candidata","tema-003":"referencia_de_terceiro_documentada",
            "termo-wp-402":"atribuicao_a_terceiro_documentada","termo-wp-3391":"expressao_recorrente_origem_pendente"}
    for k,value in states.items():
        by_id[k]["estado_atribuicao"]=value
        by_id[k]["fonte_atribuicao"]="Registro de conceitos e formulações - Lote 006.json"
    out={"versao":"1.1-operacional-l006","preserva_131_ids":True,"definicoes_individualizadas_neste_lote":len(changes),"termos":base["termos"]}
    target=ROOT/"Vocabulário revisado - Lote 006.json"
    if target.exists():
        assert read(target.name)==out
    else:
        write_new(target.name,out)
    rules={"versao":"1","regra_titulo":"frase exata normalizada, no mínimo 5 caracteres",
          "regra_descricao":"mínimo de 2 menções para palavra simples ou 1 para expressão, com exclusões ambíguas",
          "regra_tag":"tipo semântico permitido e vínculo original da publicação",
          "regra_principal":"uma correspondência precisa no título, corroborada por descrição ou tag",
          "tipos":sorted(SEMANTIC_TYPES),"exclusoes":sorted(EXCLUDE),"reserva_original":sorted(k for k,r in SAMPLE.items() if r["particao"]=="reserva")}
    files=["Vocabulário revisado - Lote 006.json","Taxonomia Semântica V1.1 - Lote 005.json",
           "Matriz de classificação revisada - Lote 005.json","auditar_evidencias_006.py"]
    manifest={"data":DATE,"regras":rules,"sha256":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}}
    frozen=ROOT/"Congelamento da reserva - Lote 006.json"
    if frozen.exists():
        assert read(frozen.name)==manifest
    else:
        write_new(frozen.name,manifest)
    return out,rules


def clean(value):
    return html.unescape(re.sub(r"<[^>]*>"," ",value or "")).strip()


def description_status(value):
    value=clean(value)
    return "publica_textual" if value else "sem_descricao"


def wp_page(page):
    fields="id,content.protected,excerpt.rendered,excerpt.protected"
    args=urlencode({"before":CUTOFF,"per_page":100,"page":page,"orderby":"id","order":"asc","_fields":fields})
    with urlopen(WP+"posts?"+args,timeout=22) as response:
        payload=json.load(response)
        total=int(response.headers["X-WP-Total"])
        pages=int(response.headers["X-WP-TotalPages"])
    statuses=[]
    target={}
    for row in payload:
        key=f"wp-cb-{row['id']}"
        protected=row.get("content",{}).get("protected")
        e=row.get("excerpt",{})
        excerpt="" if e.get("protected") or protected else clean(e.get("rendered",""))
        statuses.append({"id":key,"descricao":"publica_textual" if excerpt else "sem_descricao_publica",
                         "corpo_protegido":protected,"corpo_integral":"nao_verificado"})
        if key in WANTED and excerpt:
            target[key]=normalized(excerpt)
    return total,pages,statuses,target


def audit_wp():
    first=wp_page(1)
    total,pages=first[:2]
    status={}
    desc={}
    errors={}
    with ThreadPoolExecutor(max_workers=4) as executor:
        jobs={number:executor.submit(wp_page,number) for number in range(2,pages+1)}
        for number, job in [(1,None),*jobs.items()]:
            try:
                t,p,s,d=first if number==1 else job.result()
                if (t,p)!=(total,pages):
                    raise ValueError("Total API mudou no recorte")
                status.update((r["id"],r) for r in s)
                desc.update(d)
            except (OSError,ValueError,KeyError) as exc:
                errors[number]=type(exc).__name__
    return {"total_api":total,"total_paginas":pages,"erros":errors,"ids_auditados":len(status),"estado":"completo_no_recorte" if len(status)==total and not errors else "parcial"},status,desc


def rss_source(feed):
    code=feed["programa_id"]
    with urlopen(feed["fonte"],timeout=25) as response:
        channel=ET.parse(response).getroot().find("channel")
    status={}
    target={}
    for item in channel.findall("item"):
        guid=item.findtext("guid")
        if not guid:
            continue
        key=f"rss-{code}-{guid}"
        children={c.tag.split("}")[-1]:c for c in item}
        description=clean(item.findtext("description"))
        summary=clean(children["summary"].text) if "summary" in children else ""
        status[key]={"id":key,"feed":code,"descricao":"publica_textual" if (description or summary) else "sem_descricao_publica",
                     "roteiro":"nao_verificado","transcricao_link_anunciado":bool({"transcript","transcription"}&children.keys()),
                     "capitulos_link_anunciado":"chapters" in children,"material_complementar":"nao_verificado",
                     "enclosure":item.find("enclosure") is not None}
        if key in WANTED:
            target[key]={"descricao":normalized(description),"sumario_distinto":normalized(summary) if summary!=description else ""}
    return status,target


def audit_rss():
    feeds=read("RSS programas - Lote 002.json")["feeds"]
    output={}
    desc={}
    errors={}
    with ThreadPoolExecutor(max_workers=3) as executor:
        jobs={f["programa_id"]:executor.submit(rss_source,f) for f in feeds}
        for code,job in jobs.items():
            try:
                s,d=job.result()
                output.update(s)
                desc.update(d)
            except (OSError,ET.ParseError,AttributeError) as exc:
                errors[code]=type(exc).__name__
    return output,desc,errors


def classify(row, terms, description):
    title=normalized(row["titulo_original"])
    tags=set(row["tag_ids_originais"])
    found=[]
    for t in terms:
        if t["tipo"] not in SEMANTIC_TYPES:
            continue
        label=normalized(t["preferencial"])
        pattern=re.compile(r"(?<!\w)"+re.escape(label)+r"(?!\w)") if len(label)>=5 and label not in EXCLUDE else None
        signals=[]
        if pattern and pattern.search(title):
            signals.append("E1")
        original=sorted(tags & set(t["ids_tags_originais"]))
        if original:
            signals.append("E2")
        if pattern and len(pattern.findall(description)) >= (1 if " " in label else 2):
            signals.append("E3")
        if signals:
            found.append({"id":t["id"],"bases":signals,"tags_originais":original})
    focused=[t["id"] for t in found if "E1" in t["bases"] and ("E2" in t["bases"] or "E3" in t["bases"])]
    return found,focused[0] if len(focused)==1 else None


def main():
    vocab,rules=freeze()
    wp_checkpoint,wp,ds= audit_wp()
    rss,rs,errors= audit_rss()
    print("auditoria",wp_checkpoint,"rss",len(rss),errors,flush=True)
    stats=defaultdict(Counter)
    cat={10:"Café Brasil",31:"LíderCast",36:"Cafezinho",4948:"Café com Leite",17:"Artigos",2:"Iscas Intelectuais",5054:"Palestras"}
    for key, row in wp.items():
        original=OLD_WP.get(key,{})
        labels={cat[c] for c in original.get("categorias_originais_ids",[]) if c in cat} or {"Outros posts"}
        for label in labels:
            c=stats[("wordpress",label)]
            c["registros"]+=1
            c["descricao_publica"]+=row["descricao"]=="publica_textual"
            c["sem_descricao_publica"]+=row["descricao"]!="publica_textual"
            c["corpo_protegido"]+=row["corpo_protegido"] is True
            c["integral_nao_verificado"]+=1
    for row in rss.values():
        c=stats[("rss",row["feed"])]
        c["registros"]+=1
        c["descricao_publica"]+=row["descricao"]=="publica_textual"
        c["sem_descricao_publica"]+=row["descricao"]!="publica_textual"
        c["link_transcricao_anunciado"]+=row["transcricao_link_anunciado"]
        c["link_capitulos_anunciado"]+=row["capitulos_link_anunciado"]
        c["roteiro_nao_verificado"]+=1
    records=[]
    held=[]
    corrected=[]
    reevaluated=[]
    all_inputs=deepcopy(PRIOR["itens"])
    for row in all_inputs:
        ident=row["id"]
        evidence=row["evidencia"]
        raw=evidence["niveis"]
        level=["E0","E1"]
        if "metadados_editoriais" in raw: level.append("E2")
        if "descricao" in raw: level.append("E3")
        if "texto_integral" in raw:
            evidence["niveis"]=["passagem_textual_localizada" if n=="texto_integral" else n for n in raw]
            level.append("E4")
            corrected.append(ident)
        supplemental=rs.get(ident,{})
        desc=ds.get(ident,"") or supplemental.get("descricao","") or supplemental.get("sumario_distinto","")
        if desc and "E3" not in level: level.append("E3")
        row["evidencia_operacional"]={"niveis":level,"leitura":"passagem_localizada" if "E4" in level else "metadados",
             "texto_integral_analisado":False,"transcricao_analisada":False,"curadoria_humana":False}
        status=wp.get(ident) or rss.get(ident) or {"id":ident,"descricao":"nao_verificada","tipo":"ficha_ou_listagem"}
        row["disponibilidade_textual"]=status
        if ident in WANTED:
            hits,principal=classify(row,vocab["termos"],desc)
            # A falta de um resultado é informação sobre a evidência, não prova de ausência de tema.
            causes=[]
            if not hits:
                causes.extend(["descricao_insuficiente","limite_do_classificador_lexical","termo_adequado_nao_identificado"] if desc else
                              ["texto_util_nao_confirmado","metadados_insuficientes"])
            if not principal and len(hits)>1: causes.append("ambiguidade_de_centralidade")
            if "E4" not in level: causes.append("direitos_para_analise_integral_pendentes")
            out={"id":ident,"fonte":row["url"],"formato":row["formato"],"evidencia_niveis":level,"rotulos_candidatos":hits,
                 "tema_principal_candidato":principal,"validacao_semantica":"provisoria" if hits else "sem_evidencia_suficiente",
                 "confianca":"baixa" if hits else "nao_avaliada","causas_e_lacunas":causes,
                 "avaliacao_automatizada":True,"revisao_humana":"pendente"}
            if row["particao"]=="reserva":
                held.append(out)
                row["avaliacao_reserva_006"]=out
            else:
                had_description="descricao" in raw
                improved=bool(desc and not had_description and hits)
                out["evidencia_nova_em_relacao_ao_lote_005"]=bool(desc and not had_description)
                out["promocao_de_estado"]=improved
                row["reavaliacao_006"]=out
                if improved:
                    row["validacao_semantica"]="provisoria"
                reevaluated.append(out)
    assert len(held)==len(rules["reserva_original"])==47 and len(reevaluated)==106
    categories=[
        {"classe":"texto_integral_artigo","estado":"nao_comprovado_por_metadados"},
        {"classe":"roteiro_ou_transcricao","estado":"nao_comprovado_por_html_amplo"},
        {"classe":"descricao_sinopse_promocional","estado":"disponivel_quando_excerpt_ou_description_presentes","nota":"Tipo editorial específico exige revisão do item."},
        {"classe":"capitulos_e_material_complementar","estado":"registrar_anuncio_estruturado_em_rss_quando_presente; PDF e HTML ainda em revisão"},
        {"classe":"conteudo_restrito","estado":"flag protected observada quando presente; Premium continua condicionado a sessão"},
    ]
    write_new("Matriz de disponibilidade textual - Lote 006.json",{"coleta":DATE,"wordpress":wp_checkpoint,"erros_rss":errors,
              "por_fonte_programa_ou_tipo":[{"fonte":k[0],"programa_ou_tipo":k[1],**v} for k,v in sorted(stats.items())],
              "classes":categories,"evidencias_por_nivel":EV,
              "limite":"REST consultada com content.protected e excerpt.rendered. O campo content.rendered consta do coletor legado, mas não foi solicitado novamente. Nenhum texto integral, áudio ou transcrição foi analisado."})
    hstats={"total":len(held),"com_rotulos":sum(bool(r["rotulos_candidatos"]) for r in held),
            "sem_principal":sum(not r["tema_principal_candidato"] for r in held),
            "multiplas":sum(len(r["rotulos_candidatos"])>1 for r in held),
            "evidencia_insuficiente":sum(not r["rotulos_candidatos"] for r in held),
            "ambiguidades":sum("ambiguidade_de_centralidade" in r["causas_e_lacunas"] for r in held)}
    write_new("Avaliação da reserva - Lote 006.json",{"congelamento":"Congelamento da reserva - Lote 006.json","indicadores":hstats,
              "itens":held,"consistencia":"IDs do modelo congelado; mesmo procedimento em todas as fichas. Sem gabarito humano e sem estimativa de acurácia.",
              "necessidade_novos_termos":"Pendente de curadoria dos casos sem evidência. A lacuna pode ser de vocabulário, conteúdo ou método."})
    write_new("Matriz de classificação atualizada - Lote 006.json",{"itens":all_inputs,"correcoes_e4":corrected,
              "reavaliados_insuficientes":len(reevaluated),"promovidos_com_evidencia_nova":sum(r["promocao_de_estado"] for r in reevaluated),
              "classificacao_reserva_separada":True})
    write_new("Fila textual e de classificação - Lote 006.json",{"falhas_wp":wp_checkpoint["erros"],"falhas_rss":errors,
              "correcoes_de_evidencia":corrected,"reavaliacao":reevaluated})
    print(json.dumps({"reserva":hstats,"reavaliados":len(reevaluated),"promovidos":sum(r["promocao_de_estado"] for r in reevaluated),
                      "correcoes":corrected},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
