"""Consulta descrições públicas só para a partição de desenvolvimento."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import html
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen

from coletar_lote_002 import ROOT, WP, write_new
from consolidar_correlacoes import normalized, read
from montar_lote_005 import SEMANTIC_TYPES, UNRELIABLE_LABELS


def text(value):
    no_tags=re.sub(r"<[^>]*>"," ",value or "")
    return normalized(html.unescape(no_tags))


def wp_batch(ids):
    query=urlencode({"include":",".join(ids),"per_page":len(ids),"_fields":"id,excerpt"})
    with urlopen(WP+"posts?"+query,timeout=20) as response:
        return {f"wp-cb-{row['id']}":text(row["excerpt"]["rendered"]) for row in json.load(response)}


def rss_batch(code, endpoint, ids):
    with urlopen(endpoint,timeout=25) as response:
        items=ET.parse(response).getroot().find("channel").findall("item")
    return {key:text(item.findtext("description")) for item in items
            if (key:=f"rss-{code}-{item.findtext('guid')}") in ids}


def main():
    base=read("Matriz de classificação - Lote 005.json")
    dev=[r for r in base["itens"] if r["particao"]=="desenvolvimento"]
    data=read("Vocabulário ampliado - Lote 005.json")["termos"]
    terms={t["id"]:t for t in data}
    feeds=read("RSS programas - Lote 002.json")["feeds"]
    ids=[r["id"].rsplit("-",1)[1] for r in dev if r["formato"]=="wordpress"]
    pending={}
    descriptions={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        requests={f"wp_{i}":pool.submit(wp_batch,ids[i:i+50]) for i in range(0,len(ids),50)}
        for feed in feeds:
            code=feed["programa_id"]
            requests[code]=pool.submit(rss_batch,code,feed["fonte"],{r["id"] for r in dev if r["feed"]==code})
        for key, job in requests.items():
            try:
                descriptions.update(job.result())
            except (OSError, ValueError, KeyError, ET.ParseError) as error:
                pending[key]=type(error).__name__
    # Somente termos precisos: palavras comuns ou rótulos ambíguos nunca ganham peso pela descrição.
    broader=UNRELIABLE_LABELS|{"bem","trabalho","mudanca","futuro","escolha","vida","familia","valores","verdade",
                             "coragem","educacao","comunicacao","lideranca","dinheiro","politica","escola","sociedade"}
    patterns={}
    for term in data:
        key=normalized(term["preferencial"])
        if term["tipo"] in SEMANTIC_TYPES and len(key)>=6 and key not in broader:
            patterns[term["id"]]=(re.compile(r"(?<!\w)"+re.escape(key)+r"(?!\w)"),1 if " " in key else 2)

    talks={r["id"]:r for r in read("Livros e Palestras - Lote 002.json")["palestras"]}
    for row in dev:
        key=row["id"]
        desc=descriptions.get(key,"")
        existing={t["id"]:t for t in row["termos"]}
        existing_primary=row["tema_principal_candidato"]
        if desc:
            row["evidencia"]["niveis"]=sorted(set(row["evidencia"]["niveis"]+["descricao"]))
            for term,(pattern,minimum) in patterns.items():
                if len(pattern.findall(desc))>=minimum:
                    evidence=existing.setdefault(term,{"id":term,"base":[],"tags":[]})
                    evidence["base"].append("descricao")
        if key in talks:
            for cat in talks[key]["categorias_originais"]:
                ids={"Liderança e Inovação":["tema-001","tema-011"],"Produtividade":["tema-019"],
                     "Comunicação, marketing e vendas":["tema-005"],"Valores e Atitudes":[]}.get(cat,[])
                for term in ids:
                    evidence=existing.setdefault(term,{"id":term,"base":[],"tags":[]})
                    evidence["base"].append("categoria_oficial_da_palestra")
                    row["evidencia"]["niveis"]=sorted(set(row["evidencia"]["niveis"]+["metadados_editoriais"]))
        if key=="obra-reflexoes-sobre-o-podcast":
            row["faceta_de_formato_referenciado"]="podcast"
        for e in existing.values():
            e["base"]=sorted(set(e["base"]))
        row["termos"]=sorted(existing.values(),key=lambda e:(-len(e["base"]),e["id"]))
        # A seleção da categoria principal continua conservadora. Sinais lexicais não comprovam centralidade.
        row["tema_principal_candidato"]=existing_primary
        row["temas_secundarios_candidatos"]=[e["id"] for e in row["termos"] if e["id"]!=existing_primary]
        row["conceitos_candidatos"]=[e["id"] for e in row["termos"] if "conceito" in terms[e["id"]]["tipo"] or "metodologia" in terms[e["id"]]["tipo"]]
        if row["termos"]:
            row["validacao_semantica"]="provisoria"
            row["confianca"]="media" if any(len(e["base"])>1 for e in row["termos"]) or row["confianca"]=="media" else "baixa"
            row["pendencias"]=["Validar centralidade e sentido no conteúdo. Indícios por descrição são candidatos."]
        if "texto_integral" in row["evidencia"]["niveis"]:
            row["evidencia"]["nota_nivel_textual"]="Passagens localizadas no texto público, sem leitura integral certificada."
    for row in base["itens"]:
        if (row["data"] or "").startswith("1970-01-01"):
            row["data_validacao"]="provavel_data_tecnica_pendente"
            row["pendencias"].append("Data original da API parece técnica; verificar a data editorial.")
    c=base["cobertura"]
    c["estados_semanticos"]=dict(Counter(r["validacao_semantica"] for r in base["itens"]))
    c["descricoes_publicas_consultadas"]=sum(bool(descriptions.get(r["id"])) for r in dev)
    c["falhas_descricao"]=pending
    c["datas_wp_sem_data_tecnica"]=[min(r["data"][:10] for r in base["itens"] if r["formato"]=="wordpress" and r["data"] and not r.get("data_validacao")),
                                   max(r["data"][:10] for r in base["itens"] if r["formato"]=="wordpress" and r["data"] and not r.get("data_validacao"))]
    c["qualidade"]={"nivel_evidencia":dict(Counter(n for r in dev for n in r["evidencia"]["niveis"])),
                    "registros_multitematicos":sum(len(r["termos"])>1 for r in dev),
                    "tema_principal_candidato_inferido":sum(bool(r["tema_principal_candidato"]) for r in dev),
                    "registros_ambiguos_selecionados":sum(r["divergencia_editorial_conhecida"] for r in base["itens"])}
    write_new("Matriz de classificação revisada - Lote 005.json",base)
    print(json.dumps(c,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
