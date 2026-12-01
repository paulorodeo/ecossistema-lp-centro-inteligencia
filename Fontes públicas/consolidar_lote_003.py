"""Consolida evidências audiovisuais, entidades e divergências sem fundir originais."""

from collections import Counter, defaultdict
import hashlib
import re

from coletar_lote_002 import write_new
from consolidar_correlacoes import normalized, read


def merge_audiovisual():
    groups = [s["referencias"] for s in read("Referências YouTube - Lote 002.json")["fontes"]]
    groups.append(read("Referências YouTube em páginas do Portal - Lote 002.json")["referencias"])
    groups.extend(f["referencias"] for f in read("Referências YouTube em RSS - Lote 002.json")["feeds"])
    prior = {item["youtube_video_id"]: item for item in read("YouTube - Lote 001.json")["itens"]}
    videos = {}
    refs = []
    for group in groups:
        for row in group:
            linkage = row["origem_id"] + "|" + row["destino_id"]
            ref_id = "ref-yt-" + hashlib.sha256(linkage.encode()).hexdigest()[:24]
            refs.append({"id":ref_id,**row})
            video = row.get("youtube_video_id")
            if not video:
                continue
            if video not in videos:
                old = prior.get(video, {})
                videos[video] = {
                    "id":"yt-"+video,"youtube_video_id":video,"url_original":row["url_destino"],
                    "titulo_original":old.get("titulo_original"),"youtube_channel_id":old.get("youtube_channel_id"),
                    "estado_afiliacao":"desconhecida","estado_disponibilidade":"nao_verificada",
                    "participacao_externa_luciano":"nao_verificada",
                    "classificacao_conteudo":"conteudo_citado_em_fonte_publica",
                    "referencias_musicais_ou_documentais":"natureza_nao_verificada",
                    "direitos_reutilizacao":"pendente","elegivel_rag_publico":False,
                    "referencias_ids":[],"contextos_de_origem":[],
                }
            record = videos[video]
            record["referencias_ids"].append(ref_id)
            if row["origem_id"].startswith("rss-cm-"):
                if "feed_cafe_brasil_musical" not in record["contextos_de_origem"]:
                    record["contextos_de_origem"].append("feed_cafe_brasil_musical")
    assert len(videos) == 4255 and len(refs) == len({r["id"] for r in refs}) == 5406
    out = {
        "origem":"WordPress e RSS, preservando todos os vínculos do Lote 002",
        "definicoes":{
            "afiliacao":["canal_oficial","outro_canal","desconhecida"],
            "disponibilidade":["disponivel","indisponivel","nao_verificada"],
            "naturezas":["participacao_externa_luciano","referencia_musical","referencia_documental","conteudo_citado"],
            "regra":"Verificar canal e natureza na fonte. Contexto musical do feed não classifica o vídeo.",
        },
        "videos":sorted(videos.values(),key=lambda v:v["id"]),"referencias":refs,
        "ids_anteriormente_identificados_fora_deste_recorte":sorted(set(prior)-set(videos)),
        "checkpoint_api":"Preservado no registro mestre e no Lote 002",
    }
    write_new("Inventário audiovisual consolidado - Lote 003.json",out)
    return len(videos),len(refs)


