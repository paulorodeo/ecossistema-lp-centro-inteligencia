"""Complementa os snapshots com sinais de descrições públicas, sem armazenar texto."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import html
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import urlopen

from coletar_lote_002 import ROOT, WP, write_new
from consolidar_correlacoes import normalized, read


CUT="2026-11-30T23:59:59"
SEMANTIC={"tema","subtema","conceito","conceito_autoral_candidato","metodologia_candidata",
          "conceito_de_terceiro","metodologia_de_terceiro","valor_discutido","disciplina"}
AMBIGUOUS={"estado","ia","brasil","agro","acao","desenvolvimento","escolha","tempo","vida","valores",
           "bem","mudanca","atitude","sociedade","verdade","opiniao","trabalho","dinheiro","politicos"}
VOCAB=read("Vocabulário operacional - Lote 006.json")["termos"]
ALREADY={r["id"] for r in read("Matriz de classificação final - Lote 006.json")["itens"]
         if "E3" in r["evidencia_operacional"]["niveis"]}
WP_IDS={x["id"] for n in (1,2) for x in read(f"WordPress - Lote {n:03}.json")["itens"]}
LABELS={}
for term in VOCAB:
    label=normalized(html.unescape(term["preferencial"]))
    if term["tipo"] in SEMANTIC and label not in AMBIGUOUS and len(label)>=5:
        LABELS[label]=term["id"]
SCAN=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(x) for x in sorted(LABELS,key=lambda x:(-len(x),x)))+r")(?!\w)")


def signal(text):
    clean=normalized(html.unescape(re.sub(r"<[^>]*>"," ",text or "")))
    counts=Counter(m.group() for m in SCAN.finditer(clean))
    return {"disponivel":bool(clean),"termos":{LABELS[w]:min(n,5) for w,n in counts.items() if " " in w or n>=2}}


def wp(number):
    query={"before":CUT,"per_page":100,"page":number,"orderby":"id","order":"asc",
           "_fields":"id,content.protected,excerpt.protected,excerpt.rendered"}
    with urlopen(WP+"posts?"+urlencode(query),timeout=25) as response:
        total=int(response.headers["X-WP-Total"])
        pages=int(response.headers["X-WP-TotalPages"])
        records={}
        for row in json.load(response):
            key=f"wp-cb-{row['id']}"
            e=row.get("excerpt",{})
            if key in WP_IDS and key not in ALREADY and not e.get("protected") and not row.get("content",{}).get("protected"):
                records[key]=signal(e.get("rendered"))
        return total,pages,records


def rss(feed, old):
    code=feed["programa_id"]
    accepted={r["id"] for r in feed["itens"]+(old if code=="lc" else [])}
    with urlopen(feed["fonte"],timeout=30) as response:
        channel=ET.parse(response).getroot().find("channel")
    result={}
    for item in channel.findall("item"):
        key=f"rss-{code}-{item.findtext('guid')}"
        if key in accepted and key not in ALREADY:
            result[key]=signal(item.findtext("description"))
    return result


def main():
    merged={}
    errors={}
    old=read("RSS LíderCast - Lote 001.json")["itens"]
    feeds=read("RSS programas - Lote 002.json")["feeds"]
    with sqlite3.connect(ROOT/"Checkpoint descrições - Lote 007.sqlite") as db, ThreadPoolExecutor(max_workers=4) as pool:
        db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, payload TEXT)")
        def use(key,fn,*args):
            saved=db.execute("SELECT payload FROM snapshots WHERE id=?",(key,)).fetchone()
            return (json.loads(saved[0]),None) if saved else (None,pool.submit(fn,*args))
        def finish(key,job):
            cache,future=job
            try:
                if cache is not None:
                    return cache
                payload=future.result()
                with db:
                    db.execute("INSERT INTO snapshots VALUES (?,?)",(key,json.dumps(payload)))
                return payload
            except (OSError, ValueError, KeyError, ET.ParseError, AttributeError) as exc:
                errors[key]=type(exc).__name__
                return None
        start=finish("wp-1",use("wp-1",wp,1))
        pages=start[1] if start else 0
        if start:
            merged.update(start[2])
        tasks={f"wp-{n}":use(f"wp-{n}",wp,n) for n in range(2,pages+1)}
        tasks.update({f"rss-{f['programa_id']}":use(f"rss-{f['programa_id']}",rss,f,old) for f in feeds})
        for key,j in tasks.items():
            result=finish(key,j)
            if result is None: continue
            if key.startswith("wp"):
                if tuple(result[:2])!=tuple(start[:2]):
                    errors[key]="contagem_api_divergente"
                    continue
                merged.update(result[2])
            else:
                merged.update(result)
    payload={"metodo":"Excertos WordPress e descrições RSS públicas; texto não armazenado. E3 de piloto já disponível fica no histórico.",
             "limite":"Não houve solicitação de corpo integral, áudio, vídeo ou transcrição. As ocorrências são pistas, não leitura semântica.",
             "paginas_wordpress_informadas":pages,"erros":errors,"sinais":merged}
    write_new("Sinais de descrições - Lote 007.json",payload)
    print(json.dumps({"fichas":len(merged),"descricoes_publicas":sum(s["disponivel"] for s in merged.values()),"falhas":errors},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