def candidates_and_conflicts():
    wp=read("WordPress - Lote 001.json")["itens"]+read("WordPress - Lote 002.json")["itens"]
    feeds=read("RSS programas - Lote 002.json")["feeds"]
    older=read("RSS LíderCast - Lote 001.json")["itens"]
    previous=read("Correspondências candidatas.json")
    seen=set()
    candidates=defaultdict(list)
    known=[]

    def add(kind, label, origin, url, rule):
        key=(kind,label,origin)
        if key not in seen:
            seen.add(key)
            candidates[(kind,normalized(label))].append({"rotulo_original":label,"registro_id":origin,
                                                        "fonte":url,"metodo":rule})

    portal_index=defaultdict(list)
    cast_pattern=re.compile(r"^L[ií]der\s*Cast\s+(\d+)\s+[–—-]\s+(.+)$", re.I)
    event_pattern=re.compile(r"^(?:Especial(?: Congresso)?\s+Andav)\s*[–—-]\s*", re.I)
    category_patterns={
        31:r"^lidercast (\d+)\b",
        36:r"^cafezinho (\d+)\b",
        10:r"^cafe brasil(?: expresso)? (\d+)\b",
    }
    program_codes={31:"lc",36:"cz",10:"cb"}
    for post in wp:
        for cat in set(post["categorias_originais_ids"]) & category_patterns.keys():
            number=re.search(category_patterns[cat],normalized(post["titulo_original"]))
            if number:
                portal_index[(program_codes[cat],int(number[1]))].append(post)
    feed_index=defaultdict(list)
    for feed in feeds:
        code=feed["programa_id"]
        known.append({"id":"programa-rss-"+code,"tipo":"programa","nome":feed["programa"],
                      "estado":"confirmado_na_fonte","fonte":feed["fonte"]})
        for item in feed["itens"]+(older if code=="lc" else []):
            if code=="lc":
                match=cast_pattern.match(item["titulo_original"] or "")
                if match:
                    tail=match[2]
                    if event_pattern.match(tail):
                        add("evento","Especial Andav",item["id"],item["url"],"rótulo editorial explícito no título")
                    tail=event_pattern.sub("",tail)
                    parts=re.split(r"\s+[–—-]\s+", tail, maxsplit=1)
                    if len(parts)==2 and re.fullmatch(r"[\w .’'&/-]{4,70}",parts[0]) and " " in parts[0]:
                        add("convidado",parts[0],item["id"],item["url"],"posição após número e série em título do LíderCast")
            for cat, program in program_codes.items():
                if program!=code:
                    continue
                number=re.search(category_patterns[cat],normalized(item["titulo_original"]))
                if number:
                    feed_index[(code,int(number[1]))].append(item)

    known.append({"id":"pessoa-luciano-pires","tipo":"pessoa","nome":"Luciano Pires","estado":"confirmado_na_fonte",
                  "papeis_documentados":["apresentador","autor"],"fonte":"https://lucianopires.com.br/quem-e-esse-cara/"})
    known.append({"id":"org-cafe-brasil-editorial","tipo":"organizacao","nome":"Café Brasil Editorial Ltda",
                  "estado":"confirmado_na_fonte","fonte":"https://podcasts.apple.com/br/podcast/lidercast-caf%C3%A9-brasil/id1007913628"})
    for item in read("Livros e Palestras - Lote 002.json")["palestras"]:
        known.append({"id":item["id"],"tipo":"palestra","nome":item["titulo_original"],
                      "estado":"confirmado_na_listagem","fonte":item["fonte"]})
    for item in read("Livros e Palestras - Lote 001.json")["itens"]:
        if item["tipo"]=="livro":
            known.append({"id":item["id"],"tipo":"obra","nome":item["titulo_original"],
                          "estado":"confirmado_na_listagem","fonte":item["fonte"]})

    premium=read("../Lote 001 - Café Brasil Premium.json")["itens"]
    for item in premium:
        if item["categoria_original"]=="Cursos":
            known.append({"id":item["id"],"tipo":"curso","nome":item["titulo_original"],
                          "estado":"confirmado_na_listagem","fonte":item["url_fonte"]})
    dictionary=read("../Dicionário.json")
    for term in dictionary["temas"]:
        add("conceito",term["preferencial"],term["id"],"Dicionário.json","termo candidato da taxonomia piloto; autoria pendente")
    add("referencia_musical","Marvio Ciribelli","yt-canal:UCm8_XHZkaBjq6dApi5uxp6g",
        "https://www.youtube.com/channel/UCm8_XHZkaBjq6dApi5uxp6g","nome após o título Febre de Blues na listagem indexada")

    found=[]
    for (kind,key),occurrences in sorted(candidates.items()):
        cid=hashlib.sha256((kind+"|"+key).encode()).hexdigest()[:24]
        found.append({"id":"ent-candidata-"+cid,"tipo_candidato":kind,"chave_comparacao":key,
                      "estado":"candidato", "homonimia":"nao_resolvida" if len(occurrences)>1 else "nao_avaliada",
                      "ocorrencias":occurrences})

    conflicts=[]
    for (code,num),p in sorted(portal_index.items()):
        r=feed_index.get((code,num),[])
        if r and (len(p)>1 or len(r)>1 or normalized(p[0]["titulo_original"]) != normalized(r[0]["titulo_original"])):
            conflicts.append({"programa":code,"numero":num,"estado":"revisao_necessaria",
                              "motivo":"numero repetido ou título divergente; não há fusão automática",
                              "portal":[{k:d[k] for k in ("id","titulo_original","url")} for d in p],
                              "rss":[{k:d[k] for k in ("id","guid","titulo_original","url")} for d in r]})
    dubbed=[c for c in conflicts if c["programa"]=="lc" and c["numero"]==433]
    assert len(dubbed)==1
    conflicts_out={"casos_herdados":previous,"programa_e_numero_com_variantes":conflicts,
                   "proximo":"Conferir fontes editoriais e metadados, sem inferir equivalência por número."}
    write_new("Registro inicial de entidades - Lote 003.json",{
        "confirmadas":known,"candidatas":found,"notas":["As chaves agrupam ocorrências para revisão, sem desambiguar pessoas.",
          "Papéis de citado, artista e convidado, bem como subtipo de organização, exigem evidência explícita. Nenhuma biografia foi gerada."]})
    write_new("Matriz de conflitos - Lote 003.json",conflicts_out)
    return len(known),len(found),len(conflicts)


if __name__=="__main__":
    print("audiovisual",merge_audiovisual(),flush=True)
    print("entidades e conflitos",candidates_and_conflicts(),flush=True)
